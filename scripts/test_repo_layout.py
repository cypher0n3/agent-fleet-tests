"""Repository layout guards: R-LIB-001, R-LIB-003, R-LIB-004, R-LIB-005, R-LIB-068."""

from pytest_bdd import scenario

from .steps import g07

pytest_plugins = ["tests.scripts.steps.g07"]

FEATURE = "lib/repository_and_gate.feature"


def test_each_skill_folder_has_scripts_references_and_assets():
    """R-LIB-068: every skill folder holds SKILL.md, scripts, references, and assets."""
    assert g07.missing_parts(g07.ROOT) == []


def test_skill_names_are_the_six_fixed_names():
    """R-LIB-003: the skill folder names stay the same."""
    assert g07.skill_folders(g07.ROOT) == g07.SKILLS


def test_a_planted_third_party_import_is_found():
    """R-LIB-005: the import check can fail, so a pass means something."""
    found = g07.foreign_imports({"tool.py": "import yaml\nimport os\nfrom agent_fleet_lib import x\nfrom . import y\n"})
    assert found == {"tool.py": ["yaml"]}


def test_a_planted_home_path_fails_the_scan_and_a_sample_path_passes(tmp_path):
    """R-LIB-004: the scan fails on a home path with a user name and passes on a placeholder name."""
    bad = g07.scan(tmp_path / "bad", "/home/" + "alice" + "/notes\n")
    good = g07.scan(tmp_path / "good", "/home/me/notes\n")
    assert bad.returncode == 1 and "notes.txt" in bad.stdout
    assert not good.returncode


@scenario(FEATURE, "The suite installs as one source that holds the shared library once")
def test_the_suite_installs_as_one_source():
    """R-LIB-001: the checkout holds the six skill folders."""


@scenario(FEATURE, "Skill names stay the same and requirements and specifications move with the skills")
def test_skill_names_stay_the_same():
    """R-LIB-003: names are fixed and the documents sit in docs."""


@scenario(FEATURE, "A tracked file with a home path that names a user fails the private-detail scan")
def test_home_path_with_a_user_name_fails():
    """R-LIB-004: the scan names the file."""


@scenario(FEATURE, "A home path with a placeholder user name passes the private-detail scan")
def test_home_path_with_a_placeholder_passes():
    """R-LIB-004: the placeholder is allowed."""


@scenario(FEATURE, "Shipped tools import only the standard library")
def test_shipped_tools_import_only_the_standard_library():
    """R-LIB-005: no third-party import in shipped code."""


@scenario(FEATURE, "Each skill lives in its own top-level folder with its own parts")
def test_each_skill_lives_in_its_own_folder():
    """R-LIB-068: each skill folder holds its parts, and docs and tests sit beside them."""
