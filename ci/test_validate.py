"""Tests for ci/validate.py: the bounded --fetch-openapi download, the
schema provenance check, the gateway-headers availability check, the
unpublished Edge tag check, the vocabulary x-contract.instance check, the
main_branch_delta presence check, the diagnostic-ref values copied from gateway-errors, the PluginConfigBase
parser and catalog parity check, the cross-contract fixture check, the
qualification case check, JSON `null` documents, the schema header and
fixture expectation checks, and the vocabulary consistency check.

Run with: python -I -m unittest discover -s ci -p 'test_*.py'
Every request goes to a loopback server this test starts; nothing leaves the
runner. Cross-check tests build synthetic schema and fixture trees in a
temporary directory, plus one read-only pass over this repository.
Malformed schemas and expectations are tested on a copy of this repository's.
"""

from __future__ import annotations

import contextlib
import hashlib
import http.server
import importlib.util
import io
import json
import os
import re
import tempfile
import shutil
import subprocess
import threading
import unittest
import unittest.mock
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "contracts_validate", Path(__file__).resolve().parent / "validate.py"
)
validate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate)
ROOT = Path(__file__).resolve().parent.parent

LIMIT = 4096


class _Handler(http.server.BaseHTTPRequestHandler):
    # HTTP/1.0: a body without Content-Length runs until the connection closes.
    protocol_version = "HTTP/1.0"
    hits: list[str] = []

    def log_message(self, *args) -> None:
        pass

    def do_GET(self) -> None:
        type(self).hits.append(self.path)
        try:
            if self.path == "/ok":
                body = b"a" * LIMIT
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/stream":
                # No Content-Length: the client only learns the size by reading.
                self.send_response(200)
                self.end_headers()
                for _ in range(64):
                    self.wfile.write(b"b" * 1024)
            elif self.path == "/declared":
                self.send_response(200)
                self.send_header("Content-Length", str(LIMIT * 1024))
                self.end_headers()
                self.wfile.write(b"c" * 1024)
            elif self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", "/target")
                self.end_headers()
            else:
                self.send_response(200)
                self.send_header("Content-Length", "6")
                self.end_headers()
                self.wfile.write(b"target")
        except (BrokenPipeError, ConnectionResetError):
            # The client stops reading once it refuses the response.
            pass


class BoundedDownloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self) -> None:
        _Handler.hits.clear()

    def test_a_body_at_the_limit_is_returned(self) -> None:
        self.assertEqual(validate.download_capped(f"{self.base}/ok", LIMIT), b"a" * LIMIT)

    def test_an_undeclared_body_over_the_limit_is_abandoned(self) -> None:
        with self.assertRaisesRegex(validate.DownloadError, "exceeds the 4096 byte limit"):
            validate.download_capped(f"{self.base}/stream", LIMIT)

    def test_an_endless_body_is_abandoned_after_one_chunk_past_the_limit(self) -> None:
        # The response never ends and counts what is read: reading it whole,
        # or past the limit plus one chunk, fails the test instead of passing.
        chunk = validate.DOWNLOAD_CHUNK_BYTES
        limit = 3 * chunk + 1

        class EndlessResponse:
            headers: dict[str, str] = {}
            consumed = 0

            def __enter__(self):
                return self

            def __exit__(self, *exc) -> None:
                return None

            def read(self, amount: int = -1) -> bytes:
                if amount is None or amount < 0:
                    raise AssertionError("unbounded read")
                type(self).consumed += amount
                if type(self).consumed > limit + chunk:
                    raise AssertionError(f"read {type(self).consumed} bytes past the cap")
                return b"z" * amount

        class Opener:
            def open(self, url, timeout=None):
                return EndlessResponse()

        with unittest.mock.patch.object(
            validate.urllib.request, "build_opener", lambda *handlers: Opener()
        ):
            with self.assertRaisesRegex(validate.DownloadError, "byte limit"):
                validate.download_capped("https://example.invalid/openapi.yaml", limit)
        self.assertLessEqual(EndlessResponse.consumed, limit + chunk)

    def test_a_declared_length_over_the_limit_is_refused_before_reading(self) -> None:
        with self.assertRaisesRegex(validate.DownloadError, "declares 4194304 bytes"):
            validate.download_capped(f"{self.base}/declared", LIMIT)

    def test_a_redirect_is_refused_and_not_followed(self) -> None:
        with self.assertRaisesRegex(validate.DownloadError, "refusing HTTP 302 redirect"):
            validate.download_capped(f"{self.base}/redirect", LIMIT)
        self.assertEqual(_Handler.hits, ["/redirect"])

    def test_download_errors_are_os_errors_for_the_existing_report_path(self) -> None:
        self.assertTrue(issubclass(validate.DownloadError, OSError))

    def test_a_local_openapi_over_the_limit_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "openapi.yaml"
            path.write_bytes(b"x" * LIMIT)
            self.assertEqual(validate.read_capped(path, LIMIT), b"x" * LIMIT)
            path.write_bytes(b"x" * (LIMIT + 1))
            with self.assertRaisesRegex(validate.DownloadError, "exceeds the 4096 byte limit"):
                validate.read_capped(path, LIMIT)

    def test_the_pinned_document_cap_is_32_mib(self) -> None:
        self.assertEqual(validate.MAX_OPENAPI_BYTES, 32 * 1024 * 1024)


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _schema(name: str, version: int, body: dict) -> dict:
    return {
        "$schema": validate.META,
        "$id": f"{validate.BASE}/{name}/v{version}.schema.json",
        "x-contract": {
            "name": name,
            "version": version,
            "status": "proposed",
            "owner": "test",
            "provenance": [{"repo": "test", "path": "schema.json", "commit": "0" * 40}],
        },
        **body,
    }


class ProvenanceTests(unittest.TestCase):
    """A schema owned by another repository records repo, path and commit."""

    def check(self, contract: dict) -> list[str]:
        report = validate.Report()
        validate.check_provenance(Path("schema.json"), contract, report)
        return report.errors

    def test_a_full_provenance_entry_passes(self) -> None:
        entry = {"repo": "ferrum-edge/ferrum-edge", "path": "openapi.yaml", "commit": "a" * 40}
        contract = {"owner": "ferrum-edge/ferrum-edge", "provenance": [entry]}
        self.assertEqual(self.check(contract), [])

    def test_this_repository_needs_no_provenance(self) -> None:
        self.assertEqual(self.check({"owner": validate.CONTRACTS_REPO}), [])

    def test_another_owner_without_provenance_fails(self) -> None:
        for provenance in (None, [], {}):
            with self.subTest(provenance=provenance):
                contract = {"owner": "ferrum-edge/ferrum-alloy"}
                if provenance is not None:
                    contract["provenance"] = provenance
                self.assertEqual(
                    self.check(contract),
                    ["schema.json: x-contract.provenance must be a non-empty list"],
                )

    def test_an_incomplete_entry_fails(self) -> None:
        cases = {
            "repo": ({"path": "p", "commit": "a" * 40}, "repo is required"),
            "path": ({"repo": "r", "path": "", "commit": "a" * 40}, "path is required"),
            "short commit": ({"repo": "r", "path": "p", "commit": "a" * 12}, "commit must be"),
            "tag as commit": ({"repo": "r", "path": "p", "commit": "v0.9.20"}, "commit must be"),
            "uppercase commit": ({"repo": "r", "path": "p", "commit": "A" * 40}, "commit must be"),
            "not an object": ("r/p@" + "a" * 40, "must be an object"),
        }
        for label, (entry, message) in cases.items():
            with self.subTest(label):
                errors = self.check({"owner": "ferrum-edge/ferrum-edge", "provenance": [entry]})
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("x-contract.provenance[0]", errors[0])
                self.assertIn(message, errors[0])

    def test_every_repository_schema_passes(self) -> None:
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(ROOT, report)
        self.assertEqual(report.errors, [])
        owners = {
            versions[version]["x-contract"]["owner"]
            for versions in schemas.values()
            for version in versions
        }
        self.assertGreater(len(owners - {validate.CONTRACTS_REPO}), 0)


class HeaderAvailabilityTests(unittest.TestCase):
    """A gateway-headers availability is a published Edge release no later
    than the vocabulary's edge_release, or unreleased."""

    def check(self, availability: str, edge_release: str = "v0.9.20") -> list[str]:
        vocabulary = {
            "edge_release": edge_release,
            "headers": [{"name": "X-Test", "availability": availability}],
        }
        report = validate.Report()
        validate.check_vocabulary_consistency({"gateway-headers": vocabulary}, report)
        return report.errors

    def test_published_releases_up_to_edge_release_pass(self) -> None:
        for availability in ("v0.9.4", "v0.9.5", "v0.9.7", "v0.9.17", "v0.9.20", "unreleased"):
            with self.subTest(availability=availability):
                self.assertEqual(self.check(availability), [])

    def test_an_unpublished_tag_fails(self) -> None:
        for availability in ("v0.9.0", "v0.9.3", "v0.9.6", "v0.9.16", "v0.9.18"):
            with self.subTest(availability=availability):
                self.assertEqual(
                    self.check(availability),
                    [
                        "vocabularies/gateway-headers.json: "
                        f"X-Test availability {availability} was never published"
                    ],
                )

    def test_a_release_after_edge_release_fails(self) -> None:
        cases = (("v0.9.21", "v0.9.20"), ("v0.9.10", "v0.9.9"), ("v1.0.0", "v0.9.20"))
        for availability, edge_release in cases:
            with self.subTest(availability=availability):
                self.assertEqual(
                    self.check(availability, edge_release),
                    [
                        "vocabularies/gateway-headers.json: "
                        f"X-Test availability {availability} is after {edge_release}"
                    ],
                )

    def test_the_repository_vocabulary_passes(self) -> None:
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(ROOT, report)
            registry = validate.build_registry(schemas)
            vocabularies = validate.check_vocabularies(ROOT, schemas, registry, report)
            validate.check_vocabulary_consistency(vocabularies, report)
        self.assertEqual(report.errors, [])
        self.assertIn("gateway-headers", vocabularies)


class EdgeTagTests(unittest.TestCase):
    """No Edge release field names a tag that was never published."""

    def check(self, vocabulary: dict) -> list[str]:
        report = validate.Report()
        validate.check_vocabulary_consistency({"test": vocabulary}, report)
        return report.errors

    def test_published_tags_main_and_commits_pass(self) -> None:
        vocabulary = {
            "edge_release": "v0.9.20",
            "label": {"available_since": "v0.9.5"},
            "provenance": [{"repo": validate.EDGE_REPO, "ref": "v0.9.17", "commit": "a" * 40}],
            "main_branch_delta": {"ref": "main"},
        }
        self.assertEqual(self.check(vocabulary), [])

    def test_an_unpublished_tag_in_any_edge_release_field_fails(self) -> None:
        cases = {
            "edge_release": ({"edge_release": "v0.9.16"}, "/edge_release"),
            "available_since": (
                {"edge_release": "v0.9.20", "label": {"available_since": "v0.9.18"}},
                "/label/available_since",
            ),
            "provenance ref": (
                {
                    "edge_release": "v0.9.20",
                    "provenance": [{"repo": validate.EDGE_REPO, "ref": "v0.9.6"}],
                },
                "/provenance/0/ref",
            ),
            "source ref": (
                {"edge_release": "v0.9.20", "headers": [{"sources": [{"ref": "v0.9.3"}]}]},
                "/headers/0/sources/0/ref",
            ),
        }
        for label, (vocabulary, location) in cases.items():
            with self.subTest(label):
                errors = self.check(vocabulary)
                self.assertEqual(len(errors), 1, errors)
                self.assertTrue(errors[0].startswith(f"vocabularies/test.json: {location} names"))
                self.assertIn("was never published", errors[0])

    def test_another_repositorys_tag_is_not_an_edge_tag(self) -> None:
        vocabulary = {
            "edge_release": "v0.9.20",
            "provenance": [{"repo": "ferrum-edge/ferrum-nexus", "ref": "v0.9.16"}],
        }
        self.assertEqual(self.check(vocabulary), [])

    def test_a_schema_x_contract_naming_an_unpublished_tag_fails(self) -> None:
        report = validate.Report()
        contract = {"provenance": [{"repo": validate.EDGE_REPO, "ref": "v0.9.18"}]}
        validate.check_edge_tags("schema.json", contract, report, "/x-contract")
        self.assertEqual(
            report.errors,
            [
                "schema.json: /x-contract/provenance/0/ref names Edge v0.9.18, "
                "which was never published"
            ],
        )


class MainBranchDeltaTests(unittest.TestCase):
    """plugin-catalog, gateway-headers and gateway-errors keep a
    main_branch_delta on Edge main; a release resets it, never removes it."""

    RELEASE = "f" * 40
    EMPTY_DELTA = {
        "repo": validate.EDGE_REPO,
        "ref": "main",
        "commit": RELEASE,
        "summary": f"No contract-visible changes beyond v0.9.21 ({RELEASE}) at Edge main {RELEASE}.",
    }

    def check(self, vocabularies: dict[str, dict]) -> list[str]:
        report = validate.Report()
        validate.check_main_branch_delta(vocabularies, report)
        return report.errors

    def vocabularies(self, delta) -> dict[str, dict]:
        docs = {}
        for name in validate.DELTA_VOCABULARIES:
            docs[name] = {"edge_release": "v0.9.21"}
            if delta is not None:
                docs[name]["main_branch_delta"] = dict(delta)
        return docs

    def test_the_empty_delta_at_the_release_commit_passes(self) -> None:
        self.assertEqual(self.check(self.vocabularies(self.EMPTY_DELTA)), [])

    def test_a_removed_delta_fails_in_each_vocabulary(self) -> None:
        errors = self.check(self.vocabularies(None))
        self.assertEqual(len(errors), len(validate.DELTA_VOCABULARIES), errors)
        for name, error in zip(validate.DELTA_VOCABULARIES, errors):
            self.assertTrue(error.startswith(f"vocabularies/{name}.json: main_branch_delta is required"))

    def test_one_vocabulary_without_the_delta_fails_alone(self) -> None:
        vocabularies = self.vocabularies(self.EMPTY_DELTA)
        del vocabularies["gateway-errors"]["main_branch_delta"]
        errors = self.check(vocabularies)
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("vocabularies/gateway-errors.json: main_branch_delta is required"))

    def test_another_repository_or_branch_fails(self) -> None:
        for field, value in (("repo", "ferrum-edge/ferrum-alloy"), ("ref", "v0.9.21")):
            with self.subTest(field=field):
                delta = dict(self.EMPTY_DELTA, **{field: value})
                errors = self.check(self.vocabularies(delta))
                self.assertEqual(len(errors), len(validate.DELTA_VOCABULARIES), errors)
                self.assertIn("main_branch_delta must name ferrum-edge/ferrum-edge and ref main", errors[0])

    def test_a_missing_vocabulary_fails(self) -> None:
        vocabularies = self.vocabularies(self.EMPTY_DELTA)
        del vocabularies["plugin-catalog"]
        self.assertEqual(
            self.check(vocabularies),
            [
                "vocabularies/plugin-catalog.json: "
                "missing or invalid, so its main_branch_delta cannot be checked"
            ],
        )

    def test_the_repository_vocabularies_pass(self) -> None:
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(ROOT, report)
            registry = validate.build_registry(schemas)
            vocabularies = validate.check_vocabularies(ROOT, schemas, registry, report)
            validate.check_main_branch_delta(vocabularies, report)
        self.assertEqual(report.errors, [])

    def test_the_empty_delta_validates_against_each_vocabulary_schema(self) -> None:
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(ROOT, report)
            registry = validate.build_registry(schemas)
        self.assertEqual(report.errors, [])
        for name in validate.DELTA_VOCABULARIES:
            with self.subTest(name=name):
                doc = json.loads((ROOT / "vocabularies" / f"{name}.json").read_text(encoding="utf-8"))
                doc["main_branch_delta"] = dict(self.EMPTY_DELTA)
                schema = schemas[f"vocabulary-{name}"][doc["version"]]
                self.assertIsNone(validate.first_error(validate.validator(schema, registry), doc))


class SensitivityAndReservedHeaderTests(unittest.TestCase):
    """plugin-config-sensitivity matches the catalog's plugins; reserved-header-names
    sets are named for a catalog plugin."""

    def setUp(self) -> None:
        def read(name: str) -> dict:
            return json.loads((ROOT / "vocabularies" / f"{name}.json").read_text(encoding="utf-8"))

        self.catalog = read("plugin-catalog")
        self.sensitivity = read("plugin-config-sensitivity")
        self.reserved = read("reserved-header-names")

    def check(self) -> list[str]:
        report = validate.Report()
        validate.check_plugin_config_sensitivity(
            {"plugin-catalog": self.catalog, "plugin-config-sensitivity": self.sensitivity}, report
        )
        validate.check_reserved_header_names(
            {"plugin-catalog": self.catalog, "reserved-header-names": self.reserved}, report
        )
        return report.errors

    def test_the_repository_vocabularies_pass(self) -> None:
        self.assertEqual(self.check(), [])
        self.assertIn("x-real-ip", self.reserved["sets"][0]["names"])

    def test_a_catalog_plugin_without_an_entry_fails(self) -> None:
        removed = self.sensitivity["plugins"].pop()
        errors = self.check()
        self.assertEqual(errors, [f"vocabularies/plugin-config-sensitivity.json: catalog plugin {removed['name']!r} has no sensitivity entry"])

    def test_an_unknown_plugin_fails(self) -> None:
        self.sensitivity["plugins"].append({"name": "zz_unknown", "rules": []})
        errors = self.check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("'zz_unknown' is not a plugin", errors[0])

    def test_a_differently_spelled_repeated_path_fails(self) -> None:
        plugin = next(p for p in self.sensitivity["plugins"] if p["name"] == "otel_tracing")
        plugin["rules"].append({"path": ["end_point"], "sensitivity": "Secret"})
        errors = self.check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("otel_tracing repeats rule path 'end_point'", errors[0])

    def test_path_examples_follow_the_grammar(self) -> None:
        reach = validate.sensitivity_rule_reach
        config = {"providers": [{"name": "p", "base_url": "https://a/v1"}]}
        self.assertEqual(
            list(reach(config, ["providers", "*", "base_url"], "EndpointUrl")),
            [("/providers/0/base_url", "EndpointUrl")],
        )
        # Carrying '*' into the element instead would reach name and base_url.
        self.assertEqual(list(reach({"a": [{"b": "x"}]}, ["a", "b"], "Secret")), [("/a/0/b", "Secret")])
        self.assertEqual(list(reach({"a": "scalar"}, ["a", "*"], "EndpointUrl")), [("/a", "Secret")])
        self.assertEqual(list(reach({"a/b": {"~": 1}}, ["a/b", "*"], "Secret")), [("/a~1b/~0", "Secret")])
        example = self.sensitivity["path_examples"][0]
        example["applied"] = []
        errors = self.check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("path_examples[0]", errors[0])

    def test_an_unlisted_class_and_a_repeated_path_fail(self) -> None:
        plugin = next(p for p in self.sensitivity["plugins"] if p["rules"])
        self.sensitivity["sensitivities"] = [
            c for c in self.sensitivity["sensitivities"] if c["value"] != plugin["rules"][0]["sensitivity"]
        ]
        plugin["rules"].append(dict(plugin["rules"][0]))
        errors = self.check()
        self.assertTrue(any("uses unlisted sensitivity" in e for e in errors), errors)
        self.assertTrue(any("repeats rule path" in e for e in errors), errors)

    def test_the_mcp_bridge_vocabulary_passes_and_overlaps_fail(self) -> None:
        bridge = json.loads((ROOT / "vocabularies" / "mcp-openapi-bridge.json").read_text(encoding="utf-8"))
        report = validate.Report()
        validate.check_mcp_openapi_bridge({"mcp-openapi-bridge": bridge}, report)
        self.assertEqual(report.errors, [])
        self.assertIn("x-real-ip", bridge["reserved_request_headers"]["names"])
        bridge["reserved_request_headers"]["names"].append("x-ferrum-anything")
        bridge["keys"]["document"].remove("limits")
        report = validate.Report()
        validate.check_mcp_openapi_bridge({"mcp-openapi-bridge": bridge}, report)
        self.assertEqual(len(report.errors), 2, report.errors)
        self.assertTrue(any("covered by prefix 'x-ferrum-'" in e for e in report.errors))
        self.assertTrue(any("lacks 'limits'" in e for e in report.errors))

    def test_a_misnamed_or_unknown_reserved_set_fails(self) -> None:
        self.reserved["sets"][0]["name"] = "correlation_id.header"
        self.reserved["sets"].append(dict(self.reserved["sets"][0], name="nope.header_name", plugin="nope"))
        errors = self.check()
        self.assertTrue(any("must be named correlation_id.header_name" in e for e in errors), errors)
        self.assertTrue(any("names unknown plugin 'nope'" in e for e in errors), errors)


class PluginConfigSchemaFileTests(unittest.TestCase):
    """plugin-config-schemas/ matches the catalog offline: one valid 2020-12
    document per plugin, carrying the catalog's pin."""

    def setUp(self) -> None:
        self.catalog = json.loads((ROOT / "vocabularies" / "plugin-catalog.json").read_text(encoding="utf-8"))

    def check(self, catalog: dict) -> list[str]:
        report = validate.Report()
        validate.check_plugin_config_schema_files(ROOT, {"plugin-catalog": catalog}, report)
        return report.errors

    def test_the_repository_files_pass(self) -> None:
        self.assertEqual(self.check(self.catalog), [])

    def test_a_re_pin_without_regeneration_fails_every_file(self) -> None:
        catalog = json.loads(json.dumps(self.catalog))
        catalog["config_schema_document"]["sha256"] = "0" * 64
        errors = self.check(catalog)
        self.assertEqual(len(errors), len(catalog["plugins"]), errors[:3])
        self.assertTrue(all("x-generated.source differs" in e for e in errors))

    def test_a_missing_or_extra_plugin_fails(self) -> None:
        catalog = json.loads(json.dumps(self.catalog))
        removed = catalog["plugins"].pop(0)
        added = dict(removed, name="zz_new_plugin")
        catalog["plugins"].append(added)
        errors = self.check(catalog)
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(any("zz_new_plugin.schema.json: missing" in e for e in errors))
        self.assertTrue(any(f"{removed['name']}.schema.json: not a catalog plugin" in e for e in errors))


class ResourceSchemaFileTests(unittest.TestCase):
    """resource-schemas/ holds the published Edge resource request schemas."""

    def setUp(self) -> None:
        self.catalog = json.loads((ROOT / "vocabularies" / "plugin-catalog.json").read_text(encoding="utf-8"))

    def check(self, catalog: dict) -> list[str]:
        report = validate.Report()
        validate.check_resource_schema_files(ROOT, {"plugin-catalog": catalog}, report)
        return report.errors

    def test_the_repository_files_pass(self) -> None:
        self.assertEqual(self.check(self.catalog), [])

    def test_a_re_pin_without_regeneration_fails_every_file(self) -> None:
        catalog = json.loads(json.dumps(self.catalog))
        catalog["config_schema_document"]["ref"] = "v9.9.9"
        errors = self.check(catalog)
        self.assertEqual(len(errors), 2 * len(validate.plugin_config_schemas.RESOURCE_ROOTS), errors)


class YamlReaderParityTests(unittest.TestCase):
    """The generator's YAML reader and PyYAML with YAML 1.2 core resolvers agree."""

    DOC = (
        "a: 017\nb: 0o17\nc: 0x1F\nd: 1.0e288\ne: yes\nf: true\ng: ~\nh: 2026-11-27\n"
        "i: [two  spaces, 'q', \"x\\ty\"]\nj: |\n  line\n    more\nk: >-\n  folded\n  text\n"
        "l:\n  - m: 1\n    n: [1, 2]\n"
    )

    def test_the_parsers_agree_on_core_schema_scalars(self) -> None:
        report = validate.Report()
        validate.check_yaml_reader("doc", self.DOC.encode(), report)
        self.assertEqual(report.errors, [])
        yaml, loader = validate.yaml_core_12_loader()
        parsed = yaml.load(self.DOC, Loader=loader)
        self.assertEqual((parsed["a"], parsed["b"], parsed["e"], parsed["h"]), (17, 15, "yes", "2026-11-27"))

    def test_a_disagreement_is_reported(self) -> None:
        report = validate.Report()
        with unittest.mock.patch.object(validate.plugin_config_schemas, "load_yaml", return_value={"a": "17"}):
            validate.check_yaml_reader("doc", b"a: 17\n", report)
        self.assertEqual(len(report.errors), 1, report.errors)
        self.assertIn("disagree at /a: str", report.errors[0])

    def test_types_are_compared_strictly(self) -> None:
        self.assertIsNotNone(validate.yaml_difference({"a": 1}, {"a": 1.0}))
        self.assertIsNotNone(validate.yaml_difference({"a": 1}, {"a": True}))
        self.assertIsNone(validate.yaml_difference({"a": [1, "x"]}, {"a": [1, "x"]}))

    def test_a_generated_file_that_is_not_an_object_fails(self) -> None:
        catalog = json.loads((ROOT / "vocabularies" / "plugin-catalog.json").read_text(encoding="utf-8"))
        real = validate.load_json
        calls = []

        def first_is_null(path, report):
            calls.append(path)
            return None if len(calls) == 1 else real(path, report)

        report = validate.Report()
        with unittest.mock.patch.object(validate, "load_json", side_effect=first_is_null):
            validate.check_plugin_config_schema_files(ROOT, {"plugin-catalog": catalog}, report)
        self.assertEqual(len(report.errors), 1, report.errors)
        self.assertIn("a generated schema is a JSON object", report.errors[0])

    def test_non_json_constants_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "x.json"
            path.write_text('{"maximum": Infinity}\n', encoding="utf-8")
            report = validate.Report()
            self.assertIs(validate.load_json(path, report), validate.UNREADABLE)
            self.assertEqual(len(report.errors), 1, report.errors)


class SchemaKeywordTableTests(unittest.TestCase):
    """The generator walks or refuses every keyword that the 2020-12
    meta-schema, its deprecated keywords included, gives a schema or a
    reference as value."""

    def test_the_tables_cover_the_meta_schema(self) -> None:
        from jsonschema_specifications import REGISTRY

        base = "https://json-schema.org/draft/2020-12/"
        main = REGISTRY.contents(base + "schema")
        keywords = dict(main["properties"])  # the deprecated ones
        for part in main["allOf"]:
            keywords.update(REGISTRY.contents(base + part["$ref"]).get("properties", {}))
        schemas, references = set(), set()
        for key, value in keywords.items():
            text = json.dumps(value)
            if '"#meta"' in text or "schemaArray" in text:
                schemas.add(key)
            elif "uriReferenceString" in text:
                references.add(key)
        gen = validate.plugin_config_schemas
        self.assertEqual({*gen._SUBSCHEMA, *gen._SUBSCHEMA_MAP, *gen._SUBSCHEMA_LIST}, schemas)
        self.assertEqual(references, {"$ref", "$dynamicRef", "$recursiveRef", "$id"})


class ParsedOpenapiReuseTests(unittest.TestCase):
    """main() generates from the document the reader check parsed (issue #133)."""

    def setUp(self) -> None:
        from test_plugin_config_schemas import OPENAPI, catalog_for

        self.gen = validate.plugin_config_schemas
        self.openapi = OPENAPI
        self.catalog_for = catalog_for
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_checks(self, text: str, catalog: dict | None = None) -> tuple[list[str], int, int]:
        """(errors, passed checks, reader calls) of main()'s two steps."""
        data = text.encode()
        report = validate.Report()
        vocabularies = {"plugin-catalog": catalog or self.catalog_for(data)}
        with unittest.mock.patch.object(
            self.gen, "load_yaml", side_effect=self.gen.load_yaml
        ) as reader:
            parsed = validate.check_yaml_reader("doc", data, report)
            validate.check_plugin_config_schema_generation(
                self.root, "doc", data, vocabularies, report, parsed
            )
        return report.errors, report.checked, reader.call_count

    def test_the_document_is_read_once_and_the_files_are_the_same(self) -> None:
        data = self.openapi.encode()
        catalog = self.catalog_for(data)
        standalone = self.gen.build(catalog, data)
        parsed = self.gen.load_yaml(self.openapi)
        self.assertEqual(self.gen.build(catalog, data, parsed), standalone)
        self.gen.write(self.root, standalone)
        self.assertEqual(self.run_checks(self.openapi), ([], 2, 1))

    def test_generation_does_not_change_the_document(self) -> None:
        data = self.openapi.encode()
        parsed = self.gen.load_yaml(self.openapi)
        self.gen.build(self.catalog_for(data), data, parsed)
        self.assertIsNone(validate.yaml_difference(parsed, self.gen.load_yaml(self.openapi)))

    def test_a_refused_document_fails_both_checks(self) -> None:
        errors, checked, _ = self.run_checks(self.openapi + "x: &anchor 1\n")
        self.assertEqual(checked, 0)
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("YAML reader refuses the pinned file", errors[0])
        self.assertIn("schema generation failed", errors[1])

    def test_malformed_components_fail_generation(self) -> None:
        errors, _, calls = self.run_checks("components:\n  schemas: 1\n")
        self.assertEqual((len(errors), calls), (1, 1), errors)
        self.assertIn("has no components.schemas mapping", errors[0])

    def test_a_parsed_document_does_not_bypass_the_digest(self) -> None:
        errors, _, _ = self.run_checks(self.openapi, self.catalog_for(b"other"))
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("schema generation failed: openapi.yaml sha256", errors[0])

    def test_main_passes_the_parsed_document_on(self) -> None:
        parsed = object()
        with (
            unittest.mock.patch.object(validate, "check_openapi"),
            unittest.mock.patch.object(validate, "check_yaml_reader", return_value=parsed),
            unittest.mock.patch.object(
                validate, "check_plugin_config_schema_generation"
            ) as generation,
            unittest.mock.patch.object(validate, "read_capped", return_value=b"doc"),
            unittest.mock.patch("sys.argv", ["validate.py", "--openapi", "openapi.yaml"]),
            unittest.mock.patch("builtins.print"),
        ):
            validate.main()
        self.assertIs(generation.call_args.args[5], parsed)
        self.assertEqual(generation.call_args.args[2], b"doc")


class VocabularyInstanceTests(unittest.TestCase):
    """Every retained major of a vocabulary schema names its vocabulary file."""

    def run_check(self, v1_instance: str) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for version, instance in ((1, v1_instance), (2, "vocabularies/x.json")):
                schema = _schema("vocabulary-x", version, {"type": "object"})
                schema["x-contract"]["instance"] = instance
                _write(root / "schemas" / "vocabulary-x" / f"v{version}.schema.json", schema)
            _write(
                root / "vocabularies" / "x.json",
                {
                    "$schema": f"{validate.BASE}/vocabulary-x/v2.schema.json",
                    "vocabulary": "x",
                    "version": 2,
                },
            )
            report = validate.Report()
            with contextlib.redirect_stdout(io.StringIO()):
                schemas = validate.load_schemas(root, report)
                registry = validate.build_registry(schemas)
                validate.check_vocabularies(root, schemas, registry, report)
            return report.errors

    def test_every_major_naming_the_file_passes(self) -> None:
        self.assertEqual(self.run_check("vocabularies/x.json"), [])

    def test_an_earlier_major_naming_another_file_fails(self) -> None:
        self.assertEqual(
            self.run_check("vocabularies/y.json"),
            ["schemas/vocabulary-x/v1.schema.json: x-contract.instance must name its file"],
        )


class SchemaVersionTypeTests(unittest.TestCase):
    """x-contract.version and a vocabulary's version are the integer major;
    Python's == took `true` (and 1.0) for 1 (issue #108)."""

    def schema_errors(self, value) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            schema = _schema("thing", 1, {"type": "object"})
            schema["x-contract"]["version"] = value
            _write(root / "schemas" / "thing" / "v1.schema.json", schema)
            report = validate.Report()
            validate.load_schemas(root, report)
            return [e.removeprefix(f"{root}/") for e in report.errors]

    def test_the_integer_major_passes(self) -> None:
        self.assertEqual(self.schema_errors(1), [])

    def test_anything_but_the_integer_major_fails(self) -> None:
        for value in (True, "1", 2, 1.0, None):
            with self.subTest(value=value):
                self.assertEqual(
                    self.schema_errors(value),
                    ["schemas/thing/v1.schema.json: x-contract.version must be the integer 1"],
                )

    def vocabulary_errors(self, value) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            schema = _schema("vocabulary-x", 1, {"type": "object"})
            schema["x-contract"]["instance"] = "vocabularies/x.json"
            _write(root / "schemas" / "vocabulary-x" / "v1.schema.json", schema)
            _write(
                root / "vocabularies" / "x.json",
                {
                    "$schema": f"{validate.BASE}/vocabulary-x/v1.schema.json",
                    "vocabulary": "x",
                    "version": value,
                },
            )
            report = validate.Report()
            with contextlib.redirect_stdout(io.StringIO()):
                schemas = validate.load_schemas(root, report)
                registry = validate.build_registry(schemas)
                validate.check_vocabularies(root, schemas, registry, report)
            return [e.removeprefix(f"{root}/") for e in report.errors]

    def test_a_vocabulary_version_must_be_the_integer_major(self) -> None:
        self.assertEqual(self.vocabulary_errors(1), [])
        for value in (True, 1.0):
            with self.subTest(value=value):
                self.assertEqual(
                    self.vocabulary_errors(value),
                    [f"vocabularies/x.json: no schema vocabulary-x v{value}"],
                )


class MalformedDocumentTests(unittest.TestCase):
    """A malformed schema or expectation is listed as a problem and the checks go on."""

    REF = "schemas/diagnostic-ref/v1.schema.json"
    FINDING = "schemas/diagnostic-finding/v1.schema.json"
    EXPECTATIONS = "fixtures/invalid-expectations.json"

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("schemas", "fixtures", "vocabularies", "qualification"):
            shutil.copytree(ROOT / name, self.root / name)
        # The generated files play no part here, and checking them takes most of a run.
        for name in ("check_plugin_config_schema_files", "check_resource_schema_files"):
            patcher = unittest.mock.patch.object(validate, name)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.fixture = next(
            key
            for key in json.loads((ROOT / self.EXPECTATIONS).read_text(encoding="utf-8"))
            if key.startswith("diagnostic-finding/")
        )

    def edit(self, path: str, change) -> None:
        doc = json.loads((self.root / path).read_text(encoding="utf-8"))
        change(doc)
        _write(self.root / path, doc)

    def problems(self) -> list[str]:
        """What main() lists on stderr after `N problem(s):`."""
        stderr = io.StringIO()
        with (
            unittest.mock.patch("sys.argv", ["validate.py", "--root", str(self.root)]),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(stderr),
        ):
            code = validate.main()
        self.assertEqual(code, 1 if stderr.getvalue() else 0)
        return stderr.getvalue().split("problem(s):\n")[-1].splitlines()

    def test_a_schema_without_an_id_or_a_known_dialect_is_one_problem(self) -> None:
        original = (self.root / self.FINDING).read_bytes()
        for key, change in (
            ("$id", lambda doc: doc.pop("$id")),
            ("$schema", lambda doc: doc.pop("$schema")),
            ("$schema", lambda doc: doc.update({"$schema": "https://example.invalid/dialect"})),
        ):
            with self.subTest(key=key):
                self.edit(self.FINDING, change)
                problems = self.problems()
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(f"{key} must be", problems[0])
                (self.root / self.FINDING).write_bytes(original)

    def test_a_wrong_id_does_not_stop_the_later_checks(self) -> None:
        path = "schemas/diagnostic-report/v1.schema.json"  # the cross-contract checks resolve it
        original = (self.root / path).read_bytes()
        for value in ("https://[broken", "https://example.invalid/other.json", "", 5, None):
            with self.subTest(value=value):
                self.edit(path, lambda doc: doc.update({"$id": value}))
                problems = self.problems()
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(f"$id must be {validate.BASE}/diagnostic-report/v1.schema.json, "
                              f"found {value!r}", problems[0])
                (self.root / path).write_bytes(original)

    def test_a_schema_without_an_x_contract_object_is_reported(self) -> None:
        for path in (self.REF, "schemas/vocabulary-gateway-errors/v1.schema.json"):
            for value in (None, True, []):
                with self.subTest(path=path, value=value):
                    original = (self.root / path).read_bytes()
                    self.edit(path, lambda doc: doc.update({"x-contract": value}))
                    self.assertIn("missing x-contract object", self.problems()[0])
                    (self.root / path).write_bytes(original)

    def test_a_malformed_expectation_is_one_problem(self) -> None:
        for entry in ({"instance_path": ""}, {"keyword": "required"}, ["required"], None,
                      {"instance_path": "", "keyword": 1}):
            with self.subTest(entry=entry):
                self.edit(self.EXPECTATIONS, lambda doc: doc.update({self.fixture: entry}))
                problems = self.problems()
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(f"{self.fixture}: needs instance_path and keyword strings", problems[0])

    def test_a_copied_value_of_another_shape_is_reported(self) -> None:
        def gateway_error(value):
            return lambda doc: doc["properties"].update(gateway_error=value)

        for change, message in (
            (gateway_error(True), "gateway_error enum must allow null"),
            (gateway_error({"enum": [None, 5, "x"]}), "gateway_error enum [None, 5, 'x'] !="),
            (lambda doc: doc["properties"].pop("gateway_error"), "gateway_error enum must allow null"),
            (lambda doc: doc["properties"].update(ref=True), "ref pattern != x-ferrum-diagnostic-ref"),
            (lambda doc: doc["$defs"].update(Detail=True), "detail.rejection_phase enum must allow null"),
        ):
            with self.subTest(message=message):
                original = (self.root / self.REF).read_bytes()
                self.edit(self.REF, change)
                self.assertIn(f"{self.REF}: {message}", "\n".join(self.problems()))
                (self.root / self.REF).write_bytes(original)

    def test_every_problem_is_listed(self) -> None:
        self.assertEqual(self.problems(), [])
        self.edit(self.FINDING, lambda doc: doc.pop("$id"))
        self.edit(self.EXPECTATIONS, lambda doc: doc[self.fixture].pop("keyword"))
        self.edit("vocabularies/mcp-openapi-bridge.json", lambda doc: doc.pop("vocabulary"))
        problems = self.problems()
        expected = (
            "$id must be",
            "needs instance_path and keyword strings",
            "vocabulary must be 'mcp-openapi-bridge'",
            "'vocabulary' is a required property",
        )
        self.assertEqual(len(problems), len(expected), problems)
        for text, problem in zip(expected, problems):
            self.assertIn(text, problem)

    def test_a_file_name_that_ends_in_a_line_feed_is_refused(self) -> None:
        # Such a schema replaced the real major, and its fixtures were not refused either.
        schema = self.root / f"{self.FINDING}\n"
        try:
            shutil.copy(self.root / self.FINDING, schema)
        except OSError:
            self.skipTest("the file system does not allow such a name")
        shutil.copytree(self.root / "fixtures/admin-deployment-snapshot/v1",
                        self.root / "fixtures/admin-deployment-snapshot/v1\n")
        problems = "\n".join(self.problems())
        self.assertIn(f"{schema}: schema files are named v<N>.schema.json", problems)
        self.assertIn("v1\n: admin-deployment-snapshot has several majors", problems)


class NullDocumentTests(unittest.TestCase):
    """A file holding JSON `null` is a parsed document, not a read failure.

    load_json used to return None for both, so a vocabulary or a valid fixture
    replaced by `null` was skipped and CI passed (issue #107).
    """

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        _write(
            self.root / "schemas" / "thing" / "v1.schema.json",
            _schema("thing", 1, {"type": "object", "required": ["id"]}),
        )
        _write(self.root / "fixtures" / "thing" / "valid" / "thing.json", {"id": "a"})
        _write(self.root / "fixtures" / "thing" / "invalid" / "no-id.json", {})
        _write(self.root / "fixtures" / "vocabulary-x" / "valid" / "x.json", {})
        _write(self.root / "fixtures" / "vocabulary-x" / "invalid" / "array.json", [])
        self.expectations = {
            "thing/invalid/no-id.json": {"instance_path": "", "keyword": "required"},
            "vocabulary-x/invalid/array.json": {"instance_path": "", "keyword": "type"},
        }
        schema = _schema("vocabulary-x", 1, {"type": "object"})
        schema["x-contract"]["instance"] = "vocabularies/x.json"
        _write(self.root / "schemas" / "vocabulary-x" / "v1.schema.json", schema)
        _write(
            self.root / "vocabularies" / "x.json",
            {
                "$schema": f"{validate.BASE}/vocabulary-x/v1.schema.json",
                "vocabulary": "x",
                "version": 1,
            },
        )

    def run_checks(self) -> list[str]:
        _write(self.root / "fixtures" / validate.EXPECTATIONS, self.expectations)
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(self.root, report)
            registry = validate.build_registry(schemas)
            validate.check_fixtures(self.root, schemas, registry, report)
            validate.check_vocabularies(self.root, schemas, registry, report)
        return report.errors

    def test_the_synthetic_tree_passes(self) -> None:
        self.assertEqual(self.run_checks(), [])

    def test_null_is_returned_as_a_document(self) -> None:
        path = self.root / "null.json"
        path.write_text("null\n", encoding="utf-8")
        report = validate.Report()
        self.assertIsNone(validate.load_json(path, report))
        self.assertEqual(report.errors, [])

    def test_a_null_vocabulary_fails(self) -> None:
        _write(self.root / "vocabularies" / "x.json", None)
        self.assertEqual(self.run_checks(), ["{}: a vocabulary is a JSON object".format(
            self.root / "vocabularies" / "x.json")])

    def test_a_null_valid_fixture_fails_its_schema(self) -> None:
        _write(self.root / "fixtures" / "thing" / "valid" / "thing.json", None)
        errors = self.run_checks()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("thing.json: valid fixture fails thing v1 type at (root)", errors[0])

    def test_a_null_invalid_fixture_is_checked_against_its_expectation(self) -> None:
        _write(self.root / "fixtures" / "thing" / "invalid" / "null.json", None)
        self.expectations["thing/invalid/null.json"] = {"instance_path": "", "keyword": "type"}
        self.assertEqual(self.run_checks(), [])
        self.expectations["thing/invalid/null.json"] = {
            "instance_path": "",
            "keyword": "required",
        }
        errors = self.run_checks()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("null.json: expected 'required' at ''", errors[0])

    def test_a_null_cross_checked_fixture_fails_the_target(self) -> None:
        _write(self.root / "fixtures" / "thing" / "valid" / "thing.json", None)
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(self.root, report)
            registry = validate.build_registry(schemas)
            sets = validate.check_fixtures(self.root, schemas, registry, report)
            report.errors.clear()
            with unittest.mock.patch.object(
                validate, "CROSS_CHECKS", [("thing", "thing", "#")]
            ):
                validate.check_cross(schemas, registry, sets, report)
        self.assertEqual(len(report.errors), 1, report.errors)
        self.assertIn("valid thing fixture fails thing# type at (root)", report.errors[0])

    def test_a_null_or_non_object_schema_fails(self) -> None:
        for doc in (None, []):
            with self.subTest(doc=doc):
                path = self.root / "schemas" / "thing" / "v2.schema.json"
                _write(path, doc)
                report = validate.Report()
                schemas = validate.load_schemas(self.root, report)
                self.assertEqual(report.errors, [f"{path}: a schema is a JSON object"])
                self.assertEqual(sorted(schemas["thing"]), [1])

    def test_the_issue_reproduction_fails_on_a_copy_of_the_repository(self) -> None:
        import shutil
        import subprocess
        import sys

        dirs = ("schemas", "fixtures", "vocabularies", "qualification",
                "plugin-config-schemas", "resource-schemas")
        for name in dirs:
            shutil.copytree(ROOT / name, self.root / "repo" / name)
        repo = self.root / "repo"

        def run() -> subprocess.CompletedProcess:
            return subprocess.run(
                [sys.executable, "-I", str(ROOT / "ci" / "validate.py"), "--root", str(repo)],
                capture_output=True,
                text=True,
                check=False,
            )

        vocabulary = repo / "vocabularies" / "backend-egress-policy.json"
        original = vocabulary.read_bytes()
        vocabulary.write_text("null\n", encoding="utf-8")
        result = run()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("backend-egress-policy.json: a vocabulary is a JSON object", result.stderr)
        vocabulary.write_bytes(original)
        fixtures = sorted((repo / "fixtures" / "diagnostic-finding" / "valid").glob("*.json"))
        self.assertTrue(fixtures)
        for path in fixtures:
            path.write_text("null\n", encoding="utf-8")
        result = run()
        self.assertEqual(result.returncode, 1, result.stdout)
        for path in fixtures:
            self.assertIn(f"{path.name}: valid fixture fails diagnostic-finding", result.stderr)


def _below(root: Path, errors: list[str]) -> list[str]:
    """`errors` with paths relative to `root` and written with `/`."""
    return [error.replace(f"{root}{os.sep}", "").replace(os.sep, "/") for error in errors]


class FixtureGateTests(unittest.TestCase):
    """Every fixture proves something: a valid one passes, and an invalid one
    fails for exactly the reason fixtures/invalid-expectations.json states."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.fixtures = self.root / "fixtures"
        self.body = {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {"type": "string"},
                "at": {"type": "string", "format": "date-time"},
                "mode": {"anyOf": [{"const": "a"}, {"type": "integer", "minimum": 1}]},
            },
            "additionalProperties": False,
        }
        self.write_schema(1)
        _write(self.fixtures / "thing" / "valid" / "thing.json", {"id": "a"})
        _write(self.fixtures / "thing" / "invalid" / "no-id.json", {})
        self.expectations = {
            "thing/invalid/no-id.json": {"instance_path": "", "keyword": "required"}
        }

    def write_schema(self, version: int) -> None:
        _write(
            self.root / "schemas" / "thing" / f"v{version}.schema.json",
            _schema("thing", version, self.body),
        )

    def run_checks(self) -> list[str]:
        """The problems found, with paths relative to the synthetic tree."""
        _write(self.fixtures / validate.EXPECTATIONS, self.expectations)
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(self.root, report)
            registry = validate.build_registry(schemas)
            validate.check_fixtures(self.root, schemas, registry, report)
        return _below(self.root, report.errors)

    def test_the_synthetic_tree_passes(self) -> None:
        self.assertEqual(self.run_checks(), [])

    def test_an_invalid_fixture_the_schema_accepts_fails(self) -> None:
        # A loosened schema is noticed only here: no valid fixture can show it.
        del self.body["required"]
        self.write_schema(1)
        self.assertEqual(
            self.run_checks(),
            ["fixtures/thing/invalid/no-id.json: invalid fixture passes thing v1"],
        )

    def test_an_invalid_fixture_failing_for_another_reason_fails(self) -> None:
        no_id = self.fixtures / "thing" / "invalid" / "no-id.json"
        cases = {
            "keyword": ({"id": 1}, {"instance_path": "/id", "keyword": "pattern"},
                        "expected 'pattern' at '/id', got type at /id"),
            "path": ({"id": 1}, {"instance_path": "", "keyword": "type"},
                     "expected 'type' at '', got type at /id"),
            "two errors": ({"extra": 1}, {"instance_path": "", "keyword": "required"},
                           "expected one error, got 2"),
            "top keyword": ({"id": "a", "mode": 0},
                            {"instance_path": "/mode", "keyword": "minimum", "top_keyword": "oneOf"},
                            "expected top-level 'oneOf', got 'anyOf'"),
        }
        for label, (instance, expectation, message) in cases.items():
            with self.subTest(label):
                _write(no_id, instance)
                self.expectations["thing/invalid/no-id.json"] = expectation
                errors = self.run_checks()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(message, errors[0])
        # The nested reason passes once the top-level keyword is the real one.
        self.expectations["thing/invalid/no-id.json"]["top_keyword"] = "anyOf"
        self.assertEqual(self.run_checks(), [])

    def test_fixtures_and_expectations_must_match_one_to_one(self) -> None:
        _write(self.fixtures / "thing" / "invalid" / "new.json", {"id": 1})
        self.expectations["thing/invalid/renamed.json"] = {"instance_path": "", "keyword": "type"}
        errors = self.run_checks()
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("new.json: no entry in fixtures/invalid-expectations.json; got type at /id", errors[0])
        self.assertIn("thing/invalid/renamed.json names no invalid fixture", errors[1])

    def test_a_fixture_set_cannot_be_empty_or_missing(self) -> None:
        (self.fixtures / "thing" / "valid" / "thing.json").rename(
            self.fixtures / "thing" / "valid" / "thing.json.bak"
        )
        _write(self.fixtures / "orphan" / "valid" / "a.json", {})
        _write(self.root / "schemas" / "bare" / "v1.schema.json", _schema("bare", 1, {}))
        self.assertEqual(
            self.run_checks(),
            [
                "fixtures/orphan: no schema named 'orphan'",
                "fixtures/thing/valid/thing.json.bak: valid/ holds only *.json fixture files",
                "fixtures/thing: needs at least one valid fixture",
                "fixtures/bare: schema has no fixture set",
            ],
        )

    def test_every_major_of_a_multi_major_schema_needs_fixtures(self) -> None:
        self.write_schema(2)
        (self.fixtures / "thing" / "valid").rename(self.root / "valid")
        (self.fixtures / "thing" / "invalid").rename(self.root / "invalid")
        (self.fixtures / "thing" / "v1").mkdir()
        (self.root / "valid").rename(self.fixtures / "thing" / "v1" / "valid")
        (self.root / "invalid").rename(self.fixtures / "thing" / "v1" / "invalid")
        self.expectations = {
            "thing/v1/invalid/no-id.json": {"instance_path": "", "keyword": "required"}
        }
        self.assertEqual(self.run_checks(), ["fixtures/thing/v2: thing v2 has no fixtures"])

    def test_a_valid_fixture_must_be_strict_json_and_match_its_formats(self) -> None:
        path = self.fixtures / "thing" / "valid" / "thing.json"
        for text, message in (
            ('{"id": 1, "id": "a"}', "not valid JSON: duplicate key 'id'"),
            ('{"id": "a", "mode": NaN}', "not valid JSON: NaN is not JSON"),
            ('{"id": "a", "at": "2026-02-30T00:00:00Z"}', "valid fixture fails thing v1 format at /at"),
        ):
            with self.subTest(text=text):
                path.write_text(text, encoding="utf-8")
                errors = self.run_checks()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(message, errors[0])

    def test_a_standard_format_without_a_checker_fails(self) -> None:
        # jsonschema ignores a format it has no checker for, so a missing
        # dependency would turn the assertion above off.
        schemas = {"thing": {1: _schema("thing", 1, self.body)}}
        report = validate.Report()
        validate.check_formats(schemas, report)
        self.assertEqual(report.errors, [])
        checkers = {k: v for k, v in validate.FORMAT_CHECKER.checkers.items() if k != "date-time"}
        with unittest.mock.patch.object(validate.FORMAT_CHECKER, "checkers", checkers):
            validate.check_formats(schemas, report)
        self.assertEqual(len(report.errors), 1, report.errors)
        self.assertIn("schemas/thing/v1.schema.json: format 'date-time'", report.errors[0])


class SchemaHeaderTests(unittest.TestCase):
    """A schema's file name, `$id` and x-contract name the same contract major."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "schemas" / "thing" / "v1.schema.json"

    def load(self) -> tuple[dict, list[str]]:
        report = validate.Report()
        schemas = validate.load_schemas(self.root, report)
        return schemas, _below(self.root / "schemas", report.errors)

    def test_a_wrong_header_field_fails(self) -> None:
        cases = {
            "dialect": ({"$schema": "http://json-schema.org/draft-07/schema#"}, {}, "$schema must be"),
            "copied $id": ({"$id": f"{validate.BASE}/thing/v2.schema.json"}, {}, "$id must be"),
            "no x-contract": ({"x-contract": None}, {}, "missing x-contract object"),
            "name": ({}, {"name": "other"}, "x-contract.name must be 'thing'"),
            "status": ({}, {"status": "draft"}, "x-contract.status must be implemented or proposed"),
            "owner": ({}, {"owner": ""}, "x-contract.owner is required"),
        }
        for label, (top, contract, message) in cases.items():
            with self.subTest(label):
                schema = _schema("thing", 1, {})
                schema["x-contract"].update(contract)
                schema.update(top)
                _write(self.path, schema)
                _, errors = self.load()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(f"thing/v1.schema.json: {message}", errors[0])

    def test_a_schema_that_would_be_skipped_fails(self) -> None:
        _write(self.path, _schema("thing", 1, {}))
        self.assertEqual(self.load()[1], [])
        _write(self.root / "schemas" / "thing" / "v02.schema.json", _schema("thing", 2, {}))
        _write(self.root / "schemas" / "broken" / "v1.schema.json", _schema("broken", 1, {"type": "objekt"}))
        _write(self.root / "schemas" / "stray.schema.json", _schema("stray", 1, {}))
        schemas, errors = self.load()
        self.assertEqual(sorted(schemas), ["thing"])
        self.assertEqual(len(errors), 4, errors)
        self.assertIn("broken/v1.schema.json: not a valid 2020-12 schema", errors[0])
        self.assertEqual(errors[1:], [
            "broken: directory holds no valid schema",
            "stray.schema.json: only schema directories may live under schemas/",
            "thing/v02.schema.json: schema files are named v<N>.schema.json",
        ])


class EcmaPatternTests(unittest.TestCase):
    """Schema patterns use ECMA-262 `$` semantics: only the end of the input,
    never before a final line feed as in Python (issue #110)."""

    def errors(self, schema: dict, instance, extra: list[dict] | None = None) -> list[str]:
        schemas = {
            "t": {1: {"$schema": validate.META, "$id": f"{validate.BASE}/t/v1.schema.json", **schema}}
        }
        for index, other in enumerate(extra or [], start=2):
            schemas["t"][index] = {"$schema": validate.META, **other}
        registry = validate.build_registry(schemas)
        v = validate.validator(schemas["t"][1], registry)
        return [f"{e.validator} at {validate.pointer(e.absolute_path)}: {e.message}"
                for e in v.iter_errors(instance)]

    def test_end_anchor_rewrite(self) -> None:
        cases = {
            "^abc$": "^abc\\Z",
            "^a\\$b$": "^a\\$b\\Z",
            "^[$]+$": "^[$]+\\Z",
            "^[a\\]$]$": "^[a\\]$]\\Z",
            "^(a|b$)c$": "^(a|b\\Z)c\\Z",
            "^x(?![\\s\\S])": "^x(?![\\s\\S])",
            "no-anchor": "no-anchor",
        }
        for pattern, expected in cases.items():
            with self.subTest(pattern=pattern):
                self.assertEqual(validate.ecma_end_anchors(pattern), expected)

    def test_the_stand_in_is_installed_in_jsonschema(self) -> None:
        for module in (validate._jsonschema_keywords, validate._jsonschema_utils):
            with self.subTest(module=module.__name__):
                self.assertTrue(getattr(module.re, "ecma_end_anchors", False))
                self.assertIsNone(module.re.search("^abc$", "abc\n"))
                self.assertIsNotNone(module.re.search("^abc$", "abc"))
                self.assertIs(module.re.compile, re.compile)

    def test_pattern_refuses_a_trailing_line_feed(self) -> None:
        schema = {"type": "string", "pattern": "^abc$"}
        self.assertEqual(self.errors(schema, "abc"), [])
        # The message keeps the pattern as the schema writes it.
        self.assertEqual(
            self.errors(schema, "abc\n"), ["pattern at : 'abc\\n' does not match '^abc$'"]
        )
        # An escaped dollar and a dollar in a class stay literal.
        self.assertEqual(self.errors({"pattern": "^a\\$$"}, "a$"), [])
        self.assertEqual(self.errors({"pattern": "^[$]$"}, "$"), [])
        self.assertTrue(self.errors({"pattern": "^[$]$"}, "$\n"))

    def test_pattern_properties_and_additional_properties(self) -> None:
        schema = {
            "type": "object",
            "patternProperties": {"^[a-z]+$": {"type": "string"}},
            "additionalProperties": False,
        }
        self.assertEqual(self.errors(schema, {"abc": "x"}), [])
        self.assertEqual(
            self.errors(schema, {"abc": 1}), ["type at /abc: 1 is not of type 'string'"]
        )
        # "abc\n" matches no pattern, so patternProperties does not check it
        # (no type error) and additionalProperties refuses it.
        errors = self.errors(schema, {"abc\n": 1})
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("additionalProperties at :"), errors)
        self.assertIn("'^[a-z]+$'", errors[0])

    def test_unevaluated_properties_use_the_same_semantics(self) -> None:
        schema = {
            "type": "object",
            "allOf": [{"patternProperties": {"^[a-z]+$": {"type": "string"}}}],
            "unevaluatedProperties": False,
        }
        self.assertEqual(self.errors(schema, {"abc": "x"}), [])
        errors = self.errors(schema, {"abc\n": "x"})
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("unevaluatedProperties at :"), errors)

    def test_references_into_pattern_properties_resolve(self) -> None:
        schema = {
            "type": "object",
            "patternProperties": {"^foo$": {"type": "integer"}},
            "properties": {
                "copy": {"$ref": "#/patternProperties/^foo$"},
                "encoded": {"$ref": "#/%70atternProperties/%5Efoo%24"},
                "patternProperties": {"$defs": {"x": {"type": "string"}}},
                "named": {"$ref": "#/properties/patternProperties/$defs/x"},
            },
        }
        self.assertEqual(self.errors(schema, {"copy": 1, "encoded": 2, "named": "s"}), [])
        self.assertEqual(
            self.errors(schema, {"copy": "x"}), ["type at /copy: 'x' is not of type 'integer'"]
        )

    def test_a_referenced_pattern_uses_the_same_semantics(self) -> None:
        other = {
            "$id": f"{validate.BASE}/t/v2.schema.json",
            "$defs": {"Name": {"type": "string", "pattern": "^[a-z]+$"}},
        }
        schema = {"$ref": f"{validate.BASE}/t/v2.schema.json#/$defs/Name"}
        self.assertEqual(self.errors(schema, "abc", [other]), [])
        self.assertEqual(len(self.errors(schema, "abc\n", [other])), 1)

    def repository(self):
        report = validate.Report()
        schemas = validate.load_schemas(ROOT, report)
        self.assertEqual(report.errors, [])
        return schemas, validate.build_registry(schemas)

    def test_an_unpublished_edge_tag_with_a_line_feed_fails_the_vocabulary_schema(self) -> None:
        schemas, registry = self.repository()
        doc = json.loads((ROOT / "vocabularies" / "gateway-headers.json").read_text(encoding="utf-8"))
        schema = schemas["vocabulary-gateway-headers"][doc["version"]]
        self.assertIsNone(validate.first_error(validate.validator(schema, registry), doc))
        doc["headers"][0]["availability"] = "v0.9.16\n"
        error = validate.first_error(validate.validator(schema, registry), doc)
        self.assertIsNotNone(error)
        self.assertTrue(error.startswith("pattern at /headers/0/availability:"), error)

    def test_a_valid_fixture_with_a_line_feed_in_a_pattern_field_fails(self) -> None:
        schemas, registry = self.repository()
        fixture = ROOT / "fixtures" / "service-manifest" / "valid" / "plain-http.json"
        doc = json.loads(fixture.read_text(encoding="utf-8"))
        v = validate.validator(schemas["service-manifest"][1], registry)
        self.assertIsNone(validate.first_error(v, doc))
        doc["service"]["name"] += "\n"
        error = validate.first_error(v, doc)
        self.assertIsNotNone(error)
        self.assertTrue(error.startswith("pattern at /service/name:"), error)


class CopiedValueTests(unittest.TestCase):
    """diagnostic-ref copies the gateway-errors tokens and phase tokens exactly."""

    def setUp(self) -> None:
        def read(path: str):
            return json.loads((ROOT / path).read_text(encoding="utf-8"))

        self.schema = read("schemas/diagnostic-ref/v1.schema.json")
        self.errors = read("vocabularies/gateway-errors.json")
        self.headers = read("vocabularies/gateway-headers.json")

    def check(self) -> list[str]:
        report = validate.Report()
        validate.check_copied_values(
            {"diagnostic-ref": {1: self.schema}},
            {"gateway-errors": self.errors, "gateway-headers": self.headers},
            report,
        )
        return report.errors

    def phase_enum(self) -> list:
        return self.schema["$defs"]["Detail"]["properties"]["rejection_phase"]["enum"]

    def test_the_repository_values_match(self) -> None:
        self.assertEqual(self.check(), [])
        self.assertIn("loop_detected", self.phase_enum())

    def test_a_phase_token_missing_from_the_detail_enum_fails(self) -> None:
        self.phase_enum().remove("config_stale")
        errors = self.check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("detail.rejection_phase enum", errors[0])

    def test_a_pattern_that_differs_from_its_header_fails(self) -> None:
        for prop in ("ref", "replica_id"):
            with self.subTest(prop):
                original = self.schema["properties"][prop]["pattern"]
                self.schema["properties"][prop]["pattern"] = "^.*$"
                errors = self.check()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(f"{prop} pattern != x-ferrum-diagnostic-", errors[0])
                self.schema["properties"][prop]["pattern"] = original

    def test_a_new_token_selected_by_a_phase_fails(self) -> None:
        token = next(t for t in self.errors["x_gateway_error_tokens"] if not t["rejection_phases"])
        token["rejection_phases"] = ["new_phase"]
        errors = self.check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(token["token"], errors[0])

    def test_a_detail_enum_without_null_fails(self) -> None:
        self.phase_enum().remove(None)
        self.assertEqual(
            self.check(),
            [
                "schemas/diagnostic-ref/v1.schema.json: "
                "detail.rejection_phase enum must allow null"
            ],
        )


class VocabularyConsistencyTests(unittest.TestCase):
    """References and counts inside the vocabularies, which their schemas cannot express."""

    def setUp(self) -> None:
        self.vocabularies = {
            name: json.loads((ROOT / "vocabularies" / f"{name}.json").read_text(encoding="utf-8"))
            for name in ("gateway-errors", "gateway-headers", "provisioned-by")
        }
        self.errors = self.vocabularies["gateway-errors"]

    def check(self) -> list[str]:
        report = validate.Report()
        # The checks that need further vocabularies have tests of their own.
        with (
            unittest.mock.patch.object(validate, "check_plugin_config_sensitivity"),
            unittest.mock.patch.object(validate, "check_reserved_header_names"),
            unittest.mock.patch.object(validate, "check_mcp_openapi_bridge"),
        ):
            validate.check_vocabulary_consistency(self.vocabularies, report)
        return report.errors

    def test_the_repository_vocabularies_pass(self) -> None:
        self.assertEqual(self.check(), [])

    def test_an_error_class_naming_an_unknown_token_fails(self) -> None:
        self.errors["error_classes"][0]["x_gateway_error"] = "zz_unknown"
        self.errors["error_classes"][1]["x_gateway_error_overrides"] = [
            {"token": "zz_override", "when": "Never."}
        ]
        errors = self.check()
        self.assertEqual(len(errors), 2, errors)
        self.assertIn(f"class {self.errors['error_classes'][0]['value']} maps to unknown token 'zz_unknown'", errors[0])
        self.assertIn("maps to unknown token 'zz_override'", errors[1])

    def test_a_token_added_without_its_cardinalities_fails(self) -> None:
        # Consumers size metric label sets from these counts.
        token = dict(self.errors["x_gateway_error_tokens"][0], token="zz_new")
        token["metric_label_without_error_class"] = True
        self.errors["x_gateway_error_tokens"].append(token)
        errors = self.check()
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("X-Gateway-Error response header cardinality", errors[0])
        self.assertIn("ferrum_requests_total{error_class} cardinality", errors[1])

    def test_a_missing_or_repeated_surface_fails(self) -> None:
        surfaces = self.errors["surfaces"]
        removed = surfaces.pop()
        surfaces.append(dict(surfaces[0]))
        errors = self.check()
        self.assertEqual(len(errors), 2, errors)
        self.assertIn(f"duplicate cardinality surface {surfaces[0]['surface']!r}", errors[0])
        self.assertIn(f"missing cardinality surface {removed['surface']!r}", errors[1])

    def test_a_header_reference_and_a_byte_limit_are_checked(self) -> None:
        header = next(h for h in self.vocabularies["gateway-headers"]["headers"] if "values" in h)
        header["values"]["vocabulary"] = "zz-unknown"
        provisioned = self.vocabularies["provisioned-by"]
        limit = provisioned["header"]["max_length_bytes"]
        # Within the limit in characters, over it in UTF-8 bytes.
        provisioned["values"][0]["value"] = "\u00e9" * (limit // 2 + 1)
        errors = self.check()
        self.assertEqual(len(errors), 2, errors)
        self.assertIn(f"{header['name']} names unknown vocabulary 'zz-unknown'", errors[0])
        self.assertIn(f"exceeds {limit} bytes", errors[1])


class CopiedValueMajorTests(unittest.TestCase):
    """With a second diagnostic-ref major side by side, only the newest
    implemented major mirrors the current vocabulary; the retained major keeps
    the values it was published with."""

    def setUp(self) -> None:
        def read(path: str):
            return json.loads((ROOT / path).read_text(encoding="utf-8"))

        self.v1 = read("schemas/diagnostic-ref/v1.schema.json")
        self.errors = read("vocabularies/gateway-errors.json")
        self.headers = read("vocabularies/gateway-headers.json")
        # The scenario a v2 exists for: Edge retires a token. The current
        # vocabulary drops it, v2 drops it, and v1 keeps accepting it.
        self.retired = "loop_detected"
        self.errors["x_gateway_error_tokens"] = [
            t for t in self.errors["x_gateway_error_tokens"] if t["token"] != self.retired
        ]
        self.v2 = json.loads(json.dumps(self.v1))
        self.v2["$id"] = self.v1["$id"].replace("/v1.schema.json", "/v2.schema.json")
        self.v2["x-contract"]["version"] = 2
        for enum in (self.enum(self.v2), self.phase_enum(self.v2)):
            enum.remove(self.retired)

    @staticmethod
    def enum(schema: dict) -> list:
        return schema["properties"]["gateway_error"]["enum"]

    @staticmethod
    def phase_enum(schema: dict) -> list:
        return schema["$defs"]["Detail"]["properties"]["rejection_phase"]["enum"]

    def check(self, versions: dict[int, dict]) -> list[str]:
        report = validate.Report()
        validate.check_copied_values(
            {"diagnostic-ref": versions},
            {"gateway-errors": self.errors, "gateway-headers": self.headers},
            report,
        )
        return report.errors

    def test_the_retained_major_keeps_a_retired_token(self) -> None:
        self.assertIn(self.retired, self.enum(self.v1))
        self.assertIn(self.retired, self.phase_enum(self.v1))
        self.assertEqual(self.check({1: self.v1, 2: self.v2}), [])

    def test_the_newest_major_must_match_the_vocabulary(self) -> None:
        self.enum(self.v2).append(self.retired)
        errors = self.check({1: self.v1, 2: self.v2})
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("schemas/diagnostic-ref/v2.schema.json: gateway_error enum"))

    def test_a_single_major_is_still_compared(self) -> None:
        errors = self.check({1: self.v1})
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(all(e.startswith("schemas/diagnostic-ref/v1.schema.json: ") for e in errors))

    def test_a_proposed_newer_major_does_not_mirror_yet(self) -> None:
        self.v2["x-contract"]["status"] = "proposed"
        errors = self.check({1: self.v1, 2: self.v2})
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(all(e.startswith("schemas/diagnostic-ref/v1.schema.json: ") for e in errors))

    def test_no_implemented_major_fails(self) -> None:
        self.v1["x-contract"]["status"] = "proposed"
        self.assertEqual(
            self.check({1: self.v1}),
            [
                "schemas/diagnostic-ref/v1.schema.json: an implemented diagnostic-ref major, "
                "gateway-errors or gateway-headers is missing"
            ],
        )

    def test_the_mirroring_major_is_the_newest_implemented(self) -> None:
        self.assertEqual(validate.mirroring_major({1: self.v1, 2: self.v2}), 2)
        self.v2["x-contract"]["status"] = "proposed"
        self.assertEqual(validate.mirroring_major({1: self.v1, 2: self.v2}), 1)
        self.assertIsNone(validate.mirroring_major({}))


def _gated_item(
    name: str,
    ref: str,
    required: bool = False,
    scope: str | None = None,
    required_lines: tuple[str, ...] = ("                  required: [config]",),
) -> str:
    lines = [
        "              - if:",
        "                  required: [plugin_name]",
        "                  properties:",
        "                    plugin_name:",
        f"                      const: {name}",
        "                then:",
    ]
    if required:
        lines += list(required_lines)
    lines.append("                  properties:")
    if scope:
        lines += ["                    scope:", f"                      const: {scope}"]
    lines += [
        "                    config:",
        f'                      $ref: "#/components/schemas/{ref}"',
    ]
    return "\n".join(lines) + "\n"


def _ungated_item(condition: list[str], consequence: list[str]) -> str:
    lines = ["        - if:", "            properties:"]
    lines += ["              " + line for line in condition]
    lines += ["          then:"] + ["            " + line for line in consequence]
    return "\n".join(lines) + "\n"


def _scope_item(name: str, scope: str) -> str:
    """An item outside the enabled gate that only constrains `scope`."""
    return _ungated_item(
        ["plugin_name:", f"  const: {name}"], ["properties:", "  scope:", f"    const: {scope}"]
    )


def _openapi(gated: str, ungated: str = "", gate: str = "const: false") -> str:
    return (
        "components:\n"
        "  schemas:\n"
        "    PluginConfigBase:\n"
        "      type: object\n"
        "      allOf:\n"
        "        - if:\n"
        "            properties:\n"
        "              enabled:\n"
        "                not:\n"
        f"                  {gate}\n"
        "          then:\n"
        "            allOf:\n" + gated + ungated + "\n"
        "    AConfig:\n"
        "      type: object\n"
        "    BConfig:\n"
        "      type: object\n"
    )


class PluginConfigRuleTests(unittest.TestCase):
    """PluginConfigBase is read one if/then item at a time, and the catalog's
    pointer, config_required_when_enabled and scope_constraint must match it."""

    def rules(self, text: str) -> tuple[dict, list[str]]:
        report = validate.Report()
        rules = validate.plugin_config_rules(text, report, "openapi.yaml")
        return rules, report.errors

    def test_each_item_contributes_its_ref_requirement_and_scope(self) -> None:
        text = _openapi(
            _gated_item("a", "AConfig", required=True, scope="global")
            + _gated_item("b", "BConfig"),
            _scope_item("b", "proxy"),
        )
        rules, errors = self.rules(text)
        self.assertEqual(errors, [])
        self.assertEqual(
            rules,
            {
                "a": {"ref": "AConfig", "config_required": True, "scope": "global"},
                "b": {"ref": "BConfig", "config_required": False, "scope": "proxy"},
            },
        )

    def test_a_block_outside_components_schemas_is_not_read(self) -> None:
        text = _openapi(_gated_item("a", "AConfig"))
        base = text[text.index("    PluginConfigBase:"):text.index("    AConfig:")]
        rest = text.replace(base, "")
        expected = {"a": {"ref": "AConfig", "config_required": False, "scope": None}}
        self.assertEqual(self.rules(rest + base), (expected, []))
        for label, misplaced in {
            "another components key": rest + "  x-test:\n" + base,
            "before schemas": rest.replace("  schemas:\n", "  x-test:\n" + base + "  schemas:\n"),
            "another top-level key": rest + "x-test:\n" + base,
            "schemas of another top-level key": "components:\n  x: 1\nx-test:\n  schemas:\n" + base,
            "schemas of another components key": rest.replace(
                "components:\n", "components:\n x-example:\n  schemas:\n" + base
            ).replace("\n  schemas:\n    AConfig", "\n schemas:\n    AConfig"),
        }.items():
            with self.subTest(label):
                self.assertEqual(
                    self.rules(misplaced), ({}, ["openapi.yaml: no components.schemas.PluginConfigBase"])
                )

    def test_the_next_component_ends_the_section_whatever_its_name(self) -> None:
        text = _openapi(_gated_item("a", "AConfig"))
        for name in ("_Other", "9Other", "-other", '"Other"', "? Other\n    "):
            with self.subTest(name=name):
                moved = text.replace("      allOf:\n        - if", f"    {name}:\n      allOf:\n        - if", 1)
                self.assertNotEqual(moved, text)
                self.assertEqual(
                    self.rules(moved),
                    ({}, ["openapi.yaml: PluginConfigBase has no plugin_name if/then blocks"]),
                )
                after = text.replace("    AConfig:\n", f"    {name}:\n      type: object\n    AConfig:\n")
                self.assertEqual(self.rules(after), self.rules(text))

    def test_a_quoted_name_of_the_section_is_a_problem(self) -> None:
        text = _openapi(_gated_item("a", "AConfig")).replace("PluginConfigBase:", '"PluginConfigBase":')
        rules, errors = self.rules(text)
        self.assertEqual((rules, len(errors)), ({}, 1), errors)
        self.assertIn("expected `PluginConfigBase:`", errors[0])

    def test_a_document_that_cannot_be_read_is_a_problem(self) -> None:
        for data, message in (
            (b"components: [\n", "PyYAML cannot parse the file"),
            (b"components:\n  schemas:\n    [Other]: {}\n", "has a key that is not a plain name"),
        ):
            with self.subTest(message=message):
                document = {"sha256": hashlib.sha256(data).hexdigest()}
                catalog = {"config_schema_document": document, "plugins": []}
                report = validate.Report()
                validate.check_openapi("openapi.yaml", data, {"plugin-catalog": catalog}, report)
                self.assertEqual(len(report.errors), 1, report.errors)
                self.assertIn(message, report.errors[0])

    def test_a_scope_only_item_leaks_nothing_into_the_next_item(self) -> None:
        # The line scanner this replaced kept `b` current after its scope-only
        # item and charged the next item's $ref to it.
        text = _openapi(
            _gated_item("b", "BConfig"),
            _scope_item("b", "proxy")
            + _ungated_item(
                ["scope:", "  const: proxy"],
                ["properties:", "  config:", '    $ref: "#/components/schemas/AConfig"'],
            ),
        )
        rules, errors = self.rules(text)
        self.assertEqual(errors, [])
        self.assertEqual(
            rules, {"b": {"ref": "BConfig", "config_required": False, "scope": "proxy"}}
        )

    def test_a_config_constraint_outside_the_enabled_gate_fails(self) -> None:
        text = _openapi(
            _gated_item("a", "AConfig"),
            _ungated_item(["plugin_name:", "  const: a"], ["required: [config]"]),
        )
        _, errors = self.rules(text)
        self.assertEqual(errors, ["openapi.yaml: a: a config constraint outside the enabled gate"])

    def test_conflicting_scopes_fail(self) -> None:
        text = _openapi(
            _gated_item("a", "AConfig", scope="global"), _scope_item("a", "proxy")
        )
        _, errors = self.rules(text)
        self.assertEqual(errors, ["openapi.yaml: a constrains scope to both global and proxy"])

    def test_an_enabled_predicate_other_than_not_false_fails(self) -> None:
        # Inverting the gate keeps every name, $ref and requirement in place;
        # the reader must refuse it rather than count them as enabled-only.
        for gate in ("const: true", "const: false\n                  type: boolean"):
            with self.subTest(gate=gate):
                text = _openapi(_gated_item("a", "AConfig", required=True), gate=gate)
                rules, errors = self.rules(text)
                self.assertIn("unsupported enabled predicate", errors[0])
                self.assertNotEqual(
                    rules.get("a"), {"ref": "AConfig", "config_required": True, "scope": None}
                )

    def test_an_else_branch_is_refused(self) -> None:
        # Moving the plugin conditionals into the gate's `else` keeps the
        # predicate, names, $refs and requirements, but applies them only to
        # disabled configs; the reader must refuse it, not count them.
        gate_else = _openapi(_gated_item("a", "AConfig", required=True)).replace(
            "          then:\n            allOf:\n",
            "          then:\n            type: object\n          else:\n            allOf:\n",
        )
        item_else = _openapi(
            _gated_item("a", "AConfig")
            + "                else:\n                  required: [config]\n"
        )
        for label, text in (("gate", gate_else), ("plugin item", item_else)):
            with self.subTest(label):
                rules, errors = self.rules(text)
                self.assertTrue(
                    any("unsupported key 'else:' beside then" in e for e in errors), errors
                )
                self.assertNotEqual(
                    rules.get("a"), {"ref": "AConfig", "config_required": True, "scope": None}
                )

    def test_a_quoted_mapping_key_is_refused(self) -> None:
        for key in ('"required"', "'required'"):
            with self.subTest(key=key):
                text = _openapi(
                    _gated_item(
                        "a",
                        "AConfig",
                        required=True,
                        required_lines=(f"                  {key}: [config]",),
                    )
                )
                _, errors = self.rules(text)
                self.assertEqual(len(errors), 1, errors)
                line = f"{key}: [config]"
                self.assertIn(f"quoted YAML key {line!r} is not supported", errors[0])

    def test_quoted_and_block_required_lists_are_read(self) -> None:
        spellings = {
            "double-quoted flow": ('                  required: ["config"]',),
            "single-quoted flow": ("                  required: [plugin_name, 'config']",),
            "nested block": ("                  required:", "                    - config"),
            "same-indent block": ("                  required:", "                  - \"config\""),
        }
        for label, required_lines in spellings.items():
            with self.subTest(label):
                text = _openapi(
                    _gated_item("a", "AConfig", required=True, required_lines=required_lines)
                )
                rules, errors = self.rules(text)
                self.assertEqual(errors, [])
                self.assertEqual(
                    rules, {"a": {"ref": "AConfig", "config_required": True, "scope": None}}
                )

    def test_an_unknown_required_spelling_fails(self) -> None:
        spellings = {
            "scalar": ("                  required: config",),
            "flow mapping": ("                  required: {config: true}",),
            "block mapping": ("                  required:", "                    config: true"),
        }
        for label, required_lines in spellings.items():
            with self.subTest(label):
                text = _openapi(
                    _gated_item("a", "AConfig", required=True, required_lines=required_lines)
                    + _gated_item("b", "BConfig")
                )
                rules, errors = self.rules(text)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("a: unsupported then required:", errors[0])
                self.assertNotIn("a", rules)

    def check_catalog(self, config_schema: dict) -> list[str]:
        text = _openapi(_gated_item("a", "AConfig", required=True, scope="global"))
        data = text.encode("utf-8")
        catalog = {
            "config_schema_document": {"sha256": hashlib.sha256(data).hexdigest()},
            "plugins": [{"name": "a", "config_schema": config_schema}],
        }
        report = validate.Report()
        validate.check_openapi("openapi.yaml", data, {"plugin-catalog": catalog}, report)
        return report.errors

    def test_a_matching_catalog_entry_passes(self) -> None:
        entry = {
            "document": "openapi.yaml",
            "pointer": "#/components/schemas/AConfig",
            "config_required_when_enabled": True,
            "scope_constraint": "global",
        }
        self.assertEqual(self.check_catalog(entry), [])

    def test_catalog_drift_from_plugin_config_base_fails(self) -> None:
        base = {
            "document": "openapi.yaml",
            "pointer": "#/components/schemas/AConfig",
            "config_required_when_enabled": True,
            "scope_constraint": "global",
        }
        cases = {
            "pointer": ({"pointer": "#/components/schemas/BConfig"}, "references 'AConfig'"),
            "config required": (
                {"config_required_when_enabled": False},
                "config_required_when_enabled is True, catalog has False",
            ),
            "scope": ({"scope_constraint": "proxy"}, "scope_constraint is 'global'"),
            "no scope": ({"scope_constraint": None}, "scope_constraint is 'global'"),
        }
        for label, (change, message) in cases.items():
            with self.subTest(label):
                entry = {**base, **change}
                if entry["scope_constraint"] is None:
                    del entry["scope_constraint"]
                errors = self.check_catalog(entry)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(message, errors[0])


class PinnedOpenapiTests(unittest.TestCase):
    """The catalog describes exactly the pinned openapi.yaml."""

    def check(self, data: bytes, plugins: dict[str, str], digest: str | None = None) -> list[str]:
        catalog = {
            "config_schema_document": {"sha256": digest or hashlib.sha256(data).hexdigest()},
            "plugins": [
                {
                    "name": name,
                    "config_schema": {
                        "pointer": f"#/components/schemas/{component}",
                        "config_required_when_enabled": False,
                    },
                }
                for name, component in plugins.items()
            ],
        }
        report = validate.Report()
        validate.check_openapi("openapi.yaml", data, {"plugin-catalog": catalog}, report)
        return report.errors

    def test_another_document_than_the_pinned_one_fails(self) -> None:
        data = _openapi(_gated_item("a", "AConfig")).encode()
        self.assertEqual(self.check(data, {"a": "AConfig"}), [])
        errors = self.check(data + b"# changed\n", {"a": "AConfig"}, hashlib.sha256(data).hexdigest())
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("does not match the catalog's", errors[0])

    def test_a_plugin_or_component_only_one_side_has_fails(self) -> None:
        text = _openapi(_gated_item("a", "AConfig") + _gated_item("b", "GoneConfig"))
        self.assertEqual(
            self.check(text.encode(), {"b": "GoneConfig"}),
            [
                "openapi.yaml: b: #/components/schemas/GoneConfig does not resolve",
                "openapi.yaml: PluginConfigBase names 'a', which the catalog lacks",
            ],
        )
        self.assertEqual(
            self.check(b"openapi: 3.1.0\n", {"a": "AConfig"}),
            ["openapi.yaml: no components.schemas section"],
        )


def _git(root: Path, *args: str) -> str:
    import os
    import subprocess

    env = {
        "PATH": os.environ.get("PATH", os.defpath),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True, env=env
    ).stdout


class CompatTagTests(unittest.TestCase):
    """--compat-tag: the contracts-edge-1.* stability promise against a released tag
    (issue #109). A synthetic repository holds one tagged release."""

    TAG = "contracts-edge-1.0.0"
    SCHEMA = "schemas/thing/v1.schema.json"

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        _git(self.root, "init", "-q", "-b", "main")
        self.write_schema(
            1,
            {
                "type": "object",
                "description": "A thing.",
                "required": ["name"],
                "properties": {
                    "name": {"type": "string", "pattern": "^[a-z]{1,63}$"},
                    "description": {"type": "string", "maxLength": 100},
                },
            },
        )
        _write(self.root / "fixtures" / "thing" / "valid" / "long-name.json", {"name": "a" * 40})
        vocabulary = _schema("vocabulary-x", 1, {"type": "object", "required": ["vocabulary"]})
        vocabulary["x-contract"]["status"] = "implemented"
        _write(self.root / "schemas" / "vocabulary-x" / "v1.schema.json", vocabulary)
        _write(self.root / "vocabularies" / "x.json", {"vocabulary": "x", "version": 1})
        self.release(self.TAG)
        self.acknowledgements = None

    def write_schema(self, version: int, body: dict, status: str = "implemented") -> dict:
        schema = _schema("thing", version, body)
        schema["x-contract"]["status"] = status
        _write(self.root / "schemas" / "thing" / f"v{version}.schema.json", schema)
        return schema

    def edit_schema(self, change) -> dict:
        path = self.root / self.SCHEMA
        schema = json.loads(path.read_text(encoding="utf-8"))
        change(schema)
        _write(path, schema)
        return schema

    def commit(self) -> None:
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "--allow-empty", "-m", "change")

    def release(self, tag: str, commit: bool = True) -> None:
        """Commit (with the release record release.yml requires) and tag `tag`."""
        record = self.root / "docs" / "releases" / f"{tag}.md"
        record.parent.mkdir(parents=True, exist_ok=True)
        record.write_text(f"# {tag}\n", encoding="utf-8")
        if commit:
            self.commit()
        _git(self.root, "tag", "-a", "-m", "release", tag)

    def run_check(self, tag: str | None = None) -> tuple[list[str], int]:
        if self.acknowledgements is not None:
            _write(self.root / validate.COMPAT_ACKNOWLEDGEMENTS, self.acknowledgements)
        report = validate.Report()
        schemas = validate.load_schemas(self.root, report)
        registry = validate.build_registry(schemas)
        report.errors.clear()
        before = report.checked
        validate.check_released(self.root, tag or self.TAG, schemas, registry, report)
        return report.errors, report.checked - before

    def test_an_unchanged_tree_passes(self) -> None:
        errors, checked = self.run_check()
        self.assertEqual(errors, [])
        self.assertEqual(checked, 4)  # two majors, one fixture, one vocabulary

    def test_annotation_and_x_contract_changes_pass(self) -> None:
        def change(schema):
            schema["description"] = "Reworded."
            schema["properties"]["name"]["title"] = "Name"
            schema["properties"]["name"]["$comment"] = "note"
            schema["x-contract"]["notes"] = "provenance corrected"

        self.edit_schema(change)
        self.assertEqual(self.run_check()[0], [])

    def test_a_removed_major_fails(self) -> None:
        (self.root / self.SCHEMA).unlink()
        self.write_schema(2, {"type": "object"})
        errors, _ = self.run_check()
        self.assertIn(
            f"{self.SCHEMA}: major released in {self.TAG} is missing or invalid in the tree",
            errors,
        )

    def test_a_narrowed_pattern_no_fixture_reaches_fails(self) -> None:
        schema = self.edit_schema(
            lambda s: s["properties"]["name"].update(pattern="^[a-z]{1,50}$")
        )
        errors, _ = self.run_check()
        self.assertEqual(len(errors), 1, errors)
        digest = validate.constraint_digest(schema)
        self.assertIn(f"{self.SCHEMA}: constraints differ from {self.TAG}", errors[0])
        self.assertIn(digest, errors[0])

    def test_a_released_major_demoted_to_proposed_fails(self) -> None:
        self.edit_schema(lambda s: s["x-contract"].update(status="proposed"))
        errors, _ = self.run_check()
        self.assertEqual(
            errors, [f"{self.SCHEMA}: implemented in {self.TAG}; a released major stays implemented"]
        )

    def test_true_and_1_are_different_constraints(self) -> None:
        self.edit_schema(lambda s: s["properties"].update(flag={"const": True}))
        self.release("contracts-edge-1.0.1")
        self.edit_schema(lambda s: s["properties"].update(flag={"const": 1}))
        errors, _ = self.run_check("contracts-edge-1.0.1")
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("constraints differ", errors[0])

    def test_a_property_named_description_is_still_compared(self) -> None:
        self.edit_schema(lambda s: s["properties"]["description"].update(maxLength=10))
        errors, _ = self.run_check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("constraints differ", errors[0])

    def test_an_acknowledged_change_passes_and_a_stale_digest_fails(self) -> None:
        schema = self.edit_schema(
            lambda s: s["properties"].update(extra={"type": "string"})
        )
        entry = {"sha256": validate.constraint_digest(schema), "reason": "adds an optional field"}
        self.acknowledgements = {self.TAG: {self.SCHEMA: entry}}
        self.assertEqual(self.run_check()[0], [])
        self.edit_schema(lambda s: s["properties"]["extra"].update(maxLength=5))
        errors, _ = self.run_check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("constraints differ", errors[0])

    def test_an_acknowledgement_for_another_tag_does_not_count(self) -> None:
        schema = self.edit_schema(lambda s: s["properties"].update(extra={"type": "string"}))
        entry = {"sha256": validate.constraint_digest(schema), "reason": "adds an optional field"}
        self.acknowledgements = {"contracts-edge-1.0.1": {self.SCHEMA: entry}}
        errors, _ = self.run_check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("constraints differ", errors[0])

    def test_an_unused_or_malformed_acknowledgement_fails(self) -> None:
        entry = {"sha256": "0" * 64, "reason": "nothing changed"}
        self.acknowledgements = {self.TAG: {self.SCHEMA: entry}}
        errors, _ = self.run_check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("has no constraint change", errors[0])
        self.acknowledgements = {self.TAG: {self.SCHEMA: {"sha256": "0" * 64, "reason": ""}}}
        errors, _ = self.run_check()
        self.assertTrue(any("non-empty reason" in e for e in errors), errors)

    def test_a_released_valid_fixture_refused_by_the_tree_fails(self) -> None:
        schema = self.edit_schema(
            lambda s: s["properties"]["name"].update(pattern="^[a-z]{1,16}$")
        )
        # Even acknowledged, a released valid fixture must stay valid; the tree's
        # own fixture was changed alongside, so only the tag comparison sees it.
        _write(self.root / "fixtures" / "thing" / "valid" / "long-name.json", {"name": "a"})
        entry = {"sha256": validate.constraint_digest(schema), "reason": "wrongly narrowed"}
        self.acknowledgements = {self.TAG: {self.SCHEMA: entry}}
        errors, _ = self.run_check()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(
            f"fixtures/thing/valid/long-name.json: valid in {self.TAG} and refused by the "
            "tree's thing v1: pattern at /name",
            errors[0],
        )

    def test_a_released_fixture_with_a_non_ascii_name_is_checked(self) -> None:
        _write(self.root / "fixtures" / "thing" / "valid" / "café.json", {"name": "b" * 40})
        self.release("contracts-edge-1.0.1")
        (self.root / "fixtures" / "thing" / "valid" / "café.json").unlink()
        _write(self.root / "fixtures" / "thing" / "valid" / "long-name.json", {"name": "a"})
        schema = self.edit_schema(
            lambda s: s["properties"]["name"].update(pattern="^[a-z]{1,16}$")
        )
        entry = {"sha256": validate.constraint_digest(schema), "reason": "wrongly narrowed"}
        self.acknowledgements = {"contracts-edge-1.0.1": {self.SCHEMA: entry}}
        errors, _ = self.run_check("contracts-edge-1.0.1")
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(any("fixtures/thing/valid/café.json: valid in" in e for e in errors))

    def test_a_released_vocabulary_refused_by_the_tree_fails(self) -> None:
        path = self.root / "schemas" / "vocabulary-x" / "v1.schema.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        schema["required"].append("edge_release")
        _write(path, schema)
        errors, _ = self.run_check()
        self.assertTrue(
            any("vocabularies/x.json: valid in" in e and "required" in e for e in errors), errors
        )

    def test_released_files_are_read_by_one_process(self) -> None:
        def commands() -> list[str]:
            real = validate.subprocess.run
            seen = []

            def run(argv, **kwargs):
                seen.append(argv[3])
                return real(argv, **kwargs)

            with unittest.mock.patch.object(validate.subprocess, "run", side_effect=run):
                self.assertEqual(self.run_check()[0], [])
            return seen

        self.assertEqual(commands(), ["rev-parse", "ls-tree", "cat-file"])
        for index in range(20):
            _write(
                self.root / "fixtures" / "thing" / "valid" / f"extra-{index}.json", {"name": "b"}
            )
        _git(self.root, "tag", "-d", self.TAG)
        self.release(self.TAG)
        self.assertEqual(commands(), ["rev-parse", "ls-tree", "cat-file"])
        self.assertEqual(self.run_check()[1], 24)

    def test_a_missing_released_object_fails(self) -> None:
        for rel in (self.SCHEMA, "fixtures/thing/valid/long-name.json", "vocabularies/x.json"):
            with self.subTest(rel=rel):
                oid = _git(self.root, "rev-parse", f"{self.TAG}:{rel}").strip()
                stored = self.root / ".git" / "objects" / oid[:2] / oid[2:]
                moved = self.root / "moved-object"
                stored.rename(moved)
                try:
                    errors, checked = self.run_check()
                finally:
                    moved.rename(stored)
                self.assertEqual(checked, 0)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(f"cannot read the tag: {rel}: expected blob {oid}", errors[0])
                self.assertIn("missing", errors[0])

    def test_a_malformed_released_file_is_not_accepted(self) -> None:
        path = self.root / "fixtures" / "thing" / "valid" / "broken.json"
        path.write_text('{"name": ', encoding="utf-8")
        self.release("contracts-edge-1.0.1")
        with self.assertRaises(json.JSONDecodeError):
            self.run_check("contracts-edge-1.0.1")

    def test_blob_answers_must_be_complete(self) -> None:
        a, b = "a" * 40, "b" * 40
        wanted = [("x.json", a), ("y.json", b)]
        good = f"{a} blob 3\n1\n2\n{b} blob 0\n\n".encode()

        def read(output: bytes):
            done = validate.subprocess.CompletedProcess([], 0, stdout=output, stderr=b"")
            with unittest.mock.patch.object(validate.subprocess, "run", return_value=done):
                return validate.git_blobs(self.root, wanted)

        self.assertEqual(read(good), {"x.json": b"1\n2", "y.json": b""})
        for cut in range(len(good)):
            with self.subTest(cut=cut), self.assertRaises(ValueError):
                read(good[:cut])
        for bad in (
            good + b"x",
            good.replace(b"a" * 40, b"c" * 40),
            good.replace(b"blob 3", b"tree 3"),
            good.replace(b"blob 3", b"blob 2"),
            good.replace(b"blob 3", b"blob 99999999999"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                read(bad)

    def test_a_failed_blob_reader_fails(self) -> None:
        real = validate.subprocess.run

        def run(argv, **kwargs):
            done = real(argv, **kwargs)
            if "cat-file" in argv:  # complete output, nonzero exit
                done.returncode = 128
                if kwargs.get("check"):
                    done.check_returncode()
            return done

        with unittest.mock.patch.object(validate.subprocess, "run", side_effect=run):
            errors, checked = self.run_check()
        self.assertEqual(checked, 0)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("cannot read the tag", errors[0])

    def test_a_proposed_major_at_the_tag_is_outside_the_promise(self) -> None:
        self.write_schema(2, {"type": "object"}, status="proposed")
        self.release("contracts-edge-1.0.1")
        (self.root / "schemas" / "thing" / "v2.schema.json").unlink()
        errors, _ = self.run_check("contracts-edge-1.0.1")
        self.assertEqual(errors, [])

    def test_the_latest_tag_skips_head_and_orders_revisions(self) -> None:
        self.release("contracts-edge-1.0.10")
        self.release("contracts-edge-1.0.10-r2")
        self.release("contracts-edge-2.0.0", commit=False)
        self.release("contracts-edge-0.9.21", commit=False)
        # Not release tags (release.yml refuses them): never a baseline.
        self.release("contracts-edge-1.0.11-r1", commit=False)
        self.release("contracts-edge-1.01.0", commit=False)
        _git(self.root, "tag", "contracts-edge-1.9.0")  # lightweight
        # annotated, but its tree has no docs/releases/contracts-edge-1.8.0.md
        _git(self.root, "tag", "-a", "-m", "stray", "contracts-edge-1.8.0")
        self.release("contracts-edge-1.0.9")
        # HEAD carries contracts-edge-1.0.9 (a release run): the newest other tag wins.
        self.assertEqual(validate.latest_released_tag(self.root), "contracts-edge-1.0.10-r2")
        self.commit()
        self.assertEqual(validate.latest_released_tag(self.root), "contracts-edge-1.0.10-r2")

    def test_the_latest_tag_is_an_ancestor_of_head(self) -> None:
        # Re-running an older release after a newer one: the newer tag is not
        # in the older tree's history and is not its baseline.
        self.release("contracts-edge-1.0.1")
        self.release("contracts-edge-1.0.2")
        _git(self.root, "checkout", "-q", "contracts-edge-1.0.1")
        self.assertEqual(validate.latest_released_tag(self.root), self.TAG)
        _git(self.root, "checkout", "-q", "-b", "side", self.TAG)
        self.commit()
        self.assertEqual(validate.latest_released_tag(self.root), self.TAG)

    def test_a_root_below_the_worktree_fails(self) -> None:
        # git lists only what is below the directory, so nothing would be compared.
        nested = self.root / "nested"
        shutil.copytree(self.root / "schemas", nested / "schemas")
        self.commit()
        report = validate.Report()
        validate.check_released(nested, self.TAG, {}, None, report)
        self.assertEqual(len(report.errors), 1, report.errors)
        self.assertIn("nested is not the top directory of a Git worktree", report.errors[0])
        with self.assertRaisesRegex(ValueError, "not the top directory"):
            validate.latest_released_tag(nested)

    def test_a_linked_worktree_and_a_symlinked_root_are_checked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            linked, link = Path(temp) / "linked", Path(temp) / "link"
            _git(self.root, "worktree", "add", "-q", "--detach", str(linked))
            link.symlink_to(self.root)
            for self.root in (linked, link):
                self.assertEqual(self.run_check(), ([], 4))

    def test_a_tag_without_contracts_fails(self) -> None:
        shutil.rmtree(self.root / "schemas")
        self.release("contracts-edge-1.0.1")
        report = validate.Report()
        validate.check_released(self.root, "contracts-edge-1.0.1", {}, None, report)
        self.assertEqual(report.errors, ["--compat-tag contracts-edge-1.0.1: the tag holds no implemented "
                                         "major, so there is nothing to compare"])

    def test_a_tag_with_only_proposed_majors_fails(self) -> None:
        for path in ("schemas/thing/v1.schema.json", "schemas/vocabulary-x/v1.schema.json"):
            schema = json.loads((self.root / path).read_text(encoding="utf-8"))
            schema["x-contract"]["status"] = "proposed"
            _write(self.root / path, schema)
        self.release("contracts-edge-1.0.1")
        errors, checked = self.run_check("contracts-edge-1.0.1")
        self.assertEqual((len(errors), checked), (1, 0), errors)
        self.assertIn("the tag holds no implemented major", errors[0])

    def test_malformed_released_metadata_fails(self) -> None:
        path = self.root / self.SCHEMA
        original = json.loads(path.read_text(encoding="utf-8"))
        for number, doc in enumerate((
            {},
            [],
            None,
            {**original, "x-contract": "implemented"},
            {**original, "x-contract": {}},
            {**original, "x-contract": {**original["x-contract"], "status": "Implemented"}},
        ), 1):
            with self.subTest(doc=doc):
                _write(path, doc)
                self.release(f"contracts-edge-1.0.{number}")
                _write(path, original)
                errors, _ = self.run_check(f"contracts-edge-1.0.{number}")
                self.assertIn(
                    f"{self.SCHEMA}: not a contract schema with a known status in "
                    f"contracts-edge-1.0.{number}",
                    errors,
                )

    def test_a_released_vocabulary_without_its_major_fails(self) -> None:
        path = self.root / "vocabularies" / "x.json"
        original = json.loads(path.read_text(encoding="utf-8"))
        for number, doc in enumerate(
            ({"vocabulary": "x"}, {**original, "version": 2}, {**original, "version": [1]}, []), 1
        ):
            with self.subTest(doc=doc):
                _write(path, doc)
                self.release(f"contracts-edge-1.0.{number}")
                _write(path, original)
                errors, _ = self.run_check(f"contracts-edge-1.0.{number}")
                self.assertEqual(
                    errors,
                    [f"vocabularies/x.json: no contract schema of its major in contracts-edge-1.0.{number}"],
                )

    def test_an_unreadable_release_record_is_an_error(self) -> None:
        # Not "no record": that would select an older release as the baseline.
        self.release("contracts-edge-1.0.1")
        self.commit()
        self.assertEqual(validate.latest_released_tag(self.root), "contracts-edge-1.0.1")
        record = "contracts-edge-1.0.1:docs/releases/contracts-edge-1.0.1.md"
        for name in (record, "contracts-edge-1.0.1:docs/releases"):
            with self.subTest(name=name):
                oid = _git(self.root, "rev-parse", name).strip()
                stored = self.root / ".git" / "objects" / oid[:2] / oid[2:]
                stored.rename(self.root / "moved-object")
                try:
                    with self.assertRaises(validate.subprocess.CalledProcessError):
                        validate.latest_released_tag(self.root)
                    # A damaged object exists, but cannot be read.
                    stored.write_bytes((self.root / "moved-object").read_bytes()[:-8])
                    with self.assertRaises(validate.subprocess.CalledProcessError):
                        validate.latest_released_tag(self.root)
                finally:
                    stored.unlink(missing_ok=True)
                    (self.root / "moved-object").rename(stored)

    def test_the_callers_git_variables_do_not_choose_the_repository(self) -> None:
        # git sets GIT_DIR for a hook; with it, `git -C <root>` reads the hook's repository.
        import os

        with tempfile.TemporaryDirectory() as other:
            _git(Path(other), "init", "-q")
            location = {"GIT_DIR": f"{other}/.git", "GIT_WORK_TREE": other}
            with unittest.mock.patch.dict(os.environ, location):
                self.assertEqual(self.run_check(), ([], 4))
                self.release("contracts-edge-1.0.1")
                self.assertEqual(validate.latest_released_tag(self.root), self.TAG)

    def test_a_shallow_boundary_of_the_caller_does_not_hide_the_release(self) -> None:
        self.commit()
        shallow = self.root / "shallow"
        shallow.write_text(_git(self.root, "rev-parse", "HEAD"), encoding="utf-8")
        with unittest.mock.patch.dict("os.environ", {"GIT_SHALLOW_FILE": str(shallow)}):
            self.assertEqual(validate.latest_released_tag(self.root), self.TAG)

    def test_main_names_a_wrong_root_or_tag(self) -> None:
        # Before the contracts are loaded: a directory such as ci/ holds none.
        nested = self.root / "nested"
        nested.mkdir()
        not_top = "is not the top directory of a Git worktree"
        tags = ("latest", self.TAG)
        with tempfile.TemporaryDirectory() as outside:
            for root, tested, message in (
                (nested, tags, not_top),
                (outside, tags, "rev-parse"),
                (self.root, ("contracts-edge-1.99.0",), "rev-parse"),
            ):
                for tag in tested:
                    with self.subTest(root=root, tag=tag):
                        stderr = io.StringIO()
                        argv = ["validate.py", "--root", str(root), "--compat-tag", tag]
                        with (
                            unittest.mock.patch("sys.argv", argv),
                            contextlib.redirect_stdout(io.StringIO()),
                            contextlib.redirect_stderr(stderr),
                        ):
                            self.assertEqual(validate.main(), 1)
                        self.assertIn(f"--compat-tag {tag}: cannot ", stderr.getvalue())
                        self.assertIn(message, stderr.getvalue())

    def test_an_empty_tag_argument_fails(self) -> None:
        # An unset shell variable must not turn the check off.
        stderr = io.StringIO()
        with (
            unittest.mock.patch("sys.argv", ["validate.py", "--root", str(ROOT), "--compat-tag", ""]),
            unittest.mock.patch.object(validate, "check_plugin_config_schema_files"),
            unittest.mock.patch.object(validate, "check_resource_schema_files"),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(stderr),
        ):
            self.assertEqual(validate.main(), 1)
        self.assertIn("--compat-tag: '' is not a contracts-edge-1.* tag", stderr.getvalue())

    def test_no_released_tag(self) -> None:
        _git(self.root, "tag", "-d", self.TAG)
        self.assertIsNone(validate.latest_released_tag(self.root))

    def test_the_repository_keeps_the_promise_of_its_latest_tag(self) -> None:
        try:
            tag = validate.latest_released_tag(ROOT)
        except Exception:  # not a git checkout
            tag = None
        if tag is None:
            self.skipTest("no contracts-edge-1.* tag in this checkout (shallow clone)")
        report = validate.Report()
        schemas = validate.load_schemas(ROOT, report)
        registry = validate.build_registry(schemas)
        validate.check_released(ROOT, tag, schemas, registry, report)
        self.assertEqual(report.errors, [])


class CrossCheckTests(unittest.TestCase):
    """A cross-check covers every major's valid fixtures and never passes vacuously."""

    CHECKS = [("finding", "report", "#/$defs/Finding")]

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        _write(
            self.root / "schemas" / "report" / "v1.schema.json",
            _schema(
                "report",
                1,
                {"type": "object", "$defs": {"Finding": {"type": "object", "required": ["owner"]}}},
            ),
        )
        _write(self.root / "fixtures" / "report" / "valid" / "report.json", {})
        _write(self.root / "fixtures" / "report" / "invalid" / "not-object.json", [])
        self.expectations = {
            "report/invalid/not-object.json": {"instance_path": "", "keyword": "type"}
        }

    def add_finding_major(self, version: int, fixture_dir: Path, valid: dict) -> None:
        _write(
            self.root / "schemas" / "finding" / f"v{version}.schema.json",
            _schema("finding", version, {"type": "object", "required": ["id"]}),
        )
        _write(fixture_dir / "valid" / "finding.json", valid)
        _write(fixture_dir / "invalid" / "no-id.json", {})
        key = (fixture_dir / "invalid" / "no-id.json").relative_to(self.root / "fixtures")
        self.expectations[key.as_posix()] = {"instance_path": "", "keyword": "required"}

    def run_checks(self, checks=None) -> tuple[list[str], int]:
        _write(self.root / "fixtures" / validate.EXPECTATIONS, self.expectations)
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(self.root, report)
            registry = validate.build_registry(schemas)
            sets = validate.check_fixtures(self.root, schemas, registry, report)
            self.assertEqual(report.errors, [], "the synthetic tree itself must be valid")
            before = report.checked
            with unittest.mock.patch.object(validate, "CROSS_CHECKS", checks or self.CHECKS):
                validate.check_cross(schemas, registry, sets, report)
        return report.errors, report.checked - before

    def test_a_single_major_set_is_cross_checked(self) -> None:
        fixtures = self.root / "fixtures" / "finding"
        self.add_finding_major(1, fixtures, {"id": "a"})
        errors, checked = self.run_checks()
        self.assertEqual(checked, 0)
        self.assertEqual(len(errors), 1)
        self.assertIn("finding/valid/finding.json: valid finding fixture fails report", errors[0])

    def test_every_major_of_a_multi_major_set_is_cross_checked(self) -> None:
        fixtures = self.root / "fixtures" / "finding"
        self.add_finding_major(1, fixtures / "v1", {"id": "a", "owner": "o"})
        self.add_finding_major(2, fixtures / "v2", {"id": "a"})
        errors, checked = self.run_checks()
        self.assertEqual(checked, 1)
        self.assertEqual(len(errors), 1)
        self.assertIn(
            "finding/v2/valid/finding.json: valid finding fixture fails report", errors[0]
        )

    def test_a_cross_check_without_valid_fixtures_fails(self) -> None:
        self.add_finding_major(1, self.root / "fixtures" / "finding", {"id": "a", "owner": "o"})
        errors, checked = self.run_checks([("missing", "report", "#/$defs/Finding")])
        self.assertEqual(checked, 0)
        self.assertEqual(errors, ["cross-check missing->report: no valid missing fixture to check"])

    def test_the_repository_cross_check_covers_every_valid_finding_fixture(self) -> None:
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(ROOT, report)
            registry = validate.build_registry(schemas)
            sets = validate.check_fixtures(ROOT, schemas, registry, report)
            before = report.checked
            validate.check_cross(schemas, registry, sets, report)
        self.assertEqual(report.errors, [])
        expected = sum(
            len(list((ROOT / "fixtures" / fixture_set).glob("**/valid/*.json")))
            for fixture_set, _, _ in validate.CROSS_CHECKS
        )
        self.assertGreater(expected, 0)
        self.assertEqual(report.checked - before, expected)


class QualificationTests(unittest.TestCase):
    """Qualification cases agree with the schema, their base fixture and Alloy's derived IDs."""

    BASE = {
        "service": {"name": "svc"},
        "gateway": {
            "namespace": "ns",
            "correlation_id": True,
            "otel_endpoint": "http://127.0.0.1:4318/v1/traces",
        },
    }

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        _write(
            self.root / "schemas" / "manifest" / "v1.schema.json",
            _schema(
                "manifest",
                1,
                {
                    "type": "object",
                    "required": ["service"],
                    "properties": {
                        "gateway": {
                            "type": "object",
                            "properties": {"proxy_id": {"type": "string", "maxLength": 254}},
                        }
                    },
                },
            ),
        )
        _write(self.root / "fixtures" / "manifest" / "valid" / "base.json", self.BASE)

    def case(self, length: int, exports: bool | None = None, schema_valid: bool = True) -> dict:
        proxy_id = "a" * length
        return {
            "id": f"id-{length}",
            "schema_valid": schema_valid,
            "producer_exports": length <= 241 if exports is None else exports,
            "derived_resource_ids": [f"{proxy_id}-otel-tracing"],
            "instance": {
                "service": {"name": "svc"},
                "gateway": {"namespace": "ns", "proxy_id": proxy_id, "correlation_id": False},
            },
        }

    def run_doc(self, doc) -> tuple[list[str], int]:
        _write(self.root / "qualification" / "manifest" / "v1" / "cases.json", doc)
        report = validate.Report()
        base_bytes = (self.root / "fixtures" / "manifest" / "valid" / "base.json").read_bytes()
        bases = {
            ("manifest", 1): (
                "fixtures/manifest/valid/base.json",
                hashlib.sha256(base_bytes).hexdigest(),
            )
        }
        with contextlib.redirect_stdout(io.StringIO()), unittest.mock.patch.object(
            validate, "ALLOY_DERIVED_ID_BASES", bases
        ):
            schemas = validate.load_schemas(self.root, report)
            registry = validate.build_registry(schemas)
            before = report.checked
            validate.check_qualifications(self.root, schemas, registry, report)
        return report.errors, report.checked - before

    def run_checks(self, cases, **overrides) -> tuple[list[str], int]:
        doc = {
            "contract": "manifest",
            "contract_version": 1,
            "rule": validate.ALLOY_DERIVED_ID_RULE,
            "edge_resource_id_max_length": 254,
            "base": "fixtures/manifest/valid/base.json",
            "producer": {"repo": "o/r", "paths": ["src/x.rs"], "commit": "a" * 40},
            "cases": cases,
            **overrides,
        }
        return self.run_doc(doc)

    def assert_one_error(self, cases, message: str, **overrides) -> None:
        errors, checked = self.run_checks(cases, **overrides)
        self.assertEqual(checked, 0)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(message, errors[0])

    def test_a_consistent_boundary_pair_passes(self) -> None:
        errors, checked = self.run_checks([self.case(241), self.case(242)])
        self.assertEqual(errors, [])
        self.assertEqual(checked, 2)

    def test_a_wrong_producer_outcome_fails(self) -> None:
        self.assert_one_error([self.case(242, exports=True)], "producer_exports must be false")

    def test_derived_ids_must_be_alloys(self) -> None:
        missing = self.case(242, exports=True)
        del missing["derived_resource_ids"]
        wrong_suffix = self.case(242, exports=True)
        wrong_suffix["derived_resource_ids"] = ["a" * 242 + "-x"]
        default_correlation = self.case(241)
        del default_correlation["instance"]["gateway"]["correlation_id"]
        for case in (missing, wrong_suffix, default_correlation):
            with self.subTest(case=case):
                self.assert_one_error([case], "derived_resource_ids must be Alloy's")

    def test_alloy_derived_ids_follow_health_and_correlation(self) -> None:
        manifest = {
            "service": {"name": "svc"},
            "health": {"path": "/readyz"},
            "gateway": {"proxy_id": "p"},
        }
        self.assertEqual(
            validate.alloy_derived_ids(manifest),
            ["p-upstream", "p-correlation-id", "p-otel-tracing"],
        )
        manifest["gateway"] = {}
        manifest["health"] = None
        self.assertEqual(validate.alloy_derived_ids(manifest), ["svc-correlation-id", "svc-otel-tracing"])
        for bad in ([], {"service": "svc"}, {"service": {"name": "svc"}, "gateway": None},
                    {"service": {"name": ""}}, {"service": {"name": "s"}, "gateway": {"proxy_id": 1}},
                    {"service": {"name": "s"}, "gateway": {"proxy_id": "catalog\n"}},
                    {"service": {"name": "s"}, "gateway": {"proxy_id": "caf\u00e9"}},
                    {"service": {"name": "s"}, "gateway": {"proxy_id": "a" * 255}}):
            with self.subTest(bad=bad):
                self.assertIsNone(validate.alloy_derived_ids(bad))

    def test_a_case_may_vary_only_the_qualified_gateway_fields(self) -> None:
        auth = self.case(241)
        auth["instance"]["auth"] = {"mode": "gateway"}
        self.assert_one_error([auth], "may differ from base only in gateway")
        namespace = self.case(241)
        namespace["instance"]["gateway"]["namespace"] = "other"
        self.assert_one_error([namespace], "gateway.namespace may not differ from base")
        endpoint = self.case(241)
        endpoint["instance"]["gateway"]["otel_endpoint"] = "https://elsewhere"
        self.assert_one_error([endpoint], "gateway.otel_endpoint may not differ from base")
        kept = self.case(241)
        kept["instance"]["gateway"]["otel_endpoint"] = self.BASE["gateway"]["otel_endpoint"]
        errors, checked = self.run_checks([kept])
        self.assertEqual(errors, [])
        self.assertEqual(checked, 1)

    def test_cases_must_be_schema_valid(self) -> None:
        errors, checked = self.run_checks(
            [self.case(255, exports=False), self.case(241, schema_valid=False)]
        )
        self.assertEqual(checked, 0)
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("marked schema_valid but fails manifest v1", errors[0])
        self.assertIn("marked not schema_valid but passes manifest v1", errors[1])
        invalid = self.case(241, schema_valid=False)
        invalid["instance"] = []
        self.assert_one_error([invalid], "cases are schema-valid manifests")

    def test_a_proxy_id_alloy_refuses_fails(self) -> None:
        case = self.case(241)
        case["instance"]["gateway"]["proxy_id"] = "catalog\n"
        case["derived_resource_ids"] = ["catalog\n-otel-tracing"]
        self.assert_one_error([case], "valid proxy ID Alloy can derive IDs from")

    def test_the_repository_base_is_the_reviewed_fixture(self) -> None:
        self.assertEqual(
            list(validate.ALLOY_DERIVED_ID_BASES),
            [("service-manifest", 1)],
        )
        path, _ = validate.ALLOY_DERIVED_ID_BASES[("service-manifest", 1)]
        self.assertEqual(path, "fixtures/service-manifest/valid/plain-http.json")

    def test_a_changed_base_fixture_fails(self) -> None:
        base = self.root / "fixtures" / "manifest" / "valid" / "base.json"
        _write(self.root / "qualification" / "manifest" / "v1" / "cases.json", {})
        original = base.read_bytes()
        changed = dict(self.BASE, gateway=dict(self.BASE["gateway"], otel_endpoint="http://otel.internal"))
        doc = {
            "contract": "manifest",
            "contract_version": 1,
            "rule": validate.ALLOY_DERIVED_ID_RULE,
            "edge_resource_id_max_length": 254,
            "base": "fixtures/manifest/valid/base.json",
            "producer": {"repo": "o/r", "paths": ["src/x.rs"], "commit": "a" * 40},
            "cases": [self.case(241)],
        }
        _write(self.root / "qualification" / "manifest" / "v1" / "cases.json", doc)
        bases = {
            ("manifest", 1): ("fixtures/manifest/valid/base.json", hashlib.sha256(original).hexdigest())
        }
        _write(base, changed)
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()), unittest.mock.patch.object(
            validate, "ALLOY_DERIVED_ID_BASES", bases
        ):
            schemas = validate.load_schemas(self.root, report)
            registry = validate.build_registry(schemas)
            before = report.checked
            validate.check_qualifications(self.root, schemas, registry, report)
        self.assertEqual(report.checked - before, 0)
        self.assertEqual(len(report.errors), 1, report.errors)
        self.assertIn("changed since it was reviewed", report.errors[0])

    def test_a_numeric_type_change_is_a_variation(self) -> None:
        self.assertFalse(validate.same_json({"port": 8080}, {"port": 8080.0}))
        self.assertFalse(validate.same_json([1], [True]))
        self.assertTrue(validate.same_json({"a": [1, {"b": "c"}]}, {"a": [1, {"b": "c"}]}))
        case = self.case(241)
        case["instance"]["gateway"]["namespace"] = "ns"
        case["instance"]["service"] = {"name": "svc"}
        case["instance"]["extra"] = 1
        self.assert_one_error([case], "may differ from base only in gateway")

    def test_the_proxy_id_defaults_to_the_service_name(self) -> None:
        case = self.case(241)
        del case["instance"]["gateway"]["proxy_id"]
        case["derived_resource_ids"] = ["svc-otel-tracing"]
        errors, checked = self.run_checks([case])
        self.assertEqual(errors, [])
        self.assertEqual(checked, 1)

    def test_a_case_without_instance_fails(self) -> None:
        case = self.case(241, schema_valid=False)
        del case["instance"]
        self.assert_one_error([case], "instance is required")

    def test_duplicate_and_missing_ids_are_not_counted(self) -> None:
        nameless = self.case(241)
        del nameless["id"]
        errors, checked = self.run_checks([self.case(241), self.case(241), nameless])
        self.assertEqual(checked, 1)
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("duplicate case id", errors[0])
        self.assertIn("id is required", errors[1])

    def test_a_case_id_must_be_printable_ascii(self) -> None:
        for bad in ("\ud800", "a\nb", "caf\u00e9"):
            with self.subTest(bad=bad):
                case = self.case(241)
                case["id"] = bad
                self.assert_one_error([case], "id must be printable ASCII")

    def test_deeply_nested_json_is_reported(self) -> None:
        path = self.root / "qualification" / "manifest" / "v1" / "cases.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
        report = validate.Report()
        # Whether the C decoder hits the recursion limit depends on the Python
        # build, so force the RecursionError path deterministically.
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(self.root, report)
            registry = validate.build_registry(schemas)
            with unittest.mock.patch.object(validate.json, "loads", side_effect=RecursionError):
                validate.check_qualifications(self.root, schemas, registry, report)
        self.assertEqual(len(report.errors), 1, report.errors)
        self.assertIn("nested too deeply", report.errors[0])

    def test_an_invalid_envelope_counts_no_case(self) -> None:
        for overrides, message in (
            ({"contract_version": True}, "contract_version"),
            ({"contract_version": 2}, "contract_version"),
            ({"producer": {"repo": "o/r", "paths": [], "commit": "a" * 40}}, "producer.paths"),
            ({"producer": {"repo": "o/r", "paths": ["p"], "commit": "abc"}}, "producer.commit"),
            ({"rule": "other"}, "unknown rule"),
            ({"edge_resource_id_max_length": 255}, "must be 254"),
            ({"base": "fixtures/manifest/valid/other.json"}, "base must be"),
            ({"base": "fixtures/manifest/valid/plain-http\u0000.json"}, "base must be"),
            ({"base": None}, "base must be"),
        ):
            with self.subTest(message=message, overrides=overrides):
                errors, checked = self.run_checks([self.case(241)], **overrides)
                self.assertEqual(checked, 0)
                self.assertTrue(any(message in e for e in errors), errors)

    def test_a_null_or_non_object_case_set_fails(self) -> None:
        for doc in (None, []):
            with self.subTest(doc=doc):
                errors, checked = self.run_doc(doc)
                self.assertEqual(checked, 0)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("a qualification case set is a JSON object", errors[0])

    def test_layout_is_checked(self) -> None:
        _write(self.root / "qualification" / "manifest" / "v2" / "cases.json", {})
        _write(self.root / "qualification" / "unknown" / "v1" / "cases.json", {})
        _write(self.root / "qualification" / "manifest" / "v1\n" / "cases.json", {})
        (self.root / "qualification" / "empty").mkdir(parents=True)
        _write(self.root / "schemas" / "empty" / "v1.schema.json", _schema("empty", 1, {}))
        errors, _ = self.run_checks([self.case(241)])
        self.assertTrue(any("existing major" in e for e in errors), errors)
        self.assertTrue(any("no schema named 'unknown'" in e for e in errors), errors)
        self.assertTrue(any("empty: an empty qualification directory" in e for e in errors), errors)

    def check_root_only(self) -> list[str]:
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(self.root, report)
            registry = validate.build_registry(schemas)
            validate.check_qualifications(self.root, schemas, registry, report)
        return report.errors

    def test_a_missing_or_readme_only_qualification_directory_fails(self) -> None:
        errors = self.check_root_only()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("missing qualification/ directory", errors[0])
        (self.root / "qualification").mkdir()
        (self.root / "qualification" / "README.md").write_text("x\n", encoding="utf-8")
        errors = self.check_root_only()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("no qualification case sets", errors[0])

    def test_the_repository_cases_pass_and_keep_both_boundary_pairs(self) -> None:
        report = validate.Report()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            schemas = validate.load_schemas(ROOT, report)
            registry = validate.build_registry(schemas)
            validate.check_qualifications(ROOT, schemas, registry, report)
        self.assertEqual(report.errors, [])
        path = ROOT / "qualification" / "service-manifest" / "v1" / "derived-id-limit.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        checked = {
            line.split()[-1]
            for line in output.getvalue().splitlines()
            if line.startswith("  ok (qualification) derived-id-limit.json ")
        }
        self.assertEqual(checked, {case["id"] for case in doc["cases"]})
        base = json.loads((ROOT / doc["base"]).read_text(encoding="utf-8"))
        expected = {
            "no-exporter-241": (241, False, True),
            "no-exporter-242": (242, False, False),
            "explicit-exporter-241": (241, True, True),
            "explicit-exporter-242": (242, True, False),
        }
        cases = {case["id"]: case for case in doc["cases"]}
        self.assertEqual(set(cases), set(expected))
        for case_id, (length, exporter, exports) in expected.items():
            with self.subTest(case_id):
                case = cases[case_id]
                gateway = case["instance"]["gateway"]
                self.assertEqual(len(gateway["proxy_id"]), length)
                self.assertIs(gateway["correlation_id"], False)
                self.assertNotIn("health", case["instance"])
                for key in ("otel_endpoint", "otel_root_sampling_ratio"):
                    if exporter:
                        self.assertEqual(gateway[key], base["gateway"][key])
                    else:
                        self.assertNotIn(key, gateway)
                self.assertIs(case["producer_exports"], exports)


class RefResolutionTests(unittest.TestCase):
    """Every $ref and $dynamicRef resolves, whether or not a fixture reaches it."""

    BASE = "https://github.com/ferrum-edge/ferrum-contracts/schemas"

    def schema(self, name: str, **body) -> dict:
        return {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": f"{self.BASE}/{name}/v1.schema.json",
            **body,
        }

    def check(self, *schemas: dict) -> tuple[list[str], int]:
        by_name = {s["$id"].split("/")[-2]: {1: s} for s in schemas}
        report = validate.Report()
        validate.check_refs(by_name, validate.build_registry(by_name), report)
        return report.errors, report.checked

    def test_resolving_references_pass(self) -> None:
        other = self.schema("other", **{"$defs": {"id": {"type": "string"}}})
        main = self.schema(
            "main",
            type="object",
            properties={
                "local": {"$ref": "#/$defs/name"},
                "remote": {"$ref": f"{self.BASE}/other/v1.schema.json#/$defs/id"},
                "relative": {"$ref": "../other/v1.schema.json"},
                "anchor": {"$ref": "#named"},
                "dynamic": {"$dynamicRef": "#named"},
            },
            **{"$defs": {"name": {"type": "string"}, "named": {"$anchor": "named"}}},
        )
        self.assertEqual(self.check(main, other), ([], 5))

    def test_a_dangling_local_reference_in_an_optional_property_fails(self) -> None:
        main = self.schema(
            "main",
            type="object",
            properties={"optional": {"items": {"$ref": "#/$defs/missing"}}},
        )
        errors, _ = self.check(main)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("schemas/main/v1.schema.json: /properties/optional/items/$ref", errors[0])
        self.assertIn("'#/$defs/missing' does not resolve", errors[0])

    def test_a_reference_to_an_unknown_schema_fails(self) -> None:
        main = self.schema(
            "main",
            properties={"x": {"$ref": f"{self.BASE}/absent/v1.schema.json"}},
        )
        errors, _ = self.check(main)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("/properties/x/$ref", errors[0])

    def test_a_property_named_ref_is_not_a_reference(self) -> None:
        main = self.schema(
            "main",
            properties={"$ref": {"type": "string"}},
            required=["$ref"],
            examples=[{"$ref": "#/nowhere"}],
            default={"$ref": "#/nowhere"},
        )
        self.assertEqual(self.check(main), ([], 0))

    def test_a_reference_resolves_against_its_subschema_base(self) -> None:
        main = self.schema(
            "main",
            properties={
                "nested": {
                    "$id": "nested/v1.schema.json",
                    "$defs": {"inner": {"type": "string"}},
                    "$ref": "#/$defs/inner",
                },
                "wrong": {"$ref": "#/$defs/inner"},
            },
        )
        errors, checked = self.check(main)
        self.assertEqual(checked, 1)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("/properties/wrong/$ref", errors[0])

    def test_a_reference_to_a_non_schema_value_fails(self) -> None:
        main = self.schema(
            "main",
            properties={"name": {"type": "string"}, "x": {"$ref": "#/properties/name/type"}},
        )
        errors, _ = self.check(main)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("/properties/x/$ref", errors[0])
        self.assertIn("names a str, not a schema", errors[0])

    def test_array_indices_follow_rfc_6901(self) -> None:
        for ref in ("#/allOf/missing", "#/allOf/-1", "#/allOf/01", "#/allOf/1"):
            with self.subTest(ref=ref):
                main = self.schema("main", allOf=[{}], properties={"x": {"$ref": ref}})
                errors, _ = self.check(main)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(f"{ref!r} does not resolve", errors[0])
        main = self.schema(
            "main",
            allOf=[{}, {"type": "string"}],
            properties={"x": {"$ref": "#/allOf/1"}, "y": {"$ref": "#/properties/x~1y"}},
        )
        main["properties"]["x/y"] = {}
        self.assertEqual(self.check(main), ([], 2))

    def test_a_reference_to_an_object_that_is_not_a_schema_fails(self) -> None:
        main = self.schema(
            "main",
            properties={"type": {"type": "string"}, "x": {"$ref": "#/properties"}},
        )
        errors, _ = self.check(main)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("'#/properties' does not resolve", errors[0])
        self.assertIn("not a valid 2020-12 schema", errors[0])

    def test_a_pointer_is_percent_decoded_before_it_is_split(self) -> None:
        main = self.schema(
            "main",
            properties={"x": {"$ref": "#/$defs/a%2Ftype"}, "y": {"$ref": "#/$defs%2Fb"}},
            **{"$defs": {"a": {"type": "string"}, "a/type": {}, "b": {}}},
        )
        errors, checked = self.check(main)
        self.assertEqual(checked, 1)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("'#/$defs/a%2Ftype' does not resolve", errors[0])

    def test_an_unusable_embedded_id_is_reported(self) -> None:
        main = self.schema(
            "main",
            properties={"x": {"$id": "https://[broken", "$ref": "#/missing"}},
        )
        errors, _ = self.check(main)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("/properties/x has no usable base URI", errors[0])

    def test_references_inside_a_referenced_non_keyword_subschema_are_checked(self) -> None:
        main = self.schema(
            "main",
            allOf=[{}],
            default={"$ref": "#/allOf/missing"},
            properties={"x": {"$ref": "#/default"}},
        )
        errors, _ = self.check(main)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("/default/$ref '#/allOf/missing' does not resolve", errors[0])

    def test_a_target_with_an_invalid_regex_fails(self) -> None:
        main = self.schema(
            "main",
            examples=[{"pattern": "["}],
            properties={"x": {"$ref": "#/examples/0"}},
        )
        errors, _ = self.check(main)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("not a valid 2020-12 schema", errors[0])

    def test_a_malformed_pointer_escape_fails(self) -> None:
        main = self.schema(
            "main",
            properties={"x": {"$ref": "#/$defs/part~2"}, "y": {"$ref": "#/$defs/part~02"}},
            **{"$defs": {"part~2": {}}},
        )
        errors, checked = self.check(main)
        self.assertEqual(checked, 1)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("'#/$defs/part~2' does not resolve", errors[0])

    def test_a_meta_schema_reference_resolves(self) -> None:
        main = self.schema(
            "main",
            properties={"x": {"$ref": "https://json-schema.org/draft/2020-12/schema"}},
        )
        self.assertEqual(self.check(main), ([], 1))

    def test_an_unresolvable_reference_stops_before_instance_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for top in ("schemas", "fixtures", "vocabularies", "ci"):
                src = ROOT / top
                if src.is_dir():
                    shutil.copytree(src, root / top)
            path = root / "schemas/diagnostic-ref/v1.schema.json"
            schema = json.loads(path.read_text(encoding="utf-8"))
            schema["properties"]["zz_unreached"] = {"$ref": "#/allOf/missing"}
            path.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            argv = ["validate.py", "--root", str(root)]
            with unittest.mock.patch("sys.argv", argv), contextlib.redirect_stdout(
                out
            ), contextlib.redirect_stderr(err):
                code = validate.main()
        self.assertEqual(code, 1)
        self.assertIn("instance checks skipped", err.getvalue())
        self.assertIn("/properties/zz_unreached/$ref '#/allOf/missing' does not resolve", err.getvalue())
        self.assertNotIn("fixtures", out.getvalue())

    def test_a_fixture_reaching_a_dangling_reference_is_reported(self) -> None:
        main = self.schema(
            "main",
            type="object",
            properties={"x": {"$ref": "#/$defs/missing"}},
        )
        by_name = {"main": {1: main}}
        registry = validate.build_registry(by_name)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            entry = root / "main"
            for kind in ("valid", "invalid"):
                (entry / kind).mkdir(parents=True)
                (entry / kind / "case.json").write_text('{"x": 1}\n', encoding="utf-8")
            report = validate.Report()
            used: set[str] = set()
            validate.check_fixture_dir(
                root, entry, "main", 1, validate.validator(main, registry), {}, used, report
            )
        self.assertEqual(len(report.errors), 2, report.errors)
        for kind, error in zip(("valid", "invalid"), report.errors):
            self.assertIn(f"{kind} fixture reaches a $ref that does not resolve", error)
        self.assertEqual(used, {"main/invalid/case.json"})
        message = validate.first_error(validate.validator(main, registry), {"x": 1})
        self.assertTrue(message.startswith("$ref does not resolve"), message)

    def test_every_repository_reference_resolves(self) -> None:
        report = validate.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            schemas = validate.load_schemas(ROOT, report)
        before = report.checked
        validate.check_refs(schemas, validate.build_registry(schemas), report)
        self.assertEqual(report.errors, [])
        self.assertGreater(report.checked, before)


class ExitCodeTests(unittest.TestCase):
    """CI reads only the exit code, so each kind of problem must reach it."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("schemas", "fixtures", "vocabularies", "qualification",
                     "plugin-config-schemas", "resource-schemas"):
            shutil.copytree(ROOT / name, self.root / name)

    def run_main(self, *args: str) -> tuple[int, str]:
        stderr = io.StringIO()
        with (
            unittest.mock.patch("sys.argv", ["validate.py", "--root", str(self.root), *args]),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(stderr),
        ):
            return validate.main(), stderr.getvalue().replace(os.sep, "/")

    def test_a_loosened_repository_schema_exits_1(self) -> None:
        self.assertEqual(self.run_main(), (0, ""))
        path = self.root / "schemas" / "diagnostic-finding" / "v1.schema.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        del schema["required"]
        _write(path, schema)
        code, stderr = self.run_main()
        self.assertEqual(code, 1)
        self.assertRegex(stderr, r"/diagnostic-finding/\S+: invalid fixture passes diagnostic-finding v1")

    def test_a_tag_the_promise_cannot_be_checked_against_exits_1(self) -> None:
        no_git = subprocess.CalledProcessError(128, ["git"])
        for tag, latest, message in (
            ("v1.6.0", None, "'v1.6.0' is not a contracts-edge-1.* tag"),
            ("contracts-edge-1.6.0\n", None, "is not a contracts-edge-1.* tag"),
            ("latest", no_git, "--compat-tag latest: cannot list tags: "),
            ("latest", None, "--compat-tag latest: no contracts-edge-1.* tag other than HEAD"),
        ):
            # Whether the temporary directory lies in a Git repository is not known here.
            with (
                self.subTest(tag=tag, latest=latest),
                unittest.mock.patch.object(
                    validate, "latest_released_tag", side_effect=[latest]
                ),
            ):
                code, stderr = self.run_main("--compat-tag", tag)
                self.assertEqual(code, 1)
                self.assertIn("1 problem(s):", stderr)
                self.assertIn(message, stderr)


if __name__ == "__main__":
    unittest.main()
