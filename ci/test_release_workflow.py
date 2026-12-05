"""Offline tests for .github/workflows/release.yml.

Validates workflow pinning, least-privilege permissions, fail-closed and
happy-path tag verification, commit-pinned Markdown link rewriting, release
notes assembly, and idempotent GitHub Release creation using only the Python
standard library, git, bash, and inert public fixtures. No network access,
key generation, private keys, or SSH agent are used.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE_WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"
VALIDATE_WORKFLOW = ROOT / ".github" / "workflows" / "validate.yml"
SIGNING_FIXTURE = ROOT / "ci" / "testdata" / "release-signing"
WORKFLOW_FIXTURE = ROOT / "ci" / "testdata" / "release-workflow"
WORKFLOW_FIXTURE_TAG = "contracts-edge-0.0.1"
WORKFLOW_FIXTURE_TREE = "c13242abc0faffde99f3a8112615cf6cb36aad62"
WORKFLOW_FIXTURE_COMMIT = "3e1df75a20e93a88fa80150ed749b7899f103384"
WORKFLOW_FIXTURE_TAG_OBJECT = "9368a97a8a5dc7b37f8778842f7bd6cb57c92786"
WORKFLOW_FIXTURE_SIG_LINE = (
    'Good "git" signature for fixture@example.invalid with ED25519 key '
    "SHA256:D0KDCrtk6lig4typnetgH3pcZkApj2fRlG6z/MZfJzg"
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
        self.assertEqual(publish_job["permissions"], {"contents": "write"})
        self.assertNotIn("env", verify_job)
        self.assertNotIn("env", publish_job)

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
        for job_name, job in self.release["jobs"].items():
            for step in job["steps"]:
                run_script = step.get("run")
                if run_script:
                    with self.subTest(job=job_name, step=step.get("name")):
                        self.assertNotIn("${{", run_script)
                env = step.get("env", {})
                if "GH_TOKEN" in env:
                    self.assertEqual(job_name, "publish-release")
                    self.assertEqual(step.get("name"), "Create GitHub Release")

    def test_validation_and_publish_commands(self) -> None:
        verify_steps = self.release["jobs"]["verify-and-validate"]["steps"]
        install_step = _find_step(
            self.release["jobs"]["verify-and-validate"],
            "Install the hash-pinned validator",
        )
        self.assertIn("--no-deps", install_step["run"])
        self.assertIn("--only-binary=:all:", install_step["run"])
        self.assertIn("--require-hashes", install_step["run"])
        self.assertIn("-r ci/requirements.txt", install_step["run"])

        all_verify_runs = "\n".join(s.get("run", "") for s in verify_steps)
        self.assertIn("-I -m unittest discover -s ci -p 'test_*.py' -v", all_verify_runs)
        self.assertIn("-I ci/validate.py --fetch-openapi", all_verify_runs)

        create_step = _find_step(
            self.release["jobs"]["publish-release"], "Create GitHub Release"
        )
        self.assertIn("gh release create", create_step["run"])
        self.assertIn("--verify-tag", create_step["run"])
        self.assertIn("--notes-file", create_step["run"])
        self.assertEqual(
            create_step["env"].get("TAG_OBJECT"), "${{ steps.verify.outputs.tag_object }}"
        )
        self.assertEqual(
            create_step["env"].get("TAG_COMMIT"), "${{ steps.verify.outputs.tag_commit }}"
        )
        self.assertEqual(
            create_step["env"].get("VERIFY_SIG_LINE"),
            "${{ steps.verify.outputs.verify_sig_line }}",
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
            f"[ref-doc]: {blob_prefix}/docs/release-process.md#tagging",
            notes,
        )
        # Protocol-relative, external, anchor, inline code (including longer backtick runs), and fenced code untouched.
        self.assertIn("[proto-rel](//example.invalid/path)", notes)
        self.assertIn("[external](https://example.invalid/docs)", notes)
        self.assertIn("[anchor](#details)", notes)
        self.assertIn("`[ignored](../release-signing.md)`", notes)
        self.assertIn("`quote `` [also-ignored](../release-signing.md)`", notes)
        self.assertIn("```markdown\n[fenced](../release-signing.md)\n```", notes)
        # Appended verification evidence.
        self.assertIn("## Release verification evidence", notes)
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

    def test_rewriter_closes_unclosed_fence_and_preserves_nested_backticks(self) -> None:
        sample = self.root / "unclosed.md"
        sample.write_text(
            "Inline `use `` with [kept](../release-signing.md)` and "
            "[dir](/docs?plain=1) and [root](/)\n"
            "````text\n"
            "[inside-unclosed](../release-signing.md)",
            encoding="utf-8",
        )
        env = dict(self.base_env)
        env["NOTES_SOURCE"] = str(sample)
        env["NOTES_REL_PATH"] = "docs/releases/contracts-edge-0.0.1.md"
        env["BASE_URL"] = "https://github.com/ferrum-edge/ferrum-contracts"
        env["TAG_COMMIT"] = WORKFLOW_FIXTURE_COMMIT
        res = subprocess.run(
            ["python3", "-I", "-c", self.rewriter_script],
            cwd=self.repo,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        tree_prefix = (
            f"https://github.com/ferrum-edge/ferrum-contracts/tree/{WORKFLOW_FIXTURE_COMMIT}"
        )
        self.assertIn("`use `` with [kept](../release-signing.md)`", res.stdout)
        self.assertIn(f"[dir]({tree_prefix}/docs?plain=1)", res.stdout)
        self.assertIn(f"[root]({tree_prefix})", res.stdout)
        self.assertIn("[inside-unclosed](../release-signing.md)\n````\n", res.stdout)

    def test_rewriter_handles_list_fences_indented_code_and_paragraph_backticks(self) -> None:
        def run_rewriter(content: str) -> str:
            sample = self.root / "sample.md"
            sample.write_text(content, encoding="utf-8")
            env = dict(self.base_env)
            env["NOTES_SOURCE"] = str(sample)
            env["NOTES_REL_PATH"] = "docs/releases/contracts-edge-0.0.1.md"
            env["BASE_URL"] = "https://github.com/ferrum-edge/ferrum-contracts"
            env["TAG_COMMIT"] = WORKFLOW_FIXTURE_COMMIT
            res = subprocess.run(
                ["python3", "-I", "-c", self.rewriter_script],
                cwd=self.repo,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True,
            )
            return res.stdout

        blob_prefix = (
            f"https://github.com/ferrum-edge/ferrum-contracts/blob/{WORKFLOW_FIXTURE_COMMIT}"
        )

        # 1. List-contained unclosed fence ends when the list ends; no bogus EOF fence.
        out1 = run_rewriter(
            "- item\n"
            "  ```text\n"
            "  [inside-list-fence](../release-signing.md)\n"
            "\n"
            "After list [pinned](../release-signing.md).\n"
        )
        self.assertIn("  [inside-list-fence](../release-signing.md)\n", out1)
        self.assertIn(
            f"After list [pinned]({blob_prefix}/docs/release-signing.md).\n",
            out1,
        )
        self.assertFalse(out1.rstrip("\n").endswith("```"))

        # 2. List-contained unclosed fence at EOF must not emit a column-0 opening fence.
        out2 = run_rewriter(
            "- item\n"
            "  ```text\n"
            "  [still-in-list](../release-signing.md)\n"
        )
        self.assertIn("  [still-in-list](../release-signing.md)\n", out2)
        self.assertFalse(out2.rstrip("\n").endswith("```"))

        # 3. Indented code block stays literal; unmatched backtick in para 1 does not hide para 2 link.
        out3 = run_rewriter(
            "Paragraph with unmatched ` backtick.\n"
            "\n"
            "    [indented-code](../release-signing.md)\n"
            "\n"
            "Next paragraph [guide](../release-signing.md) and `code`.\n"
        )
        self.assertIn("    [indented-code](../release-signing.md)\n", out3)
        self.assertIn(
            f"Next paragraph [guide]({blob_prefix}/docs/release-signing.md) and `code`.\n",
            out3,
        )

        # 4. Fence starting on list-marker line stays literal; Setext heading ends paragraph before indented code.
        out4 = run_rewriter(
            "- ```text\n"
            "  [inside-marker-fence](../release-signing.md)\n"
            "  ```\n"
            "\n"
            "Setext Title\n"
            "===\n"
            "    [after-setext-indented](../release-signing.md)\n"
        )
        self.assertIn("  [inside-marker-fence](../release-signing.md)\n", out4)
        self.assertIn("    [after-setext-indented](../release-signing.md)\n", out4)

        # 5. Wrapped link destination across a newline is still rewritten; unclosed HTML comment is closed.
        out5 = run_rewriter(
            "See [wrapped](\n"
            "  ../release-signing.md\n"
            ") and [wrapped-angle](\n"
            "  <../versioning.md#top>\n"
            ").\n"
            "\n"
            "<!-- unclosed comment with [ignored](../release-signing.md)\n"
        )
        self.assertIn(
            f"See [wrapped](\n  {blob_prefix}/docs/release-signing.md\n)",
            out5,
        )
        self.assertIn(
            f"[wrapped-angle](\n  <{blob_prefix}/docs/versioning.md#top>\n)",
            out5,
        )
        self.assertIn("<!-- unclosed comment with [ignored](../release-signing.md)\n-->\n", out5)

        # 6. List-contained unclosed HTML comment ends with the list item; no stray EOF closer.
        out6 = run_rewriter(
            "- item\n"
            "  <!-- unclosed inside list with [ignored](../release-signing.md)\n"
            "\n"
            "After list [pinned](../release-signing.md).\n"
        )
        self.assertIn("  <!-- unclosed inside list with [ignored](../release-signing.md)\n", out6)
        self.assertIn(
            f"After list [pinned]({blob_prefix}/docs/release-signing.md).\n",
            out6,
        )
        self.assertFalse(out6.rstrip("\n").endswith("-->"))

        # 7. Tilde-fenced code inside a block quote stays literal; wrapped ref link is rewritten.
        out7 = run_rewriter(
            "> ~~~text\n"
            "> [quoted-fenced](../release-signing.md)\n"
            "> ~~~\n"
            "\n"
            "See [guide].\n"
            "\n"
            "[guide]:\n"
            "  ../release-signing.md\n"
        )
        self.assertIn("> [quoted-fenced](../release-signing.md)\n", out7)
        self.assertIn(
            f"[guide]:\n  {blob_prefix}/docs/release-signing.md\n",
            out7,
        )

        # 8. `> ~~~` inside a top-level tilde fence is literal content, not a closer.
        out8 = run_rewriter(
            "~~~markdown\n"
            "> ~~~\n"
            "[still-fenced](../release-signing.md)\n"
        )
        self.assertIn("> ~~~\n[still-fenced](../release-signing.md)\n~~~\n", out8)

        # 9. Fence and HTML comment inside a blockquote nested under a list item stay literal.
        out9 = run_rewriter(
            "- > ~~~text\n"
            "  > [nested-fence](../release-signing.md)\n"
            "  > ~~~\n"
            "- > <!--\n"
            "  > [nested-comment](../release-signing.md)\n"
            "  > -->\n"
            "\n"
            "Outside [pinned](../release-signing.md).\n"
        )
        self.assertIn("  > [nested-fence](../release-signing.md)\n", out9)
        self.assertIn("  > [nested-comment](../release-signing.md)\n", out9)
        self.assertIn(
            f"Outside [pinned]({blob_prefix}/docs/release-signing.md).\n",
            out9,
        )

        # 10. Reference-shaped text inside a multiline code span stays literal.
        out10 = run_rewriter(
            "Start `multiline code\n"
            "[not-a-ref]: ../release-signing.md\n"
            "end`.\n"
        )
        self.assertIn("[not-a-ref]: ../release-signing.md\n", out10)

        # 11. Wrapped reference definition starting on a list-marker line is rewritten.
        out11 = run_rewriter(
            "- [list-guide]:\n"
            "  ../release-signing.md\n"
        )
        self.assertIn(
            f"- [list-guide]:\n  {blob_prefix}/docs/release-signing.md\n",
            out11,
        )

        # 12. Wrapped link inside a blockquote keeps the quote prefix and pins the target.
        out12 = run_rewriter(
            "> [Guide](\n"
            ">   ../release-signing.md)\n"
        )
        self.assertEqual(
            out12,
            f"> [Guide](\n>   {blob_prefix}/docs/release-signing.md)\n",
        )

        # 13. Wrapped ref candidate before a list-contained tilde fence must not consume the fence.
        out13 = run_rewriter(
            "- [guide]:\n"
            "  ~~~text\n"
            "  [literal](../release-signing.md)\n"
            "  ~~~\n"
        )
        self.assertIn("  ~~~text\n  [literal](../release-signing.md)\n  ~~~\n", out13)

        # 14. Ordered-list marker starting at 2 does not interrupt a paragraph / multiline code span.
        out14 = run_rewriter(
            "Start `code\n"
            "2. [literal](../release-signing.md)\n"
            "end`.\n"
        )
        self.assertIn("2. [literal](../release-signing.md)\n", out14)

        # 15. Thematic break ends paragraph state before indented code and reference definitions.
        out15 = run_rewriter(
            "Intro paragraph\n"
            "***\n"
            "    [indented](../release-signing.md)\n"
            "\n"
            "***\n"
            "[after-hr]: ../release-signing.md\n"
        )
        self.assertIn("    [indented](../release-signing.md)\n", out15)
        self.assertIn(f"[after-hr]: {blob_prefix}/docs/release-signing.md\n", out15)

        # 16. Sibling ordered-list items stay separate and 01. starts an ordered list.
        out16 = run_rewriter(
            "1. Item with unmatched ` backtick\n"
            "2. See [sibling](../release-signing.md) and `code`\n"
            "\n"
            "Paragraph with unmatched ` backtick\n"
            "01. See [zero-one](../release-signing.md) and `code`\n"
        )
        self.assertIn(
            f"2. See [sibling]({blob_prefix}/docs/release-signing.md) and `code`\n",
            out16,
        )
        self.assertIn(
            f"01. See [zero-one]({blob_prefix}/docs/release-signing.md) and `code`\n",
            out16,
        )

        # 17. Five spaces after a list marker starts an indented code block (CommonMark 5.2 rule 2).
        out17 = run_rewriter("-     [literal](../release-signing.md)\n")
        self.assertEqual(out17, "-     [literal](../release-signing.md)\n")

        # 18. Wrapped reference destination indented four spaces is pinned (CommonMark example 193).
        out18 = run_rewriter("[guide]:\n    ../release-signing.md\n")
        self.assertEqual(
            out18,
            f"[guide]:\n    {blob_prefix}/docs/release-signing.md\n",
        )

        # 19. Linked image pins both inner image src (raw) and outer link href (blob).
        raw_prefix = (
            f"https://github.com/ferrum-edge/ferrum-contracts/raw/{WORKFLOW_FIXTURE_COMMIT}"
        )
        out19 = run_rewriter("[![Diagram](../diagram.png)](../release-signing.md)\n")
        self.assertEqual(
            out19,
            f"[![Diagram]({raw_prefix}/docs/diagram.png)]({blob_prefix}/docs/release-signing.md)\n",
        )

        # 20. HTML <pre> block preserves literal links and closes at EOF so evidence stays visible.
        out20 = run_rewriter("<pre>\n[Literal](../release-signing.md)\n")
        self.assertEqual(out20, "<pre>\n[Literal](../release-signing.md)\n</pre>\n")
        out20b = run_rewriter("<pre>\n[Literal](../release-signing.md)\n</pre>\n")
        self.assertEqual(out20b, "<pre>\n[Literal](../release-signing.md)\n</pre>\n")

        # 21. List delimiter switch starts a new list and recognizes reference definitions.
        out21 = run_rewriter(
            "1. Notes\n"
            "2) [guide]: ../release-signing.md\n"
            "\n"
            "- First item `\n"
            "2. [Guide](../release-signing.md) and `code`\n"
        )
        self.assertIn(f"2) [guide]: {blob_prefix}/docs/release-signing.md\n", out21)
        self.assertIn(
            f"2. [Guide]({blob_prefix}/docs/release-signing.md) and `code`\n",
            out21,
        )

        # 22. Brackets inside linked-image titles do not break outer link pinning.
        out22 = run_rewriter(
            '[![Diagram](../diagram.png "Figure ] detail")](../release-signing.md)\n'
        )
        self.assertEqual(
            out22,
            f'[![Diagram]({raw_prefix}/docs/diagram.png "Figure ] detail")]({blob_prefix}/docs/release-signing.md)\n',
        )

        # 23. Reference definitions with multiline titles are pinned.
        out23 = run_rewriter(
            '[guide]: ../release-signing.md "Release\n'
            'signing guide"\n'
        )
        self.assertEqual(
            out23,
            f'[guide]: {blob_prefix}/docs/release-signing.md "Release\nsigning guide"\n',
        )

        # 24. GFM table cells keep unmatched backticks isolated per cell (including 1-column tables).
        out24 = run_rewriter(
            "| Col A ` | Col B |\n"
            "| --- | --- |\n"
            "| [Row Link](../release-signing.md) | `code` |\n"
            "\n"
            "Header `\n"
            ":---:\n"
            "[One Col](../release-signing.md) and `code`\n"
        )
        self.assertIn(
            f"| [Row Link]({blob_prefix}/docs/release-signing.md) | `code` |\n",
            out24,
        )
        self.assertIn(
            f"[One Col]({blob_prefix}/docs/release-signing.md) and `code`\n",
            out24,
        )

        # 25. Ref-title lookahead stops at HTML block openers (does not swallow <!--).
        out25 = run_rewriter(
            '[x]: ../release-signing.md "unclosed\n'
            "<!--\n"
            '[literal](../release-signing.md) "\n'
        )
        self.assertIn("<!--\n[literal](../release-signing.md) \"\n-->\n", out25)

        # 26. Wrapped angle-bracket destination (CommonMark example 195) is pinned.
        out26 = run_rewriter(
            "[Foo bar]:\n"
            "<../release-signing.md>\n"
            "'title'\n"
        )
        self.assertEqual(
            out26,
            f"[Foo bar]:\n<{blob_prefix}/docs/release-signing.md>\n'title'\n",
        )

        # 27. Inline link with multiline quoted title (2+ newlines) is pinned.
        out27 = run_rewriter(
            '[Guide](../release-signing.md\n'
            '  "Release\n'
            '  signing\n'
            '  guide")\n'
        )
        self.assertEqual(
            out27,
            f'[Guide]({blob_prefix}/docs/release-signing.md\n  "Release\n  signing\n  guide")\n',
        )

        # 28. Standalone next-line reference title is preserved verbatim (not rewritten as prose).
        out28 = run_rewriter(
            "[guide]: ../release-signing.md\n"
            '"See [the fixture](../fixtures/README.md)"\n'
        )
        self.assertEqual(
            out28,
            f'[guide]: {blob_prefix}/docs/release-signing.md\n"See [the fixture](../fixtures/README.md)"\n',
        )

    def test_revoked_key_on_origin_main_fails_both_steps_with_diagnostic(self) -> None:
        # Advance origin/main with a revocation commit while keeping the tagged
        # commit (whose own revoked_signers is empty) checked out as an ancestor.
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
                    self.assertIn("missing, a symlink, or differs from tag commit", res.stdout + res.stderr)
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
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir()
        self.runner_temp = self.root / "runner_temp"
        self.runner_temp.mkdir()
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
    ) -> subprocess.CompletedProcess[str]:
        env = {
            "PATH": str(self.bin_dir) + os.pathsep + os.defpath + os.pathsep + os.environ.get("PATH", ""),
            "LANG": "C",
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
            cwd=self.root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def _write_release_json(
        self,
        body: str,
        *,
        tag_name: str = WORKFLOW_FIXTURE_TAG,
        draft: bool = False,
    ) -> Path:
        payload_path = self.root / "existing_release.json"
        payload_path.write_text(
            json.dumps(
                {
                    "tag_name": tag_name,
                    "draft": draft,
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
                "- Policy evaluated at `origin/main`: `" + ("a" * 40) + "`",
            )
            .replace("\n", "\r\n")
        )
        tricky_prefix_body = (
            self.evidence_block
            + "\n---\n\n"
            + "Syntax example:\n\n"
            "    <!-- indented comment marker\n\n"
            "Multiline `code\n<!-- span` here.\n\n"
            "- item with unclosed list fence\n"
            "  ```text\n"
            "  sample output\n"
        )
        for label, expected_notes, existing_body in (
            ("standard", self.verified_body, self.verified_body),
            ("different_run_and_crlf", self.verified_body, different_run_body),
            ("tricky_markdown_prefix", tricky_prefix_body, tricky_prefix_body),
        ):
            with self.subTest(case=label):
                self.notes_file.write_text(expected_notes, encoding="utf-8")
                self.log_file.write_text("", encoding="utf-8")
                payload = self._write_release_json(existing_body)
                self._install_fake_gh(
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
                    'if [[ "$1" == "api" ]]; then\n'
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
                self.assertIn(f"api repos/ferrum-edge/ferrum-contracts/releases/tags/{WORKFLOW_FIXTURE_TAG}", log)
                self.assertNotIn("release create", log)

    def test_fails_when_existing_release_lacks_or_mismatches_evidence(self) -> None:
        unrelated_sig = self.verified_body.replace(
            "SHA256:D0KDCrtk6lig4typnetgH3pcZkApj2fRlG6z/MZfJzg",
            "SHA256:UNRELATEDFINGERPRINT00000000000000000000000",
        )
        sig_extra_char = self.verified_body.replace(
            WORKFLOW_FIXTURE_SIG_LINE,
            WORKFLOW_FIXTURE_SIG_LINE + "A",
        )
        outside_section = (
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\n"
            f"- Target commit SHA: `{WORKFLOW_FIXTURE_COMMIT}`\n"
            f"```text\n{WORKFLOW_FIXTURE_SIG_LINE}\n```\n\n"
            "## Release verification evidence\n\n"
            "Empty evidence section.\n"
        )
        fenced_example = (
            "```markdown\n"
            "## Release verification evidence\n\n"
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\n"
            f"- Target commit SHA: `{WORKFLOW_FIXTURE_COMMIT}`\n"
            f"{WORKFLOW_FIXTURE_SIG_LINE}\n"
            "```\n"
        )
        under_tab_heading = (
            "## Release verification evidence\n\n"
            "##\tSubsequent section\n\n"
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\n"
            f"- Target commit SHA: `{WORKFLOW_FIXTURE_COMMIT}`\n"
            f"```text\n{WORKFLOW_FIXTURE_SIG_LINE}\n```\n"
        )
        sha_in_fence_only = (
            "## Release verification evidence\n\n"
            "```text\n"
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\n"
            f"- Target commit SHA: `{WORKFLOW_FIXTURE_COMMIT}`\n"
            f"{WORKFLOW_FIXTURE_SIG_LINE}\n"
            "```\n"
        )
        html_commented_evidence = (
            "# Release\n\n"
            "<!--\n"
            "## Release verification evidence\n\n"
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\n"
            f"- Target commit SHA: `{WORKFLOW_FIXTURE_COMMIT}`\n"
            f"```text\n{WORKFLOW_FIXTURE_SIG_LINE}\n```\n"
            "-->\n"
        )
        html_commented_fields = (
            f"# {WORKFLOW_FIXTURE_TAG} release record\n\n"
            "## Release verification evidence\n\n"
            "<!--\n"
            f"- Tag object SHA: `{WORKFLOW_FIXTURE_TAG_OBJECT}`\n"
            f"- Target commit SHA: `{WORKFLOW_FIXTURE_COMMIT}`\n"
            "-->\n"
            f"```text\n{WORKFLOW_FIXTURE_SIG_LINE}\n```\n"
        )
        fake_heading_after_comment = self.verified_body.replace(
            "## Release verification evidence",
            "<!-- comment\n--> ## Release verification evidence",
        )
        evidence_under_setext = self.verified_body.replace(
            "## Release verification evidence",
            "## Release verification evidence\n\nDifferent section\n-----------------",
        )
        tampered_record_prefix = self.evidence_block + "\n---\n\n# Tampered release record\n"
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
        cases = (
            ("missing_evidence", "# Unverified manual release notes\n", WORKFLOW_FIXTURE_TAG, False),
            ("wrong_tag_object", self.verified_body.replace(WORKFLOW_FIXTURE_TAG_OBJECT, "0" * 40), WORKFLOW_FIXTURE_TAG, False),
            ("wrong_signer_fingerprint", unrelated_sig, WORKFLOW_FIXTURE_TAG, False),
            ("sig_extra_char", sig_extra_char, WORKFLOW_FIXTURE_TAG, False),
            ("evidence_outside_section", outside_section, WORKFLOW_FIXTURE_TAG, False),
            ("fenced_example", fenced_example, WORKFLOW_FIXTURE_TAG, False),
            ("under_tab_heading", under_tab_heading, WORKFLOW_FIXTURE_TAG, False),
            ("sha_in_fence_only", sha_in_fence_only, WORKFLOW_FIXTURE_TAG, False),
            ("html_commented_evidence", html_commented_evidence, WORKFLOW_FIXTURE_TAG, False),
            ("html_commented_fields", html_commented_fields, WORKFLOW_FIXTURE_TAG, False),
            ("fake_heading_after_comment", fake_heading_after_comment, WORKFLOW_FIXTURE_TAG, False),
            ("evidence_under_setext", evidence_under_setext, WORKFLOW_FIXTURE_TAG, False),
            ("tampered_record_prefix", tampered_record_prefix, WORKFLOW_FIXTURE_TAG, False),
            ("literal_sha_placeholder", literal_sha_placeholder, WORKFLOW_FIXTURE_TAG, False),
            ("literal_run_placeholder", literal_run_placeholder, WORKFLOW_FIXTURE_TAG, False),
            ("unicode_line_sep", unicode_line_sep, WORKFLOW_FIXTURE_TAG, False),
            ("draft_release", self.verified_body, WORKFLOW_FIXTURE_TAG, True),
            ("mismatched_tag_name", self.verified_body, "contracts-edge-9.9.9", False),
        )
        for label, body, tag_name, draft in cases:
            with self.subTest(case=label):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                self.log_file.write_text("", encoding="utf-8")
                payload = self._write_release_json(body, tag_name=tag_name, draft=draft)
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

    def test_creates_release_when_api_returns_404(self) -> None:
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" ]]; then\n'
            '  echo "gh: Not Found (HTTP 404)" >&2\n'
            '  exit 1\n'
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
            f"--verify-tag --title {WORKFLOW_FIXTURE_TAG} --notes-file {self.notes_file}",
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
        tricky_prefix_body = (
            self.evidence_block
            + "\n---\n\n"
            + "    <!-- indented comment marker\n\n"
            "- item\n"
            "  ```text\n"
            "  unclosed list fence\n"
        )
        different_run_body = tricky_prefix_body.replace("/actions/runs/12345", "/actions/runs/77777")
        for label, expected_notes, existing_body in (
            ("standard", self.verified_body, self.verified_body),
            ("tricky_prefix_different_run", tricky_prefix_body, different_run_body),
        ):
            with self.subTest(case=label):
                self.notes_file.write_text(expected_notes, encoding="utf-8")
                state_file = self.root / f"api_calls_ok_{label}"
                payload = self._write_release_json(existing_body)
                self._install_fake_gh(
                    f'STATE="{state_file}"\n'
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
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
            ("missing_evidence", "# Unverified race release\n", WORKFLOW_FIXTURE_TAG, False),
            ("sig_extra_char", sig_extra_char, WORKFLOW_FIXTURE_TAG, False),
            ("draft_release", self.verified_body, WORKFLOW_FIXTURE_TAG, True),
            ("mismatched_tag_name", self.verified_body, "contracts-edge-9.9.9", False),
        )
        for label, body, tag_name, draft in cases:
            with self.subTest(case=label):
                self.notes_file.write_text(self.verified_body, encoding="utf-8")
                state_file = self.root / f"api_calls_{label}"
                payload = self._write_release_json(body, tag_name=tag_name, draft=draft)
                self._install_fake_gh(
                    f'STATE="{state_file}"\n'
                    'printf "%s\\n" "$*" >> "$GH_LOG"\n'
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

        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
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
            'json.dump({"tag_name": "contracts-edge-0.0.1", "draft": False, "html_url": "https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-0.0.1", "body": body}, open(os.environ["OUT_JSON"], "w", encoding="utf-8"))\n'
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
        )
        self.assertEqual(rerun_res.returncode, 0, rerun_res.stdout + rerun_res.stderr)
        self.assertIn("already exists with verified evidence", rerun_res.stdout)


if __name__ == "__main__":
    unittest.main()
