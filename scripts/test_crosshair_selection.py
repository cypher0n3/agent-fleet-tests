"""The symbolic check blocks only on the modules a change touches (R-LIB-071; agent-fleet-lib: The Gate, step 6)."""

import importlib.util
import os
import shutil
import subprocess

import pytest

from tests.scripts.steps.g08 import FIXTURE, ROOT

SCRIPT = ROOT / "scripts" / "select_crosshair_paths.py"
SPEC = importlib.util.spec_from_file_location("select_crosshair_paths", SCRIPT)
selector = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(selector)

SKILLS = {"alpha", "beta"}


@pytest.mark.parametrize("changed, expected", [
    ([], []),
    (["alpha/scripts/tool.py"], ["alpha/scripts/tool.py"]),
    (["alpha/scripts/pkg/deep.py"], ["alpha/scripts/pkg/deep.py"]),
    (["beta/scripts/b.py", "alpha/scripts/a.py", "alpha/scripts/a.py"], ["alpha/scripts/a.py", "beta/scripts/b.py"]),
    (["alpha/scripts/notes.md", "alpha/scripts/run.sh"], []),
    (["alpha/tool.py", "alpha/SKILL.md"], []),
    (["scripts/check_x.py", "docs/scripts/x.py"], []),
    (["gamma/scripts/g.py"], []),
    (["tests/scripts/test_x.py"], []),
])
def test_only_python_modules_under_a_skill_scripts_folder_are_selected(changed, expected):
    """R-LIB-071: a changed file is selected only when it is Python under `<skill>/scripts`."""
    assert selector.select_modules(changed, SKILLS) == expected


def test_script_reads_nul_separated_names_from_standard_input(tmp_path):
    """R-LIB-071: the script reads NUL-separated names, keeps non-ASCII ones, and prints NUL-separated modules."""
    (tmp_path / "alpha").mkdir()
    (tmp_path / "alpha" / "SKILL.md").write_text("x", encoding="utf-8")
    stdin = "alpha/scripts/a.py\0\0beta/scripts/b.py\0README.md\0alpha/scripts/caf\u00e9.py\0".encode("utf-8")
    outcome = subprocess.run(["python3", str(SCRIPT)], cwd=tmp_path, input=stdin, capture_output=True, check=True,
                             timeout=30)
    assert outcome.stdout == "alpha/scripts/a.py\0alpha/scripts/caf\u00e9.py\0".encode("utf-8")


def git(repo, *args):
    """Run git in `repo` and return its output."""
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True, timeout=30).stdout


@pytest.fixture(name="repo")
def _repo(tmp_path):
    """A checkout holding the real recipe and selector, two skill modules (one broken), and an origin/main."""
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "justfile", repo / "justfile")
    shutil.copy(SCRIPT, repo / "scripts" / SCRIPT.name)
    for skill in ("alpha", "beta"):
        (repo / skill / "scripts").mkdir(parents=True)
        (repo / skill / "SKILL.md").write_text("skill\n", encoding="utf-8")
    (repo / "alpha" / "scripts" / "sound.py").write_text(
        'def double(number: int) -> int:\n    """Twice.\n\n    post: __return__ == number * 2\n    """\n'
        "    return number * 2\n", encoding="utf-8")
    shutil.copy(FIXTURE, repo / "beta" / "scripts" / "broken.py")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.test", "add", ".")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-q", "-m", "base")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    return repo


def commit_all(repo, name, text):
    """Write `text` to `name` in `repo` and commit it."""
    (repo / name).write_text(text, encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-q", "-m", name)


def run_check(repo, **env):
    """Run `just check-crosshair` with no path in `repo`."""
    return subprocess.run(["just", "check-crosshair"], cwd=repo, capture_output=True, text=True, check=False,
                          timeout=240, env={**os.environ, **env})


def test_no_changed_module_says_so_and_passes(repo):
    """R-LIB-071: with no module changed the recipe says so and exits 0, though another module is broken."""
    commit_all(repo, "README.md", "notes\n")
    outcome = run_check(repo)
    assert not outcome.returncode
    assert "nothing to check" in outcome.stdout


def test_changed_sound_module_is_checked_and_the_broken_untouched_module_is_not(repo):
    """R-LIB-071: only the touched module is checked, so a broken untouched module does not block."""
    path = repo / "alpha" / "scripts" / "sound.py"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    outcome = run_check(repo)
    assert not outcome.returncode, outcome.stdout + outcome.stderr
    assert "checking 1 changed module(s)" in outcome.stdout


def test_changed_broken_module_blocks(repo):
    """R-LIB-071: a touched module whose contract some input breaks fails the recipe."""
    path = repo / "beta" / "scripts" / "broken.py"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    outcome = run_check(repo)
    assert outcome.returncode == 1
    assert "when calling" in outcome.stdout


def test_new_untracked_module_is_checked(repo):
    """R-LIB-071: a module not yet added to git counts as changed."""
    shutil.copy(FIXTURE, repo / "alpha" / "scripts" / "fresh.py")
    assert run_check(repo).returncode == 1


def test_missing_base_falls_back_to_the_full_library(repo):
    """R-LIB-071: when no merge base can be found the recipe checks everything instead of passing unchecked."""
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    outcome = run_check(repo)
    assert "no merge base" in outcome.stderr
    assert outcome.returncode == 1
    assert "when calling" in outcome.stdout


def test_hosted_base_ref_names_the_target_branch(repo):
    """R-LIB-071: in hosted checks the base ref comes from GITHUB_BASE_REF."""
    git(repo, "update-ref", "refs/remotes/origin/target", "HEAD")
    commit_all(repo, "README.md", "notes\n")
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    outcome = run_check(repo, GITHUB_BASE_REF="target")
    assert not outcome.returncode
    assert "since origin/target" in outcome.stdout


def test_non_ascii_module_name_is_checked(repo):
    """R-LIB-071: a module whose name git would quote is still selected."""
    shutil.copy(FIXTURE, repo / "alpha" / "scripts" / "caf\u00e9.py")
    commit_all(repo, "README.md", "notes\n")
    assert run_check(repo).returncode == 1


def test_branch_whose_upstream_is_its_own_pushed_copy_is_compared_with_main(repo):
    """R-LIB-071: the branch's own pushed copy is no base, so the change since main is still checked."""
    git(repo, "checkout", "-q", "-b", "feature")
    path = repo / "alpha" / "scripts" / "sound.py"
    commit_all(repo, "alpha/scripts/sound.py", path.read_text(encoding="utf-8") + "\n")
    git(repo, "update-ref", "refs/remotes/origin/feature", "HEAD")
    git(repo, "config", "branch.feature.remote", "origin")
    git(repo, "config", "branch.feature.merge", "refs/heads/feature")
    outcome = run_check(repo)
    assert not outcome.returncode, outcome.stdout + outcome.stderr
    assert "checking 1 changed module(s) since origin/main" in outcome.stdout


def test_renamed_module_is_checked_under_its_new_name(repo):
    """R-LIB-071: a renamed module is selected by its new name."""
    git(repo, "mv", "beta/scripts/broken.py", "beta/scripts/renamed.py")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-q", "-m", "rename")
    outcome = run_check(repo)
    assert outcome.returncode == 1
    assert "checking 1 changed module(s)" in outcome.stdout


def test_deleted_module_needs_no_check(repo):
    """R-LIB-071: a deleted module is not selected, so the recipe finds nothing to check."""
    git(repo, "rm", "-q", "beta/scripts/broken.py")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-q", "-m", "delete")
    outcome = run_check(repo)
    assert not outcome.returncode
    assert "nothing to check" in outcome.stdout


def test_checkout_equal_to_its_base_checks_the_whole_library(repo):
    """R-LIB-071: with HEAD at the base and a clean tree (a push to the target branch) nothing is skipped."""
    outcome = run_check(repo)
    assert outcome.returncode == 1
    assert "checking the whole library" in outcome.stderr


@pytest.mark.parametrize("failing", ["diff", "ls-files"])
def test_failing_git_command_fails_the_recipe(repo, tmp_path, failing):
    """R-LIB-071: a git command that fails is an error, never a pass with nothing to check."""
    commit_all(repo, "README.md", "notes\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    wrapper = bin_dir / "git"
    guard = f'for arg in "$@"; do [ "$arg" = "{failing}" ] && exit 3; done'
    wrapper.write_text(f'#!/bin/sh\n{guard}\nexec {shutil.which("git")} "$@"\n', encoding="utf-8")
    wrapper.chmod(0o755)
    outcome = run_check(repo, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    assert outcome.returncode
    assert "nothing to check" not in outcome.stdout


def test_failing_selector_fails_the_recipe(repo):
    """R-LIB-071: a selector that fails is an error, never a pass with nothing to check."""
    commit_all(repo, "README.md", "notes\n")
    (repo / "scripts" / SCRIPT.name).write_text("raise SystemExit(5)\n", encoding="utf-8")
    outcome = run_check(repo)
    assert outcome.returncode
    assert "nothing to check" not in outcome.stdout
