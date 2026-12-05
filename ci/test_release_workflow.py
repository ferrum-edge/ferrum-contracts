"""Offline tests for .github/workflows/release.yml.

Validates workflow pinning, least-privilege permissions, fail-closed tag
verification logic, and idempotent GitHub Release creation using only the
Python standard library, git, bash, and inert fixtures. No network access,
key generation, private keys, or SSH agent are used.
"""

from __future__ import annotations

import importlib.util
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
FIXTURE = ROOT / "ci" / "testdata" / "release-signing"
_SHA_PIN_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")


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

        self.git("init", "-q", "-b", "main")
        (self.repo / "docs" / "releases").mkdir(parents=True)
        (self.repo / "docs" / "allowed_signers").write_bytes(
            (ROOT / "docs" / "allowed_signers").read_bytes()
        )
        (self.repo / "docs" / "revoked_signers").write_bytes(
            (ROOT / "docs" / "revoked_signers").read_bytes()
        )
        (self.repo / "docs" / "releases" / "contracts-edge-1.0.2.md").write_text(
            "# contracts-edge-1.0.2 release record\n", encoding="utf-8"
        )
        self.git("add", ".")
        self.git("commit", "-q", "-m", "Initial commit")
        self.main_commit = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", self.main_commit)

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
        tag: str = "contracts-edge-1.0.2",
        ref_type: str = "tag",
        ref: str | None = None,
        sha: str | None = None,
        script: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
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
            res = self.run_verify(script=script)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("not an annotated tag", res.stdout + res.stderr)

    def test_rejects_unsigned_annotated_tag(self) -> None:
        self.git("tag", "-a", "contracts-edge-1.0.2", self.main_commit, "-m", "Unsigned")
        for script in (self.verify_script, self.publish_verify_script):
            res = self.run_verify(script=script)
            self.assertNotEqual(res.returncode, 0)

    def test_rejects_transplanted_signed_tag_under_wrong_name(self) -> None:
        tag_oid = self.git(
            "hash-object", "-w", "-t", "tag", "--stdin",
            data=(FIXTURE / "tag.txt").read_bytes(),
        )
        self.git("update-ref", "refs/tags/contracts-edge-1.0.2", tag_oid)
        res = self.run_verify()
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
        (self.repo / "docs" / "allowed_signers").write_text(
            "# comments only\n\n", encoding="utf-8"
        )
        self.git("add", "docs/allowed_signers")
        self.git("commit", "-q", "-m", "Empty signers")
        new_main = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", new_main)
        self.git("tag", "-a", "contracts-edge-1.0.2", new_main, "-m", "Tagged")

        res = self.run_verify(sha=new_main)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("contains no authorized signers", res.stdout + res.stderr)

    def test_rejects_symlink_trust_policy_on_origin_main(self) -> None:
        allowed = self.repo / "docs" / "allowed_signers"
        allowed.unlink()
        allowed.symlink_to("revoked_signers")
        self.git("add", "docs/allowed_signers")
        self.git("commit", "-q", "-m", "Symlink allowed_signers")
        new_main = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", new_main)
        self.git("tag", "-a", "contracts-edge-1.0.2", new_main, "-m", "Tagged")

        res = self.run_verify(sha=new_main)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("must be a regular file", res.stdout + res.stderr)


class ReleasePublishStepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        release = _load_workflow(RELEASE_WORKFLOW)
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
        self.notes_file = self.runner_temp / "release-notes-contracts-edge-1.0.2.md"
        self.notes_file.write_text("# contracts-edge-1.0.2\n", encoding="utf-8")
        self.log_file = self.root / "gh.log"

    def _install_fake_gh(self, body: str) -> None:
        gh_path = self.bin_dir / "gh"
        gh_path.write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + body, encoding="utf-8")
        gh_path.chmod(gh_path.stat().st_mode | stat.S_IXUSR)

    def _run_create(self, *, notes_file: Path | None = None) -> subprocess.CompletedProcess[str]:
        env = {
            "PATH": str(self.bin_dir) + os.pathsep + os.defpath + os.pathsep + os.environ.get("PATH", ""),
            "LANG": "C",
            "GH_TOKEN": "test-token",
            "GITHUB_REPOSITORY": "ferrum-edge/ferrum-contracts",
            "TAG_NAME": "contracts-edge-1.0.2",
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

    def test_skips_when_release_already_exists(self) -> None:
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" ]]; then\n'
            '  echo "https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.0.2"\n'
            '  exit 0\n'
            'fi\n'
            'echo "unexpected call: $*" >&2\n'
            'exit 99\n'
        )
        res = self._run_create()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("already exists", res.stdout)
        log = self.log_file.read_text(encoding="utf-8")
        self.assertIn("api repos/ferrum-edge/ferrum-contracts/releases/tags/contracts-edge-1.0.2", log)
        self.assertNotIn("release create", log)

    def test_creates_release_when_api_returns_404(self) -> None:
        self._install_fake_gh(
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" ]]; then\n'
            '  echo "gh: Not Found (HTTP 404)" >&2\n'
            '  exit 1\n'
            'fi\n'
            'if [[ "$1" == "release" && "$2" == "create" ]]; then\n'
            '  echo "https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.0.2"\n'
            '  exit 0\n'
            'fi\n'
            'exit 99\n'
        )
        res = self._run_create()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        log = self.log_file.read_text(encoding="utf-8")
        self.assertIn(
            f"release create contracts-edge-1.0.2 --repo ferrum-edge/ferrum-contracts "
            f"--verify-tag --title contracts-edge-1.0.2 --notes-file {self.notes_file}",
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

    def test_handles_concurrent_creation_race_idempotently(self) -> None:
        state_file = self.root / "api_calls"
        self._install_fake_gh(
            f'STATE="{state_file}"\n'
            'printf "%s\\n" "$*" >> "$GH_LOG"\n'
            'if [[ "$1" == "api" ]]; then\n'
            '  if [[ ! -f "$STATE" ]]; then\n'
            '    touch "$STATE"\n'
            '    echo "gh: Not Found (HTTP 404)" >&2\n'
            '    exit 1\n'
            '  fi\n'
            '  echo "https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.0.2"\n'
            '  exit 0\n'
            'fi\n'
            'echo "gh: Validation Failed (HTTP 422): already_exists" >&2\n'
            'exit 1\n'
        )
        res = self._run_create()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("already exists", res.stdout)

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


if __name__ == "__main__":
    unittest.main()
