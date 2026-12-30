"""Steps for the repository layout scenarios (G07)."""

from pytest_bdd import given, then, when

from .layout import ROOT, SCAN_FILE, SKILLS, foreign_imports, missing_parts, scan, shipped_sources, skill_folders


@given("the repository checkout", target_fixture="checkout")
def _checkout():
    return ROOT


@given("the shipped tool scripts", target_fixture="sources")
def _sources():
    return shipped_sources(ROOT)


@given("a tracked file that holds a home path with a user name", target_fixture="planted")
def _planted_user():
    return "/home/" + "alice" + "/notes\n"


@given("a tracked file that holds a home path with the user name example", target_fixture="planted")
def _planted_example():
    return "/home/example/notes\n"


@when("I list its top-level skill folders", target_fixture="listed")
def _list_top(checkout):
    return skill_folders(checkout)


@when("I read the skill folder names and the documentation folders", target_fixture="listed")
def _read_names(checkout):
    return skill_folders(checkout)


@when("I list the contents of each skill folder", target_fixture="missing")
def _list_contents(checkout):
    return missing_parts(checkout)


@when("I list every module they import", target_fixture="foreign")
def _list_imports(sources):
    return foreign_imports(sources)


@when("I run the private-detail scan", target_fixture="result")
def _run_scan(planted, tmp_path):
    return scan(tmp_path / "repo", planted)


@then("the folders are agent-fleet, agent-fleet-lib, decision-log, herdr, task-management, and work-log")
def _folders_named(listed):
    assert listed == SKILLS


@then("the shared code sits only in the agent-fleet-lib folder")
def _shared_code_once(checkout):
    holders = [n for n in SKILLS if (checkout / n / "scripts" / "agent_fleet_lib").exists()]
    assert holders in ([], ["agent-fleet-lib"])
    assert not [n for n in SKILLS if n != "agent-fleet-lib" and list((checkout / n).rglob("agent_fleet_lib"))]


@then("each skill keeps its name")
def _names_kept(listed):
    assert listed == SKILLS


@then("the requirements and specifications sit in the repository's docs folder")
def _docs_hold_the_documents(checkout):
    assert (checkout / "docs" / "requirements" / "requirements.md").is_file()
    assert list((checkout / "docs" / "specs").glob("*.md"))


@then("the scan fails and names the file")
def _scan_failed(result):
    assert result.returncode == 1
    assert SCAN_FILE in result.stdout


@then("the scan passes")
def _scan_passed(result):
    assert not result.returncode


@then("each holds a SKILL.md, scripts, references, and assets")
def _each_has_parts(missing):
    assert missing == []


@then("the repository also holds docs and tests at its top level")
def _docs_and_tests(checkout):
    assert (checkout / "docs").is_dir()
    assert (checkout / "tests").is_dir()


@then("each module is in the Python standard library or in the suite's own skills")
def _imports_allowed(foreign):
    assert foreign == {}
