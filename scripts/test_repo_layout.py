"""Repository layout guards: R-LIB-001, R-LIB-003, R-LIB-004, R-LIB-005, R-LIB-068."""

from pytest_bdd import scenario

from .steps import layout

pytest_plugins = ["tests.scripts.steps.g07"]

FEATURE = "lib/repository_and_gate.feature"


def test_each_skill_folder_has_scripts_references_and_assets():
    """R-LIB-068: every skill folder holds SKILL.md, scripts, references, and assets."""
    assert layout.missing_parts(layout.ROOT) == []


def test_skill_names_are_the_six_fixed_names():
    """R-LIB-003: the skill folder names stay the same."""
    assert layout.skill_folders(layout.ROOT) == layout.SKILLS


def test_a_planted_third_party_import_is_found():
    """R-LIB-005: the import check can fail, so a pass means something."""
    source = "import yaml\nimport os\nfrom agent_fleet_lib import x\nfrom . import y\n"
    found = layout.foreign_imports({"tool.py": source}, own={"agent_fleet_lib"})
    assert found == {"tool.py": ["yaml"]}


def test_own_packages_are_read_from_the_checkout(tmp_path):
    """R-LIB-005: package folders with an __init__.py and top-level script modules count; other folders do not."""
    scripts = tmp_path / "herdr" / "scripts"
    (scripts / "herdr_lib").mkdir(parents=True)
    (scripts / "herdr_lib" / "__init__.py").write_text("")
    (scripts / "plain_folder").mkdir()
    (scripts / "tool.py").write_text("")
    assert layout.own_packages(tmp_path) == {"herdr_lib", "tool"}


def test_a_planted_home_path_fails_the_scan_and_a_sample_path_passes(tmp_path):
    """R-LIB-004: the scan fails on a home path with a user name and passes on a placeholder name."""
    bad = layout.scan(tmp_path / "bad", "/home/" + "alice" + "/notes\n")
    good = layout.scan(tmp_path / "good", "/home/me/notes\n")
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
