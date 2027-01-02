"""The skill loader finds a sibling from the tool's own file (R-LIB-002).

A missing sibling is skill_missing with exit 13. The scenario of
features/lib/repository_and_gate.feature that asks the loader for decision-log runs through steps/l18.py.
"""

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest
from pytest_bdd import scenario

from agent_fleet_lib import skill_loader
from agent_fleet_lib.errors import FleetError

FEATURE = "lib/repository_and_gate.feature"
INSTALL = "Install the whole suite from the repository's git address."
pytest_plugins = ["tests.lib.steps.l18"]


@scenario(FEATURE, "The skill loader reports a missing sibling skill with the roots searched")
def test_the_skill_loader_reports_a_missing_sibling_skill():
    """R-LIB-002: a missing sibling names the roots and the install remedy."""


@pytest.fixture(autouse=True)
def _restore_path():
    """Restore sys.path after each test. Loading a skill inserts its scripts folder."""
    saved = list(sys.path)
    yield
    sys.path[:] = saved


def _tool(folder: Path) -> Path:
    """Return a tool file at `<folder>/herdr/scripts/tool.py`."""
    tool = folder / "herdr" / "scripts" / "tool.py"
    tool.parent.mkdir(parents=True)
    tool.write_text("", encoding="utf-8")
    return tool


def _present(root: Path, name: str) -> Path:
    """Create skill `name` under `root` and return its folder."""
    folder = root / name
    (folder / "scripts").mkdir(parents=True)
    (folder / "SKILL.md").write_text("skill\n", encoding="utf-8")
    return folder


def _roots(tool: Path) -> list[str]:
    """Return the skills roots the specification searches, unresolved first."""
    unresolved = str(tool.absolute().parents[2])
    resolved = str(tool.resolve().parents[2])
    if unresolved == resolved:
        return [unresolved]
    return [unresolved, resolved]


def test_missing_sibling_exits_13_with_skill_missing(tmp_path):
    """R-LIB-002: a sibling that no searched root holds is skill_missing, exit 13."""
    tool = _tool(tmp_path / "skills")
    with pytest.raises(FleetError) as caught:
        skill_loader.require_skill("decision-log", tool)
    error = caught.value
    assert error.code == "skill_missing"
    assert error.exit_code == 13
    assert error.subject == "decision-log"
    assert error.retryable is False
    assert error.candidates == _roots(tool)
    assert error.remedies == [{"label": INSTALL}]
    record = error.record()
    assert record["message"] == "A sibling skill is missing."
    assert record["code"] == "skill_missing"
    assert record["retryable"] is False
    assert record["candidates"] == error.candidates
    assert record["remedies"] == error.remedies


def test_present_skill_scripts_go_on_the_module_path(tmp_path):
    """R-LIB-002: a present skill's scripts folder is put on the module path and returned."""
    tool = _tool(tmp_path / "skills")
    folder = _present(tool.absolute().parents[2], "work-log")
    found = skill_loader.require_skill("work-log", tool)
    assert found == folder / "scripts"
    assert sys.path[0] == str(found)


def test_scripts_already_on_the_module_path_stay_once(tmp_path):
    """A scripts folder that is already on the module path is not added a second time."""
    tool = _tool(tmp_path / "skills")
    folder = _present(tool.absolute().parents[2], "work-log")
    entry = str(folder / "scripts")
    sys.path.append(entry)
    found = skill_loader.require_skill("work-log", tool)
    assert found == folder / "scripts"
    assert sys.path.count(entry) == 1
    assert sys.path[0] != entry


def test_resolved_root_supplies_a_skill_the_unresolved_root_lacks(tmp_path):
    """The link-resolved root is searched when the unresolved root has no SKILL.md."""
    real = tmp_path / "repo" / "skills"
    _tool(real)
    home = tmp_path / "home"
    home.mkdir()
    (home / "herdr").symlink_to(real / "herdr")
    tool = home / "herdr" / "scripts" / "tool.py"
    roots = _roots(tool)
    _present(Path(roots[1]), "work-log")
    found = skill_loader.require_skill("work-log", tool)
    assert len(roots) == 2
    assert found == Path(roots[1]) / "work-log" / "scripts"
    assert sys.path[0] == str(found)


def test_unresolved_root_wins_when_it_holds_the_skill(tmp_path):
    """The unresolved root is used when it already holds the skill."""
    real = tmp_path / "repo" / "skills"
    _tool(real)
    _present(real, "work-log")
    home = tmp_path / "home"
    home.mkdir()
    (home / "herdr").symlink_to(real / "herdr")
    (home / "work-log").symlink_to(real / "work-log")
    tool = home / "herdr" / "scripts" / "tool.py"
    roots = _roots(tool)
    found = skill_loader.require_skill("work-log", tool)
    assert len(roots) == 2
    assert found == Path(roots[0]) / "work-log" / "scripts"
    assert sys.path[0] == str(found)


def test_a_folder_without_skill_md_is_missing(tmp_path):
    """A sibling folder with no SKILL.md is not a skill."""
    tool = _tool(tmp_path / "skills")
    (tool.absolute().parents[2] / "work-log" / "scripts").mkdir(parents=True)
    with pytest.raises(FleetError) as caught:
        skill_loader.require_skill("work-log", tool)
    assert caught.value.code == "skill_missing"
    assert caught.value.candidates == _roots(tool)


def test_missing_sibling_lists_both_roots_when_the_link_resolves_elsewhere(tmp_path):
    """Candidates are both roots when the tool is reached through a link."""
    real = tmp_path / "repo" / "skills"
    _tool(real)
    home = tmp_path / "home"
    home.mkdir()
    (home / "herdr").symlink_to(real / "herdr")
    tool = home / "herdr" / "scripts" / "tool.py"
    with pytest.raises(FleetError) as caught:
        skill_loader.require_skill("decision-log", tool)
    assert caught.value.candidates == _roots(tool)
    assert len(caught.value.candidates) == 2


def test_omitted_tool_file_is_the_running_script(tmp_path):
    """require_skill(name) reads the running script when no tool file is passed."""
    tool = _tool(tmp_path / "skills")
    folder = _present(tool.absolute().parents[2], "work-log")
    with mock.patch.dict(sys.modules, {"__main__": SimpleNamespace(__file__=str(tool))}):
        found = skill_loader.require_skill("work-log")
    assert found == folder / "scripts"


def test_a_running_script_with_no_file_is_refused():
    """Without a tool file and without a running script, the lookup cannot start."""
    with mock.patch.dict(sys.modules, {"__main__": SimpleNamespace()}):
        with pytest.raises(ValueError):
            skill_loader.require_skill("work-log")


def test_an_empty_running_script_path_is_refused():
    """An empty __file__ is not a tool file."""
    with mock.patch.dict(sys.modules, {"__main__": SimpleNamespace(__file__="")}):
        with pytest.raises(ValueError):
            skill_loader.require_skill("work-log")


def test_a_blank_skill_name_is_refused(tmp_path):
    """A skill name is a non-empty string."""
    tool = _tool(tmp_path / "skills")
    with pytest.raises(ValueError):
        skill_loader.require_skill("", tool)


def test_a_non_string_skill_name_is_refused(tmp_path):
    """A skill name that is not a string is refused before any root is searched."""
    tool = _tool(tmp_path / "skills")
    with pytest.raises(ValueError):
        skill_loader.require_skill(None, tool)


def test_a_tool_file_too_shallow_for_a_skills_root_is_a_value_error():
    """A tool file fewer than three folders deep has no skills root, so the call is refused."""
    with pytest.raises(ValueError):
        skill_loader.require_skill("x", "/a.py")
