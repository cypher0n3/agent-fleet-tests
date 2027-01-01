"""The published tables equal the code (R-LIB-024).

The library specification publishes the exit-code table and the closed lists; this test reads them and fails when
the shipped data files differ. The scenarios of features/lib/output_and_exit_codes.feature that carry R-LIB-024
run through the steps of steps/l01.py.
"""

import importlib
import re
from pathlib import Path

import pytest
from pytest_bdd import scenario

from .steps.numbers import expand

ROOT = Path(__file__).resolve().parents[2]
closed_lists = importlib.import_module("agent_fleet_lib.closed_lists")
exit_codes = importlib.import_module("agent_fleet_lib.exit_codes")
SPEC = (ROOT / "docs" / "specs" / "agent-fleet-lib.md").read_text(encoding="utf-8")
FEATURE = "lib/output_and_exit_codes.feature"
pytest_plugins = ["tests.lib.steps.l01"]
ROW = re.compile(r"^- (\d+) `(\w+)`(?: or `(\w+)`)?", re.MULTILINE)


def section(heading):
    """Return the text of one specification section, up to the next heading."""
    start = SPEC.index(f"\n## {heading}\n")
    end = SPEC.find("\n## ", start + 1)
    return SPEC[start:end if end > 0 else len(SPEC)]


def published_rows():
    """Return `(code, name)` of each published exit code, with the second code of the `130 ..., 143 ...` line."""
    text = section("Exit Codes")
    rows = [(int(code), name) for code, name, _ in ROW.findall(text)]
    tail = re.search(r"^- 130 `\w+`, (143) `(\w+)`", text, re.MULTILINE)
    return rows + [(int(tail.group(1)), tail.group(2))]


def ticks(text):
    """Return every back-quoted lowercase word of a text."""
    return re.findall(r"`([a-z][\w-]*)`", text)


def line_after(prefix):
    """Return the specification line that starts with `prefix`, without the prefix."""
    return next(line for line in SPEC.splitlines() if line.startswith(prefix))[len(prefix):]


def test_exit_table_equals_the_spec_list():
    """The shipped table has the code and the name of each published row and no other."""
    shipped = [(row["code"], row["name"]) for row in exit_codes.TABLE["codes"]]
    assert sorted(shipped) == sorted(published_rows())


def test_a_second_published_name_is_not_a_row_of_its_own():
    """Code 12 is `lock_held` in the table; `lock_timeout` is the same row's other condition."""
    text = section("Exit Codes")
    assert "- 12 `lock_held` or `lock_timeout`" in text
    assert "lock_timeout" not in exit_codes.CODES


def test_retired_numbers_are_the_published_ones_and_unused():
    """The spec's retired list is the list the scenario checks, and the table holds none of it."""
    text = section("Exit Codes")
    retired = re.search(r"No other number is used: (.*?) are retired", text).group(1)
    feature = (ROOT / "tests" / "features" / FEATURE).read_text(encoding="utf-8")
    assert retired in feature.replace("or ", "and ")
    assert expand(retired) >= {20, 21}
    assert not expand(retired) & set(exit_codes.CODES.values())


@pytest.mark.parametrize("name, words", [
    ("kinds", lambda: ["agent-fleet-" + word for word in ticks(
        re.search(r"The file kinds, all prefixed `agent-fleet-`: (.*?)\.\n", SPEC).group(1))]),
    ("outcomes", lambda: ticks(re.search(r"`outcome` \((.*?)\)", SPEC).group(1))),
    ("note_codes", lambda: ticks(re.sub(r"\([^)]*\)", "", line_after("Note codes:")))),
    ("repair_steps", lambda: [word for word in ticks(re.search(
        r"The steps \(.*?\), each a note `step`: (.*?)\.\n", SPEC).group(1)) if word != "pending"]
     + ticks(re.search(r"adds the pattern repairs (.*?) \(\[", SPEC).group(1))),
    ("ref_types", lambda: ticks(line_after("Built-in types:"))),
    ("meter_error_codes", lambda: ticks(re.search(r"meter error codes \((.*?)\)", SPEC).group(1))),
    ("agent_types", lambda: ticks(re.search(r"Agent types are the built-ins (.*?) \(no definition", SPEC).group(1))),
])
def test_each_closed_list_equals_the_published_one(name, words):
    """The list in `closed-lists.yaml` holds the published values, each once, in lowercase snake_case or kind form."""
    assert list(closed_lists.ALL[name]) == words()


def test_reserved_sender_names_are_published():
    """The spec names `operator*` and `fleet-monitor` as the reserved sender names."""
    assert "(`operator*`, `fleet-monitor`)" in SPEC
    assert closed_lists.RESERVED_NAMES == {"operator", "fleet-monitor"}


@scenario(FEATURE, "The exit code table is published once with one meaning per code")
def test_scenario_table_published_once():
    """Run the scenario."""


@scenario(FEATURE, "A listed condition exits with its code")
def test_scenario_condition_exits_with_its_code():
    """Run the outline."""


@scenario(FEATURE, "The help command prints the table or one row")
def test_scenario_help_prints_one_row():
    """Run the scenario."""


@scenario(FEATURE, "No tool exits with a retired number")
def test_scenario_no_retired_number():
    """Run the scenario."""


@scenario(FEATURE, "A check whose findings need attention exits 1 with no error record")
def test_scenario_check_findings_exit_one():
    """Run the scenario."""
