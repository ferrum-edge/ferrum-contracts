"""Offline tests for .github/workflows/release.yml.

Validates workflow pinning, least-privilege permissions, fail-closed and
happy-path tag verification, strict fail-closed release-record link pinning,
release notes assembly, and idempotent GitHub Release creation using only the
Python standard library, git, bash, and inert public fixtures. No network
access, key generation, private keys, or SSH agent are used.
"""

from __future__ import annotations

import html
import importlib.util
import ipaddress
import json
import os
import re
import stat
import string
import subprocess
import tempfile
import time
import unicodedata
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE_WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"
VALIDATE_WORKFLOW = ROOT / ".github" / "workflows" / "validate.yml"
SIGNING_FIXTURE = ROOT / "ci" / "testdata" / "release-signing"
WORKFLOW_FIXTURE = ROOT / "ci" / "testdata" / "release-workflow"
WORKFLOW_FIXTURE_TAG = "contracts-edge-0.0.1"
WORKFLOW_FIXTURE_TREE = "44db5c5d79f3920815c545484865d3bb7a8ca890"
WORKFLOW_FIXTURE_COMMIT = "d78067cf7e60611a51f93c66b5fcd85c0d04532c"
WORKFLOW_FIXTURE_TAG_OBJECT = "1a0cde7f88d5166e9cea674c4e7e38acb60103fe"
WORKFLOW_FIXTURE_SIG_LINE = (
    'Good "git" signature for fixture@example.invalid with ED25519 key '
    "SHA256:7ovn8OQSR+xtNx+cgIaWriACKPFtIzuZck6vsgyUxSg"
)
_SHA_PIN_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")
_HEREDOC_RE = re.compile(
    r"python3 -I - <<'PY'\n(.*?)\nPY",
    re.DOTALL,
)


def _load_yaml_module():
    spec = importlib.util.spec_from_file_location(
        "plugin_config_schemas", ROOT / "ci" / "plugin_config_schemas.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_YAML = _load_yaml_module()


def _load_workflow(path: Path) -> dict:
    data = _YAML.load_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise AssertionError(f"Expected mapping in {path}")
    return data


def _find_step(job: dict, name: str) -> dict:
    for step in job["steps"]:
        if step.get("name") == name:
            return step
    raise AssertionError(f"Step {name!r} not found")


def _populate_signed_fixture_repo(
    repo: Path, env: dict[str, str]
) -> tuple[str, str]:
    """Reconstruct the inert signed contracts-edge-0.0.1 fixture repo."""

    def git(*args: str, data: bytes | None = None) -> str:
        res = subprocess.run(
            ["git", *args],
            cwd=repo,
            env=env,
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        return res.stdout.decode().strip()

    git("init", "-q", "--object-format=sha1", "-b", "main")
    (repo / "docs" / "releases").mkdir(parents=True)
    (repo / "docs" / "allowed_signers").write_bytes(
        (WORKFLOW_FIXTURE / "allowed_signers").read_bytes()
    )
    (repo / "docs" / "revoked_signers").write_bytes(
        (WORKFLOW_FIXTURE / "revoked_signers").read_bytes()
    )
    (repo / "docs" / "releases" / f"{WORKFLOW_FIXTURE_TAG}.md").write_bytes(
        (WORKFLOW_FIXTURE / "release_record.md").read_bytes()
    )
    git("add", ".")
    tree_sha = git("write-tree")
    if tree_sha != WORKFLOW_FIXTURE_TREE:
        raise AssertionError(
            f"Fixture tree mismatch: {tree_sha} != {WORKFLOW_FIXTURE_TREE}"
        )
    commit_sha = git(
        "hash-object", "-w", "-t", "commit", "--stdin",
        data=(WORKFLOW_FIXTURE / "commit.txt").read_bytes(),
    )
    if commit_sha != WORKFLOW_FIXTURE_COMMIT:
        raise AssertionError(
            f"Fixture commit mismatch: {commit_sha} != {WORKFLOW_FIXTURE_COMMIT}"
        )
    tag_sha = git(
        "hash-object", "-w", "-t", "tag", "--stdin",
        data=(WORKFLOW_FIXTURE / "tag.txt").read_bytes(),
    )
    if tag_sha != WORKFLOW_FIXTURE_TAG_OBJECT:
        raise AssertionError(
            f"Fixture tag mismatch: {tag_sha} != {WORKFLOW_FIXTURE_TAG_OBJECT}"
        )
    git("update-ref", "refs/heads/main", commit_sha)
    git("update-ref", "refs/remotes/origin/main", commit_sha)
    git("update-ref", f"refs/tags/{WORKFLOW_FIXTURE_TAG}", tag_sha)
    git("checkout", "-q", "--detach", commit_sha)
    return commit_sha, tag_sha


class ReleaseWorkflowPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.release = _load_workflow(RELEASE_WORKFLOW)
        cls.validate = _load_workflow(VALIDATE_WORKFLOW)

    def test_trigger_concurrency_and_top_level_permissions(self) -> None:
        self.assertEqual(
            self.release["on"],
            {"push": {"tags": ["contracts-edge-*"]}},
        )
        self.assertEqual(self.release["permissions"], {})
        self.assertNotIn("env", self.release)
        self.assertEqual(
            self.release["concurrency"],
            {
                "group": "release-${{ github.ref }}",
                "cancel-in-progress": False,
            },
        )

    def test_job_permissions_dependencies_and_runner_pin(self) -> None:
        jobs = self.release["jobs"]
        self.assertEqual(list(jobs.keys()), ["verify-and-validate", "publish-release"])

        validate_runner = self.validate["jobs"]["validate"]["runs-on"]
        verify_job = jobs["verify-and-validate"]
        publish_job = jobs["publish-release"]

        self.assertEqual(verify_job["runs-on"], validate_runner)
        self.assertEqual(verify_job["permissions"], {"contents": "read"})
        self.assertEqual(publish_job["runs-on"], validate_runner)
        self.assertEqual(publish_job["needs"], "verify-and-validate")
        self.assertEqual(
            publish_job["permissions"],
            {"contents": "write", "actions": "read"},
        )
        self.assertEqual(
            publish_job["concurrency"],
            {
                "group": "publish-contracts-release",
                "cancel-in-progress": False,
                "queue": "max",
            },
        )
        self.assertNotIn("env", verify_job)
        self.assertNotIn("env", publish_job)
        self.assertNotIn("if", verify_job)
        self.assertNotIn("if", publish_job)
        for job_name, job in jobs.items():
            for step in job["steps"]:
                with self.subTest(job=job_name, step=step.get("name") or step.get("uses")):
                    self.assertNotIn("if", step)
                    self.assertNotIn("continue-on-error", step)

    def test_actions_are_sha_pinned_and_match_validate_workflow(self) -> None:
        validate_pins: dict[str, str] = {}
        for job in self.validate["jobs"].values():
            for step in job["steps"]:
                uses = step.get("uses")
                if uses:
                    repo = uses.split("@", 1)[0]
                    validate_pins[repo] = uses

        seen_checkouts = 0
        for job_name, job in self.release["jobs"].items():
            for step in job["steps"]:
                uses = step.get("uses")
                if not uses:
                    continue
                with self.subTest(job=job_name, uses=uses):
                    self.assertRegex(uses, _SHA_PIN_RE)
                    repo = uses.split("@", 1)[0]
                    self.assertIn(repo, validate_pins)
                    self.assertEqual(uses, validate_pins[repo])
                    if repo == "actions/checkout":
                        seen_checkouts += 1
                        with_cfg = step.get("with", {})
                        self.assertEqual(with_cfg.get("fetch-depth"), 0)
                        self.assertIs(with_cfg.get("persist-credentials"), False)
        self.assertEqual(seen_checkouts, 2)

    def test_no_expression_injection_and_scoped_token(self) -> None:
        gh_token_steps: list[tuple[str, str | None, object]] = []
        for job_name, job in self.release["jobs"].items():
            for step in job["steps"]:
                run_script = step.get("run")
                if run_script:
                    with self.subTest(job=job_name, step=step.get("name")):
                        self.assertNotIn("${{", run_script)
                env = step.get("env", {})
                if "GH_TOKEN" in env:
                    gh_token_steps.append((job_name, step.get("name"), env["GH_TOKEN"]))
        self.assertEqual(
            gh_token_steps,
            [("publish-release", "Create GitHub Release", "${{ github.token }}")],
        )

    def test_validation_and_publish_commands(self) -> None:
        verify_job = self.release["jobs"]["verify-and-validate"]
        verify_tag_step = _find_step(
            verify_job,
            "Verify signed tag, main reachability, and release record",
        )
        self.assertIn("verify-tag", verify_tag_step["run"])

        install_step = _find_step(
            verify_job,
            "Install the hash-pinned validator",
        )
        self.assertIn("--no-deps", install_step["run"])
        self.assertIn("--only-binary=:all:", install_step["run"])
        self.assertIn("--require-hashes", install_step["run"])
        self.assertIn("-r ci/requirements.txt", install_step["run"])

        test_step = _find_step(
            verify_job,
            "Test bounded downloads, release signing, and release workflow",
        )
        self.assertIn("-I -m unittest discover -s ci -p 'test_*.py' -v", test_step["run"])

        vocab_step = _find_step(
            verify_job,
            "Verify tag version matches vocabularies",
        )
        self.assertEqual(vocab_step["env"].get("TAG_NAME"), "${{ github.ref_name }}")

        validate_step = _find_step(verify_job, "Validate")
        self.assertIn("-I ci/validate.py --fetch-openapi --compat-tag latest", validate_step["run"])

    def test_validate_workflow_checks_the_stability_promise(self) -> None:
        job = self.validate["jobs"]["validate"]
        checkout = next(
            step for step in job["steps"] if step.get("uses", "").startswith("actions/checkout@")
        )
        # --compat-tag latest needs the released tags in the checkout.
        self.assertEqual(checkout["with"].get("fetch-depth"), 0)
        self.assertIs(checkout["with"].get("persist-credentials"), False)
        validate_step = _find_step(job, "Validate")
        self.assertIn("-I ci/validate.py --fetch-openapi --compat-tag latest", validate_step["run"])

        publish_verify_step = _find_step(
            self.release["jobs"]["publish-release"],
            "Verify signed tag and assemble release notes",
        )
        self.assertEqual(publish_verify_step.get("id"), "verify")
        self.assertNotIn("if", publish_verify_step)

        create_step = _find_step(
            self.release["jobs"]["publish-release"], "Create GitHub Release"
        )
        self.assertNotIn("if", create_step)
        self.assertIn("gh release create", create_step["run"])
        self.assertIn("--verify-tag", create_step["run"])
        self.assertIn("--notes-file", create_step["run"])
        self.assertEqual(
            create_step["env"],
            {
                "GH_TOKEN": "${{ github.token }}",
                "TAG_NAME": "${{ steps.verify.outputs.tag_name }}",
                "TAG_OBJECT": "${{ steps.verify.outputs.tag_object }}",
                "TAG_COMMIT": "${{ steps.verify.outputs.tag_commit }}",
                "VERIFY_SIG_LINE": "${{ steps.verify.outputs.verify_sig_line }}",
                "RELEASE_NOTES": "${{ steps.verify.outputs.notes_file }}",
            },
        )

    def test_ferrum_policy_does_not_trust_workflow_fixture_key(self) -> None:
        fixture_key = (WORKFLOW_FIXTURE / "signer.pub").read_text(encoding="utf-8").split()[1]
        repo_policy = (ROOT / "docs" / "allowed_signers").read_text(encoding="utf-8")
        self.assertNotIn(fixture_key, repo_policy)


class ReleaseVerificationStepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        release = _load_workflow(RELEASE_WORKFLOW)
        cls.verify_script = _find_step(
            release["jobs"]["verify-and-validate"],
            "Verify signed tag, main reachability, and release record",
        )["run"]
        cls.publish_verify_script = _find_step(
            release["jobs"]["publish-release"],
            "Verify signed tag and assemble release notes",
        )["run"]
        match = _HEREDOC_RE.search(cls.publish_verify_script)
        if match is None:
            raise AssertionError("Expected Markdown link rewriter heredoc")
        cls.rewriter_script = match.group(1)

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.runner_temp = self.root / "runner_temp"
        self.runner_temp.mkdir()
        self.github_output = self.root / "github_output"
        self.github_output.write_text("", encoding="utf-8")

        self.base_env = {
            "PATH": os.defpath + os.pathsep + os.environ.get("PATH", ""),
            "LANG": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Test Author",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test Committer",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "RUNNER_TEMP": str(self.runner_temp),
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_REPOSITORY": "ferrum-edge/ferrum-contracts",
            "GITHUB_RUN_ID": "12345",
            "GITHUB_OUTPUT": str(self.github_output),
        }

        self.main_commit, self.tag_object = _populate_signed_fixture_repo(
            self.repo, self.base_env
        )

    def git(self, *args: str, data: bytes | None = None) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=self.repo,
            env=self.base_env,
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        return result.stdout.decode().strip()

    def run_verify(
        self,
        *,
        tag: str = WORKFLOW_FIXTURE_TAG,
        ref_type: str = "tag",
        ref: str | None = None,
        sha: str | None = None,
        script: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        self.github_output.write_text("", encoding="utf-8")
        env = dict(self.base_env)
        env["GITHUB_REF_TYPE"] = ref_type
        env["GITHUB_REF_NAME"] = tag
        env["GITHUB_REF"] = f"refs/tags/{tag}" if ref is None else ref
        env["GITHUB_SHA"] = self.main_commit if sha is None else sha
        return subprocess.run(
            ["bash", "-c", self.verify_script if script is None else script],
            cwd=self.repo,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def _run_rewriter(
        self,
        content: str | None = None,
        *,
        source_path: Path | None = None,
        cwd: Path | None = None,
        rel_path: str = "docs/releases/contracts-edge-0.0.1.md",
    ) -> subprocess.CompletedProcess[str]:
        if source_path is None:
            assert content is not None
            sample = self.root / "sample.md"
            sample.write_bytes(content.encode("utf-8"))
            source_path = sample
        env = dict(self.base_env)
        env["NOTES_SOURCE"] = str(source_path)
        env["NOTES_REL_PATH"] = rel_path
        env["BASE_URL"] = "https://github.com/ferrum-edge/ferrum-contracts"
        env["TAG_COMMIT"] = WORKFLOW_FIXTURE_COMMIT
        return subprocess.run(
            ["python3", "-I", "-c", self.rewriter_script],
            cwd=self.repo if cwd is None else cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def test_valid_signed_tag_passes_both_steps_and_assembles_notes(self) -> None:
        res1 = self.run_verify(script=self.verify_script)
        self.assertEqual(res1.returncode, 0, res1.stdout + res1.stderr)
        self.assertIn(WORKFLOW_FIXTURE_SIG_LINE, res1.stdout)

        res2 = self.run_verify(script=self.publish_verify_script)
        self.assertEqual(res2.returncode, 0, res2.stdout + res2.stderr)
        self.assertIn(WORKFLOW_FIXTURE_SIG_LINE, res2.stdout)

        outputs = dict(
            line.split("=", 1)
            for line in self.github_output.read_text(encoding="utf-8").splitlines()
            if line
        )
        self.assertEqual(outputs["tag_name"], WORKFLOW_FIXTURE_TAG)
        self.assertEqual(outputs["tag_object"], WORKFLOW_FIXTURE_TAG_OBJECT)
        self.assertEqual(outputs["tag_commit"], WORKFLOW_FIXTURE_COMMIT)
        self.assertEqual(outputs["verify_sig_line"], WORKFLOW_FIXTURE_SIG_LINE)

        notes_path = Path(outputs["notes_file"])
        self.assertTrue(notes_path.is_file())
        notes = notes_path.read_text(encoding="utf-8")
        blob_prefix = (
            f"https://github.com/ferrum-edge/ferrum-contracts/blob/{WORKFLOW_FIXTURE_COMMIT}"
        )
        tree_prefix = (
            f"https://github.com/ferrum-edge/ferrum-contracts/tree/{WORKFLOW_FIXTURE_COMMIT}"
        )

        # Prepended verification evidence comes first, separated by ---.
        self.assertTrue(notes.startswith("## Release verification evidence\n\n"))
        self.assertIn("\n---\n\n# contracts-edge-0.0.1 release record\n", notes)
        self.assertIn(
            f"- Release URL: https://github.com/ferrum-edge/ferrum-contracts/releases/tag/{WORKFLOW_FIXTURE_TAG}",
            notes,
        )
        self.assertIn(f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`", notes)
        self.assertIn(f"- Target commit SHA: `{WORKFLOW_FIXTURE_COMMIT}`", notes)
        self.assertIn(
            f"- Trust-policy commit (`docs/allowed_signers`): `{WORKFLOW_FIXTURE_COMMIT}`",
            notes,
        )
        self.assertIn(
            f"- Revocation-policy commit (`docs/revoked_signers`): `{WORKFLOW_FIXTURE_COMMIT}`",
            notes,
        )
        self.assertIn(
            f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`",
            notes,
        )
        self.assertIn(
            "- Validation and publication workflow run: https://github.com/ferrum-edge/ferrum-contracts/actions/runs/12345",
            notes,
        )
        self.assertIn(WORKFLOW_FIXTURE_SIG_LINE, notes)

        # Relative, root-relative, repo-root, and directory-with-query links rewritten.
        self.assertIn(f"[release-signing.md]({blob_prefix}/docs/release-signing.md)", notes)
        self.assertIn(f"[root-rel]({blob_prefix}/docs/release-signing.md)", notes)
        self.assertIn(f"[repo-root]({tree_prefix})", notes)
        self.assertIn(f"[docs-dir]({tree_prefix}/docs?plain=1#top)", notes)
        self.assertIn(
            f"[stability]({blob_prefix}/docs/versioning.md#stability-promise-for-contracts-edge-1)",
            notes,
        )
        self.assertIn(
            f"[previous]({blob_prefix}/docs/releases/contracts-edge-0.0.0.md)",
            notes,
        )
        self.assertIn(
            f"[release-process.md]({blob_prefix}/docs/release-process.md#tagging)",
            notes,
        )
        # Fragment-only anchor links resolve to the commit-pinned release record (GitHub Release pages omit heading IDs).
        self.assertIn(
            f"[anchor]({blob_prefix}/docs/releases/contracts-edge-0.0.1.md#details)",
            notes,
        )
        # Protocol-relative, external, inline code, and column-0 fenced code untouched.
        self.assertIn("[proto-rel](//example.invalid/path)", notes)
        self.assertIn("[external](https://example.invalid/docs)", notes)
        self.assertIn("`[ignored](../release-signing.md)`", notes)
        self.assertIn("`quote `` [also-ignored](../release-signing.md)`", notes)
        self.assertIn("```markdown\n[fenced](../release-signing.md)\n```", notes)

    def _assert_rewritten_markdown_has_no_relative_links(
        self, text: str, label: str
    ) -> None:
        fence_re = re.compile(r"^(`{3,}|~{3,})(.*)$")
        close_fence_re = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})([ \t]*)$")
        scheme_re = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*):")
        authority_schemes = frozenset({"http", "https", "ftp", "ws", "wss", "file"})
        fence_char = ""
        fence_len = 0
        for line in text.split("\n"):
            if fence_char:
                cfm = close_fence_re.match(line)
                if (
                    cfm
                    and cfm.group(1)[0] == fence_char
                    and len(cfm.group(1)) >= fence_len
                ):
                    fence_char = ""
                    fence_len = 0
                continue
            fm = fence_re.match(line)
            if fm:
                fence_char = fm.group(1)[0]
                fence_len = len(fm.group(1))
                continue
            # Replace ASCII-punctuation escapes and balanced inline code spans with a neutral
            # space separator so adjacent characters never merge into a synthetic '](' link.
            plain: list[str] = []
            i = 0
            while i < len(line):
                if line[i] == "\\" and i + 1 < len(line) and line[i + 1] in string.punctuation:
                    plain.append(" ")
                    i += 2
                    continue
                if line[i] == "`":
                    ticks = 0
                    while i + ticks < len(line) and line[i + ticks] == "`":
                        ticks += 1
                    j = i + ticks
                    closed = False
                    while j < len(line):
                        if line[j] == "`":
                            run = 0
                            while j + run < len(line) and line[j + run] == "`":
                                run += 1
                            if run == ticks:
                                plain.append(" ")
                                i = j + run
                                closed = True
                                break
                            j += run
                        else:
                            j += 1
                    if not closed:
                        self.fail(f"Unclosed backtick in rewritten record {label}: {line!r}")
                    continue
                plain.append(line[i])
                i += 1
            host_label_re = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")
            bracketed_host_re = re.compile(r"^\[([^\]]+)\](?::([0-9]+))?$")

            def assert_valid_authority(url: str) -> None:
                parsed = urllib.parse.urlsplit(url)
                _ = parsed.port
                unescaped = urllib.parse.urlsplit(html.unescape(url))
                _ = unescaped.port
                self.assertNotIn("&", parsed.netloc, f"Entity in URL authority in {label}: {url}")
                self.assertEqual(unescaped.netloc, parsed.netloc, f"Entity alters URL authority in {label}: {url}")
                self.assertEqual(unescaped.scheme, parsed.scheme, f"Entity alters URL scheme in {label}: {url}")
                host = parsed.hostname
                self.assertTrue(bool(host), f"Empty-host link in {label}: {url}")
                assert host is not None
                hostport = parsed.netloc.rsplit("@", 1)[-1]
                if ":" in host or "[" in hostport or "]" in hostport:
                    bm = bracketed_host_re.fullmatch(hostport)
                    self.assertIsNotNone(bm, f"Malformed bracketed IPv6 authority in {label}: {url}")
                    assert bm is not None
                    bracket_host = bm.group(1)
                    self.assertNotIn("%", bracket_host, f"Scoped IPv6 host in {label}: {url}")
                    ipaddress.IPv6Address(bracket_host)
                    return
                dns_host = host[:-1] if host.endswith(".") else host
                self.assertTrue(
                    bool(dns_host) and len(dns_host) <= 253,
                    f"Invalid hostname in {label}: {url}",
                )
                labels = dns_host.split(".")
                self.assertTrue(
                    all(host_label_re.fullmatch(part) for part in labels),
                    f"Invalid hostname label in {label}: {url}",
                )
                last_label = labels[-1]
                if last_label.isdigit() or (
                    last_label.lower().startswith("0x")
                    and all(c in "0123456789abcdefABCDEF" for c in last_label[2:])
                ):
                    ipaddress.IPv4Address(host)

            for target in re.findall(r"\]\(([^)]+)\)", "".join(plain)):
                if target.startswith("//"):
                    assert_valid_authority(target)
                    continue
                sm = scheme_re.match(target)
                self.assertIsNotNone(sm, f"Relative or fragment-only link remained in {label}: {target}")
                assert sm is not None
                rest = target[sm.end() :]
                unescaped_rest = html.unescape(rest)
                if sm.group(1).lower() in authority_schemes:
                    self.assertTrue(
                        rest.startswith("//"),
                        f"Authority-less scheme link remained in {label}: {target}",
                    )
                    assert_valid_authority(target)
                elif rest.startswith("//") or unescaped_rest.startswith("//"):
                    self.assertTrue(
                        rest.startswith("//"),
                        f"Entity-encoded authority delimiter in {label}: {target}",
                    )
                    assert_valid_authority(target)

    @staticmethod
    def _extract_changelog_release_tags(changelog_text: str) -> list[str]:
        """Extract column-0 release headings from CHANGELOG.md, failing closed on ambiguous blocks."""
        if changelog_text.startswith("\ufeff"):
            raise ValueError("UTF-8 BOM is not supported in CHANGELOG.md")
        if any(
            (unicodedata.category(ch) == "Cc" and ch not in "\n\r\t")
            or ch in "\u2028\u2029"
            for ch in changelog_text
        ):
            raise ValueError("Control characters or Unicode line separators are not supported in CHANGELOG.md")
        normalized = changelog_text.replace("\r\n", "\n")
        if "\r" in normalized:
            raise ValueError("Bare CR line endings are not supported in CHANGELOG.md")

        col0_fence_re = re.compile(r"^(`{3,}|~{3,})(.*)$")
        fence_close_re = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})[ \t]*$")
        indented_fence_re = re.compile(r"^[ ]+(?:`{3,}|~{3,})")
        indented_heading_re = re.compile(r"^[ ]+#{1,6}(?:[ ]|$)")
        raw_html_block_re = re.compile(r"^[ ]{0,3}<(?:!--|\?|!|/?[A-Za-z])")
        raw_html_inline_re = re.compile(r"<(?:!--|\?|!|/?[A-Za-z])")
        list_marker_re = re.compile(r"[ ]*(?:[-+*]|[0-9]{1,9}[.)])[ ]+")
        task_item_re = re.compile(r"^\[[ xX]\](?:[ ]|$)")
        heading_re = re.compile(
            r"^##[ ]+\[(contracts-edge-[^\]]+)\](?:[ ]+#+)?[ ]*$"
        )
        unreleased_heading_re = re.compile(
            r"^##[ ]+\[Unreleased\](?:[ ]+#+)?[ ]*$"
        )
        level2_heading_re = re.compile(r"^##(?:[ ]|$)")

        def is_table_delim(text: str) -> bool:
            inner = text.strip(" ")
            if not inner or "-" not in inner:
                return False
            if inner.startswith("|"):
                inner = inner[1:]
            if inner.endswith("|"):
                inner = inner[:-1]
            cells = inner.split("|")
            if not cells:
                return False
            for cell in cells:
                part = cell.strip(" ")
                if not part:
                    return False
                if part.startswith(":"):
                    part = part[1:]
                if part.endswith(":"):
                    part = part[:-1]
                if not part or not all(ch == "-" for ch in part):
                    return False
            return True

        tags: list[str] = []
        fence_char = ""
        fence_len = 0
        for lineno, line in enumerate(normalized.split("\n"), 1):
            if fence_char:
                cfm = fence_close_re.match(line)
                if cfm and cfm.group(1)[0] == fence_char and len(cfm.group(1)) >= fence_len:
                    fence_char = ""
                    fence_len = 0
                continue
            ofm = col0_fence_re.match(line)
            if ofm:
                if ofm.group(1)[0] == "`" and "`" in ofm.group(2):
                    raise ValueError(f"Line {lineno}: invalid backtick fence info string")
                fence_char = ofm.group(1)[0]
                fence_len = len(ofm.group(1))
                continue
            if "\t" in line:
                raise ValueError(f"Line {lineno}: tabs are not supported outside fenced blocks in CHANGELOG.md")
            if indented_fence_re.match(line):
                raise ValueError(f"Line {lineno}: indented fenced code block in CHANGELOG.md")
            if indented_heading_re.match(line):
                raise ValueError(f"Line {lineno}: indented ATX heading in CHANGELOG.md")
            if raw_html_block_re.match(line):
                raise ValueError(f"Line {lineno}: raw HTML or comment block in CHANGELOG.md")
            if line.lstrip(" ").startswith(">"):
                raise ValueError(f"Line {lineno}: blockquote in CHANGELOG.md")
            stripped = line.strip(" ")
            if stripped and (all(c == "=" for c in stripped) or all(c == "-" for c in stripped)):
                raise ValueError(f"Line {lineno}: Setext underline or thematic break in CHANGELOG.md")
            if is_table_delim(line):
                raise ValueError(f"Line {lineno}: GFM table delimiter row in CHANGELOG.md")
            pos = 0
            in_list = False
            while True:
                lm = list_marker_re.match(line, pos)
                if not lm:
                    break
                in_list = True
                pos = lm.end()
            if in_list:
                rest = line[pos:].lstrip(" ")
                rest_stripped = rest.strip(" ")
                if (
                    col0_fence_re.match(rest)
                    or re.match(r"^#{1,6}(?:[ ]|$)", rest)
                    or raw_html_block_re.match(rest)
                    or rest.startswith(">")
                    or task_item_re.match(rest)
                    or is_table_delim(rest)
                    or (
                        rest_stripped
                        and (
                            all(c == "=" for c in rest_stripped)
                            or all(c == "-" for c in rest_stripped)
                        )
                    )
                ):
                    raise ValueError(
                        f"Line {lineno}: unsupported block or task construct inside list item in CHANGELOG.md"
                    )
            # Scan outside inline code spans to reject inline raw HTML / comments and unclosed code spans.
            idx = 0
            line_len = len(line)
            while idx < line_len:
                ch = line[idx]
                if ch == "\\" and idx + 1 < line_len and line[idx + 1] in string.punctuation:
                    idx += 2
                    continue
                if ch == "`":
                    ticks = 0
                    while idx + ticks < line_len and line[idx + ticks] == "`":
                        ticks += 1
                    j = idx + ticks
                    closed = False
                    while j < line_len:
                        if line[j] == "`":
                            run = 0
                            while j + run < line_len and line[j + run] == "`":
                                run += 1
                            if run == ticks:
                                idx = j + run
                                closed = True
                                break
                            j += run
                        else:
                            j += 1
                    if not closed:
                        raise ValueError(f"Line {lineno}: unclosed inline code span in CHANGELOG.md")
                    continue
                if ch == "<" and raw_html_inline_re.match(line, idx):
                    raise ValueError(f"Line {lineno}: inline raw HTML or comment in CHANGELOG.md")
                idx += 1
            hm = heading_re.match(line)
            if hm:
                tags.append(hm.group(1))
            elif level2_heading_re.match(line) and not unreleased_heading_re.match(line):
                raise ValueError(
                    f"Line {lineno}: unrecognized level-2 heading in CHANGELOG.md: {line!r}"
                )
        if fence_char:
            raise ValueError("Unclosed fenced code block in CHANGELOG.md")
        return tags

    def test_all_committed_release_records_pass_rewriter(self) -> None:
        tag_ver_re = re.compile(
            r"^contracts-edge-(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-r(?:[2-9]|[1-9][0-9]+))?$"
        )
        changelog_tags = self._extract_changelog_release_tags(
            (ROOT / "CHANGELOG.md").read_bytes().decode("utf-8")
        )
        # Verify column-0 release headings (including optional closing hashes) are extracted
        # while column-0 fenced code blocks are ignored and ambiguous structures fail closed.
        self.assertEqual(
            self._extract_changelog_release_tags(
                "## [contracts-edge-1.0.1]\n"
                "## [contracts-edge-1.0.1] ##\n"
                "```markdown\n"
                "## [contracts-edge-9.9.9]\n"
                "```\n"
                "## [contracts-edge-1.0.2]\n"
            ),
            ["contracts-edge-1.0.1", "contracts-edge-1.0.1", "contracts-edge-1.0.2"],
        )
        for bad_label, bad_changelog in (
            ("bom_before_html_comment", "\ufeff<!--\n## [contracts-edge-9.9.9]\n-->\n"),
            ("unicode_line_sep_before_heading", "Intro\u2028## [contracts-edge-9.9.9]\n"),
            ("c1_control_in_changelog", "## [contracts-edge-1.0.1]\n\nControl\u009bchar.\n"),
            ("indented_heading_after_para_list", "Intro.\n2. Example\n   ## [contracts-edge-1.0.2]\n"),
            ("html_details_block", "<details>\n## [contracts-edge-1.0.2]\n</details>\n"),
            ("html_comment_block", "<!--\n## [contracts-edge-9.9.9]\n-->\n"),
            ("list_nested_heading", "- Example\n  ## [contracts-edge-9.9.9]\n"),
            ("list_marker_heading", "- ## [contracts-edge-9.9.9]\n"),
            ("list_marker_blockquote", "- > Quote\n"),
            ("list_marker_fence", "- ```text\n  ## [contracts-edge-9.9.9]\n"),
            ("tab_separated_list_fence", "-\t```text\n## [contracts-edge-9.9.9]\n"),
            ("setext_underline_with_tab", "Title\n---\t\n"),
            ("indented_fence", "- item\n  ```text\n  ## [contracts-edge-9.9.9]\n"),
            ("invalid_backtick_info", "```a`b\n## [contracts-edge-1.0.2]\n"),
            ("unclosed_fence", "```markdown\n## [contracts-edge-9.9.9]\n"),
            ("dated_release_heading", "## [contracts-edge-1.0.1] - 2026-12-05\n"),
            ("unbracketed_release_heading", "## contracts-edge-1.0.1\n"),
            ("empty_level2_heading", "##\n"),
            ("gfm_table_piped", "## [contracts-edge-1.0.1]\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n"),
            ("gfm_table_one_col", "## [contracts-edge-1.0.1]\n\nHeader\n:---:\nValue\n"),
            ("gfm_task_list_checked", "## [contracts-edge-1.0.1]\n\n- [x] Review release notes\n"),
            ("gfm_task_list_unchecked", "## [contracts-edge-1.0.1]\n\n- [ ] Review release notes\n"),
            ("inline_html_kbd", "## [contracts-edge-1.0.1]\n\nPress <kbd>Enter</kbd>.\n"),
            ("inline_html_comment", "## [contracts-edge-1.0.1]\n\nNote <!-- hidden -->.\n"),
            ("unclosed_inline_code", "## [contracts-edge-1.0.1]\n\nStart `unclosed\n"),
        ):
            with self.subTest(ambiguous_changelog=bad_label):
                with self.assertRaises(ValueError):
                    self._extract_changelog_release_tags(bad_changelog)

        self.assertGreater(len(changelog_tags), 0, "CHANGELOG.md must list at least one release tag")
        self.assertEqual(
            len(changelog_tags),
            len(set(changelog_tags)),
            f"Duplicate release tag headings in CHANGELOG.md: {changelog_tags}",
        )
        for tag in changelog_tags:
            self.assertRegex(tag, tag_ver_re, f"Invalid release tag heading in CHANGELOG.md: {tag}")

        records = sorted((ROOT / "docs" / "releases").glob("contracts-edge-*.md"))
        self.assertGreater(len(records), 0)
        record_tags = [record.stem for record in records]
        for tag in record_tags:
            self.assertRegex(tag, tag_ver_re, f"Invalid release record filename: {tag}.md")
        self.assertEqual(
            sorted(record_tags),
            sorted(changelog_tags),
            "docs/releases/contracts-edge-*.md must have exactly one record per CHANGELOG.md release heading",
        )
        for record in records:
            with self.subTest(record=record.name):
                self.assertFalse(record.is_symlink(), f"{record.name} must not be a symlink")
                self.assertTrue(record.is_file(), f"{record.name} must be a regular file")
                st = record.stat()
                self.assertGreater(st.st_size, 0, f"{record.name} must not be empty")
                self.assertEqual(
                    st.st_mode & 0o111,
                    0,
                    f"{record.name} must not be executable (expected Git mode 100644)",
                )
                res = self._run_rewriter(
                    source_path=record,
                    cwd=ROOT,
                    rel_path=f"docs/releases/{record.name}",
                )
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self._assert_rewritten_markdown_has_no_relative_links(
                    res.stdout, record.name
                )

        # Escaped bracket text, escaped punctuation or inline code between ']' and '(',
        # unscoped IPv6 hosts, and non-HTTP URI schemes accepted by the rewriter must pass.
        res_special = self._run_rewriter(
            "Literal \\[name\\](example.md), [Note]\\!(example.md), "
            "[Note]`code`(example.md), [ipv6](https://[::1]:443/docs), "
            "and [archive](ftp://example.invalid/file).\n"
        )
        self.assertEqual(res_special.returncode, 0, res_special.stdout + res_special.stderr)
        self.assertIn("\\[name\\](example.md)", res_special.stdout)
        self.assertIn("[Note]\\!(example.md)", res_special.stdout)
        self.assertIn("[Note]`code`(example.md)", res_special.stdout)
        self.assertIn("[ipv6](https://[::1]:443/docs)", res_special.stdout)
        self.assertIn("[archive](ftp://example.invalid/file)", res_special.stdout)
        self._assert_rewritten_markdown_has_no_relative_links(
            res_special.stdout, "escaped-and-ftp"
        )

    def test_documented_presign_check_matches_release_workflow(self) -> None:
        doc_text = (ROOT / "docs" / "release-process.md").read_text(encoding="utf-8")
        m = re.search(
            r"RELEASE_TAG=\"\$RELEASE_TAG\" RELEASE_COMMIT=\"\$RELEASE_COMMIT\" python3 -I - <<'PY'\n(.*?)\nPY",
            doc_text,
            re.S,
        )
        self.assertIsNotNone(m, "Pre-sign python check block missing from docs/release-process.md")
        assert m is not None
        presign_py = m.group(1)

        current_edge_release = json.loads(
            (ROOT / "vocabularies" / "gateway-headers.json").read_text(encoding="utf-8")
        )["edge_release"]
        current_ver = current_edge_release.removeprefix("v")
        head_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
            text=True,
        ).strip()

        def run_presign(tag: str, commit: str, cwd: Path) -> subprocess.CompletedProcess[str]:
            env = {
                "PATH": os.defpath + os.pathsep + os.environ.get("PATH", ""),
                "LANG": "C",
                "RELEASE_TAG": tag,
                "RELEASE_COMMIT": commit,
            }
            return subprocess.run(
                ["python3", "-I", "-c", presign_py],
                cwd=cwd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

        ok_res = run_presign(f"contracts-edge-{current_ver}", head_commit, ROOT)
        self.assertEqual(ok_res.returncode, 0, ok_res.stdout + ok_res.stderr)

        # Controlled fixture commits test valid -r2 revisions, missing records, empty
        # vocabularies, nested-field spoofing, and executable vocabulary mode parity.
        workflow = _load_workflow(RELEASE_WORKFLOW)
        vocab_script = _find_step(
            workflow["jobs"]["verify-and-validate"],
            "Verify tag version matches vocabularies",
        )["run"]

        def run_workflow_vocab_check(tag: str, cwd: Path) -> subprocess.CompletedProcess[str]:
            env = {
                "PATH": os.defpath + os.pathsep + os.environ.get("PATH", ""),
                "LANG": "C",
                "TAG_NAME": tag,
            }
            return subprocess.run(
                ["bash", "-c", vocab_script],
                cwd=cwd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

        scratch_repo = self.root / "presign-repo"
        scratch_repo.mkdir()
        git_env = {
            "PATH": os.defpath + os.pathsep + os.environ.get("PATH", ""),
            "LANG": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }
        subprocess.run(["git", "init", "-q"], cwd=scratch_repo, env=git_env, check=True)
        (scratch_repo / "docs" / "releases").mkdir(parents=True)
        (scratch_repo / "docs" / "releases" / "contracts-edge-1.0.2.md").write_text(
            "# Release 1.0.2\n", encoding="utf-8"
        )
        subprocess.run(["git", "add", "."], cwd=scratch_repo, env=git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "No vocabs"], cwd=scratch_repo, env=git_env, check=True)
        no_vocabs_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=scratch_repo, env=git_env, text=True
        ).strip()
        self.assertNotEqual(
            run_presign("contracts-edge-1.0.2", no_vocabs_commit, scratch_repo).returncode, 0
        )

        (scratch_repo / "vocabularies").mkdir()
        vocab_file = scratch_repo / "vocabularies" / "gateway-headers.json"
        vocab_file.write_text(
            json.dumps({"edge_release": "v1.0.1", "nested": {"edge_release": "v1.0.2"}}),
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "."], cwd=scratch_repo, env=git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Nested mismatch"], cwd=scratch_repo, env=git_env, check=True)
        nested_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=scratch_repo, env=git_env, text=True
        ).strip()
        self.assertNotEqual(
            run_presign("contracts-edge-1.0.2", nested_commit, scratch_repo).returncode, 0
        )

        # Valid 1.0.2 and 1.0.2-r2 records with matching 100644 vocabulary must both pass,
        # while a missing -r3 record against that same fixed commit must fail.
        vocab_file.write_text(json.dumps({"edge_release": "v1.0.2"}), encoding="utf-8")
        (scratch_repo / "docs" / "releases" / "contracts-edge-1.0.2-r2.md").write_text(
            "# Release 1.0.2-r2\n", encoding="utf-8"
        )
        subprocess.run(["git", "add", "."], cwd=scratch_repo, env=git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Valid 1.0.2 and r2"], cwd=scratch_repo, env=git_env, check=True)
        valid_rev_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=scratch_repo, env=git_env, text=True
        ).strip()
        for ok_tag in ("contracts-edge-1.0.2", "contracts-edge-1.0.2-r2"):
            with self.subTest(presign_tag=ok_tag):
                res = run_presign(ok_tag, valid_rev_commit, scratch_repo)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        missing_rev = run_presign("contracts-edge-1.0.2-r3", valid_rev_commit, scratch_repo)
        self.assertNotEqual(missing_rev.returncode, 0)

        # Executable (100755) vocabulary JSON must fail BOTH the runbook check and the workflow step.
        vocab_file.chmod(0o755)
        subprocess.run(["git", "add", "."], cwd=scratch_repo, env=git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Exec vocab"], cwd=scratch_repo, env=git_env, check=True)
        exec_vocab_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=scratch_repo, env=git_env, text=True
        ).strip()
        self.assertNotEqual(
            run_presign("contracts-edge-1.0.2", exec_vocab_commit, scratch_repo).returncode, 0
        )
        exec_wf = run_workflow_vocab_check("contracts-edge-1.0.2", scratch_repo)
        self.assertNotEqual(exec_wf.returncode, 0)
        self.assertIn("executable file mode", exec_wf.stdout + exec_wf.stderr)

        # Non-ASCII (Git-quoted) vocabulary path with mismatched pin and non-object JSON must both fail cleanly.
        vocab_file.chmod(0o644)
        quoted_vocab = scratch_repo / "vocabularies" / "caf\u00e9.json"
        quoted_vocab.write_text(json.dumps({"edge_release": "v1.0.1"}), encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=scratch_repo, env=git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Quoted vocab mismatch"], cwd=scratch_repo, env=git_env, check=True)
        quoted_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=scratch_repo, env=git_env, text=True
        ).strip()
        quoted_res = run_presign("contracts-edge-1.0.2", quoted_commit, scratch_repo)
        self.assertNotEqual(quoted_res.returncode, 0)
        self.assertIn("v1.0.1", quoted_res.stdout + quoted_res.stderr)

        quoted_vocab.write_text("[]\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=scratch_repo, env=git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Non-object vocab"], cwd=scratch_repo, env=git_env, check=True)
        list_json_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=scratch_repo, env=git_env, text=True
        ).strip()
        list_json_res = run_presign("contracts-edge-1.0.2", list_json_commit, scratch_repo)
        self.assertNotEqual(list_json_res.returncode, 0)
        self.assertIn("JSON root is not an object", list_json_res.stdout + list_json_res.stderr)
        self.assertNotIn("AttributeError", list_json_res.stdout + list_json_res.stderr)

    def test_tag_version_matches_vocabularies_step(self) -> None:
        workflow = _load_workflow(RELEASE_WORKFLOW)
        vocab_script = _find_step(
            workflow["jobs"]["verify-and-validate"],
            "Verify tag version matches vocabularies",
        )["run"]
        current_edge_release = json.loads(
            (ROOT / "vocabularies" / "gateway-headers.json").read_text(encoding="utf-8")
        )["edge_release"]
        current_ver = current_edge_release.removeprefix("v")

        def run_check(tag: str, cwd: Path) -> subprocess.CompletedProcess[str]:
            env = {
                "PATH": os.defpath + os.pathsep + os.environ.get("PATH", ""),
                "LANG": "C",
                "TAG_NAME": tag,
            }
            return subprocess.run(
                ["bash", "-c", vocab_script],
                cwd=cwd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

        for ok_tag in (f"contracts-edge-{current_ver}", f"contracts-edge-{current_ver}-r2"):
            with self.subTest(tag=ok_tag):
                res = run_check(ok_tag, ROOT)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

        # Mismatched tag version against the live repository vocabularies must fail.
        mismatch_res = run_check("contracts-edge-999.0.0", ROOT)
        self.assertNotEqual(mismatch_res.returncode, 0)
        self.assertIn("disagrees with vocabulary pins", mismatch_res.stdout + mismatch_res.stderr)

        # Empty vocabularies directory and single-file mismatch must both fail closed.
        empty_repo = self.root / "empty-vocabs"
        (empty_repo / "vocabularies").mkdir(parents=True)
        self.assertNotEqual(run_check("contracts-edge-1.0.2", empty_repo).returncode, 0)

        (empty_repo / "vocabularies" / "a.json").write_text(
            json.dumps({"edge_release": "v1.0.2"}), encoding="utf-8"
        )
        (empty_repo / "vocabularies" / "b.json").write_text(
            json.dumps({"edge_release": "v1.0.1"}), encoding="utf-8"
        )
        partial_res = run_check("contracts-edge-1.0.2", empty_repo)
        self.assertNotEqual(partial_res.returncode, 0)
        self.assertIn("b.json", partial_res.stdout + partial_res.stderr)

    def test_rewriter_handles_query_only_links_and_nbsp_fence_closers(self) -> None:
        blob_prefix = (
            f"https://github.com/ferrum-edge/ferrum-contracts/blob/{WORKFLOW_FIXTURE_COMMIT}"
        )
        res_query = self._run_rewriter(
            "See [raw record](?plain=1#L1), _https://example.invalid_, "
            "~www.example.invalid~, and https://example.invalid/docs.\n"
        )
        self.assertEqual(res_query.returncode, 0, res_query.stdout + res_query.stderr)
        self.assertEqual(
            res_query.stdout,
            f"See [raw record]({blob_prefix}/docs/releases/contracts-edge-0.0.1.md?plain=1#L1), "
            "_https://example.invalid_, ~www.example.invalid~, and https://example.invalid/docs.\n",
        )

        # A closing fence followed by NBSP (\u00a0) does NOT close the fence in GFM;
        # the rewriter must treat the following link as literal fence content and fail
        # closed if no real ASCII closer follows, or preserve it when a real closer follows.
        res_nbsp_closed = self._run_rewriter(
            "```markdown\n"
            "```\u00a0\n"
            "[still-fenced](../release-signing.md)\n"
            "```\n"
        )
        self.assertEqual(
            res_nbsp_closed.returncode,
            0,
            res_nbsp_closed.stdout + res_nbsp_closed.stderr,
        )
        self.assertIn("[still-fenced](../release-signing.md)\n", res_nbsp_closed.stdout)

        res_nbsp_unclosed = self._run_rewriter(
            "```markdown\n"
            "```\u00a0\n"
            "[still-fenced](../release-signing.md)\n"
        )
        self.assertNotEqual(res_nbsp_unclosed.returncode, 0)

        # CommonMark allows 0-3 leading spaces on a closing fence; the following link is outside the fence.
        res_indented_close = self._run_rewriter(
            "```markdown\n"
            "  ```\n"
            "See [outside](../release-signing.md).\n"
        )
        self.assertEqual(
            res_indented_close.returncode,
            0,
            res_indented_close.stdout + res_indented_close.stderr,
        )
        self.assertIn(
            f"See [outside]({blob_prefix}/docs/release-signing.md).\n",
            res_indented_close.stdout,
        )

    def test_rewriter_refuses_unsupported_markdown_fail_closed(self) -> None:
        refused_cases = (
            ("unclosed_fence", "```markdown\n[inside](../release-signing.md)\n"),
            ("indented_fence", "- item\n  ```text\n  code\n  ```\n"),
            ("list_marker_fence", "- ```text\n  code\n  ```\n"),
            ("indented_atx_heading", "10. item\n    ## Heading\n        [code](../release-signing.md)\n"),
            ("list_marker_heading", "- ## Heading\n      [code](../release-signing.md)\n"),
            ("nested_list_marker_heading", "10. item\n    - ## Heading\n"),
            ("list_marker_blockquote", "- > [quoted](../release-signing.md)\n"),
            ("gfm_task_list_unchecked", "- [ ] \n      [Guide](../release-signing.md)\n"),
            ("gfm_task_list_checked", "- [x] \n      [Guide](../release-signing.md)\n"),
            ("empty_list_item", "-\n      [code](../release-signing.md)\n"),
            ("indented_code_after_blank", "Intro.\n\n    [code](../release-signing.md)\n"),
            ("indented_code_after_heading", "## Heading\n    [code](../release-signing.md)\n"),
            ("tab_after_atx_heading", "##\tHeading\n    [code](../release-signing.md)\n"),
            ("indented_code_in_list_start", "-     [code](../release-signing.md)\n"),
            ("leading_tab", "\t- item\n"),
            ("blockquote", "> [quoted](../release-signing.md)\n"),
            ("raw_html_pre", "<pre>\n[literal](../release-signing.md)\n</pre>\n"),
            ("raw_html_comment", "<!-- comment -->\n"),
            ("inline_html_tag", 'See <a href="../release-signing.md">guide</a>.\n'),
            ("setext_heading", "Title\n===\n"),
            ("thematic_break", "***\n"),
            ("gfm_table_piped", "| A | B |\n| --- | --- |\n| 1 | 2 |\n"),
            ("gfm_table_one_col", "Header\n:---:\nValue\n"),
            ("ref_def_inline", "[guide]: ../release-signing.md\n"),
            ("ref_def_wrapped", "[guide]:\n  ../release-signing.md\n"),
            ("ref_label_multiline", "[release\nsigning]: ../release-signing.md\n"),
            ("ref_style_link", "See [guide][ref].\n"),
            ("inline_image", "![Diagram](../diagram.png)\n"),
            ("unclosed_backtick", "Start `multiline\ncode`.\n"),
            ("multiline_inline_link", "See [Guide](\n../release-signing.md).\n"),
            ("inline_link_with_title", 'See [Guide](../release-signing.md "title").\n'),
            ("inline_link_angle_target", "See [Guide](<../release-signing.md>).\n"),
            ("nested_bracket_in_label", "See [[Guide]](../release-signing.md).\n"),
            ("escaping_relative_path", "See [escape](../../../etc/passwd).\n"),
            ("percent_encoded_dot_segment", "See [enc](%2e%2e/%2e%2e/%2e%2e/etc/passwd).\n"),
            ("escaped_paren_in_query_link", "See [Search](?q=foo\\)[term](bar)).\n"),
            ("escaped_paren_in_abs_link", "See [Search](https://example.invalid/?q=foo\\)[term](bar)).\n"),
            ("backtick_in_link_target", "See [guide](weird`path).\n"),
            ("bare_url_with_link_syntax", "Visit https://example.invalid/[guide](../release-signing.md)\n"),
            ("bare_url_after_code_span_with_link_syntax", "`https://one.invalid`https://two.invalid/[Guide](../release-signing.md)\n"),
            ("bare_url_after_inline_link_with_link_syntax", "[a](https://one.invalid)https://two.invalid/[Guide](../release-signing.md)\n"),
            ("bare_ftp_url_with_link_syntax", "Visit ftp://example.invalid/[notes](release.md)\n"),
            ("bare_url_after_colon_with_link_syntax", "URL:https://example.invalid/[guide](../release-signing.md)\n"),
            ("bare_url_with_nbsp_and_link_syntax", "Visit https://example.invalid/\u00a0[guide](../release-signing.md)\n"),
            ("backslash_prefixed_bare_url_with_link_syntax", "\\https://example.invalid/[guide](../release-process.md)\n"),
            ("backslash_prefixed_www_with_link_syntax", "\\www.example.invalid/[guide](../release-process.md)\n"),
            ("bare_www_with_link_syntax", "Visit www.example.invalid/[guide](../release-signing.md)\n"),
            ("bare_cr_line_ending", "Line one\r[link](../release-signing.md)\n"),
            ("nul_in_link_target", "See [guide](../release-signing.md\x00).\n"),
            ("bel_control_in_link_target", "See [guide](../release-signing.md\x07).\n"),
            ("del_control_in_link_target", "See [guide](../release-signing.md\x7f).\n"),
            ("c1_control_in_link_target", "See [guide](../release-signing\u009b.md).\n"),
            ("unicode_line_sep_in_record", "Line one\u2028[guide](../release-signing.md).\n"),
            ("utf8_bom_before_fence", "\ufeff~~~text\n[fenced](../release-signing.md)\n"),
            ("scheme_without_authority_https", "See [notes](https:release.md).\n"),
            ("scheme_single_slash_https", "See [docs](https:/docs/release-signing.md).\n"),
            ("scheme_empty_authority_https", "See [docs](https:///docs/release-signing.md).\n"),
            ("scheme_empty_host_port_https", "See [docs](https://:443/docs).\n"),
            ("scheme_empty_host_userinfo_https", "See [docs](https://user@/docs).\n"),
            ("scheme_empty_ipv6_host_https", "See [docs](https://[]/docs).\n"),
            ("scoped_ipv6_host_https", "See [docs](https://[fe80::1%25en0]/docs).\n"),
            ("ipv6_trailing_suffix_https", "See [docs](https://[::1]suffix/docs).\n"),
            ("scheme_invalid_port_https", "See [docs](https://example.invalid:bad/docs).\n"),
            ("scheme_percent_encoded_host_https", "See [docs](https://example%20invalid/docs).\n"),
            ("entity_in_url_authority", "See [Guide](https://user&sol;@example.invalid/docs).\n"),
            ("custom_scheme_entity_authority", "See [repo](git+ssh:&sol;&sol;:2222/docs).\n"),
            ("scheme_invalid_ipv4_host_https", "See [docs](https://999.999.999.999/docs).\n"),
            ("bare_invalid_ipv4_url", "Visit https://999.999.999.999/docs\n"),
            ("bare_invalid_www_url", "Visit www.example.123/docs\n"),
            ("scheme_invalid_ipv4_octet_https", "See [docs](https://127.0.0.256/docs).\n"),
            ("scheme_numeric_tld_host_https", "See [docs](https://example.123/docs).\n"),
            ("scheme_bare_number_host_https", "See [docs](https://12345/docs).\n"),
            ("custom_scheme_empty_host_port", "See [repo](git+ssh://:2222/repo).\n"),
            ("custom_scheme_invalid_port", "See [repo](git+ssh://example.invalid:bad/repo).\n"),
            ("scheme_without_authority_ftp", "See [notes](ftp:release.md).\n"),
            ("proto_rel_empty_host", "See [bad](///docs/release-signing.md).\n"),
            ("proto_rel_empty_host_port", "See [bad](//:443/docs).\n"),
            ("proto_rel_empty_host_userinfo", "See [bad](//user@/docs).\n"),
            ("empty_release_record", ""),
            ("whitespace_only_release_record", "   \n"),
            ("unicode_whitespace_only_release_record", "\u00a0\n"),
            ("expanded_body_exceeds_github_limit", "- [a](b.md)\n" * 1300),
            ("entity_in_relative_path", "See [ent](..&#47;release-signing.md).\n"),
            ("backslash_in_relative_path", "See [bs](..\\release-signing.md).\n"),
        )
        for label, content in refused_cases:
            with self.subTest(case=label):
                res = self._run_rewriter(content)
                self.assertNotEqual(res.returncode, 0, f"{label} unexpectedly passed:\n{res.stdout}")
                self.assertIn("::error::", res.stderr)

        # Symlinked and executable release records must also be refused by the rewriter.
        real_doc = self.root / "real-record.md"
        real_doc.write_text("# Valid record\n", encoding="utf-8")
        sym_doc = self.root / "symlink-record.md"
        sym_doc.symlink_to(real_doc)
        sym_res = self._run_rewriter(source_path=sym_doc)
        self.assertNotEqual(sym_res.returncode, 0)
        self.assertIn("regular non-symlink", sym_res.stdout + sym_res.stderr)

        exec_doc = self.root / "exec-record.md"
        exec_doc.write_text("# Valid record\n", encoding="utf-8")
        exec_doc.chmod(0o755)
        exec_res = self._run_rewriter(source_path=exec_doc)
        self.assertNotEqual(exec_res.returncode, 0)
        self.assertIn("must not be executable", exec_res.stdout + exec_res.stderr)

    def test_release_body_size_limits_at_exact_boundaries(self) -> None:
        # 1. Rewriter budget boundary: 120,000 passes; 120,001 fails (including link expansion).
        one_link = "- [a](b.md)\n"
        expanded_one = self._run_rewriter(one_link)
        self.assertEqual(expanded_one.returncode, 0, expanded_one.stdout + expanded_one.stderr)
        expanded_len = len(expanded_one.stdout)
        link_count = 120_000 // expanded_len
        pad_len = 120_000 - (link_count * expanded_len)
        # Keep trailing newline exact: pad_len chars including "\n".
        exact_120k = (one_link * link_count) + ("x" * (pad_len - 1) + "\n" if pad_len >= 1 else "")
        res_120k = self._run_rewriter(exact_120k)
        self.assertEqual(res_120k.returncode, 0, res_120k.stdout + res_120k.stderr)
        self.assertEqual(len(res_120k.stdout), 120_000)

        over_120k = (one_link * link_count) + ("x" * pad_len) + "\n"
        res_120k_plus_1 = self._run_rewriter(over_120k)
        self.assertNotEqual(res_120k_plus_1.returncode, 0)
        self.assertIn("120000-character budget", res_120k_plus_1.stdout + res_120k_plus_1.stderr)

        # 2. Assembled GitHub Release body limit: 125,000 passes; 125,001 fails before writing outputs.
        baseline = self.run_verify(script=self.publish_verify_script)
        self.assertEqual(baseline.returncode, 0, baseline.stdout + baseline.stderr)
        baseline_outputs = dict(
            line.split("=", 1)
            for line in self.github_output.read_text(encoding="utf-8").splitlines()
            if line
        )
        baseline_len = len(Path(baseline_outputs["notes_file"]).read_text(encoding="utf-8"))
        base_run_id_len = len(self.base_env["GITHUB_RUN_ID"])

        orig_run_id = self.base_env["GITHUB_RUN_ID"]
        try:
            for target_len, expect_ok in ((125_000, True), (125_001, False)):
                with self.subTest(assembled_chars=target_len):
                    self.base_env["GITHUB_RUN_ID"] = "1" * (
                        target_len - baseline_len + base_run_id_len
                    )
                    res = self.run_verify(script=self.publish_verify_script)
                    if expect_ok:
                        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                        outputs = dict(
                            line.split("=", 1)
                            for line in self.github_output.read_text(encoding="utf-8").splitlines()
                            if line
                        )
                        self.assertEqual(
                            len(Path(outputs["notes_file"]).read_text(encoding="utf-8")),
                            125_000,
                        )
                    else:
                        self.assertNotEqual(res.returncode, 0)
                        self.assertEqual(self.github_output.read_text(encoding="utf-8"), "")
                        self.assertIn("125,000-character limit", res.stdout + res.stderr)
        finally:
            self.base_env["GITHUB_RUN_ID"] = orig_run_id

        # 3. Linear-time scan regression checks (no suffix copying or quadratic backtracking).
        self.assertNotIn("RAW_HTML_RE.match(line[", self.rewriter_script)
        self.assertNotIn("cur = cur[", self.rewriter_script)
        for label, sample_text in (
            ("long_word", ("a" * 40_000) + "\n"),
            ("table_prose", "intro\n" + (" " * 2000) + ":-" + (" " * 2000) + "x:\n"),
            ("comparison_prose", ("1 < 2 " * 10_000) + "\n"),
            ("nested_list_markers", ("- " * 10_000) + "item\n"),
        ):
            with self.subTest(linear_case=label):
                t0 = time.monotonic()
                res = self._run_rewriter(sample_text)
                elapsed = time.monotonic() - t0
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertLess(
                    elapsed,
                    2.0,
                    f"{label} took {elapsed:.2f}s, suggesting non-linear scanning regression",
                )

    def test_revoked_key_on_origin_main_fails_both_steps_with_diagnostic(self) -> None:
        self.git("checkout", "-q", "main")
        signer_pub = (WORKFLOW_FIXTURE / "signer.pub").read_text(encoding="utf-8")
        (self.repo / "docs" / "revoked_signers").write_text(signer_pub, encoding="utf-8")
        self.git("add", "docs/revoked_signers")
        self.git("commit", "-q", "-m", "Revoke fixture signing key")
        revoked_main = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", revoked_main)
        self.git("checkout", "-q", "--detach", self.main_commit)

        for script in (self.verify_script, self.publish_verify_script):
            res = self.run_verify(script=script)
            self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
            combined = res.stdout + res.stderr
            self.assertIn("SSH tag signature verification failed", combined)
            self.assertRegex(
                combined.lower(),
                r"(revoked|could not verify signature)",
            )

    def test_modified_missing_empty_or_symlink_working_tree_record_fails(self) -> None:
        record = self.repo / "docs" / "releases" / f"{WORKFLOW_FIXTURE_TAG}.md"
        original = record.read_bytes()
        for mode in ("missing", "empty", "symlink", "modified"):
            with self.subTest(mode=mode):
                if record.exists() or record.is_symlink():
                    record.unlink()
                if mode == "empty":
                    record.write_bytes(b"")
                elif mode == "symlink":
                    record.symlink_to("../release-signing.md")
                elif mode == "modified":
                    record.write_text("# Tampered working tree content\n", encoding="utf-8")
                for script in (self.verify_script, self.publish_verify_script):
                    res = self.run_verify(script=script)
                    self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
                    self.assertIn(
                        "missing, a symlink, or differs from tag commit",
                        res.stdout + res.stderr,
                    )
                if record.exists() or record.is_symlink():
                    record.unlink()
                record.write_bytes(original)

    def test_rejects_non_tag_ref_and_ref_mismatch(self) -> None:
        res = self.run_verify(ref_type="branch", ref="refs/heads/main")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Expected a tag push ref", res.stdout + res.stderr)

        res = self.run_verify(ref="refs/tags/contracts-edge-9.9.9")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Expected a tag push ref", res.stdout + res.stderr)

    def test_rejects_invalid_tag_names(self) -> None:
        invalid_tags = (
            "v1.0.2",
            "contracts-edge-1.0.2-rc.1",
            "contracts-edge-1.0.2-r1",
            "contracts-edge-1.0.2-r02",
            "contracts-edge-01.0.2",
            "contracts-edge-../escape",
        )
        for tag in invalid_tags:
            with self.subTest(tag=tag):
                res = self.run_verify(tag=tag)
                self.assertNotEqual(res.returncode, 0)
                self.assertIn("does not match contracts-edge-X.Y.Z", res.stdout + res.stderr)

    def test_rejects_lightweight_tag(self) -> None:
        self.git("tag", "contracts-edge-1.0.2", self.main_commit)
        for script in (self.verify_script, self.publish_verify_script):
            res = self.run_verify(tag="contracts-edge-1.0.2", script=script)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("not an annotated tag", res.stdout + res.stderr)

    def test_rejects_unsigned_annotated_tag_with_diagnostic(self) -> None:
        self.git("tag", "-a", "contracts-edge-1.0.2", self.main_commit, "-m", "Unsigned")
        for script in (self.verify_script, self.publish_verify_script):
            res = self.run_verify(tag="contracts-edge-1.0.2", script=script)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("SSH tag signature verification failed", res.stdout + res.stderr)

    def test_rejects_transplanted_signed_tag_under_wrong_name(self) -> None:
        tag_oid = self.git(
            "hash-object", "-w", "-t", "tag", "--stdin",
            data=(SIGNING_FIXTURE / "tag.txt").read_bytes(),
        )
        self.git("update-ref", "refs/tags/contracts-edge-1.0.2", tag_oid)
        res = self.run_verify(tag="contracts-edge-1.0.2")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Signed tag object names 'v4.4.1'", res.stdout + res.stderr)

    def test_rejects_commit_not_reachable_from_origin_main(self) -> None:
        self.git("checkout", "-q", "-b", "side-branch")
        (self.repo / "docs" / "releases" / "contracts-edge-1.0.3.md").write_text(
            "# side branch release\n", encoding="utf-8"
        )
        self.git("add", ".")
        self.git("commit", "-q", "-m", "Unmerged commit")
        side_commit = self.git("rev-parse", "HEAD")
        self.git("tag", "-a", "contracts-edge-1.0.3", side_commit, "-m", "Side")

        res = self.run_verify(tag="contracts-edge-1.0.3", sha=side_commit)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("not reachable from origin/main", res.stdout + res.stderr)

    def test_rejects_empty_allowed_signers_on_origin_main(self) -> None:
        self.git("checkout", "-q", "main")
        (self.repo / "docs" / "allowed_signers").write_text(
            "# comments only\n\n", encoding="utf-8"
        )
        self.git("add", "docs/allowed_signers")
        self.git("commit", "-q", "-m", "Empty signers")
        new_main = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", new_main)
        self.git("checkout", "-q", "--detach", self.main_commit)

        res = self.run_verify()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("contains no authorized signers", res.stdout + res.stderr)

    def test_rejects_symlink_trust_policy_on_origin_main(self) -> None:
        self.git("checkout", "-q", "main")
        allowed = self.repo / "docs" / "allowed_signers"
        allowed.unlink()
        allowed.symlink_to("revoked_signers")
        self.git("add", "docs/allowed_signers")
        self.git("commit", "-q", "-m", "Symlink allowed_signers")
        new_main = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", new_main)
        self.git("checkout", "-q", "--detach", self.main_commit)

        res = self.run_verify()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("must be a regular file", res.stdout + res.stderr)


class ReleasePublishStepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        release = _load_workflow(RELEASE_WORKFLOW)
        cls.publish_verify_script = _find_step(
            release["jobs"]["publish-release"],
            "Verify signed tag and assemble release notes",
        )["run"]
        cls.create_script = _find_step(
            release["jobs"]["publish-release"], "Create GitHub Release"
        )["run"]

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir()
        self.runner_temp = self.root / "runner_temp"
        self.runner_temp.mkdir()
        self.git_env = {
            "PATH": os.defpath + os.pathsep + os.environ.get("PATH", ""),
            "LANG": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Test Author",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test Committer",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }
        _populate_signed_fixture_repo(self.repo, self.git_env)
        subprocess.run(["git", "checkout", "-q", "main"], cwd=self.repo, env=self.git_env, check=True)
        (self.repo / "README.md").write_text("# Fixture repo\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.repo, env=self.git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Advance main"], cwd=self.repo, env=self.git_env, check=True)
        self.newer_main_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, env=self.git_env, text=True
        ).strip()
        subprocess.run(
            ["git", "update-ref", "refs/remotes/origin/main", self.newer_main_commit],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        subprocess.run(
            ["git", "checkout", "-q", "--detach", WORKFLOW_FIXTURE_COMMIT],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        self.notes_file = self.runner_temp / f"release-notes-{WORKFLOW_FIXTURE_TAG}.md"
        self.evidence_block = (
            "## Release verification evidence\n\n"
            f"- Release URL: https://github.com/ferrum-edge/ferrum-contracts/releases/tag/{WORKFLOW_FIXTURE_TAG}\n"
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\n"
            f"- Target commit SHA: `{WORKFLOW_FIXTURE_COMMIT}`\n"
            f"- Trust-policy commit (`docs/allowed_signers`): `{WORKFLOW_FIXTURE_COMMIT}`\n"
            f"- Revocation-policy commit (`docs/revoked_signers`): `{WORKFLOW_FIXTURE_COMMIT}`\n"
            f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`\n"
            "- Validation and publication workflow run: https://github.com/ferrum-edge/ferrum-contracts/actions/runs/12345\n"
            "- Signature verification (`git verify-tag`, exit status `0`):\n\n"
            f"```text\n{WORKFLOW_FIXTURE_SIG_LINE}\n```\n"
        )
        self.verified_body = (
            self.evidence_block
            + "\n---\n\n"
            + f"# {WORKFLOW_FIXTURE_TAG} release record\n"
        )
        self.notes_file.write_text(self.verified_body, encoding="utf-8")
        self.log_file = self.root / "gh.log"

    def _install_fake_gh(self, body: str) -> None:
        gh_path = self.bin_dir / "gh"
        gh_path.write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + body, encoding="utf-8")
        gh_path.chmod(gh_path.stat().st_mode | stat.S_IXUSR)

    def _run_create(
        self,
        *,
        tag: str = WORKFLOW_FIXTURE_TAG,
        tag_object: str = WORKFLOW_FIXTURE_TAG_OBJECT,
        tag_commit: str = WORKFLOW_FIXTURE_COMMIT,
        verify_sig_line: str = WORKFLOW_FIXTURE_SIG_LINE,
        notes_file: Path | None = None,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = {
            "PATH": str(self.bin_dir) + os.pathsep + os.defpath + os.pathsep + os.environ.get("PATH", ""),
            "LANG": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GH_TOKEN": "test-token",
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_REPOSITORY": "ferrum-edge/ferrum-contracts",
            "TAG_NAME": tag,
            "TAG_OBJECT": tag_object,
            "TAG_COMMIT": tag_commit,
            "VERIFY_SIG_LINE": verify_sig_line,
            "RELEASE_NOTES": str(self.notes_file if notes_file is None else notes_file),
            "RUNNER_TEMP": str(self.runner_temp),
            "GH_LOG": str(self.log_file),
        }
        return subprocess.run(
            ["bash", "-c", self.create_script],
            cwd=self.repo if cwd is None else cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def _write_run_json(
        self,
        run_id: object = 12345,
        *,
        path: str = ".github/workflows/release.yml",
        event: str = "push",
        head_branch: str = WORKFLOW_FIXTURE_TAG,
        head_sha: str = WORKFLOW_FIXTURE_COMMIT,
        status: str = "completed",
        conclusion: str | None = "success",
        filename: str = "workflow_run.json",
    ) -> Path:
        payload_path = self.root / filename
        payload_path.write_text(
            json.dumps(
                {
                    "id": run_id,
                    "path": path,
                    "event": event,
                    "head_branch": head_branch,
                    "head_sha": head_sha,
                    "status": status,
                    "conclusion": conclusion,
                }
            ),
            encoding="utf-8",
        )
        return payload_path

    def _write_release_json(
        self,
        body: str,
        *,
        tag_name: str = WORKFLOW_FIXTURE_TAG,
        draft: bool = False,
        prerelease: bool = False,
    ) -> Path:
        payload_path = self.root / "existing_release.json"
        payload_path.write_text(
            json.dumps(
                {
                    "tag_name": tag_name,
                    "draft": draft,
                    "prerelease": prerelease,
                    "html_url": f"https://github.com/ferrum-edge/ferrum-contracts/releases/tag/{tag_name}",
                    "body": body,
                }
            ),
            encoding="utf-8",
        )
        return payload_path

    def test_skips_when_existing_release_has_verified_evidence(self) -> None:
        different_run_body = (
            self.verified_body.replace("/actions/runs/12345", "/actions/runs/98765")
            .replace(
                f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`",
                f"- Policy evaluated at `origin/main`: `{self.newer_main_commit}`",
            )
            .replace("\n", "\r\n")
        )
        for label, expected_notes, existing_body, run_id, status, conclusion in (
            ("standard", self.verified_body, self.verified_body, 12345, "completed", "success"),
            ("different_run_and_crlf", self.verified_body, different_run_body, 98765, "in_progress", None),
        ):
            with self.subTest(case=label):
                self.notes_file.write_text(expected_notes, encoding="utf-8")
                self.log_file.write_text("", encoding="utf-8")
                payload = self._write_release_json(existing_body)
                run_payload = self._write_run_json(run_id, status=status, conclusion=conclusion)
                self._install_fake_gh(
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
                    f'if [[ "$1" == "api" && "$2" == "repos/ferrum-edge/ferrum-contracts/actions/runs/{run_id}" ]]; then\n'
                    f'  cat "{run_payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
                    f'  cat "{payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'echo "unexpected call: $*" >&2\n'
                    'exit 99\n'
                )
                res = self._run_create()
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertIn("already exists with verified evidence", res.stdout)
                log = self.log_file.read_text(encoding="utf-8")
                self.assertIn(
                    f"api repos/ferrum-edge/ferrum-contracts/releases/tags/{WORKFLOW_FIXTURE_TAG}",
                    log,
                )
                self.assertIn(
                    f"api repos/ferrum-edge/ferrum-contracts/actions/runs/{run_id}",
                    log,
                )
                self.assertNotIn("release create", log)

    def test_skips_when_principal_renamed_after_original_release_snapshot(self) -> None:
        # Advance origin/main by renaming the signer principal in docs/allowed_signers while
        # keeping the exact same public key. Existing release recorded the pre-rename principal
        # verified at WORKFLOW_FIXTURE_COMMIT; rerun evaluates under the post-rename principal.
        subprocess.run(["git", "checkout", "-q", "main"], cwd=self.repo, env=self.git_env, check=True)
        allowed_path = self.repo / "docs" / "allowed_signers"
        allowed_path.write_text(
            allowed_path.read_text(encoding="utf-8").replace(
                "fixture@example.invalid", "renamed@example.invalid"
            ),
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "docs/allowed_signers"], cwd=self.repo, env=self.git_env, check=True)
        subprocess.run(
            ["git", "commit", "-q", "-m", "Rename signer principal"],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        renamed_main = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, env=self.git_env, text=True
        ).strip()
        subprocess.run(
            ["git", "update-ref", "refs/remotes/origin/main", renamed_main],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        subprocess.run(
            ["git", "checkout", "-q", "--detach", WORKFLOW_FIXTURE_COMMIT],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )

        current_sig_line = WORKFLOW_FIXTURE_SIG_LINE.replace(
            "fixture@example.invalid", "renamed@example.invalid"
        )
        current_expected_notes = (
            self.verified_body.replace(
                f"- Trust-policy commit (`docs/allowed_signers`): `{WORKFLOW_FIXTURE_COMMIT}`",
                f"- Trust-policy commit (`docs/allowed_signers`): `{renamed_main}`",
            )
            .replace(
                f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`",
                f"- Policy evaluated at `origin/main`: `{renamed_main}`",
            )
            .replace(WORKFLOW_FIXTURE_SIG_LINE, current_sig_line)
        )
        self.notes_file.write_text(current_expected_notes, encoding="utf-8")
        self.log_file.write_text("", encoding="utf-8")
        payload = self._write_release_json(self.verified_body)
        run_payload = self._write_run_json(12345)
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" && "$2" == "repos/ferrum-edge/ferrum-contracts/actions/runs/12345" ]]; then\n'
            f'  cat "{run_payload}"\n'
            '  exit 0\n'
            'fi\n'
            'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
            f'  cat "{payload}"\n'
            '  exit 0\n'
            'fi\n'
            'exit 99\n'
        )
        res = self._run_create(verify_sig_line=current_sig_line)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("already exists with verified evidence", res.stdout)
        self.assertNotIn("release create", self.log_file.read_text(encoding="utf-8"))

    def test_fails_when_existing_release_has_fabricated_policy_or_run_provenance(self) -> None:
        # Also test a historical origin/main snapshot where the fixture key was revoked before
        # a later commit un-revoked it: current origin/main accepts the key, but verification
        # against the recorded snapshot must fail closed.
        subprocess.run(["git", "checkout", "-q", "main"], cwd=self.repo, env=self.git_env, check=True)
        signer_pub = (WORKFLOW_FIXTURE / "signer.pub").read_text(encoding="utf-8")
        (self.repo / "docs" / "revoked_signers").write_text(signer_pub, encoding="utf-8")
        subprocess.run(["git", "add", "docs/revoked_signers"], cwd=self.repo, env=self.git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Revoke key"], cwd=self.repo, env=self.git_env, check=True)
        revoked_snapshot = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, env=self.git_env, text=True
        ).strip()
        (self.repo / "docs" / "revoked_signers").write_bytes(
            (WORKFLOW_FIXTURE / "revoked_signers").read_bytes()
        )
        subprocess.run(["git", "add", "docs/revoked_signers"], cwd=self.repo, env=self.git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "Restore revoked_signers"], cwd=self.repo, env=self.git_env, check=True)
        restored_main = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, env=self.git_env, text=True
        ).strip()
        subprocess.run(
            ["git", "checkout", "-q", "-b", "merged-side-branch", WORKFLOW_FIXTURE_COMMIT],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        (self.repo / "side-note.txt").write_text("side branch commit\n", encoding="utf-8")
        subprocess.run(["git", "add", "side-note.txt"], cwd=self.repo, env=self.git_env, check=True)
        subprocess.run(
            ["git", "commit", "-q", "-m", "Side branch commit"],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        side_branch_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, env=self.git_env, text=True
        ).strip()
        # Shadow short ref name "origin/main" with a tag pointing to the side branch;
        # rerun checks must resolve refs/remotes/origin/main rather than refs/tags/origin/main.
        subprocess.run(
            ["git", "update-ref", "refs/tags/origin/main", side_branch_commit],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        subprocess.run(["git", "checkout", "-q", "main"], cwd=self.repo, env=self.git_env, check=True)
        subprocess.run(
            ["git", "merge", "-q", "--no-ff", "merged-side-branch", "-m", "Merge side branch"],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        merged_main = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, env=self.git_env, text=True
        ).strip()
        subprocess.run(
            ["git", "update-ref", "refs/remotes/origin/main", merged_main],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )
        subprocess.run(
            ["git", "checkout", "-q", "--detach", WORKFLOW_FIXTURE_COMMIT],
            cwd=self.repo,
            env=self.git_env,
            check=True,
        )

        valid_run = self._write_run_json(12345, filename="valid_run.json")
        # Positive check with shadowing refs/tags/origin/main present: a first-parent commit on
        # refs/remotes/origin/main (not on the shadowing tag) must still pass.
        shadowed_ok_body = self.verified_body.replace(
            f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`",
            f"- Policy evaluated at `origin/main`: `{self.newer_main_commit}`",
        )
        self.notes_file.write_text(self.verified_body, encoding="utf-8")
        self.log_file.write_text("", encoding="utf-8")
        shadowed_ok_payload = self._write_release_json(shadowed_ok_body)
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" && "$2" == "repos/ferrum-edge/ferrum-contracts/actions/runs/12345" ]]; then\n'
            f'  cat "{valid_run}"\n'
            '  exit 0\n'
            'fi\n'
            'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
            f'  cat "{shadowed_ok_payload}"\n'
            '  exit 0\n'
            'fi\n'
            'exit 99\n'
        )
        shadowed_ok_res = self._run_create()
        self.assertEqual(
            shadowed_ok_res.returncode, 0, shadowed_ok_res.stdout + shadowed_ok_res.stderr
        )
        self.assertIn("already exists with verified evidence", shadowed_ok_res.stdout)

        cases: list[tuple[str, str, Path | None, int]] = [
            (
                "annotated_tag_sha_as_origin_main",
                self.verified_body.replace(
                    f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`",
                    f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_TAG_OBJECT}`",
                ),
                valid_run,
                12345,
            ),
            (
                "side_branch_commit_as_origin_main",
                self.verified_body.replace(
                    f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`",
                    f"- Policy evaluated at `origin/main`: `{side_branch_commit}`",
                ),
                valid_run,
                12345,
            ),
            (
                "fabricated_principal_at_recorded_snapshot",
                self.verified_body.replace(
                    "fixture@example.invalid",
                    "former-principal@example.invalid",
                ),
                valid_run,
                12345,
            ),
            (
                "revoked_at_recorded_snapshot",
                self.verified_body.replace(
                    f"- Revocation-policy commit (`docs/revoked_signers`): `{WORKFLOW_FIXTURE_COMMIT}`",
                    f"- Revocation-policy commit (`docs/revoked_signers`): `{revoked_snapshot}`",
                ).replace(
                    f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`",
                    f"- Policy evaluated at `origin/main`: `{revoked_snapshot}`",
                ),
                valid_run,
                12345,
            ),
            (
                "fabricated_origin_main_sha",
                self.verified_body.replace(
                    f"- Policy evaluated at `origin/main`: `{WORKFLOW_FIXTURE_COMMIT}`",
                    "- Policy evaluated at `origin/main`: `" + ("1" * 40) + "`",
                ),
                valid_run,
                12345,
            ),
            (
                "mismatched_trust_policy_sha",
                self.verified_body.replace(
                    f"- Trust-policy commit (`docs/allowed_signers`): `{WORKFLOW_FIXTURE_COMMIT}`",
                    f"- Trust-policy commit (`docs/allowed_signers`): `{self.newer_main_commit}`",
                ),
                valid_run,
                12345,
            ),
            (
                "mismatched_revoked_policy_sha",
                self.verified_body.replace(
                    f"- Revocation-policy commit (`docs/revoked_signers`): `{WORKFLOW_FIXTURE_COMMIT}`",
                    f"- Revocation-policy commit (`docs/revoked_signers`): `{self.newer_main_commit}`",
                ),
                valid_run,
                12345,
            ),
            (
                "leading_zero_run_id",
                self.verified_body.replace("/actions/runs/12345", "/actions/runs/012345"),
                valid_run,
                12345,
            ),
            ("run_id_404", self.verified_body, None, 12345),
            (
                "wrong_workflow_path",
                self.verified_body,
                self._write_run_json(
                    12345, path=".github/workflows/validate.yml", filename="wrong_path.json"
                ),
                12345,
            ),
            (
                "wrong_event",
                self.verified_body,
                self._write_run_json(12345, event="workflow_dispatch", filename="wrong_event.json"),
                12345,
            ),
            (
                "wrong_head_branch",
                self.verified_body,
                self._write_run_json(12345, head_branch="main", filename="wrong_branch.json"),
                12345,
            ),
            (
                "wrong_head_sha",
                self.verified_body,
                self._write_run_json(
                    12345, head_sha=self.newer_main_commit, filename="wrong_sha.json"
                ),
                12345,
            ),
            (
                "failed_workflow_run",
                self.verified_body,
                self._write_run_json(
                    12345, status="completed", conclusion="failure", filename="failed_run.json"
                ),
                12345,
            ),
            (
                "queued_workflow_run",
                self.verified_body,
                self._write_run_json(
                    12345, status="queued", conclusion=None, filename="queued_run.json"
                ),
                12345,
            ),
            (
                "bool_run_id_coercion",
                self.verified_body.replace("/actions/runs/12345", "/actions/runs/1"),
                self._write_run_json(True, filename="bool_id.json"),
                1,
            ),
        ]
        for label, body, run_payload, run_id in cases:
            with self.subTest(case=label):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                self.log_file.write_text("", encoding="utf-8")
                payload = self._write_release_json(body)
                if run_payload is None:
                    run_handler = '  echo "gh: Not Found (HTTP 404)" >&2\n  exit 1\n'
                else:
                    run_handler = f'  cat "{run_payload}"\n  exit 0\n'
                self._install_fake_gh(
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
                    f'if [[ "$1" == "api" && "$2" == "repos/ferrum-edge/ferrum-contracts/actions/runs/{run_id}" ]]; then\n'
                    + run_handler
                    + 'fi\n'
                    'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
                    f'  cat "{payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'exit 99\n'
                )
                res = self._run_create()
                self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertIn("lacks verified evidence", res.stdout + res.stderr)
                self.assertNotIn("release create", self.log_file.read_text(encoding="utf-8"))

    def test_fails_when_existing_release_lacks_or_mismatches_evidence(self) -> None:
        unrelated_sig = self.verified_body.replace(
            "SHA256:7ovn8OQSR+xtNx+cgIaWriACKPFtIzuZck6vsgyUxSg",
            "SHA256:UNRELATEDFINGERPRINT00000000000000000000000",
        )
        sig_extra_char = self.verified_body.replace(
            WORKFLOW_FIXTURE_SIG_LINE,
            WORKFLOW_FIXTURE_SIG_LINE + "A",
        )
        tampered_record = self.evidence_block + "\n---\n\n# Tampered release record\n"
        literal_sha_placeholder = self.verified_body.replace(
            f"- Trust-policy commit (`docs/allowed_signers`): `{WORKFLOW_FIXTURE_COMMIT}`",
            "- Trust-policy commit (`docs/allowed_signers`): <sha>",
        )
        literal_run_placeholder = self.verified_body.replace(
            "- Validation and publication workflow run: https://github.com/ferrum-edge/ferrum-contracts/actions/runs/12345",
            "- Validation and publication workflow run: <run>",
        )
        unicode_line_sep = self.verified_body.replace(
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\n",
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\u2028",
        )
        fake_heading_after_comment = self.verified_body.replace(
            "## Release verification evidence",
            "<!-- comment\n--> ## Release verification evidence",
        )
        cases = (
            ("missing_evidence", "# Unverified manual release notes\n", WORKFLOW_FIXTURE_TAG, False, False),
            ("wrong_tag_object", self.verified_body.replace(WORKFLOW_FIXTURE_TAG_OBJECT, "0" * 40), WORKFLOW_FIXTURE_TAG, False, False),
            ("wrong_signer_fingerprint", unrelated_sig, WORKFLOW_FIXTURE_TAG, False, False),
            ("sig_extra_char", sig_extra_char, WORKFLOW_FIXTURE_TAG, False, False),
            ("tampered_record", tampered_record, WORKFLOW_FIXTURE_TAG, False, False),
            ("literal_sha_placeholder", literal_sha_placeholder, WORKFLOW_FIXTURE_TAG, False, False),
            ("literal_run_placeholder", literal_run_placeholder, WORKFLOW_FIXTURE_TAG, False, False),
            ("unicode_line_sep", unicode_line_sep, WORKFLOW_FIXTURE_TAG, False, False),
            ("fake_heading_after_comment", fake_heading_after_comment, WORKFLOW_FIXTURE_TAG, False, False),
            ("draft_release", self.verified_body, WORKFLOW_FIXTURE_TAG, True, False),
            ("prerelease_release", self.verified_body, WORKFLOW_FIXTURE_TAG, False, True),
            ("mismatched_tag_name", self.verified_body, "contracts-edge-9.9.9", False, False),
        )
        for label, body, tag_name, draft, prerelease in cases:
            with self.subTest(case=label):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                self.log_file.write_text("", encoding="utf-8")
                payload = self._write_release_json(
                    body, tag_name=tag_name, draft=draft, prerelease=prerelease
                )
                self._install_fake_gh(
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
                    'if [[ "$1" == "api" ]]; then\n'
                    f'  cat "{payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'exit 99\n'
                )
                res = self._run_create()
                self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertIn("lacks verified evidence", res.stdout + res.stderr)
                self.assertNotIn("release create", self.log_file.read_text(encoding="utf-8"))

    def test_fails_when_tag_endpoint_404s_but_draft_exists_in_releases_list(self) -> None:
        list_payload = self.root / "releases_list_with_draft.json"
        list_payload.write_text(
            json.dumps(
                [
                    [{"id": 1, "tag_name": "contracts-edge-1.0.0", "draft": False, "prerelease": False}],
                    [{"id": 42, "tag_name": WORKFLOW_FIXTURE_TAG, "draft": True, "prerelease": False}],
                ]
            ),
            encoding="utf-8",
        )
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
            '  echo "gh: Not Found (HTTP 404)" >&2\n'
            '  exit 1\n'
            'fi\n'
            'if [[ "$1" == "api" && "$*" == *"--paginate --slurp"* && "$*" == *"/releases?per_page=100"* ]]; then\n'
            f'  cat "{list_payload}"\n'
            '  exit 0\n'
            'fi\n'
            'exit 99\n'
        )
        res = self._run_create()
        self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("Existing draft, prerelease, or duplicate release(s)", res.stdout + res.stderr)
        self.assertNotIn("release create", self.log_file.read_text(encoding="utf-8"))

    def test_retries_by_tag_when_published_release_appears_during_404_list_check(self) -> None:
        list_payload = self.root / "releases_list_with_published.json"
        list_payload.write_text(
            json.dumps(
                [
                    [{"id": 9, "tag_name": None, "draft": True, "prerelease": False}],
                    [{"id": 43, "tag_name": WORKFLOW_FIXTURE_TAG, "draft": False, "prerelease": False}],
                ]
            ),
            encoding="utf-8",
        )
        for label, body, expect_ok in (
            ("valid_evidence", self.verified_body, True),
            ("invalid_evidence", "# Unverified published race\n", False),
        ):
            with self.subTest(case=label):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                self.log_file.write_text("", encoding="utf-8")
                state_file = self.root / f"tag_race_state_{label}"
                tag_payload = self._write_release_json(body)
                run_payload = self._write_run_json(12345)
                self._install_fake_gh(
                    f'STATE="{state_file}"\n'
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
                    'if [[ "$1" == "api" && "$2" == "repos/ferrum-edge/ferrum-contracts/actions/runs/12345" ]]; then\n'
                    f'  cat "{run_payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
                    '  if [[ ! -f "$STATE" ]]; then\n'
                    '    touch "$STATE"\n'
                    '    echo "gh: Not Found (HTTP 404)" >&2\n'
                    '    exit 1\n'
                    '  fi\n'
                    f'  cat "{tag_payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'if [[ "$1" == "api" && "$*" == *"--paginate --slurp"* && "$*" == *"/releases?per_page=100"* ]]; then\n'
                    f'  cat "{list_payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'exit 99\n'
                )
                res = self._run_create()
                if expect_ok:
                    self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                    self.assertIn("already exists with verified evidence", res.stdout)
                else:
                    self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
                    self.assertIn("lacks verified evidence", res.stdout + res.stderr)
                self.assertNotIn("release create", self.log_file.read_text(encoding="utf-8"))

    def test_fails_closed_on_malformed_releases_list_after_404(self) -> None:
        malformed_cases = (
            ("empty_outer_list", []),
            ("null_and_unexpected_object", [[None, {"unexpected": True}]]),
            ("unwrapped_object_page", [{"tag_name": "contracts-edge-1.0.0", "draft": False, "prerelease": False}]),
            ("published_empty_tag_name", [[{"tag_name": "", "draft": False, "prerelease": False}]]),
            ("published_whitespace_tag_name", [[{"tag_name": "   ", "draft": False, "prerelease": False}]]),
            ("non_bool_draft", [[{"tag_name": "contracts-edge-1.0.0", "draft": "false", "prerelease": False}]]),
        )
        for label, payload_obj in malformed_cases:
            with self.subTest(case=label):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                self.log_file.write_text("", encoding="utf-8")
                list_payload = self.root / f"malformed_list_{label}.json"
                list_payload.write_text(json.dumps(payload_obj), encoding="utf-8")
                self._install_fake_gh(
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
                    'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
                    '  echo "gh: Not Found (HTTP 404)" >&2\n'
                    '  exit 1\n'
                    'fi\n'
                    'if [[ "$1" == "api" && "$*" == *"/releases?per_page=100"* ]]; then\n'
                    f'  cat "{list_payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'exit 99\n'
                )
                res = self._run_create()
                self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertIn("Failed to query existing GitHub Release", res.stdout + res.stderr)
                self.assertNotIn("release create", self.log_file.read_text(encoding="utf-8"))

    def test_fails_closed_when_draft_list_query_errors_after_404(self) -> None:
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
            '  echo "gh: Not Found (HTTP 404)" >&2\n'
            '  exit 1\n'
            'fi\n'
            'if [[ "$1" == "api" && "$*" == *"/releases?per_page=100"* ]]; then\n'
            '  echo "gh: Internal Server Error (HTTP 500)" >&2\n'
            '  exit 1\n'
            'fi\n'
            'exit 99\n'
        )
        res = self._run_create()
        self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("Failed to query existing GitHub Release", res.stdout + res.stderr)
        self.assertNotIn("release create", self.log_file.read_text(encoding="utf-8"))

    def test_creates_release_when_api_returns_404(self) -> None:
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
            '  echo "gh: Not Found (HTTP 404)" >&2\n'
            '  exit 1\n'
            'fi\n'
            'if [[ "$1" == "api" && "$*" == *"--paginate --slurp"* && "$*" == *"/releases?per_page=100"* ]]; then\n'
            '  echo "[[]]"\n'
            '  exit 0\n'
            'fi\n'
            'if [[ "$1" == "release" && "$2" == "create" ]]; then\n'
            f'  echo "https://github.com/ferrum-edge/ferrum-contracts/releases/tag/{WORKFLOW_FIXTURE_TAG}"\n'
            '  exit 0\n'
            'fi\n'
            'exit 99\n'
        )
        res = self._run_create()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        log = self.log_file.read_text(encoding="utf-8")
        self.assertIn(
            f"release create {WORKFLOW_FIXTURE_TAG} --repo ferrum-edge/ferrum-contracts "
            f"--verify-tag --latest --title {WORKFLOW_FIXTURE_TAG} --notes-file {self.notes_file}",
            log,
        )

    def test_out_of_order_publication_does_not_move_latest_backwards(self) -> None:
        state_file = self.root / "published_releases.json"
        # Seed page 1 with higher-version draft and prerelease entries, which must be
        # excluded from Latest comparisons, and append newly created stable releases onto
        # page 2 so multi-page pagination is exercised.
        state_file.write_text(
            json.dumps(
                [
                    [
                        {"tag_name": "contracts-edge-9.9.9", "draft": True, "prerelease": False},
                        {"tag_name": "contracts-edge-9.9.8", "draft": False, "prerelease": True},
                    ],
                    [],
                ]
            ),
            encoding="utf-8",
        )
        self._install_fake_gh(
            f'STATE="{state_file}"\n'
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" && "$*" == *"/releases/tags/"* ]]; then\n'
            '  echo "gh: Not Found (HTTP 404)" >&2\n'
            '  exit 1\n'
            'fi\n'
            'if [[ "$1" == "api" && "$*" == *"--paginate --slurp"* && "$*" == *"/releases?per_page=100"* ]]; then\n'
            '  cat "$STATE"\n'
            '  exit 0\n'
            'fi\n'
            'if [[ "$1" == "release" && "$2" == "create" ]]; then\n'
            '  tag="$3"\n'
            '  STATE="$STATE" TAG="$tag" python3 -I - <<\'PY\'\n'
            'import json, os\n'
            'pages = json.load(open(os.environ["STATE"], encoding="utf-8"))\n'
            'pages[1].append({"tag_name": os.environ["TAG"], "draft": False, "prerelease": False})\n'
            'json.dump(pages, open(os.environ["STATE"], "w", encoding="utf-8"))\n'
            'PY\n'
            '  echo "https://github.com/ferrum-edge/ferrum-contracts/releases/tag/${tag}"\n'
            '  exit 0\n'
            'fi\n'
            'exit 99\n'
        )
        # 1.0.2 published first -> ignores higher draft/prerelease -> --latest.
        # 1.0.1 and 1.0.1-r2 published after 1.0.2 (on page 2) -> --latest=false.
        # 1.0.2-r9 published after 1.0.2 -> higher revision -> --latest.
        # 1.0.2-r10 published after 1.0.2-r9 -> numeric 10 > 9 -> --latest.
        # 1.0.2-r8 published after 1.0.2-r10 -> numeric 8 < 10 -> --latest=false.
        sequence = (
            ("contracts-edge-1.0.2", "--latest"),
            ("contracts-edge-1.0.1", "--latest=false"),
            ("contracts-edge-1.0.1-r2", "--latest=false"),
            ("contracts-edge-1.0.2-r9", "--latest"),
            ("contracts-edge-1.0.2-r10", "--latest"),
            ("contracts-edge-1.0.2-r8", "--latest=false"),
        )
        for tag, expected_flag in sequence:
            with self.subTest(tag=tag):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                self.log_file.write_text("", encoding="utf-8")
                res = self._run_create(tag=tag)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                log = self.log_file.read_text(encoding="utf-8")
                self.assertIn(
                    f"release create {tag} --repo ferrum-edge/ferrum-contracts "
                    f"--verify-tag {expected_flag} --title {tag} --notes-file {self.notes_file}",
                    log,
                )

    def test_fails_closed_on_non_404_api_error(self) -> None:
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'echo "gh: Internal Server Error (HTTP 500)" >&2\n'
            'exit 1\n'
        )
        res = self._run_create()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Failed to query existing GitHub Release", res.stdout + res.stderr)
        self.assertNotIn("release create", self.log_file.read_text(encoding="utf-8"))

    def test_handles_concurrent_creation_race_when_evidence_matches(self) -> None:
        different_run_body = self.verified_body.replace("/actions/runs/12345", "/actions/runs/77777")
        for label, existing_body, run_id, status, conclusion in (
            ("standard", self.verified_body, 12345, "completed", "success"),
            ("different_run", different_run_body, 77777, "in_progress", None),
        ):
            with self.subTest(case=label):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                state_file = self.root / f"api_calls_ok_{label}"
                payload = self._write_release_json(existing_body)
                run_payload = self._write_run_json(run_id, status=status, conclusion=conclusion)
                self._install_fake_gh(
                    f'STATE="{state_file}"\n'
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
                    f'if [[ "$1" == "api" && "$2" == "repos/ferrum-edge/ferrum-contracts/actions/runs/{run_id}" ]]; then\n'
                    f'  cat "{run_payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'if [[ "$1" == "api" && "$*" == *"/releases?per_page=100"* ]]; then\n'
                    '  echo "[[]]"\n'
                    '  exit 0\n'
                    'fi\n'
                    'if [[ "$1" == "api" ]]; then\n'
                    '  if [[ ! -f "$STATE" ]]; then\n'
                    '    touch "$STATE"\n'
                    '    echo "gh: Not Found (HTTP 404)" >&2\n'
                    '    exit 1\n'
                    '  fi\n'
                    f'  cat "{payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'echo "gh: Validation Failed (HTTP 422): already_exists" >&2\n'
                    'exit 1\n'
                )
                res = self._run_create()
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertIn("already exists with verified evidence", res.stdout)

    def test_fails_on_concurrent_creation_race_with_invalid_existing_release(self) -> None:
        sig_extra_char = self.verified_body.replace(
            WORKFLOW_FIXTURE_SIG_LINE,
            WORKFLOW_FIXTURE_SIG_LINE + "A",
        )
        cases = (
            ("missing_evidence", "# Unverified race release\n", WORKFLOW_FIXTURE_TAG, False, False),
            ("sig_extra_char", sig_extra_char, WORKFLOW_FIXTURE_TAG, False, False),
            ("draft_release", self.verified_body, WORKFLOW_FIXTURE_TAG, True, False),
            ("prerelease_release", self.verified_body, WORKFLOW_FIXTURE_TAG, False, True),
            ("mismatched_tag_name", self.verified_body, "contracts-edge-9.9.9", False, False),
        )
        for label, body, tag_name, draft, prerelease in cases:
            with self.subTest(case=label):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                state_file = self.root / f"api_calls_{label}"
                payload = self._write_release_json(
                    body, tag_name=tag_name, draft=draft, prerelease=prerelease
                )
                self._install_fake_gh(
                    f'STATE="{state_file}"\n'
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
                    'if [[ "$1" == "api" && "$*" == *"/releases?per_page=100"* ]]; then\n'
                    '  echo "[[]]"\n'
                    '  exit 0\n'
                    'fi\n'
                    'if [[ "$1" == "api" ]]; then\n'
                    '  if [[ ! -f "$STATE" ]]; then\n'
                    '    touch "$STATE"\n'
                    '    echo "gh: Not Found (HTTP 404)" >&2\n'
                    '    exit 1\n'
                    '  fi\n'
                    f'  cat "{payload}"\n'
                    '  exit 0\n'
                    'fi\n'
                    'echo "gh: Validation Failed (HTTP 422): already_exists" >&2\n'
                    'exit 1\n'
                )
                res = self._run_create()
                self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertIn("lacks verified evidence", res.stdout + res.stderr)

    def test_fails_when_release_create_fails_and_release_does_not_exist(self) -> None:
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" && "$*" == *"/releases?per_page=100"* ]]; then\n'
            '  echo "[[]]"\n'
            '  exit 0\n'
            'fi\n'
            'if [[ "$1" == "api" ]]; then\n'
            '  echo "gh: Not Found (HTTP 404)" >&2\n'
            '  exit 1\n'
            'fi\n'
            'echo "gh: tag does not exist" >&2\n'
            'exit 1\n'
        )
        res = self._run_create()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Failed to create GitHub Release", res.stdout + res.stderr)

    def test_fails_when_notes_file_missing(self) -> None:
        missing = self.runner_temp / "missing.md"
        res = self._run_create(notes_file=missing)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("missing or empty", res.stdout + res.stderr)

    def test_assembled_notes_flow_end_to_end_through_create_and_idempotent_rerun(self) -> None:
        repo = self.root / "e2e-repo"
        repo.mkdir()
        gh_output = self.root / "e2e_github_output"
        gh_output.write_text("", encoding="utf-8")
        verify_env = {
            "PATH": os.defpath + os.pathsep + os.environ.get("PATH", ""),
            "LANG": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "RUNNER_TEMP": str(self.runner_temp),
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_REPOSITORY": "ferrum-edge/ferrum-contracts",
            "GITHUB_RUN_ID": "54321",
            "GITHUB_OUTPUT": str(gh_output),
            "GITHUB_REF_TYPE": "tag",
            "GITHUB_REF_NAME": WORKFLOW_FIXTURE_TAG,
            "GITHUB_REF": f"refs/tags/{WORKFLOW_FIXTURE_TAG}",
            "GITHUB_SHA": WORKFLOW_FIXTURE_COMMIT,
        }
        _populate_signed_fixture_repo(repo, verify_env)

        verify_res = subprocess.run(
            ["bash", "-c", self.publish_verify_script],
            cwd=repo,
            env=verify_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(verify_res.returncode, 0, verify_res.stdout + verify_res.stderr)
        outputs = dict(
            line.split("=", 1)
            for line in gh_output.read_text(encoding="utf-8").splitlines()
            if line
        )
        published_notes = Path(outputs["notes_file"]).read_text(encoding="utf-8")
        captured_json = self.root / "captured_release.json"
        e2e_run_json = self._write_run_json(54321, filename="e2e_run.json")

        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" && "$2" == "repos/ferrum-edge/ferrum-contracts/actions/runs/54321" ]]; then\n'
            f'  cat "{e2e_run_json}"\n'
            '  exit 0\n'
            'fi\n'
            'if [[ "$1" == "api" && "$*" == *"/releases?per_page=100"* ]]; then\n'
            '  echo "[[]]"\n'
            '  exit 0\n'
            'fi\n'
            'if [[ "$1" == "api" ]]; then\n'
            f'  if [[ -f "{captured_json}" ]]; then\n'
            f'    cat "{captured_json}"\n'
            '    exit 0\n'
            '  fi\n'
            '  echo "gh: Not Found (HTTP 404)" >&2\n'
            '  exit 1\n'
            'fi\n'
            'if [[ "$1" == "release" && "$2" == "create" ]]; then\n'
            '  notes_arg=""\n'
            '  while [[ $# -gt 0 ]]; do\n'
            '    if [[ "$1" == "--notes-file" ]]; then notes_arg="$2"; shift 2; continue; fi\n'
            '    shift\n'
            '  done\n'
            f'  NOTES_ARG="$notes_arg" OUT_JSON="{captured_json}" python3 -I - <<\'PY\'\n'
            'import json, os\n'
            'body = open(os.environ["NOTES_ARG"], encoding="utf-8").read()\n'
            'json.dump({"tag_name": "contracts-edge-0.0.1", "draft": False, "prerelease": False, "html_url": "https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-0.0.1", "body": body}, open(os.environ["OUT_JSON"], "w", encoding="utf-8"))\n'
            'PY\n'
            '  exit 0\n'
            'fi\n'
            'exit 99\n'
        )

        # First run creates the release from the assembled notes.
        create_res = self._run_create(
            tag=outputs["tag_name"],
            tag_object=outputs["tag_object"],
            tag_commit=outputs["tag_commit"],
            verify_sig_line=outputs["verify_sig_line"],
            notes_file=Path(outputs["notes_file"]),
            cwd=repo,
        )
        self.assertEqual(create_res.returncode, 0, create_res.stdout + create_res.stderr)
        self.assertEqual(
            json.loads(captured_json.read_text(encoding="utf-8"))["body"],
            published_notes,
        )

        # Re-assemble notes and re-run create: must skip idempotently with verified evidence.
        Path(outputs["notes_file"]).write_text(published_notes, encoding="utf-8")
        rerun_res = self._run_create(
            tag=outputs["tag_name"],
            tag_object=outputs["tag_object"],
            tag_commit=outputs["tag_commit"],
            verify_sig_line=outputs["verify_sig_line"],
            notes_file=Path(outputs["notes_file"]),
            cwd=repo,
        )
        self.assertEqual(rerun_res.returncode, 0, rerun_res.stdout + rerun_res.stderr)
        self.assertIn("already exists with verified evidence", rerun_res.stdout)


if __name__ == "__main__":
    unittest.main()
