#!/usr/bin/env python3
"""Validate the ferrum-contracts repository.

Checks, in order:

1. Layout: every schema lives at schemas/<name>/v<N>.schema.json, its `$id`
   is BASE/<name>/v<N>.schema.json, and its `x-contract` block names the same
   <name> and <N>, a status and an owner. A schema whose owner is not this
   repository also lists its `provenance`: repo, path and full commit SHA.
   No Edge `ref` in `x-contract` names an unpublished Edge tag.
2. Every schema is valid against the JSON Schema 2020-12 meta-schema, and
   every `$ref` / `$dynamicRef` in it resolves (not only those a fixture
   reaches).
3. Fixtures: every file under fixtures/<name>/valid/ must validate against
   schema <name>, and every file under fixtures/<name>/invalid/ must fail it
   with exactly one top-level error whose instance path and keyword (or
   those of an error nested under it) match the entry in
   fixtures/invalid-expectations.json; an entry may also pin the top-level
   keyword with `top_keyword`. A schema with several majors keeps its
   fixtures in fixtures/<name>/v<N>/{valid,invalid}/, one directory per
   major, each checked against that major. Each fixture set needs at least
   one of each; any other file in valid/ or invalid/ fails.
   Formats are asserted (date-time needs the pinned rfc3339-validator).
4. Vocabularies: every vocabularies/<v>.json validates against the schema its
   `$schema` names, which must be schemas/vocabulary-<v>/v<version>, and
   every major of schemas/vocabulary-<v> names vocabularies/<v>.json as its
   `x-contract.instance`.
5. Vocabulary consistency checks that JSON Schema cannot express (unique
   values, cross-references between vocabularies, required cardinality
   surfaces, plugin-config-sensitivity entries for exactly the catalog's
   plugins with listed classes and no repeated rule path, reserved-header-names
   sets named <plugin>.<field> for a catalog plugin, mcp-openapi-bridge
   reserved names not covered by a reserved prefix, a gateway-headers
   availability that is a published Edge
   release no later than edge_release, no `edge_release`,
   `available_since` or Edge source `ref` naming an unpublished Edge tag,
   and a `main_branch_delta` on Edge `main` in plugin-catalog,
   gateway-headers and gateway-errors), and values copied from a vocabulary
   into a schema (the gateway_error enum, detail.rejection_phase enum and
   ref / replica_id patterns of the newest implemented diagnostic-ref major;
   an older major is retained for earlier Edge releases and is checked only
   against its own fixtures).
6. Cross-contract fixture checks (for example: every valid Anvil
   DiagnosticFinding fixture is also a valid Alloy diagnostic_report Finding).
   The valid fixtures of every major are checked, wherever the layout of
   step 3 puts them; a cross-check with no valid fixture fails.
7. Qualification cases: every qualification/<name>/v<N>/<case-set>.json
   names contract <name> and integer contract_version <N> (a schema that
   exists), the producer revision it was derived from (repo, paths and a
   full commit SHA), a known `rule`, and a non-empty list of cases with
   unique ids. Each case's `instance` must pass schema <name> v<N> exactly
   when `schema_valid` is true. For the `alloy-derived-resource-id-limit`
   rule, every case is schema-valid and equals the set's `base` (the one
   reviewed exportable fixture for that contract major) except for gateway proxy_id and correlation_id (and the
   optional removal of otel_endpoint and otel_root_sampling_ratio);
   the effective proxy ID must match Alloy's valid_id grammar,
   `derived_resource_ids` must be exactly the IDs Alloy derives from the
   instance, `edge_resource_id_max_length` must be 254, and
   `producer_exports` must be true exactly when every derived ID fits.
   These cases record producer outcomes the schema cannot express; they are
   not fixtures.
8. Optional (--openapi PATH or --fetch-openapi): the Edge openapi.yaml the
   plugin catalog pins has the recorded sha256, and every plugin's
   config_schema pointer is the component that Edge's PluginConfigBase
   if/then block for that plugin_name references (and the component
   exists). --fetch-openapi downloads that file from
   raw.githubusercontent.com at the pinned commit. Each plugin's
   config_required_when_enabled and scope_constraint must also match what
   PluginConfigBase requires of it; every if/then item is read on its own.
   The download refuses redirects and stops at MAX_OPENAPI_BYTES, so an
   oversized response fails before it is buffered whole or hashed;
   --openapi applies the same cap.
9. Standalone plugin config schemas: plugin-config-schemas/ holds exactly
   one <plugin>.schema.json per catalog plugin with a config_schema, each
   valid against the JSON Schema 2020-12 meta-schema, with the `$id` and
   `x-generated` (plugin, pointer, and the catalog's config_schema_document)
   the generator writes. With --openapi or --fetch-openapi, every file must
   also equal what ci/plugin_config_schemas.py generates from that pinned
   openapi.yaml, so re-pinning the file without regenerating fails. The same
   holds for resource-schemas/ (one document per RESOURCE_ROOTS component of
   that openapi.yaml). The
   generator's YAML reader must parse that file exactly as PyYAML does with
   YAML 1.2 core-schema resolvers.
10. Optional (--compat-tag TAG, or `latest` for the newest
   contracts-edge-1.* tag not at HEAD): the contracts-edge-1.* stability
   promise against that released tag (docs/versioning.md). Every schema
   major at the tag is still in the tree with the same `$id` (rule 1);
   every valid fixture and vocabulary published at the tag still passes the
   tree's schema of the same major; and a major whose constraints (the
   schema without `title`, `description`, `$comment` and the root
   `x-contract`) differ from the tag has an entry for that tag, with the
   sha256 the failure prints and a reason, in COMPAT_ACKNOWLEDGEMENTS
   (rule 2). Majors that are `proposed` at the tag are outside the promise.

Exit status is 0 when every check passes and 1 otherwise. Only the Python
standard library and the pinned packages in ci/requirements.txt are used.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import importlib.util

from jsonschema import Draft202012Validator
from jsonschema import _keywords as _jsonschema_keywords
from jsonschema import _utils as _jsonschema_utils
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
from referencing.exceptions import Unresolvable
from jsonschema_specifications import REGISTRY as SPECIFICATIONS

# The stdlib-only generator of plugin-config-schemas/ (run with -I, so it is
# loaded by path rather than from sys.path).
_GENERATOR_SPEC = importlib.util.spec_from_file_location(
    "plugin_config_schemas", Path(__file__).resolve().parent / "plugin_config_schemas.py"
)
plugin_config_schemas = importlib.util.module_from_spec(_GENERATOR_SPEC)
_GENERATOR_SPEC.loader.exec_module(plugin_config_schemas)

BASE = "https://github.com/ferrum-edge/ferrum-contracts/schemas"
META = "https://json-schema.org/draft/2020-12/schema"
SCHEMA_FILE = re.compile(r"^v([1-9][0-9]*)\.schema\.json$")
VERSION_DIR = re.compile(r"^v([1-9][0-9]*)$")
NAME = re.compile(r"^[a-z][a-z0-9-]*$")
# Pinned Edge openapi.yaml structure (plugin_config_rules, check_openapi).
_PLUGIN_NAME_CONST_RE = re.compile(r"const: ([A-Za-z0-9_]+)")
_COMPONENT_REF_RE = re.compile(r'\$ref: "#/components/schemas/([A-Za-z0-9]+)"')
# config_schema_document fields that may be fetched (fetch_openapi).
_FETCH_REPO_RE = re.compile(r"ferrum-edge/[A-Za-z0-9._-]+")
_FETCH_COMMIT_RE = re.compile(r"[0-9a-f]{40}")
_FETCH_PATH_RE = re.compile(r"[A-Za-z0-9._/-]+")
EXPECTATIONS = "invalid-expectations.json"
# Edge tags with no published release (docs/versioning.md). A gateway-headers
# `availability` names the first published release, never one of these, and
# no other Edge release field (EDGE_TAG_KEYS) names one either.
UNPUBLISHED_EDGE_TAGS = frozenset(
    {"v0.9.0", "v0.9.1", "v0.9.2", "v0.9.3", "v0.9.6", "v0.9.16", "v0.9.18"}
)
EDGE_REPO = "ferrum-edge/ferrum-edge"
# Keys whose tag-shaped value names an Edge release: the release a vocabulary
# was read from, the first release that has a value, and the tag a source was
# read at (a `ref` inside an object naming another `repo` is that repo's tag).
# A gateway-headers `availability` is checked by check_header_availability.
EDGE_TAG_KEYS = frozenset({"edge_release", "available_since", "ref"})
# Vocabularies whose `main_branch_delta` the consumers' scheduled Edge `main`
# checks read as their anchor (docs/consumer-pins.md). A release keeps the
# block and resets it (docs/release-process.md); it is never removed.
DELTA_VOCABULARIES = ("plugin-catalog", "gateway-headers", "gateway-errors")
_EDGE_TAG_RE = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+")
# Schemas this repository owns (the vocabulary shapes) transcribe no other
# repository; every other schema records where its content was read.
CONTRACTS_REPO = "ferrum-edge/ferrum-contracts"
_PROVENANCE_COMMIT_RE = re.compile(r"[0-9a-f]{40}")
# Upper bound for the pinned Edge openapi.yaml, downloaded or local. The real
# file is a small fraction of this; a response that reaches it is not the
# pinned document, and reading it whole would only exhaust the runner.
MAX_OPENAPI_BYTES = 32 * 1024 * 1024
DOWNLOAD_CHUNK_BYTES = 64 * 1024
FORMAT_CHECKER = Draft202012Validator.FORMAT_CHECKER
# Every format the JSON Schema 2020-12 validation spec defines. A schema may
# use a standard format only if this validator has a checker for it; otherwise
# the keyword silently degrades to an annotation. Formats outside this set
# (Anvil's generated `uint32`, for example) are annotations by design. The
# formats the schemas actually use are collected and checked in
# check_formats().
STANDARD_FORMATS = frozenset(
    {
        "date",
        "date-time",
        "duration",
        "email",
        "hostname",
        "idn-email",
        "idn-hostname",
        "ipv4",
        "ipv6",
        "iri",
        "iri-reference",
        "json-pointer",
        "regex",
        "relative-json-pointer",
        "time",
        "uri",
        "uri-reference",
        "uri-template",
        "uuid",
    }
)

# (fixture set, target schema name, JSON pointer fragment inside the target)
CROSS_CHECKS = [
    ("diagnostic-finding", "diagnostic-report", "#/$defs/Finding"),
]


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.checked = 0

    def fail(self, where: Path | str, message: str) -> None:
        self.errors.append(f"{where}: {message}")

    def ok(self) -> None:
        self.checked += 1


# What load_json returns when a file cannot be read or parsed (the failure is
# already reported). A file holding JSON `null` parses to Python None, which is
# a document like any other and must reach its schema check.
UNREADABLE = object()


def load_json(path: Path, report: Report):
    """The parsed document, or UNREADABLE after reporting why it is not JSON."""

    def no_duplicates(pairs):
        seen = {}
        for key, value in pairs:
            if key in seen:
                raise ValueError(f"duplicate key {key!r}")
            seen[key] = value
        return seen

    def no_constants(name):
        raise ValueError(f"{name} is not JSON")

    try:
        text = path.read_text(encoding="utf-8")
        return json.loads(text, object_pairs_hook=no_duplicates, parse_constant=no_constants)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        report.fail(path, f"not valid JSON: {exc}")
        return UNREADABLE
    except RecursionError:
        report.fail(path, "not valid JSON: nested too deeply")
        return UNREADABLE


def describe(errors) -> str:
    errors = sorted(errors, key=lambda e: list(map(str, e.absolute_path)))
    err = errors[0]
    location = pointer(err.absolute_path) or "(root)"
    more = f" (+{len(errors) - 1} more)" if len(errors) > 1 else ""
    return f"{err.validator} at {location}: {err.message}{more}"


def first_error(validator: Draft202012Validator, instance) -> str | None:
    try:
        errors = list(validator.iter_errors(instance))
    except Unresolvable as exc:  # reported by check_refs as well
        return f"$ref does not resolve: {exc}"
    return describe(errors) if errors else None


def same_major(value, major: int) -> bool:
    """`value` is the JSON integer `major`. Python's == takes `true` for 1 and
    `1.0` for 1; a typed consumer reads neither as an integer version."""
    return type(value) is int and value == major


def load_schemas(root: Path, report: Report) -> dict[str, dict[int, dict]]:
    schemas: dict[str, dict[int, dict]] = {}
    schema_root = root / "schemas"
    for entry in sorted(schema_root.iterdir()):
        if not entry.is_dir():
            report.fail(entry, "only schema directories may live under schemas/")
            continue
        name = entry.name
        if not NAME.fullmatch(name):  # `$` alone also matches before a final line feed
            report.fail(entry, "schema directory names are lowercase kebab-case")
        for path in sorted(entry.iterdir()):
            match = SCHEMA_FILE.fullmatch(path.name)
            if not match:
                report.fail(path, "schema files are named v<N>.schema.json")
                continue
            version = int(match.group(1))
            schema = load_json(path, report)
            if schema is UNREADABLE:
                continue
            if not isinstance(schema, dict):
                report.fail(path, "a schema is a JSON object")
                continue
            if schema.get("$schema") != META:
                report.fail(path, f"$schema must be {META}")
                schema["$schema"] = META  # the later checks read it as this dialect
            expected_id = f"{BASE}/{name}/v{version}.schema.json"
            if schema.get("$id") != expected_id:
                report.fail(path, f"$id must be {expected_id}, found {schema.get('$id')!r}")
                # The later checks still run, with the $id the schema should have.
                schema["$id"] = expected_id
            contract = schema.get("x-contract")
            if not isinstance(contract, dict):
                report.fail(path, "missing x-contract object")
                schema["x-contract"] = {}  # the later checks read its fields
            else:
                if contract.get("name") != name:
                    report.fail(path, f"x-contract.name must be {name!r}")
                if not same_major(contract.get("version"), version):
                    report.fail(path, f"x-contract.version must be the integer {version}")
                if contract.get("status") not in ("implemented", "proposed"):
                    report.fail(path, "x-contract.status must be implemented or proposed")
                if not contract.get("owner"):
                    report.fail(path, "x-contract.owner is required")
                check_provenance(path, contract, report)
                check_edge_tags(path, contract, report, "/x-contract")
            try:
                Draft202012Validator.check_schema(schema)
            except Exception as exc:  # jsonschema.SchemaError
                report.fail(path, f"not a valid 2020-12 schema: {exc}")
                continue
            schemas.setdefault(name, {})[version] = schema
            report.ok()
        if name not in schemas:
            report.fail(entry, "directory holds no valid schema")
    return schemas


def check_provenance(path: Path, contract: dict, report: Report) -> None:
    """A schema owned by another repository names the sources it was read from.

    `x-contract.provenance` is a non-empty list; each entry names `repo`,
    `path` and the full 40-hex `commit`. Schemas owned by this repository
    may carry provenance and are not required to.
    """
    if contract.get("owner") == CONTRACTS_REPO:
        return
    provenance = contract.get("provenance")
    if not isinstance(provenance, list) or not provenance:
        report.fail(path, "x-contract.provenance must be a non-empty list")
        return
    for index, entry in enumerate(provenance):
        where = f"x-contract.provenance[{index}]"
        if not isinstance(entry, dict):
            report.fail(path, f"{where} must be an object")
            continue
        for key in ("repo", "path"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                report.fail(path, f"{where}.{key} is required")
        commit = entry.get("commit")
        if not isinstance(commit, str) or not _PROVENANCE_COMMIT_RE.fullmatch(commit):
            report.fail(path, f"{where}.commit must be a full 40-hex commit SHA")


def edge_tags(node, location: str = ""):
    """(JSON pointer, tag) for every EDGE_TAG_KEYS value that names an Edge tag.

    Values that are not tag-shaped (`main`, a commit) are skipped, and so is
    the `ref` of an object whose `repo` is not Edge: that is another
    repository's tag.
    """
    if isinstance(node, dict):
        other_repo = "repo" in node and node["repo"] != EDGE_REPO
        for key, value in node.items():
            here = f"{location}/{key}"
            if (
                key in EDGE_TAG_KEYS
                and isinstance(value, str)
                and _EDGE_TAG_RE.fullmatch(value)
                and not (key == "ref" and other_repo)
            ):
                yield here, value
            else:
                yield from edge_tags(value, here)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from edge_tags(value, f"{location}/{index}")


def check_edge_tags(where: Path | str, node, report: Report, location: str = "") -> None:
    """No Edge release field names a tag that was never published."""
    for here, tag in edge_tags(node, location):
        if tag in UNPUBLISHED_EDGE_TAGS:
            report.fail(where, f"{here} names Edge {tag}, which was never published")


def collect_formats(node) -> set[str]:
    """Every `format` keyword value anywhere in a schema."""
    formats: set[str] = set()
    if isinstance(node, dict):
        value = node.get("format")
        if isinstance(value, str):
            formats.add(value)
        for child in node.values():
            formats |= collect_formats(child)
    elif isinstance(node, list):
        for child in node:
            formats |= collect_formats(child)
    return formats


def check_formats(schemas: dict[str, dict[int, dict]], report: Report) -> None:
    """Fail closed on a standard format this validator cannot assert."""
    files: dict[str, set[str]] = {}
    for name, versions in schemas.items():
        for version, schema in versions.items():
            where = f"schemas/{name}/v{version}.schema.json"
            for fmt in collect_formats(schema):
                files.setdefault(fmt, set()).add(where)
    for fmt in sorted(set(files) & STANDARD_FORMATS):
        if fmt in FORMAT_CHECKER.checkers:
            report.ok()
            continue
        for where in sorted(files[fmt]):
            report.fail(
                where,
                f"format {fmt!r} is a JSON Schema 2020-12 format but no checker is "
                f"registered; install the dependency that provides it (ci/requirements.txt)",
            )


def build_registry(schemas: dict[str, dict[int, dict]]) -> Registry:
    resources = []
    for versions in schemas.values():
        for schema in versions.values():
            resources.append((schema["$id"], Resource.from_contents(schema)))
    return Registry().with_resources(resources)


def ecma_end_anchors(pattern: str) -> str:
    """A Python `re` pattern with ECMA-262 end anchors.

    JSON Schema patterns are ECMA-262 regular expressions, where `$` (without
    the `m` flag) matches only at the end of the input. Python's `$` also
    matches before a final line feed, so `^[a-z]+$` would accept "abc\\n",
    which Ajv and the Rust `jsonschema` crate refuse. Every unescaped `$`
    outside a character class becomes `\\Z`; escapes (`\\$`) and class
    members (`[$]`) are left alone.
    """
    out, i, in_class = [], 0, False
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\":
            out.append(pattern[i : i + 2])
            i += 2
            continue
        if in_class:
            in_class = ch != "]"
        elif ch == "[":
            in_class = True
        elif ch == "$":
            ch = "\\Z"
        out.append(ch)
        i += 1
    return "".join(out)


@functools.lru_cache(maxsize=None)
def ecma_regex(pattern: str) -> re.Pattern:
    return re.compile(ecma_end_anchors(pattern))


class _EcmaRe:
    """Stands in for the `re` module inside jsonschema's keyword code, whose
    `pattern`, `patternProperties`, `additionalProperties` and
    `unevaluatedProperties` keywords all call `re.search(<schema pattern>,
    <string>)`. Searching with ecma_end_anchors gives every one of them
    ECMA-262 `$` semantics without changing any schema, so messages show the
    pattern as written and every JSON Pointer into a schema still resolves.
    Everything else is the real `re` module."""

    def search(self, pattern, string, flags=0):
        if isinstance(pattern, str) and not flags:
            return ecma_regex(pattern).search(string)
        return re.search(pattern, string, flags)

    ecma_end_anchors = True  # marks an installed stand-in (this file may load twice)

    def __getattr__(self, name):
        return getattr(re, name)


# The pinned jsonschema (ci/requirements.txt) looks `re` up as a module global
# in these two modules; EcmaPatternTests fails if a new version stops doing so.
for _module in (_jsonschema_keywords, _jsonschema_utils):
    _current = getattr(_module, "re", None)
    if _current is not re and not getattr(_current, "ecma_end_anchors", False):
        raise SystemExit(f"{_module.__name__} no longer uses the re module; update _EcmaRe")
    _module.re = _EcmaRe()


def validator(schema: dict, registry: Registry) -> Draft202012Validator:
    return Draft202012Validator(schema, registry=registry, format_checker=FORMAT_CHECKER)


def pointer(path) -> str:
    """JSON Pointer (RFC 6901) for a jsonschema error path; "" is the root."""
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in path)


def error_tree(error):
    yield error
    for child in error.context or ():
        yield from error_tree(child)


def _pointers(node, location: str = ""):
    """(id of each JSON object or array, its JSON Pointer) in `node`."""
    yield id(node), location
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, (dict, list)):
                escaped = str(key).replace("~", "~0").replace("/", "~1")
                yield from _pointers(value, f"{location}/{escaped}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            if isinstance(value, (dict, list)):
                yield from _pointers(value, f"{location}/{index}")


ARRAY_INDEX = re.compile(r"0|[1-9][0-9]*")
BAD_ESCAPE = re.compile(r"~(?![01])")
# What `Draft202012Validator.check_schema` uses, so an invalid regex is caught.
META_SCHEMA_VALIDATOR = Draft202012Validator(
    Draft202012Validator.META_SCHEMA, format_checker=Draft202012Validator.FORMAT_CHECKER
)


def ref_target(resolver, ref: str):
    """(the subschema `ref` names, its resolver), or raise LookupError.

    `resolver.lookup` is lenient where a schema compiler is not: it walks a
    JSON Pointer into arrays with Python indexing (so `-1` resolves), accepts
    a `~` that is not an RFC 6901 escape, and returns whatever value the
    pointer reaches. The pointer is therefore walked again strictly (RFC 6901
    escapes and array indices only), decoded the way `referencing` decodes it
    (percent-decoding before splitting), and the target must be a schema:
    valid against the 2020-12 meta-schema, formats asserted.
    """
    try:
        resolved = resolver.lookup(ref)
        target = resolved.contents
        url, fragment = urllib.parse.urldefrag(ref)
        if fragment.startswith("/"):
            node = resolver.lookup(f"{url}#").contents
            for raw in urllib.parse.unquote(fragment[1:]).split("/"):
                if BAD_ESCAPE.search(raw):
                    raise LookupError(f"{raw!r} is not an RFC 6901 reference token")
                segment = raw.replace("~1", "/").replace("~0", "~")
                if isinstance(node, dict) and segment in node:
                    node = node[segment]
                elif (
                    isinstance(node, list)
                    and ARRAY_INDEX.fullmatch(segment)
                    and int(segment) < len(node)
                ):
                    node = node[int(segment)]
                else:
                    raise LookupError(f"no {segment!r} along the pointer")
            target = node
    except Unresolvable as exc:
        raise LookupError(type(exc).__name__) from exc
    except (ValueError, TypeError, IndexError, KeyError) as exc:
        raise LookupError(f"{type(exc).__name__}: {exc}") from exc
    if not isinstance(target, (dict, bool)):
        raise LookupError(f"it names a {type(target).__name__}, not a schema")
    if not META_SCHEMA_VALIDATOR.is_valid(target):
        raise LookupError("it names a value that is not a valid 2020-12 schema")
    return target, resolved.resolver


def check_refs(schemas: dict[str, dict[int, dict]], registry: Registry, report: Report) -> bool:
    """Every `$ref` and `$dynamicRef` in every schema resolves to a schema.

    jsonschema resolves a reference only when an instance reaches it, so one
    in a branch no fixture exercises was never looked up, while consumers
    that compile a schema up front (Ajv, the Rust `jsonschema` crate) refuse
    the whole schema. Subschemas are found the way `referencing` finds them
    (by keyword position, so a property named `$ref` is not a reference),
    plus every subschema a reference reaches outside those positions (under
    `default`, say), and each reference is resolved against its subschema's
    base URI, with the meta-schemas jsonschema itself knows. Returns False
    when one does not resolve, so instance checks that could reach it are
    not run.
    """
    registry = registry.combine(SPECIFICATIONS)
    locations: dict[int, tuple[str, str]] = {}
    pending = []
    for name, versions in sorted(schemas.items(), reverse=True):
        for version, schema in sorted(versions.items(), reverse=True):
            where = f"schemas/{name}/v{version}.schema.json"
            for node_id, location in _pointers(schema):
                locations[node_id] = (where, location)
            resolver = registry.resolver(base_uri=schema.get("$id", ""))
            pending.append((resolver, Resource.from_contents(schema)))
    resolved = True
    walked: set[int] = set()
    while pending:
        resolver, current = pending.pop()
        contents = current.contents
        if id(contents) in walked:
            continue
        walked.add(id(contents))
        if isinstance(contents, dict):
            for keyword in ("$ref", "$dynamicRef"):
                ref = contents.get(keyword)
                if not isinstance(ref, str):
                    continue
                where, location = locations.get(id(contents), ("schemas", "?"))
                try:
                    target, target_resolver = ref_target(resolver, ref)
                except LookupError as exc:
                    resolved = False
                    report.fail(where, f"{location}/{keyword} {ref!r} does not resolve: {exc}")
                    continue
                report.ok()
                if isinstance(target, dict) and id(target) in locations:
                    resource = Resource.from_contents(target, default_specification=DRAFT202012)
                    pending.append((target_resolver, resource))
        for sub in current.subresources():
            try:
                pending.append((resolver.in_subresource(sub), sub))
            except (ValueError, TypeError) as exc:
                # An `$id` that is not a usable URI: no reference below it
                # can be resolved.
                resolved = False
                where, location = locations.get(id(sub.contents), ("schemas", "?"))
                report.fail(where, f"{location} has no usable base URI: {exc}")
    return resolved


def load_expectations(root: Path, report: Report) -> dict[str, dict | None]:
    """Fixture path to expectation. A malformed entry, already reported, is None."""
    path = root / "fixtures" / EXPECTATIONS
    data = load_json(path, report) if path.is_file() else None
    if data is UNREADABLE:
        return {}
    if not isinstance(data, dict):
        report.fail(path, "missing or not a JSON object")
        return {}
    required = {"instance_path", "keyword"}
    allowed = required | {"top_keyword"}
    for key, value in data.items():
        if (
            not isinstance(value, dict)
            or not required <= set(value)
            or not set(value) <= allowed
            or not all(isinstance(v, str) for v in value.values())
        ):
            report.fail(
                path,
                f"{key}: needs instance_path and keyword strings, "
                f"and an optional top_keyword string",
            )
            data[key] = None
    return data


def fixture_sets(entry: Path, name: str, versions, report: Report) -> list[tuple[Path, int]]:
    """(directory holding valid/ and invalid/, schema major) pairs for one fixture set.

    A schema with one major keeps fixtures/<name>/{valid,invalid}/, checked
    against that major. A schema with several majors keeps
    fixtures/<name>/v<N>/{valid,invalid}/ for every major N.
    """
    if len(versions) == 1:
        for sub in sorted(entry.iterdir()):
            if sub.name not in ("valid", "invalid") or not sub.is_dir():
                report.fail(sub, "fixture sets contain only valid/ and invalid/")
        return [(entry, max(versions))]
    sets = []
    for sub in sorted(entry.iterdir()):
        match = VERSION_DIR.fullmatch(sub.name)
        if not (sub.is_dir() and match and int(match.group(1)) in versions):
            report.fail(sub, f"{name} has several majors; fixtures live only in v<N>/ per major")
            continue
        for kind in sorted(sub.iterdir()):
            if kind.name not in ("valid", "invalid") or not kind.is_dir():
                report.fail(kind, "fixture sets contain only valid/ and invalid/")
        sets.append((sub, int(match.group(1))))
    for version in sorted(set(versions) - {major for _, major in sets}):
        report.fail(entry / f"v{version}", f"{name} v{version} has no fixtures")
    return sets


def check_fixtures(
    root: Path, schemas, registry, report: Report
) -> dict[str, list[tuple[Path, int]]]:
    """Check every fixture set; return each set's (directory, major) pairs for check_cross."""
    fixture_root = root / "fixtures"
    expectations = load_expectations(root, report)
    used = set()
    seen = set()
    sets_by_name: dict[str, list[tuple[Path, int]]] = {}
    for entry in sorted(fixture_root.iterdir()):
        if not entry.is_dir():
            if entry.name not in ("README.md", EXPECTATIONS):
                report.fail(entry, "unexpected file under fixtures/")
            continue
        name = entry.name
        seen.add(name)
        if name not in schemas:
            report.fail(entry, f"no schema named {name!r}")
            continue
        sets_by_name[name] = fixture_sets(entry, name, schemas[name], report)
        for fixture_dir, version in sets_by_name[name]:
            v = validator(schemas[name][version], registry)
            check_fixture_dir(
                fixture_root, fixture_dir, name, version, v, expectations, used, report
            )
    for key in sorted(set(expectations) - used):
        report.fail(fixture_root / EXPECTATIONS, f"{key} names no invalid fixture")
    for name in schemas:
        if name not in seen:
            report.fail(f"fixtures/{name}", "schema has no fixture set")
    return sets_by_name


def check_fixture_dir(
    fixture_root: Path,
    entry: Path,
    name: str,
    version: int,
    v: Draft202012Validator,
    expectations: dict[str, dict | None],
    used: set[str],
    report: Report,
) -> None:
    for kind in ("valid", "invalid"):
        directory = entry / kind
        files = []
        if directory.is_dir():
            for path in sorted(directory.iterdir()):
                if path.is_file() and path.suffix == ".json":
                    files.append(path)
                else:
                    report.fail(path, f"{kind}/ holds only *.json fixture files")
        if not files:
            report.fail(entry, f"needs at least one {kind} fixture")
        for path in files:
            instance = load_json(path, report)
            if instance is UNREADABLE:
                continue
            rel = path.relative_to(fixture_root).as_posix()
            try:
                errors = list(v.iter_errors(instance))
            except Unresolvable as exc:  # reported by check_refs as well
                report.fail(path, f"{kind} fixture reaches a $ref that does not resolve: {exc}")
                if kind == "invalid":
                    used.add(rel)
                continue
            if kind == "valid":
                if errors:
                    detail = describe(errors)
                    report.fail(path, f"valid fixture fails {name} v{version} {detail}")
                else:
                    report.ok()
                continue
            used.add(rel)
            expected = expectations.get(rel)
            if not errors:
                report.fail(path, f"invalid fixture passes {name} v{version}")
            elif rel not in expectations:
                detail = describe(errors)
                report.fail(path, f"no entry in fixtures/{EXPECTATIONS}; got {detail}")
            elif expected is None:
                continue  # load_expectations reported the malformed entry
            elif len(errors) != 1:
                report.fail(path, f"expected one error, got {len(errors)}: {describe(errors)}")
            elif not any(
                pointer(e.absolute_path) == expected["instance_path"]
                and e.validator == expected["keyword"]
                for e in error_tree(errors[0])
            ):
                report.fail(
                    path,
                    f"expected {expected['keyword']!r} at {expected['instance_path']!r}, "
                    f"got {describe(errors)}",
                )
            elif (
                expected.get("top_keyword") is not None
                and errors[0].validator != expected["top_keyword"]
            ):
                report.fail(
                    path,
                    f"expected top-level {expected['top_keyword']!r}, "
                    f"got {errors[0].validator!r}: {describe(errors)}",
                )
            else:
                report.ok()
                print(f"  ok (rejected) {rel}: {describe(errors)}")


def check_cross(
    schemas, registry, fixture_sets_by_name: dict[str, list[tuple[Path, int]]], report: Report
) -> None:
    """Every valid fixture of every major of a set must also pass the target fragment.

    Fixture directories come from check_fixtures (fixture_sets owns the layout),
    and a cross-check that finds no valid fixture fails rather than passing vacuously.
    """
    for fixture_set, target, fragment in CROSS_CHECKS:
        where = f"cross-check {fixture_set}->{target}"
        if target not in schemas:
            report.fail(where, "target schema missing")
            continue
        target_id = schemas[target][max(schemas[target])]["$id"]
        v = validator({"$ref": target_id + fragment}, registry)
        paths = [
            path
            for fixture_dir, _ in fixture_sets_by_name.get(fixture_set, [])
            for path in sorted((fixture_dir / "valid").glob("*.json"))
        ]
        if not paths:
            report.fail(where, f"no valid {fixture_set} fixture to check")
            continue
        for path in paths:
            instance = load_json(path, report)
            if instance is UNREADABLE:
                continue
            error = first_error(v, instance)
            if error:
                report.fail(path, f"valid {fixture_set} fixture fails {target}{fragment} {error}")
            else:
                report.ok()


QUALIFICATION_DIR = "qualification"

# Alloy's derived resource ID rule (ferrum-alloy crates/ferrum-alloy-edge at
# v0.1.0, c949978d7e90be33bac6a16e23744bcdd4ee3924, unchanged since
# db412da37564ffbe869e2b40530dbebf5afe7ac8: manifest.rs
# EDGE_RESOURCE_ID_MAX_LENGTH and ServiceManifest::validate, export.rs
# resources and the *_SUFFIX constants). Edge's MAX_ID_LENGTH is the same 254.
# The export generates, in this order, `<proxy_id>-upstream` when `health` is
# set, `<proxy_id>-correlation-id` when `gateway.correlation_id` is true (the
# default), and `<proxy_id>-otel-tracing` always.
ALLOY_DERIVED_ID_RULE = "alloy-derived-resource-id-limit"
ALLOY_RESOURCE_ID_MAX_LENGTH = 254


def check_qualifications(root: Path, schemas, registry, report: Report) -> None:
    """Check qualification/<name>/v<N>/*.json case sets (step 7 of the module docstring)."""
    qualification_root = root / QUALIFICATION_DIR
    if not qualification_root.is_dir():
        report.fail(qualification_root, f"missing {QUALIFICATION_DIR}/ directory")
        return
    entries = sorted(qualification_root.iterdir())
    if not any(entry.is_dir() for entry in entries):
        report.fail(qualification_root, "no qualification case sets")
    for entry in entries:
        if not entry.is_dir():
            if entry.name != "README.md":
                report.fail(entry, f"unexpected file under {QUALIFICATION_DIR}/")
            continue
        name = entry.name
        if name not in schemas:
            report.fail(entry, f"no schema named {name!r}")
            continue
        subs = sorted(entry.iterdir())
        if not subs:
            report.fail(entry, "an empty qualification directory")
        for sub in subs:
            match = VERSION_DIR.fullmatch(sub.name)
            if not (sub.is_dir() and match and int(match.group(1)) in schemas[name]):
                report.fail(sub, f"{name} qualification cases live only in v<N>/ for an existing major")
                continue
            version = int(match.group(1))
            paths = sorted(sub.iterdir())
            if not paths:
                report.fail(sub, "an empty qualification directory")
            for path in paths:
                if path.suffix != ".json" or not path.is_file():
                    report.fail(path, "qualification directories hold only <case-set>.json files")
                    continue
                check_qualification_file(root, path, name, version, schemas, registry, report)


def check_qualification_file(
    root: Path, path: Path, name: str, version: int, schemas, registry, report: Report
) -> None:
    failures = len(report.errors)
    doc = load_json(path, report)
    if not isinstance(doc, dict):
        if len(report.errors) == failures:
            report.fail(path, "a qualification case set is a JSON object")
        return
    contract_version = doc.get("contract_version")
    if (
        doc.get("contract") != name
        or not isinstance(contract_version, int)
        or isinstance(contract_version, bool)
        or contract_version != version
    ):
        report.fail(path, f"contract and contract_version must be {name!r} and {version}")
    producer = doc.get("producer")
    if not isinstance(producer, dict):
        report.fail(path, "producer is required")
    else:
        if not isinstance(producer.get("repo"), str) or not producer["repo"]:
            report.fail(path, "producer.repo is required")
        paths = producer.get("paths")
        if not isinstance(paths, list) or not paths or not all(
            isinstance(p, str) and p for p in paths
        ):
            report.fail(path, "producer.paths must be a non-empty list of paths")
        commit = producer.get("commit")
        if not isinstance(commit, str) or not _PROVENANCE_COMMIT_RE.fullmatch(commit):
            report.fail(path, "producer.commit must be a full 40-hex commit SHA")
    rule = doc.get("rule")
    if rule != ALLOY_DERIVED_ID_RULE:
        report.fail(path, f"unknown rule {rule!r}; known: {ALLOY_DERIVED_ID_RULE!r}")
        return
    if doc.get("edge_resource_id_max_length") != ALLOY_RESOURCE_ID_MAX_LENGTH:
        report.fail(
            path,
            f"edge_resource_id_max_length must be {ALLOY_RESOURCE_ID_MAX_LENGTH}, Alloy's limit",
        )
        return
    base = load_case_base(root, doc.get("base"), name, version, path, report)
    cases = doc.get("cases")
    if not isinstance(cases, list) or not cases:
        report.fail(path, "cases must be a non-empty list")
    if len(report.errors) != failures:
        # A case set whose envelope is wrong certifies nothing; its cases
        # are not counted.
        return
    v = validator(schemas[name][version], registry)
    seen: set[str] = set()
    for index, case in enumerate(cases):
        where = f"{path}: cases[{index}]"
        if not isinstance(case, dict):
            report.fail(where, "a case is an object")
            continue
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id:
            report.fail(where, "id is required")
            continue
        if not case_id.isascii() or not case_id.isprintable():
            report.fail(where, "id must be printable ASCII")
            continue
        if case_id in seen:
            report.fail(where, f"duplicate case id {case_id!r}")
            continue
        seen.add(case_id)
        where = f"{path}: case {case_id}"
        schema_valid = case.get("schema_valid")
        if not isinstance(schema_valid, bool):
            report.fail(where, "schema_valid must be a boolean")
            continue
        if "instance" not in case:
            report.fail(where, "instance is required")
            continue
        instance = case["instance"]
        error = first_error(v, instance)
        if schema_valid and error:
            report.fail(where, f"marked schema_valid but fails {name} v{version} {error}")
            continue
        if not schema_valid and not error:
            report.fail(where, f"marked not schema_valid but passes {name} v{version}")
            continue
        if not schema_valid:
            report.fail(where, f"{ALLOY_DERIVED_ID_RULE} cases are schema-valid manifests")
            continue
        if not check_case_variation(where, instance, base, report):
            continue
        if not check_derived_ids(where, case, report):
            continue
        report.ok()
        print(f"  ok (qualification) {path.name} {case_id}")


# Gateway fields an alloy-derived-resource-id-limit case may change from its
# base fixture. The base is a valid fixture Alloy exports, so with every
# other field equal the only remaining producer refusal is the ID limit.
ALLOY_DERIVED_ID_VARIABLE_FIELDS = ("proxy_id", "correlation_id")
ALLOY_DERIVED_ID_REMOVABLE_FIELDS = ("otel_endpoint", "otel_root_sampling_ratio")


# The one base each contract major may vary for this rule: a valid fixture
# transcribed from an Alloy manifest that Alloy exports at the cited revision
# (ferrum-alloy contracts/fixtures/manifests/plain-http.toml).
ALLOY_DERIVED_ID_BASES = {
    ("service-manifest", 1): (
        "fixtures/service-manifest/valid/plain-http.json",
        "406524f908fe1d9bac6f73031cfad3fd4a646cf065872eeeb2b60857e1a98cdd",
    ),
}
# Alloy's valid_id grammar (manifest.rs), matched against the whole string.
ALLOY_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def load_case_base(root: Path, base, name: str, version: int, path: Path, report: Report):
    """The reviewed exportable fixture a case set varies (ALLOY_DERIVED_ID_BASES)."""
    allowed, digest = ALLOY_DERIVED_ID_BASES.get((name, version), (None, None))
    if allowed is None or base != allowed:
        report.fail(path, f"base must be {allowed!r}, the reviewed exportable fixture")
        return None
    try:
        data = (root / allowed).read_bytes()
    except OSError as exc:
        report.fail(path, f"base {allowed!r} cannot be read: {exc}")
        return None
    if hashlib.sha256(data).hexdigest() != digest:
        report.fail(
            path,
            f"base {allowed!r} changed since it was reviewed against the producer; "
            "re-qualify it and update ALLOY_DERIVED_ID_BASES",
        )
        return None
    doc = load_json(root / allowed, report)
    if not isinstance(doc, dict) or not isinstance(doc.get("gateway"), dict):
        report.fail(path, f"base {allowed!r} has no gateway object")
        return None
    return doc


def same_json(a, b) -> bool:
    """JSON equality that keeps types apart (1, 1.0 and true are all different)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same_json(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same_json(x, y) for x, y in zip(a, b))
    return a == b


def check_case_variation(where: str, instance, base: dict, report: Report) -> bool:
    """A case equals its base except for the gateway fields the rule varies."""
    if not isinstance(instance, dict) or not isinstance(instance.get("gateway"), dict):
        report.fail(where, "instance must be an object with a gateway object")
        return False
    rest = {k: v for k, v in instance.items() if k != "gateway"}
    base_rest = {k: v for k, v in base.items() if k != "gateway"}
    if not same_json(rest, base_rest):
        report.fail(where, "instance may differ from base only in gateway")
        return False
    gateway, base_gateway = instance["gateway"], base["gateway"]
    for key in set(gateway) | set(base_gateway):
        if key in ALLOY_DERIVED_ID_VARIABLE_FIELDS:
            continue
        if key in ALLOY_DERIVED_ID_REMOVABLE_FIELDS and key not in gateway:
            continue
        if (key in gateway) != (key in base_gateway) or (
            key in gateway and not same_json(gateway[key], base_gateway[key])
        ):
            report.fail(where, f"gateway.{key} may not differ from base")
            return False
    return True


def alloy_derived_ids(instance) -> list[str] | None:
    """The resource IDs Alloy derives from a manifest, or None for a shape Alloy cannot parse."""
    if not isinstance(instance, dict):
        return None
    gateway = instance.get("gateway", {})
    service = instance.get("service")
    if not isinstance(gateway, dict) or not isinstance(service, dict):
        return None
    proxy_id = gateway.get("proxy_id", service.get("name"))
    correlation = gateway.get("correlation_id", True)
    if (
        not isinstance(proxy_id, str)
        or not ALLOY_ID_RE.fullmatch(proxy_id)
        or len(proxy_id) > ALLOY_RESOURCE_ID_MAX_LENGTH
        or not isinstance(correlation, bool)
    ):
        return None
    ids = []
    if instance.get("health") is not None:
        ids.append(f"{proxy_id}-upstream")
    if correlation:
        ids.append(f"{proxy_id}-correlation-id")
    ids.append(f"{proxy_id}-otel-tracing")
    return ids


def check_derived_ids(where: str, case: dict, report: Report) -> bool:
    """derived_resource_ids are exactly Alloy's; producer_exports follows from the limit."""
    expected_ids = alloy_derived_ids(case.get("instance"))
    if expected_ids is None:
        report.fail(where, "instance has no service, gateway and valid proxy ID Alloy can derive IDs from")
        return False
    if case.get("derived_resource_ids") != expected_ids:
        report.fail(where, f"derived_resource_ids must be Alloy's {expected_ids!r}")
        return False
    exports = case.get("producer_exports")
    expected = all(len(i) <= ALLOY_RESOURCE_ID_MAX_LENGTH for i in expected_ids)
    if exports is not expected:
        report.fail(
            where,
            f"producer_exports must be {str(expected).lower()}: the longest derived ID "
            f"has {max(map(len, expected_ids))} characters and the limit is "
            f"{ALLOY_RESOURCE_ID_MAX_LENGTH}",
        )
        return False
    return True


def check_vocabularies(root: Path, schemas, registry, report: Report) -> dict[str, dict]:
    vocabularies: dict[str, dict] = {}
    for path in sorted((root / "vocabularies").iterdir()):
        if path.suffix != ".json":
            report.fail(path, "vocabularies/ holds only <name>.json files")
            continue
        name = path.stem
        doc = load_json(path, report)
        if doc is UNREADABLE:
            continue
        if not isinstance(doc, dict):
            report.fail(path, "a vocabulary is a JSON object")
            continue
        schema_name = f"vocabulary-{name}"
        version = doc.get("version")
        if schema_name not in schemas or not any(
            same_major(version, major) for major in schemas[schema_name]
        ):
            report.fail(path, f"no schema {schema_name} v{version}")
            continue
        schema = schemas[schema_name][version]
        if doc.get("$schema") != schema["$id"]:
            report.fail(path, f"$schema must be {schema['$id']}")
        if doc.get("vocabulary") != name:
            report.fail(path, f"vocabulary must be {name!r}")
        error = first_error(validator(schema, registry), doc)
        if error:
            report.fail(path, f"fails {schema_name} v{version} {error}")
            continue
        vocabularies[name] = doc
        report.ok()
    for schema_name, versions in schemas.items():
        if schema_name.startswith("vocabulary-"):
            name = schema_name.removeprefix("vocabulary-")
            for version in sorted(versions):
                instance = versions[version]["x-contract"].get("instance")
                if instance != f"vocabularies/{name}.json":
                    report.fail(
                        f"schemas/{schema_name}/v{version}.schema.json",
                        "x-contract.instance must name its file",
                    )
            if not (root / "vocabularies" / f"{name}.json").is_file():
                report.fail(f"schemas/{schema_name}", f"missing vocabularies/{name}.json")
    return vocabularies


def unique(report: Report, where: str, values: list[str], label: str) -> None:
    seen = set()
    for value in values:
        key = value.lower()
        if key in seen:
            report.fail(where, f"duplicate {label} {value!r}")
        seen.add(key)


def edge_version(tag: str) -> tuple[int, ...]:
    """`vX.Y.Z` as a comparable tuple (the vocabulary schemas fix the form)."""
    return tuple(int(part) for part in tag.removeprefix("v").split("."))


def check_header_availability(where: str, header: dict, edge_release: str, report: Report) -> None:
    """A header's availability is a published Edge release no later than the
    release the vocabulary was read from, or `unreleased`."""
    availability = header["availability"]
    if availability == "unreleased":
        return
    name = header["name"]
    if availability in UNPUBLISHED_EDGE_TAGS:
        report.fail(where, f"{name} availability {availability} was never published")
    elif edge_version(availability) > edge_version(edge_release):
        report.fail(where, f"{name} availability {availability} is after {edge_release}")


def check_vocabulary_consistency(vocabularies: dict[str, dict], report: Report) -> None:
    for name, doc in vocabularies.items():
        check_edge_tags(f"vocabularies/{name}.json", doc, report)
    errors = vocabularies.get("gateway-errors")
    if errors:
        where = "vocabularies/gateway-errors.json"
        classes = [c["value"] for c in errors["error_classes"]]
        tokens = [t["token"] for t in errors["x_gateway_error_tokens"]]
        unique(report, where, classes, "error class")
        unique(report, where, [c["rust_variant"] for c in errors["error_classes"]], "variant")
        unique(report, where, tokens, "token")
        for c in errors["error_classes"]:
            named = [c["x_gateway_error"]]
            named += [o["token"] for o in c.get("x_gateway_error_overrides", [])]
            for token in named:
                if token not in tokens:
                    report.fail(where, f"class {c['value']} maps to unknown token {token!r}")
        surfaces: dict[str, int] = {}
        for entry in errors["surfaces"]:
            surface = entry["surface"]
            if surface in surfaces:
                report.fail(where, f"duplicate cardinality surface {surface!r}")
                continue
            surfaces[surface] = entry["cardinality"]
        metric_tokens = [
            t for t in errors["x_gateway_error_tokens"] if t["metric_label_without_error_class"]
        ]
        required = {
            "X-Gateway-Error response header": len(tokens),
            "access-log error_class": len(classes),
            "ferrum_requests_total{error_class}": len(classes) + len(metric_tokens),
        }
        for surface, count in required.items():
            if surface not in surfaces:
                report.fail(where, f"missing cardinality surface {surface!r}")
            elif surfaces[surface] != count:
                report.fail(where, f"{surface} cardinality {surfaces[surface]} != {count}")
        report.ok()
    headers = vocabularies.get("gateway-headers")
    if headers:
        where = "vocabularies/gateway-headers.json"
        unique(report, where, [h["name"] for h in headers["headers"]], "header")
        for h in headers["headers"]:
            ref = h.get("values", {}).get("vocabulary")
            if ref and ref not in vocabularies:
                report.fail(where, f"{h['name']} names unknown vocabulary {ref!r}")
            check_header_availability(where, h, headers["edge_release"], report)
        report.ok()
    provisioned = vocabularies.get("provisioned-by")
    if provisioned:
        where = "vocabularies/provisioned-by.json"
        unique(report, where, [v["value"] for v in provisioned["values"]], "value")
        limit = provisioned["header"]["max_length_bytes"]
        for v in provisioned["values"]:
            if len(v["value"].encode("utf-8")) > limit:
                report.fail(where, f"{v['value']!r} exceeds {limit} bytes")
        report.ok()
    catalog = vocabularies.get("plugin-catalog")
    if catalog:
        where = "vocabularies/plugin-catalog.json"
        names = [p["name"] for p in catalog["plugins"]]
        removed = [p["name"] for p in catalog["removed_plugins"]]
        unique(report, where, names + removed, "plugin name")
        report.ok()
    check_plugin_config_sensitivity(vocabularies, report)
    check_reserved_header_names(vocabularies, report)
    check_mcp_openapi_bridge(vocabularies, report)


def check_plugin_config_sensitivity(vocabularies: dict[str, dict], report: Report) -> None:
    """plugin-config-sensitivity covers exactly the catalog's built-ins.

    Edge requires a sensitivity entry for every built-in (an empty rule list
    is an explicit decision), so the plugin set must equal the plugin
    catalog's. Every rule names a listed sensitivity class, each class is
    listed once, and no plugin repeats a rule path.
    """
    doc = vocabularies.get("plugin-config-sensitivity")
    if not doc:
        return
    where = "vocabularies/plugin-config-sensitivity.json"
    names = [p["name"] for p in doc["plugins"]]
    unique(report, where, names, "plugin name")
    classes = [c["value"] for c in doc["sensitivities"]]
    unique(report, where, classes, "sensitivity")
    catalog = vocabularies.get("plugin-catalog")
    if catalog:
        built_in = {p["name"] for p in catalog["plugins"]}
        for name in sorted(built_in - set(names)):
            report.fail(where, f"catalog plugin {name!r} has no sensitivity entry")
        for name in sorted(set(names) - built_in):
            report.fail(where, f"{name!r} is not a plugin in vocabularies/plugin-catalog.json")
    for plugin in doc["plugins"]:
        paths = set()
        for rule in plugin["rules"]:
            if rule["sensitivity"] not in classes:
                report.fail(where, f"{plugin['name']} uses unlisted sensitivity {rule['sensitivity']!r}")
            # Edge matches named segments by normalize_config_key, so two
            # spellings of one path reach the same values.
            key = tuple(normalize_config_key(segment) for segment in rule["path"])
            if key in paths:
                report.fail(where, f"{plugin['name']} repeats rule path {'.'.join(rule['path'])!r}")
            paths.add(key)
    for index, example in enumerate(doc.get("path_examples", [])):
        rule = example["rule"]
        got = sorted(sensitivity_rule_reach(example["config"], rule["path"], rule["sensitivity"]))
        want = sorted((a["pointer"], a["sensitivity"]) for a in example["applied"])
        if got != want:
            report.fail(where, f"path_examples[{index}] applied {want} but the path grammar reaches {got}")
    report.ok()


def normalize_config_key(key: str) -> str:
    """Edge's normalize_config_key: drop '-', '.' and '_', ASCII-lowercase; '*' stays."""
    if key == "*":
        return key
    return "".join(c for c in key if c not in "-._").translate(
        {code: code + 32 for code in range(ord("A"), ord("Z") + 1)}
    )


def sensitivity_rule_reach(value, path: list[str], sensitivity: str, pointer: str = ""):
    """Every (JSON Pointer, class) a sensitivity rule reaches, per path_matching.

    A transcription of Edge's Projector::apply_rule
    (src/admin/plugin_config_projection.rs): '*' selects every object key or
    array element (consumed at an array), a named segment matches object keys
    by normalize_config_key and continues into array elements without being
    consumed, an exhausted path applies the class (null excepted), and a
    scalar met while segments remain is withheld as Secret.
    """
    def child(key) -> str:
        return pointer + "/" + str(key).replace("~", "~0").replace("/", "~1")

    if not path:
        if value is not None:
            yield pointer, sensitivity
        return
    head, rest = path[0], path[1:]
    if isinstance(value, dict):
        wanted = None if head == "*" else normalize_config_key(head)
        for key, item in value.items():
            if wanted is None or normalize_config_key(key) == wanted:
                yield from sensitivity_rule_reach(item, rest, sensitivity, child(key))
    elif isinstance(value, list):
        following = rest if head == "*" else path
        for index, item in enumerate(value):
            yield from sensitivity_rule_reach(item, following, sensitivity, child(index))
    elif value is not None:
        yield pointer, "Secret"


def check_mcp_openapi_bridge(vocabularies: dict[str, dict], report: Report) -> None:
    """mcp-openapi-bridge: no reserved name is already covered by a reserved
    prefix (Edge's lists are disjoint), and the document-level key set names
    the endpoint, selector and limits objects the other key sets describe."""
    doc = vocabularies.get("mcp-openapi-bridge")
    if not doc:
        return
    where = "vocabularies/mcp-openapi-bridge.json"
    reserved = doc["reserved_request_headers"]
    for name in reserved["names"]:
        covering = [p for p in reserved["prefixes"] if name.startswith(p)]
        if covering:
            report.fail(where, f"reserved name {name!r} is already covered by prefix {covering[0]!r}")
    document = set(doc["keys"]["document"])
    for key in ("endpoint", "limits", "include", "exclude"):
        if key not in document:
            report.fail(where, f"keys.document lacks {key!r}, which keys.endpoint/selector/limits describe")
    report.ok()


def check_reserved_header_names(vocabularies: dict[str, dict], report: Report) -> None:
    """Each reserved-header-names set is named <plugin>.<field> for a catalog plugin."""
    doc = vocabularies.get("reserved-header-names")
    if not doc:
        return
    where = "vocabularies/reserved-header-names.json"
    unique(report, where, [s["name"] for s in doc["sets"]], "set")
    catalog = vocabularies.get("plugin-catalog")
    built_in = {p["name"] for p in catalog["plugins"]} if catalog else None
    for entry in doc["sets"]:
        if entry["name"] != f"{entry['plugin']}.{entry['field']}":
            report.fail(where, f"set {entry['name']!r} must be named {entry['plugin']}.{entry['field']}")
        if built_in is not None and entry["plugin"] not in built_in:
            report.fail(where, f"set {entry['name']!r} names unknown plugin {entry['plugin']!r}")
    report.ok()


def check_main_branch_delta(vocabularies: dict[str, dict], report: Report) -> None:
    """Each DELTA_VOCABULARIES file keeps a `main_branch_delta` on Edge `main`.

    The vocabulary schemas leave the block optional (making it required would
    be a breaking change within the major), so this check holds it in place:
    a release resets the delta to the Edge `main` commit it read and never
    drops it. The schemas already check the commit and summary forms.
    """
    for name in DELTA_VOCABULARIES:
        where = f"vocabularies/{name}.json"
        doc = vocabularies.get(name)
        if doc is None:
            report.fail(where, "missing or invalid, so its main_branch_delta cannot be checked")
            continue
        delta = doc.get("main_branch_delta")
        if not isinstance(delta, dict):
            report.fail(
                where,
                "main_branch_delta is required: consumers' Edge main checks read its commit "
                "(reset it to the Edge main commit read, never remove it)",
            )
            continue
        if delta.get("repo") != EDGE_REPO or delta.get("ref") != "main":
            report.fail(
                where,
                f"main_branch_delta must name {EDGE_REPO} and ref main, "
                f"not {delta.get('repo')!r} and {delta.get('ref')!r}",
            )
            continue
        report.ok()


def mirroring_major(versions: dict[int, dict]) -> int | None:
    """The major of a schema that copies the current vocabularies.

    That is the newest `implemented` major. An older major is retained side by
    side for readers of earlier Edge releases (docs/versioning.md): it keeps
    the values it was published with, is checked against its own fixtures, and
    is not compared with the current vocabularies.
    """
    implemented = [
        major
        for major, schema in versions.items()
        if schema.get("x-contract", {}).get("status") == "implemented"
    ]
    return max(implemented) if implemented else None


def check_plugin_config_schema_files(root: Path, vocabularies: dict[str, dict], report: Report) -> None:
    """plugin-config-schemas/ matches the catalog without the openapi.yaml (step 9).

    Every catalog plugin with a config_schema has exactly one generated
    document, which is a valid JSON Schema 2020-12 schema whose `$id`,
    `x-generated.plugin`, `x-generated.source` and the catalog's
    config_required_when_enabled / scope_constraint are what the generator
    writes for the catalog as it stands. A catalog re-pin without
    regeneration therefore fails even offline.
    """
    catalog = vocabularies.get("plugin-catalog")
    output = plugin_config_schemas.OUTPUT_DIR
    if not catalog:
        report.fail(output, "plugin-catalog is missing, so the generated schemas cannot be checked")
        return
    document = catalog["config_schema_document"]
    expected = {
        p["name"]: p["config_schema"] for p in catalog["plugins"] if p.get("config_schema")
    }
    directory = root / output
    present = (
        {path.name for path in directory.iterdir() if path.name != "README.md"}
        if directory.is_dir()
        else set()
    )
    wanted = {f"{name}.schema.json" for name in expected}
    for name in sorted(wanted - present):
        report.fail(f"{output}/{name}", f"missing; run {plugin_config_schemas.GENERATOR} --write")
    for name in sorted(present - wanted):
        report.fail(f"{output}/{name}", "not a catalog plugin with a config_schema; remove it")
    for name in sorted(wanted & present):
        plugin = name.removesuffix(".schema.json")
        config = expected[plugin]
        path = directory / name
        doc = load_json(path, report)
        if not isinstance(doc, dict):
            report.fail(path, "a generated schema is a JSON object")
            continue
        source = {
            "repo": document["repo"],
            "ref": document["ref"],
            "commit": document["commit"],
            "path": document["path"],
            "sha256": document["sha256"],
            "pointer": config["pointer"],
        }
        generated = doc.get("x-generated") if isinstance(doc, dict) else None
        problems = []
        if not isinstance(generated, dict):
            problems.append("x-generated is missing")
        else:
            if generated.get("plugin") != plugin:
                problems.append(f"x-generated.plugin must be {plugin!r}")
            if generated.get("source") != source:
                problems.append(
                    "x-generated.source differs from the catalog's config_schema_document and "
                    f"pointer; run {plugin_config_schemas.GENERATOR} --write"
                )
            if generated.get("config_required_when_enabled") != config.get(
                "config_required_when_enabled", False
            ) or generated.get("scope_constraint") != config.get("scope_constraint"):
                problems.append("x-generated config_required_when_enabled/scope_constraint differ from the catalog")
        expected_id = f"{plugin_config_schemas.ID_BASE}/edge-{document['ref']}/{name}"
        if doc.get("$id") != expected_id:
            problems.append(f"$id must be {expected_id}")
        if doc.get("$schema") != plugin_config_schemas.SCHEMA_DIALECT:
            problems.append(f"$schema must be {plugin_config_schemas.SCHEMA_DIALECT}")
        try:
            Draft202012Validator.check_schema(doc)
        except Exception as exc:  # jsonschema.SchemaError and friends
            problems.append(f"not a valid JSON Schema 2020-12 document: {exc}")
        for problem in problems:
            report.fail(path, problem)
        if not problems:
            report.ok()


def check_resource_schema_files(root: Path, vocabularies: dict[str, dict], report: Report) -> None:
    """resource-schemas/ holds exactly RESOURCE_ROOTS, each a valid 2020-12
    document with the generator's `$id` and the catalog's pinned source (step 9)."""
    catalog = vocabularies.get("plugin-catalog")
    gen = plugin_config_schemas
    if not catalog:
        report.fail(gen.RESOURCE_DIR, "plugin-catalog is missing, so the resource schemas cannot be checked")
        return
    document = catalog["config_schema_document"]
    directory = root / gen.RESOURCE_DIR
    present = (
        {path.name for path in directory.iterdir() if path.name != "README.md"}
        if directory.is_dir()
        else set()
    )
    wanted = {f"{name}.schema.json" for name in gen.RESOURCE_ROOTS}
    for name in sorted(wanted - present):
        report.fail(f"{gen.RESOURCE_DIR}/{name}", f"missing; run {gen.GENERATOR} --write")
    for name in sorted(present - wanted):
        report.fail(f"{gen.RESOURCE_DIR}/{name}", "not a published resource schema; remove it")
    for name in sorted(wanted & present):
        resource = name.removesuffix(".schema.json")
        path = directory / name
        doc = load_json(path, report)
        if not isinstance(doc, dict):
            report.fail(path, "a generated schema is a JSON object")
            continue
        source = {
            "repo": document["repo"],
            "ref": document["ref"],
            "commit": document["commit"],
            "path": document["path"],
            "sha256": document["sha256"],
            "pointer": gen.COMPONENT_PREFIX + resource,
        }
        problems = []
        generated = doc.get("x-generated")
        if not isinstance(generated, dict) or generated.get("resource") != resource:
            problems.append(f"x-generated.resource must be {resource!r}")
        elif generated.get("source") != source:
            problems.append(f"x-generated.source differs from the catalog's config_schema_document; run {gen.GENERATOR} --write")
        expected_id = f"{gen.RESOURCE_ID_BASE}/edge-{document['ref']}/{name}"
        if doc.get("$id") != expected_id:
            problems.append(f"$id must be {expected_id}")
        if doc.get("$schema") != gen.SCHEMA_DIALECT:
            problems.append(f"$schema must be {gen.SCHEMA_DIALECT}")
        try:
            Draft202012Validator.check_schema(doc)
        except Exception as exc:  # jsonschema.SchemaError and friends
            problems.append(f"not a valid JSON Schema 2020-12 document: {exc}")
        for problem in problems:
            report.fail(path, problem)
        if not problems:
            report.ok()


def check_plugin_config_schema_generation(
    root: Path, label: str, data: bytes, vocabularies: dict[str, dict], report: Report, parsed=None
) -> None:
    """Every generated file equals the generator output for the pinned openapi.yaml (step 9).

    `parsed` is check_yaml_reader's result for the same `data`, or None to parse it here."""
    catalog = vocabularies.get("plugin-catalog")
    if not catalog:
        return
    try:
        files = plugin_config_schemas.build(catalog, data, parsed)
    except ValueError as exc:  # YamlError is a ValueError
        report.fail(label, f"plugin config schema generation failed: {exc}")
        return
    problems = plugin_config_schemas.compare(root, files)
    for problem in problems:
        report.fail(problem.split(":", 1)[0], problem.split(":", 1)[1].strip())
    if not problems:
        report.ok()


def yaml_core_12_loader():
    """A PyYAML SafeLoader that resolves plain scalars with the YAML 1.2 core
    schema (the schema ci/plugin_config_schemas.py implements), not YAML 1.1:
    no yes/no booleans, no sexagesimal or timestamp scalars, no merge keys,
    and 1.2 integers and floats."""
    import yaml  # hash-pinned in ci/requirements.txt

    class Core12Loader(yaml.SafeLoader):
        pass

    Core12Loader.yaml_implicit_resolvers = {}
    resolvers = [
        ("tag:yaml.org,2002:bool", r"^(?:true|True|TRUE|false|False|FALSE)$", "tTfF"),
        ("tag:yaml.org,2002:null", r"^(?:~|null|Null|NULL|)$", ["~", "n", "N", ""]),
        ("tag:yaml.org,2002:int", r"^(?:[-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+)$", "-+0123456789"),
        (
            "tag:yaml.org,2002:float",
            r"^(?:[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$",
            "-+.0123456789",
        ),
    ]
    for tag, pattern, first in resolvers:
        Core12Loader.add_implicit_resolver(tag, re.compile(pattern), list(first))

    def construct_int(loader, node):
        value = loader.construct_scalar(node)
        if value.startswith("0o"):
            return int(value[2:], 8)
        if value.startswith("0x"):
            return int(value[2:], 16)
        return int(value)

    def construct_float(loader, node):
        value = loader.construct_scalar(node)
        bare = value.lstrip("+-").lower()
        if bare in (".inf", ".nan"):
            return float(value.replace(".", "", 1))
        return float(value)

    def construct_bool(loader, node):
        return loader.construct_scalar(node).lower() == "true"

    Core12Loader.add_constructor("tag:yaml.org,2002:int", construct_int)
    Core12Loader.add_constructor("tag:yaml.org,2002:float", construct_float)
    Core12Loader.add_constructor("tag:yaml.org,2002:bool", construct_bool)
    return yaml, Core12Loader


def yaml_difference(left, right, path: str = "") -> str | None:
    """The first difference between two parsed documents, types included."""
    if type(left) is not type(right):
        return f"{path or '/'}: {type(left).__name__} {left!r:.80} vs {type(right).__name__} {right!r:.80}"
    if isinstance(left, dict):
        if list(left) != list(right):
            return f"{path or '/'}: keys {sorted(set(left) ^ set(right))[:5] or 'order'}"
        for key in left:
            found = yaml_difference(left[key], right[key], f"{path}/{key}")
            if found:
                return found
        return None
    if isinstance(left, list):
        if len(left) != len(right):
            return f"{path or '/'}: {len(left)} vs {len(right)} items"
        for index, (a, b) in enumerate(zip(left, right)):
            found = yaml_difference(a, b, f"{path}/{index}")
            if found:
                return found
        return None
    if left != right and not (isinstance(left, float) and left != left and right != right):
        return f"{path or '/'}: {left!r:.80} vs {right!r:.80}"
    return None


def check_yaml_reader(label: str, data: bytes, report: Report):
    """ci/plugin_config_schemas.py's YAML reader parses the pinned openapi.yaml
    exactly as an independent YAML 1.2 core-schema parser does (step 9).

    Returns that reader's document, so generation from the same `data` need
    not parse it again, or None when the reader refuses it."""
    text = data.decode("utf-8")
    try:
        ours = plugin_config_schemas.load_yaml(text)
    except ValueError as exc:
        report.fail(label, f"the generator's YAML reader refuses the pinned file: {exc}")
        return None
    yaml, loader = yaml_core_12_loader()
    try:
        theirs = yaml.load(text, Loader=loader)  # noqa: S506 (SafeLoader subclass)
    except yaml.YAMLError as exc:
        report.fail(label, f"PyYAML cannot parse the pinned file: {exc}")
        return ours
    difference = yaml_difference(ours, theirs)
    if difference:
        report.fail(label, f"the generator's YAML reader and PyYAML (YAML 1.2 core) disagree at {difference}")
    else:
        report.ok()
    return ours


def subschema(schema, *path: str) -> dict:
    """The object at `path` in a schema, or {} where the path leads to nothing or to
    something else (a schema can be a boolean, so any step can miss)."""
    for key in path:
        schema = schema.get(key) if isinstance(schema, dict) else None
    return schema if isinstance(schema, dict) else {}


def check_copied_values(schemas, vocabularies: dict[str, dict], report: Report) -> None:
    """Values a schema copies from a vocabulary must match it exactly.

    Only the diagnostic-ref major that mirrors the current Edge release (see
    mirroring_major) is compared with gateway-errors and gateway-headers.
    """
    major = mirroring_major(schemas.get("diagnostic-ref", {}))
    ref_schema = schemas["diagnostic-ref"][major] if major is not None else None
    errors = vocabularies.get("gateway-errors")
    headers = vocabularies.get("gateway-headers")
    where = f"schemas/diagnostic-ref/v{major if major is not None else 1}.schema.json"
    if not (ref_schema and errors and headers):
        report.fail(
            where,
            "an implemented diagnostic-ref major, gateway-errors or gateway-headers is missing",
        )
        return
    tokens = [t["token"] for t in errors["x_gateway_error_tokens"]]
    enum = subschema(ref_schema, "properties", "gateway_error").get("enum", [])
    if None not in enum:
        report.fail(where, "gateway_error enum must allow null")
    # Sorted by repr: a wrong enum can mix types that do not compare.
    if sorted((e for e in enum if e is not None), key=repr) != sorted(tokens, key=repr):
        report.fail(where, f"gateway_error enum {enum} != gateway-errors tokens {tokens}")
    # detail.rejection_phase carries token_for_rejection_phase(phase): the
    # token of every vocabulary entry that a rejection phase selects.
    phase = subschema(ref_schema, "$defs", "Detail", "properties", "rejection_phase")
    phase_enum = phase.get("enum", [])
    phase_tokens = [t["token"] for t in errors["x_gateway_error_tokens"] if t["rejection_phases"]]
    if None not in phase_enum:
        report.fail(where, "detail.rejection_phase enum must allow null")
    if sorted((e for e in phase_enum if e is not None), key=repr) != sorted(phase_tokens, key=repr):
        report.fail(
            where,
            f"detail.rejection_phase enum {phase_enum} != gateway-errors tokens "
            f"with rejection_phases {phase_tokens}",
        )
    by_name = {h["name"].lower(): h for h in headers["headers"]}
    pairs = [
        ("ref", "x-ferrum-diagnostic-ref"),
        ("replica_id", "x-ferrum-diagnostic-owner-replica"),
    ]
    for prop, header in pairs:
        expected = by_name.get(header, {}).get("values", {}).get("pattern")
        if expected is None:
            report.fail("vocabularies/gateway-headers.json", f"{header} has no values.pattern")
        elif subschema(ref_schema, "properties", prop).get("pattern") != expected:
            report.fail(where, f"{prop} pattern != {header} pattern {expected!r}")
    report.ok()


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _yaml_block(lines: list[str], indent: int, key: str) -> list[str] | None:
    """Lines nested under the first `key:` line at exactly `indent`, or None."""
    for index, line in enumerate(lines):
        if line == " " * indent + key + ":":
            end = index + 1
            while end < len(lines) and (not lines[end].strip() or _indent(lines[end]) > indent):
                end += 1
            return lines[index + 1 : end]
    return None


def _yaml_scalar(lines: list[str] | None, indent: int, key: str) -> str | None:
    """The value of the first `key: value` line at exactly `indent`, or None."""
    prefix = " " * indent + key + ": "
    for line in lines or ():
        if line.startswith(prefix):
            return line[len(prefix) :].strip()
    return None


_YAML_KEY_RE = re.compile(r"[A-Za-z0-9_]+")
# A mapping key written in quotes (`"required": [config]`): the reader matches
# bare keys only, so a quoted one would read as absent. It is refused instead.
_QUOTED_YAML_KEY_RE = re.compile(r"""^\s*(?:-\s+)?(?:"[^"]*"|'[^']*')\s*:""")


def _yaml_key_list(lines: list[str], indent: int, key: str) -> tuple[list[str], str | None]:
    """The YAML list of keys under the first `key` at exactly `indent`.

    Returns (keys, error). An absent `key` is an empty list. A flow list
    (`[a, "b", 'c']`) or a block list (`- a` lines, nested or at the same
    indent) is read; any other spelling is an error, never an empty list, so
    a requirement is not lost to a spelling this reader does not know.
    """
    prefix = " " * indent + key + ":"
    for index, line in enumerate(lines):
        if line != prefix and not line.startswith(prefix + " "):
            continue
        value = line[len(prefix) :].strip()
        if value:
            if not (value.startswith("[") and value.endswith("]")):
                return [], f"{key}: {value} is not a list"
            raw = [item.strip() for item in value[1:-1].split(",")]
            if raw == [""]:
                raw = []
        else:
            raw = []
            for follow in lines[index + 1 :]:
                stripped = follow.strip()
                if not stripped:
                    continue
                depth = _indent(follow)
                if depth < indent or (depth == indent and not stripped.startswith("- ")):
                    break
                if not stripped.startswith("- "):
                    return [], f"{key}: unsupported block list line {stripped!r}"
                raw.append(stripped[2:].strip())
            if not raw:
                return [], f"{key}: empty or unsupported list"
        keys = []
        for item in raw:
            if len(item) >= 2 and item[0] == item[-1] and item[0] in "'\"":
                item = item[1:-1]
            if not _YAML_KEY_RE.fullmatch(item):
                return [], f"{key}: unsupported list item {item!r}"
            keys.append(item)
        return keys, None
    return [], None


def components_schemas_spans(text: str) -> dict[str, tuple[int, int]]:
    """Each entry of `components.schemas` to where it starts and ends in `text`.

    The boundaries come from a YAML parser, so neither a `schemas` key of
    another node nor an entry with an unusual name can move them. Raises
    ValueError when `text` is not YAML."""
    import yaml  # hash-pinned in ci/requirements.txt

    try:
        node = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as exc:
        raise ValueError(f"PyYAML cannot parse the file: {exc}") from exc
    for name in ("components", "schemas"):
        entries = node.value if isinstance(node, yaml.MappingNode) else []
        node = next((value for key, value in entries if key.value == name), None)
    if not isinstance(node, yaml.MappingNode):
        return {}
    names = [key.value for key, _ in node.value]
    if not all(isinstance(name, str) for name in names):
        raise ValueError("components.schemas has a key that is not a plain name")
    starts = [key.start_mark.index for key, _ in node.value]
    return dict(zip(names, zip(starts, [*starts[1:], node.end_mark.index])))


def plugin_config_rules(
    text: str, report: Report, label: str, spans: dict[str, tuple[int, int]] | None = None
) -> dict[str, dict]:
    """What Edge's PluginConfigBase if/then items say about each plugin_name.

    Each `- if:` list item is read on its own, so nothing one item says leaks
    into the next. An item whose `if` names a `plugin_name` const contributes:
    `ref`, the component its `then` gives `config`; `config_required`, whether
    its `then` requires `config`; and `scope`, the const its `then` gives
    `scope`. `config` constraints apply only while the config is enabled, so
    `ref` and `config_required` count only inside the `then` of the item whose
    `if` is exactly `properties: {enabled: {not: {const: false}}}`, and an
    ungated item may only constrain `scope`. Any other `if` that tests
    `enabled`, an `else` or other key beside `then`, a quoted mapping key, and
    any `required` spelling the reader does not know, fail.

    `spans` is components_schemas_spans(text), or None to read it here.
    """
    if spans is None:
        spans = components_schemas_spans(text)
    if "PluginConfigBase" not in spans:
        report.fail(label, "no components.schemas.PluginConfigBase")
        return {}
    first, last = spans["PluginConfigBase"]
    start = text.count("\n", 0, first)
    head, *lines = text[first:last].split("\n")
    if head.rstrip() != "PluginConfigBase:":
        # Written another way, what follows may be laid out in a way this does not read.
        report.fail(f"{label}:{start + 1}", f"expected `PluginConfigBase:`, found {head!r}")
        return {}
    for index, line in enumerate(lines):
        if _QUOTED_YAML_KEY_RE.match(line):
            report.fail(
                label,
                f"PluginConfigBase line {start + 2 + index}: quoted YAML key "
                f"{line.strip()!r} is not supported",
            )

    items = []  # (first body line, end, indent of the "- if:" line)
    for index, line in enumerate(lines):
        if line.strip() == "- if:":
            depth = _indent(line)
            stop = index + 1
            while stop < len(lines) and (not lines[stop].strip() or _indent(lines[stop]) > depth):
                stop += 1
            items.append((index + 1, stop, depth))

    gates = []
    parsed = []
    for first, stop, depth in items:
        body = lines[first:stop]
        then_at = next(
            (i for i, line in enumerate(body) if line == " " * (depth + 2) + "then:"), None
        )
        if then_at is None:
            report.fail(label, f"PluginConfigBase line {start + 1 + first}: if without then")
            continue
        # `then:` is the item's only key beside `if`: an `else:` (or any other
        # sibling) would put constraints in a branch the reader cannot place,
        # so it is refused. The `then` subtree is then the rest of the item.
        siblings = [
            line.strip()
            for i, line in enumerate(body)
            if i != then_at and line.strip() and _indent(line) <= depth + 3
        ]
        if siblings:
            report.fail(
                label,
                f"PluginConfigBase line {start + 1 + first}: unsupported key "
                f"{siblings[0]!r} beside then",
            )
            continue
        condition = _yaml_block(body[:then_at], depth + 4, "properties") or []
        consequence = body[then_at + 1 :]
        if _yaml_block(condition, depth + 6, "enabled") is not None:
            gate = [
                " " * (depth + 4) + "properties:",
                " " * (depth + 6) + "enabled:",
                " " * (depth + 8) + "not:",
                " " * (depth + 10) + "const: false",
            ]
            if [line for line in body[:then_at] if line.strip()] != gate:
                report.fail(
                    label,
                    f"PluginConfigBase line {start + 1 + first}: unsupported enabled "
                    f"predicate; only `enabled: {{not: {{const: false}}}}` is understood",
                )
                continue
            gates.append((first + then_at + 1, stop))
            continue
        name = _yaml_scalar(_yaml_block(condition, depth + 6, "plugin_name"), depth + 8, "const")
        if name is None:
            continue
        if not _PLUGIN_NAME_CONST_RE.fullmatch(f"const: {name}"):
            report.fail(label, f"PluginConfigBase plugin_name const {name!r} is not a plugin name")
            continue
        required_keys, error = _yaml_key_list(consequence, depth + 4, "required")
        if error:
            report.fail(label, f"{name}: unsupported then {error}")
            continue
        props = _yaml_block(consequence, depth + 4, "properties")
        ref_line = _yaml_scalar(_yaml_block(props or [], depth + 6, "config"), depth + 8, "$ref")
        ref = _COMPONENT_REF_RE.fullmatch(f"$ref: {ref_line}") if ref_line else None
        if ref_line and not ref:
            report.fail(label, f"{name}: config $ref {ref_line} is not a component reference")
        scope = _yaml_scalar(_yaml_block(props or [], depth + 6, "scope"), depth + 8, "const")
        parsed.append(
            (first, name, ref.group(1) if ref else None, "config" in required_keys, scope)
        )

    rules: dict[str, dict] = {}
    for first, name, ref, config_required, scope in parsed:
        rule = rules.setdefault(name, {"ref": None, "config_required": False, "scope": None})
        gated = any(gate_first <= first < gate_stop for gate_first, gate_stop in gates)
        if not gated and (ref or config_required):
            report.fail(label, f"{name}: a config constraint outside the enabled gate")
        if ref:
            if rule["ref"] not in (None, ref):
                report.fail(label, f"{name} references both {rule['ref']} and {ref}")
            else:
                rule["ref"] = ref
        rule["config_required"] = rule["config_required"] or (gated and config_required)
        if scope:
            if rule["scope"] not in (None, scope):
                report.fail(label, f"{name} constrains scope to both {rule['scope']} and {scope}")
            else:
                rule["scope"] = scope
    if not rules:
        report.fail(label, "PluginConfigBase has no plugin_name if/then blocks")
    return rules


class DownloadError(OSError):
    """A download refused for its size or a redirect."""


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    # The URL names an immutable commit; a redirect means the response is not
    # the pinned file, and following it would leave the allowlisted host.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise DownloadError(f"refusing HTTP {code} redirect to {newurl}")


def download_capped(url: str, limit: int, timeout: float = 60) -> bytes:
    """Download `url` into memory, refusing redirects and more than `limit` bytes.

    A declared Content-Length over the limit is refused before the body is
    read. Without one, the body is read in chunks and abandoned as soon as it
    passes the limit, so at most `limit` plus one chunk is read. Memory is
    O(limit): the buffer, plus one immutable copy while it is returned.
    """
    opener = urllib.request.build_opener(_RefuseRedirect)
    with opener.open(url, timeout=timeout) as response:
        declared = (response.headers.get("Content-Length") or "").strip()
        if declared.isdigit() and int(declared) > limit:
            raise DownloadError(f"response declares {declared} bytes; the limit is {limit}")
        data = bytearray()
        while chunk := response.read(DOWNLOAD_CHUNK_BYTES):
            data += chunk
            if len(data) > limit:
                raise DownloadError(f"response exceeds the {limit} byte limit")
        return bytes(data)


def read_capped(path: Path, limit: int) -> bytes:
    """Read a local file, refusing more than `limit` bytes."""
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise DownloadError(f"{path} exceeds the {limit} byte limit")
    return data


def fetch_openapi(vocabularies: dict[str, dict], report: Report) -> bytes | None:
    catalog = vocabularies.get("plugin-catalog")
    if not catalog:
        report.fail("vocabularies/plugin-catalog.json", "missing or invalid; cannot fetch openapi")
        return None
    doc = catalog["config_schema_document"]
    repo, commit, path = doc["repo"], doc["commit"], doc["path"]
    if not (
        _FETCH_REPO_RE.fullmatch(repo)
        and _FETCH_COMMIT_RE.fullmatch(commit)
        and _FETCH_PATH_RE.fullmatch(path)
        and ".." not in path
    ):
        report.fail("vocabularies/plugin-catalog.json", "config_schema_document is not fetchable")
        return None
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"
    print(f"  fetching {url}")
    try:
        return download_capped(url, MAX_OPENAPI_BYTES)
    except OSError as exc:
        report.fail(url, f"download failed: {exc}")
        return None


def check_openapi(
    openapi: str, data: bytes, vocabularies: dict[str, dict], report: Report
) -> None:
    catalog = vocabularies.get("plugin-catalog")
    if not catalog:
        report.fail(openapi, "no plugin catalog to check against")
        return
    expected = catalog["config_schema_document"]["sha256"]
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        report.fail(openapi, f"sha256 {actual} does not match the catalog's {expected}")
        return
    text = data.decode("utf-8")
    try:
        components = components_schemas_spans(text)
    except ValueError as exc:
        report.fail(openapi, str(exc))
        return
    if not components:
        report.fail(openapi, "no components.schemas section")
        return
    rules = plugin_config_rules(text, report, openapi, components)
    names = set()
    for plugin in catalog["plugins"]:
        name = plugin["name"]
        names.add(name)
        config_schema = plugin["config_schema"]
        target = config_schema["pointer"]
        component = target.removeprefix("#/components/schemas/")
        if component not in components:
            report.fail(openapi, f"{name}: {target} does not resolve")
        rule = rules.get(name, {"ref": None, "config_required": False, "scope": None})
        if rule["ref"] != component:
            report.fail(
                openapi,
                f"{name}: PluginConfigBase references {rule['ref']!r}, catalog has {component!r}",
            )
        required = config_schema["config_required_when_enabled"]
        if rule["config_required"] != required:
            report.fail(
                openapi,
                f"{name}: PluginConfigBase config_required_when_enabled is "
                f"{rule['config_required']}, catalog has {required}",
            )
        scope = config_schema.get("scope_constraint")
        if rule["scope"] != scope:
            report.fail(
                openapi,
                f"{name}: PluginConfigBase scope_constraint is {rule['scope']!r}, "
                f"catalog has {scope!r}",
            )
    for name in sorted(set(rules) - names):
        report.fail(openapi, f"PluginConfigBase names {name!r}, which the catalog lacks")
    report.ok()


# The released tags the stability promise covers (docs/versioning.md).
# Same form as the release workflow's tag check (.github/workflows/release.yml).
COMPAT_TAG = re.compile(
    r"contracts-edge-1\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-r([2-9]|[1-9][0-9]+))?"
)
# Reviewed in-place constraint changes of released majors (check_released):
# {tag: {"schemas/<name>/v<N>.schema.json": {"sha256": ..., "reason": ...}}}.
COMPAT_ACKNOWLEDGEMENTS = "ci/compat-acknowledgements.json"
# Schema keywords whose value is a map of subschemas, one subschema, or a list
# of subschemas. Every other keyword's value is compared as written.
_SCHEMA_MAP_KEYWORDS = frozenset(
    {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}
)
_SCHEMA_KEYWORDS = frozenset(
    {
        "items",
        "additionalItems",
        "additionalProperties",
        "contains",
        "propertyNames",
        "not",
        "if",
        "then",
        "else",
        "unevaluatedItems",
        "unevaluatedProperties",
        "contentSchema",
    }
)
_SCHEMA_LIST_KEYWORDS = frozenset({"allOf", "anyOf", "oneOf", "prefixItems"})
_ANNOTATION_KEYWORDS = frozenset({"title", "description", "$comment"})
_RELEASED_SCHEMA = re.compile(r"schemas/([a-z][a-z0-9-]*)/v([1-9][0-9]*)\.schema\.json")
_RELEASED_FIXTURE = re.compile(
    r"fixtures/([a-z][a-z0-9-]*)/(?:v([1-9][0-9]*)/)?valid/[^/]+\.json"
)
_RELEASED_VOCABULARY = re.compile(r"vocabularies/([a-z][a-z0-9-]*)\.json")


def run_git(root: Path, *args: str, **kwargs) -> subprocess.CompletedProcess:
    """git in the repository that holds `root`, whatever the caller's environment.

    GIT_* variables can name another repository or change what this one holds
    (GIT_DIR, GIT_SHALLOW_FILE); git sets some for the hooks it runs."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, env=env, **kwargs)


def git(root: Path, *args: str) -> bytes:
    return run_git(root, *args, check=True).stdout


def require_git_root(root: Path) -> None:
    """Raise ValueError unless `root` is the top directory of a Git worktree.

    git also answers from a directory inside a worktree, but then lists only
    the released files below it: a contract tree copied into another checkout
    would be compared with nothing and pass."""
    top = os.fsdecode(git(root, "rev-parse", "--show-toplevel").removesuffix(b"\n"))
    if not os.path.samefile(top, root):
        raise ValueError(f"{root} is not the top directory of a Git worktree")


def git_blobs(root: Path, wanted: list[tuple[str, str]]) -> dict[str, bytes]:
    """{path: contents} for `wanted` (path, blob ID) pairs, in one git process.

    Every blob must be answered in full and in order. A missing object, an
    object that is not a blob, or a short or overlong stream raises
    ValueError; a git failure raises CalledProcessError."""
    output = run_git(
        root,
        "cat-file",
        "--batch",
        input="".join(f"{oid}\n" for _, oid in wanted).encode("ascii"),
        check=True,
    ).stdout
    blobs = {}
    at = 0
    for path, oid in wanted:
        end = output.find(b"\n", at)
        if end < 0:
            raise ValueError(f"{path}: git cat-file ended before object {oid}")
        header = output[at:end].decode("ascii", "replace")
        match = re.fullmatch(r"([0-9a-f]+) blob ([0-9]+)", header)
        if not match or match.group(1) != oid:
            raise ValueError(f"{path}: expected blob {oid}, git cat-file answered {header!r}")
        start = end + 1
        at = start + int(match.group(2))
        if output[at : at + 1] != b"\n":
            raise ValueError(f"{path}: git cat-file truncated blob {oid}")
        blobs[path] = output[start:at]
        at += 1
    if at != len(output):
        raise ValueError("git cat-file answered more than the requested objects")
    return blobs


def constraints(schema, root: bool = True):
    """A schema without what the stability promise leaves free to change:
    the `title`, `description` and `$comment` annotations of every
    subschema, and the root `x-contract`. Keywords are recognised by
    position, so a property named `description` is still compared."""
    if not isinstance(schema, dict):
        return schema
    out = {}
    for key, value in schema.items():
        if key in _ANNOTATION_KEYWORDS or (root and key == "x-contract"):
            continue
        if key in _SCHEMA_MAP_KEYWORDS and isinstance(value, dict):
            out[key] = {name: constraints(sub, False) for name, sub in value.items()}
        elif key in _SCHEMA_KEYWORDS and not isinstance(value, list):
            out[key] = constraints(value, False)
        elif (key in _SCHEMA_LIST_KEYWORDS or key in _SCHEMA_KEYWORDS) and isinstance(
            value, list
        ):
            out[key] = [constraints(sub, False) for sub in value]
        else:
            out[key] = value
    return out


def constraint_digest(schema) -> str:
    text = json.dumps(constraints(schema), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def latest_released_tag(root: Path) -> str | None:
    """The newest annotated contracts-edge-1.* tag whose commit is an ancestor
    of HEAD and not HEAD itself: a PR compares with the last release it builds
    on, a release run compares the tagged tree with the release before it, and
    a re-run of an older release never compares with a newer one. Releases are
    annotated tags whose tree holds their release record docs/releases/<tag>.md
    (release.yml refuses anything else), so a lightweight tag or a stray tag
    without a record is never a baseline. The signature is not checked here."""
    require_git_root(root)
    head = git(root, "rev-parse", "HEAD").decode().strip()
    best = None
    for tag in git(root, "tag", "--list", "contracts-edge-1.*").decode().split():
        match = COMPAT_TAG.fullmatch(tag)
        if not match:
            continue
        if git(root, "cat-file", "-t", f"refs/tags/{tag}").decode().strip() != "tag":
            continue
        # ls-tree: a failed lookup by path looks the same as a missing file.
        record = git(root, "ls-tree", f"refs/tags/{tag}", f"docs/releases/{tag}.md").split()
        if not record:
            continue
        # "<mode> <type> <object ID>\t<path>". Read in full: -e accepts a damaged object.
        git(root, "cat-file", "blob", record[2].decode())
        commit = git(root, "rev-parse", f"refs/tags/{tag}^{{commit}}").decode().strip()
        if commit == head:
            continue
        ancestor = run_git(root, "merge-base", "--is-ancestor", commit, head)
        if ancestor.returncode == 1:
            continue
        if ancestor.returncode != 0:
            raise subprocess.CalledProcessError(
                ancestor.returncode, ancestor.args, ancestor.stdout, ancestor.stderr
            )
        key = (int(match.group(1)), int(match.group(2)), int(match.group(3) or 1))
        if best is None or key > best[0]:
            best = (key, tag)
    return best[1] if best else None


def load_compat_acknowledgements(root: Path, tag: str, report: Report) -> dict[str, dict]:
    """The acknowledgement entries recorded for `tag` (entries for other tags
    are kept as history and only checked for shape)."""
    path = root / COMPAT_ACKNOWLEDGEMENTS
    failures = len(report.errors)
    data = load_json(path, report) if path.is_file() else {}
    if not isinstance(data, dict):
        if len(report.errors) == failures:
            report.fail(path, "a JSON object of tag -> schema path -> {sha256, reason}")
        return {}
    for released, entries in data.items():
        if not COMPAT_TAG.fullmatch(released) or not isinstance(entries, dict):
            report.fail(path, f"{released}: a contracts-edge-1.* tag mapping schema paths")
            continue
        for rel, entry in entries.items():
            if (
                not _RELEASED_SCHEMA.fullmatch(rel)
                or not isinstance(entry, dict)
                or set(entry) != {"sha256", "reason"}
                or not isinstance(entry["sha256"], str)
                or not _SHA256.fullmatch(entry["sha256"])
                or not isinstance(entry["reason"], str)
                or not entry["reason"].strip()
            ):
                report.fail(
                    path,
                    f"{released}: {rel}: needs a schema path, a sha256 and a non-empty reason",
                )
    entries = data.get(tag)
    return entries if isinstance(entries, dict) else {}


_SHA256 = re.compile(r"[0-9a-f]{64}")


def check_released(root: Path, tag: str, schemas, registry, report: Report) -> None:
    """The contracts-edge-1.* stability promise against released `tag`."""
    where = f"--compat-tag {tag}"
    try:
        require_git_root(root)
        # -z: paths verbatim (without it git quotes non-ASCII names).
        listing = git(root, "ls-tree", "-r", "-z", f"refs/tags/{tag}")
        objects = {}
        for entry in listing.decode("utf-8").split("\0"):
            if entry:  # "<mode> <type> <object ID>\t<path>"
                meta, _, rel = entry.partition("\t")
                objects[rel] = meta.split(" ")[2]
        files = list(objects)
        contracts = (_RELEASED_SCHEMA, _RELEASED_FIXTURE, _RELEASED_VOCABULARY)
        blobs = git_blobs(
            root,
            [(rel, objects[rel]) for rel in files if any(p.fullmatch(rel) for p in contracts)],
        )
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        report.fail(where, f"cannot read the tag: {exc}")
        return

    def released(rel: str):
        return json.loads(blobs[rel].decode("utf-8"))

    released_majors: dict[str, dict[int, dict]] = {}
    implemented = []
    for rel in files:
        match = _RELEASED_SCHEMA.fullmatch(rel)
        if not match:
            continue
        name, version = match.group(1), int(match.group(2))
        old = released(rel)
        contract = old.get("x-contract") if isinstance(old, dict) else None
        status = contract.get("status") if isinstance(contract, dict) else None
        if status not in ("implemented", "proposed"):
            report.fail(rel, f"not a contract schema with a known status in {tag}")
            continue
        released_majors.setdefault(name, {})[version] = old
        if status == "implemented":
            implemented.append((rel, name, version, old))
    if not implemented:
        report.fail(where, "the tag holds no implemented major, so there is nothing to compare")
        return
    acknowledged = load_compat_acknowledgements(root, tag, report)
    used = set()
    for rel, name, version, old in implemented:
        new = schemas.get(name, {}).get(version)
        if new is None:
            report.fail(rel, f"major released in {tag} is missing or invalid in the tree")
            continue
        if new.get("$id") != old.get("$id"):
            report.fail(rel, f"$id differs from {tag}")
            continue
        if new["x-contract"].get("status") != "implemented":
            report.fail(rel, f"implemented in {tag}; a released major stays implemented")
            continue
        report.ok()
        # Digests, not ==: Python equality takes true for 1 and false for 0.
        digest = constraint_digest(new)
        if digest == constraint_digest(old):
            continue
        entry = acknowledged.get(rel)
        used.add(rel)
        if not isinstance(entry, dict) or entry.get("sha256") != digest:
            report.fail(
                rel,
                f"constraints differ from {tag}; a released major keeps accepting what it "
                f"accepted (docs/versioning.md rule 2). If the change keeps rule 2 (it "
                f"widens the major, or refuses only what the owner always refused), record "
                f'"{tag}": {{"{rel}": {{"sha256": "{digest}", "reason": ...}}}} '
                f"in {COMPAT_ACKNOWLEDGEMENTS}",
            )
        else:
            report.ok()
    for rel in sorted(set(acknowledged) - used):
        report.fail(
            root / COMPAT_ACKNOWLEDGEMENTS,
            f"{tag}: {rel} has no constraint change from {tag} to acknowledge",
        )

    for rel in files:
        fixture = _RELEASED_FIXTURE.fullmatch(rel)
        vocabulary = _RELEASED_VOCABULARY.fullmatch(rel)
        if not (fixture or vocabulary):
            continue
        doc = released(rel)
        if vocabulary:
            name = f"vocabulary-{vocabulary.group(1)}"
            version = doc.get("version") if isinstance(doc, dict) else None
        else:
            name = fixture.group(1)
            majors = released_majors.get(name, {})
            # a set with one major at the tag keeps fixtures/<name>/valid/
            version = int(fixture.group(2)) if fixture.group(2) else max(majors, default=None)
        if type(version) is not int or version not in released_majors.get(name, {}):
            report.fail(rel, f"no contract schema of its major in {tag}")
            continue
        if released_majors[name][version]["x-contract"]["status"] != "implemented":
            continue
        new = schemas.get(name, {}).get(version)
        if new is None:
            continue  # reported above
        error = first_error(validator(new, registry), doc)
        if error:
            report.fail(
                rel,
                f"valid in {tag} and refused by the tree's {name} v{version}: {error}",
            )
        else:
            report.ok()


def compat_baseline(root: Path, tag: str, report: Report) -> str | None:
    """The released tag that --compat-tag names, or None after a reported problem."""
    if tag == "latest":
        try:
            latest = latest_released_tag(root)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            report.fail("--compat-tag latest", f"cannot list tags: {exc}")
            return None
        if latest is None:
            report.fail(
                "--compat-tag latest",
                "no contracts-edge-1.* tag other than HEAD; fetch the tags "
                "(actions/checkout fetch-depth: 0)",
            )
        return latest
    if not COMPAT_TAG.fullmatch(tag):
        report.fail("--compat-tag", f"{tag!r} is not a contracts-edge-1.* tag")
        return None
    try:
        require_git_root(root)
        git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        report.fail(f"--compat-tag {tag}", f"cannot read the tag: {exc}")
        return None
    return tag


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--openapi", type=Path, help="local copy of the pinned Edge openapi.yaml")
    source.add_argument(
        "--fetch-openapi",
        action="store_true",
        help="download the pinned Edge openapi.yaml from raw.githubusercontent.com",
    )
    parser.add_argument(
        "--compat-tag",
        metavar="TAG",
        help="check the contracts-edge-1.* stability promise against this released tag "
        "(`latest`: the newest contracts-edge-1.* tag not at HEAD; needs the tags fetched)",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    report = Report()

    # Before the contracts: a wrong --root may hold none.
    tag = args.compat_tag
    if tag is not None:
        tag = compat_baseline(root, tag, report)
        if tag is None:
            return finish(report)
    print("schemas")
    schemas = load_schemas(root, report)
    check_formats(schemas, report)
    registry = build_registry(schemas)
    if not check_refs(schemas, registry, report):
        # An unresolvable reference can abort jsonschema mid-validation (a
        # bad array index raises ValueError, a non-schema target
        # AttributeError), so nothing that validates instances runs.
        print("instance checks skipped: a schema reference does not resolve", file=sys.stderr)
        return finish(report)
    print("fixtures")
    fixture_sets_by_name = check_fixtures(root, schemas, registry, report)
    print("cross-contract fixtures")
    check_cross(schemas, registry, fixture_sets_by_name, report)
    print("vocabularies")
    vocabularies = check_vocabularies(root, schemas, registry, report)
    check_vocabulary_consistency(vocabularies, report)
    check_main_branch_delta(vocabularies, report)
    check_copied_values(schemas, vocabularies, report)
    print("plugin config schemas")
    check_plugin_config_schema_files(root, vocabularies, report)
    check_resource_schema_files(root, vocabularies, report)
    print("qualification cases")
    check_qualifications(root, schemas, registry, report)
    if tag is not None:
        print(f"stability promise against {tag}")
        check_released(root, tag, schemas, registry, report)
    if args.openapi or args.fetch_openapi:
        print("plugin config schema pointers")
        if args.openapi:
            label = str(args.openapi)
            try:
                data = read_capped(args.openapi, MAX_OPENAPI_BYTES)
            except OSError as exc:
                report.fail(label, f"read failed: {exc}")
                data = None
        else:
            data, label = fetch_openapi(vocabularies, report), "pinned openapi.yaml"
        if data is not None:
            check_openapi(label, data, vocabularies, report)
            print("generated plugin config schemas")
            parsed = check_yaml_reader(label, data, report)
            check_plugin_config_schema_generation(root, label, data, vocabularies, report, parsed)

    return finish(report)


def finish(report: Report) -> int:
    if report.errors:
        print(f"\n{len(report.errors)} problem(s):", file=sys.stderr)
        for error in report.errors:
            print(f"  {error}", file=sys.stderr)
        return 1
    print(f"\nall {report.checked} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
