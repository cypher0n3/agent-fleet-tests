"""Tests for the traceability and feature checker, scripts/check_traceability.py and scripts/gherkin_lite.py.

Serves the gate's traceability step (specification agent-fleet-lib: The Gate, step 7) and R-LIB-006: every
requirement id is traced by a specification section, a scenario, and a test.
"""

import importlib
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
check = importlib.import_module("check_traceability")
gherkin = importlib.import_module("gherkin_lite")

REQUIREMENTS = """# Requirements

- R-AAA-001: The tool SHALL do a.
- R-AAA-002: The tool SHALL do b.
- R-BBB-001: The tool SHALL do c.
"""
SPEC = "# Spec\n\n## One\n\nTraces To: R-AAA-001, R-AAA-002\n\n## Two\n\nTraces To: R-BBB-001\n"
FEATURE = """@R-AAA-001
Feature: A

  Background:
    Given a thing

  @R-AAA-002
  Scenario: first
    When it runs
    Then it ends

  Scenario Outline: second
    When <x> runs
    Then it ends
    Examples:
      | x |
      | 1 |
"""
TEST = '"""Cites R-AAA-001 and R-AAA-002."""\n'


def make_repo(tmp_path, requirements=REQUIREMENTS, spec=SPEC, feature=FEATURE, test=TEST):
    """Write a small repository layout and return its root."""
    (tmp_path / "docs/requirements").mkdir(parents=True)
    (tmp_path / "docs/specs").mkdir(parents=True)
    (tmp_path / "tests/features/area").mkdir(parents=True)
    (tmp_path / "tests/area").mkdir(parents=True)
    (tmp_path / "docs/requirements/requirements.md").write_text(requirements, encoding="utf-8")
    (tmp_path / "docs/specs/s.md").write_text(spec, encoding="utf-8")
    (tmp_path / "tests/features/area/a.feature").write_text(feature, encoding="utf-8")
    (tmp_path / "tests/area/test_a.py").write_text(test, encoding="utf-8")
    return tmp_path


def test_requirement_without_scenario_is_reported(tmp_path):
    """A requirement that no scenario tags is reported as missing its scenario."""
    root = make_repo(tmp_path)
    report = check.check(root)
    row = next(r for r in report["requirements"] if r["id"] == "R-BBB-001")
    assert row["missing"] == ["scenario", "test"]
    assert report["ok"] is False
    assert check.main(["--root", str(root)]) == 1


def test_fully_traced_ids_pass(tmp_path, capsys):
    """Selecting only the traced ids passes and prints one YAML document."""
    root = make_repo(tmp_path)
    assert not check.main(["--root", str(root), "--ids", "R-AAA-001,R-AAA-002"])
    out = capsys.readouterr().out
    assert "ok: true" in out
    assert "id: R-AAA-001" in out


def test_ids_accept_spaces_and_prefix_narrows(tmp_path):
    """Ids split on commas or spaces, and --prefix keeps the matching ids."""
    root = make_repo(tmp_path)
    assert [r["id"] for r in check.check(root, ids="R-AAA-001 R-BBB-001")["requirements"]] == ["R-AAA-001", "R-BBB-001"]
    assert [r["id"] for r in check.check(root, prefix="R-AAA")["requirements"]] == ["R-AAA-001", "R-AAA-002"]


def test_unknown_selected_id_is_reported(tmp_path):
    """An id that no requirement defines fails the check."""
    report = check.check(make_repo(tmp_path), ids="R-ZZZ-009")
    assert report["ok"] is False
    assert report["problems"] == [{"code": "unknown_id", "id": "R-ZZZ-009", "where": "--ids"}]


def test_spec_missing_is_reported(tmp_path):
    """A requirement with no Traces To line is missing its specification trace."""
    root = make_repo(tmp_path, spec="# Spec\n\nTraces To: R-AAA-001\n")
    row = next(r for r in check.check(root)["requirements"] if r["id"] == "R-AAA-002")
    assert "spec" in row["missing"]


def test_strict_flags_unknown_ids_in_traces_and_tags(tmp_path):
    """With --strict, ids in Traces To lines and feature tags that no requirement defines are problems."""
    root = make_repo(
        tmp_path,
        spec=SPEC + "\nTraces To: R-NOPE-001\n",
        feature=FEATURE.replace("@R-AAA-002", "@R-NOPE-002"),
        test=TEST + "# R-NOPE-003\n",
    )
    assert not [p for p in check.check(root)["problems"] if p["code"] == "unknown_id"]
    strict = check.check(root, strict=True)
    where = {p["where"].split(":")[0] for p in strict["problems"] if p["code"] == "unknown_id"}
    assert where == {"docs/specs/s.md", "tests/features/area/a.feature"}


def test_features_mode_checks_feature_files_only(tmp_path):
    """--features checks syntax and that every scenario carries a requirement tag."""
    root = make_repo(tmp_path)
    assert not check.main(["--root", str(root), "--features"])
    (root / "tests/features/area/b.feature").write_text("Feature: B\n  Scenario: bare\n    Given x\n", encoding="utf-8")
    report = check.check(root, features=True)
    assert report["ok"] is False
    assert report["problems"] == [
        {"code": "scenario_untagged", "where": "tests/features/area/b.feature:2", "name": "bare"}
    ]


def test_features_mode_reports_syntax_error(tmp_path):
    """A malformed feature file is a problem, not a crash."""
    root = make_repo(tmp_path, feature="Scenario: orphan\n")
    report = check.check(root, features=True)
    assert report["problems"][0]["code"] == "feature_syntax"
    assert report["problems"][0]["where"] == "tests/features/area/a.feature:1"


def test_features_mode_unknown_tag_id_is_a_problem(tmp_path):
    """A scenario tag naming no requirement fails --features."""
    root = make_repo(tmp_path, feature="Feature: A\n  @R-NOPE-001\n  Scenario: s\n    Given x\n")
    report = check.check(root, features=True)
    assert [p["code"] for p in report["problems"]] == ["unknown_id"]


def test_missing_requirements_file_is_a_problem(tmp_path):
    """A repository without the requirements file fails with a named problem."""
    report = check.check(tmp_path)
    assert report["ok"] is False
    assert report["problems"][0]["code"] == "requirements_missing"


def test_main_defaults_root_to_the_checkout(capsys):
    """Without --root the checker reads the checkout it sits in and prints a report."""
    status = check.main(["--prefix", "R-NO-SUCH"])
    assert not status
    assert "requirements: []" in capsys.readouterr().out


def test_render_quotes_and_nests():
    """The YAML writer quotes risky strings and nests lists of records."""
    text = check.render({"a": "x: y", "b": [], "c": [{"k": "v", "l": ["p"]}], "d": True, "e": 3, "f": "R-1"})
    assert 'a: "x: y"' in text
    assert "b: []" in text
    assert "- k: v" in text
    assert "d: true" in text
    assert "e: 3" in text
    assert "f: R-1" in text
    assert check.render({"l": ["a", "b"]}) == "l:\n  - a\n  - b\n"


def test_script_runs_as_a_program(tmp_path):
    """Run as a program, the checker exits 1 on a repository with an untraced requirement."""
    root = make_repo(tmp_path)
    command = [sys.executable, str(SCRIPTS / "check_traceability.py"), "--root", str(root)]
    done = subprocess.run(command, check=False, capture_output=True)
    assert done.returncode == 1
    assert b"ok: false" in done.stdout


def test_gherkin_parses_tags_background_outline_and_rules():
    """The parser keeps tags, inherits feature and rule tags, and reads docstrings and tables."""
    text = """# comment
@top
Feature: F
  desc line
  Background:
    Given b
  @one
  Scenario: s1
    Given a docstring
      \"\"\"
      Scenario: not a scenario
      \"\"\"
    And a table
      | a |
  Rule: r
    @two
    Example: s2
      * step
      But other
"""
    feature = gherkin.parse(text)
    assert feature["name"] == "F"
    assert [s["name"] for s in feature["scenarios"]] == ["s1", "s2"]
    assert feature["scenarios"][0]["tags"] == ["@top", "@one"]
    assert feature["scenarios"][0]["line"] == 8
    assert feature["scenarios"][0]["steps"] == ["Given a docstring", "And a table"]
    assert feature["scenarios"][1]["tags"] == ["@top", "@two"]
    assert feature["background"] == ["Given b"]


@pytest.mark.parametrize(
    ("text", "line", "message"),
    [
        ("", 0, "no Feature"),
        ("Scenario: s\n", 1, "before Feature"),
        ("Feature: A\nFeature: B\n", 2, "second Feature"),
        ("Feature: A\n  Given x\n", 2, "step outside"),
        ("Feature: A\n  Scenario: s\n", 2, "has no steps"),
        ("Feature: A\n  Scenario: s\n    Given x\n  Background:\n    Given y\n", 4, "Background after"),
        ("Feature: A\n  @t\n", 2, "tag with nothing"),
        ("Feature: A\n  Scenario: s\n    Given x\n      \"\"\"\n", 4, "unclosed doc string"),
        ("Feature: A\n  Scenario: s\n    Given x\n  nonsense\n", 4, "unrecognised line"),
        ("Feature: A\n  \"\"\"\n", 2, "doc string outside"),
        ("Feature: A\n  | a |\n", 2, "table outside"),
        ("Feature: A\n  Scenario: s\n    Given x\n    Examples:\n      | a |\n", 4, "Examples outside"),
        ("Feature: A\n  Scenario: s\n    Given x\n  Examples:\n", 4, "Examples outside"),
    ],
)
def test_gherkin_rejects_malformed_files(text, line, message):
    """Each malformed file raises one error naming its line."""
    with pytest.raises(gherkin.GherkinError) as caught:
        gherkin.parse(text)
    assert caught.value.line == line
    assert message in str(caught.value)


def test_gherkin_outline_examples_are_allowed():
    """Examples may follow a Scenario Outline and its steps."""
    text = "Feature: A\n  Scenario Outline: s\n    Given <x>\n    Examples:\n      | x |\n      | 1 |\n"
    assert gherkin.parse(text)["scenarios"][0]["kind"] == "Scenario Outline"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("R-AAA-001..003", ["R-AAA-001", "R-AAA-002", "R-AAA-003"]),
        ("R-AAA-001..R-AAA-002", ["R-AAA-001", "R-AAA-002"]),
        ("R-AAA-009..R-AAA-011", ["R-AAA-009", "R-AAA-010", "R-AAA-011"]),
        ("R-AAA-002..2, R-BBB-001 R-AAA-002", ["R-AAA-002", "R-BBB-001"]),
        ("R-AAA-005..005", ["R-AAA-005"]),
    ],
)
def test_ids_expand_ranges_with_zero_padding(value, expected):
    """A range names every id from start to end inclusive, keeping three-digit padding; duplicates collapse."""
    assert check.split_ids(value) == expected


@pytest.mark.parametrize("value", ["R-AAA-001..R-BBB-003", "R-AAA-003..001", "R-AAA-003..R-AAA-001", "R-AAA-001..x"])
def test_bad_ranges_are_rejected(value):
    """A range across prefixes, backwards, or malformed is a usage error."""
    with pytest.raises(ValueError, match="range"):
        check.split_ids(value)


def test_bad_range_on_the_command_line_is_a_usage_error(tmp_path, capsys):
    """A bad --ids range exits 2 with a message on standard error and no report."""
    with pytest.raises(SystemExit) as caught:
        check.main(["--root", str(make_repo(tmp_path)), "--ids", "R-AAA-003..001"])
    assert caught.value.code == 2
    assert "range" in capsys.readouterr().err


def test_range_selects_the_listed_requirements(tmp_path):
    """--ids with a range checks each id in it."""
    report = check.check(make_repo(tmp_path), ids="R-AAA-001..002")
    assert [r["id"] for r in report["requirements"]] == ["R-AAA-001", "R-AAA-002"]


def test_features_mode_lists_selected_ids_without_a_scenario(tmp_path):
    """--features with --ids or --prefix reports each selected id that no scenario tags."""
    root = make_repo(tmp_path)
    report = check.check(root, features=True, ids="R-AAA-001, R-BBB-001")
    assert report["ok"] is False
    assert report["requirements"] == [
        {"id": "R-AAA-001", "missing": []},
        {"id": "R-BBB-001", "missing": ["scenario"]},
    ]
    report = check.check(root, features=True, prefix="R-BBB")
    assert report["requirements"] == [{"id": "R-BBB-001", "missing": ["scenario"]}]
    assert check.main(["--root", str(root), "--features", "--ids", "R-BBB-001"]) == 1
    assert check.check(root, features=True, ids="R-AAA-001..002")["ok"] is True


def test_features_mode_reports_unknown_selected_id(tmp_path):
    """--features with an id no requirement defines reports it."""
    report = check.check(make_repo(tmp_path), features=True, ids="R-ZZZ-009")
    assert report["problems"] == [{"code": "unknown_id", "id": "R-ZZZ-009", "where": "--ids"}]


def test_features_mode_without_a_features_folder_is_a_problem(tmp_path):
    """A repository with no tests/features folder is not ok in --features mode."""
    root = make_repo(tmp_path)
    (root / "tests/features/area/a.feature").unlink()
    (root / "tests/features/area").rmdir()
    (root / "tests/features").rmdir()
    report = check.check(root, features=True)
    assert report["ok"] is False
    assert report["problems"] == [{"code": "features_missing", "where": "tests/features"}]
