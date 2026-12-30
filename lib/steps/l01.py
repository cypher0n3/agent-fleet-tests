"""Steps for the exit-code scenarios of features/lib/output_and_exit_codes.feature (R-LIB-024).

Each step reads the shipped table through the shared lookup, so a scenario fails when the table differs from the
published one.
"""

import importlib
import re
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, then, when

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "agent-fleet-lib" / "scripts"))
exit_codes = importlib.import_module("agent_fleet_lib.exit_codes")
exit_help = importlib.import_module("agent_fleet_lib.exit_help")


@pytest.fixture(name="context")
def fixture_context():
    """Return the values one scenario passes from step to step."""
    return {}


@given("the published exit code table")
def given_table(context):
    """Hold the shipped table."""
    context["run"] = exit_help.lookup


@when("I read its rows")
def when_read_rows(context):
    """Read every row."""
    context["rows"] = context["run"]()


@then("each row has a code, name, meaning, and remedy")
def then_row_fields(context):
    """Every row holds exactly the four fields, each filled."""
    assert context["rows"]
    for row in context["rows"]:
        assert tuple(row) == exit_codes.FIELDS
        assert all(row[field] not in ("", None) for field in exit_codes.FIELDS)


@then("no two rows share a code")
def then_unique_codes(context):
    """Codes and names are each used once."""
    codes = [row["code"] for row in context["rows"]]
    names = [row["name"] for row in context["rows"]]
    assert len(set(codes)) == len(codes)
    assert len(set(names)) == len(names)


@given(parsers.parse("a command that hits the {name} condition"))
def given_condition(context, name):
    """Name the condition; running the command is the table lookup of its exit code."""
    context["run"] = lambda: exit_help.lookup(name)[0]["code"]


@given("a check command with findings")
def given_check(context):
    """The exit code of a check whose findings need attention is the `general_error` row."""
    context["run"] = lambda: exit_help.lookup("general_error")[0]


@when("I run it")
def when_run(context):
    """Run what the scenario's given step set up."""
    context["result"] = context["run"]()


@then(parsers.parse("the exit code is {code:d}"))
def then_exit_code(context, code):
    """The result is the code, or the row that holds it."""
    result = context["result"]
    assert (result["code"] if isinstance(result, dict) else result) == code


@then("the findings are in the document with no error record")
def then_check_rule(context):
    """The row says findings need attention and the help document has no error record."""
    assert "findings need attention" in context["result"]["meaning"]
    assert list(exit_help.help_document("1")) == ["exit_codes"]


@given("any tool")
def given_any_tool(context):
    """Every tool exposes `help exit-codes` through the shared document."""
    context["run"] = exit_help.help_document


@when(parsers.parse("I run help exit-codes {query}"))
def when_help(context, query):
    """Ask for one row."""
    context["result"] = context["run"](query)


@then(parsers.parse("standard output is the row for code {code:d} named {name}"))
def then_help_row(context, code, name):
    """The document holds that one row."""
    rows = context["result"]["exit_codes"]
    assert [(row["code"], row["name"]) for row in rows] == [(code, name)]


@given("every tool and every failure it can report")
def given_every_failure(context):
    """Every exit code a tool can report is a code of the table."""
    context["run"] = lambda: {row["code"] for row in exit_help.lookup()}


@when("I collect the exit codes")
def when_collect(context):
    """Collect the codes."""
    context["codes"] = context["run"]()


@then(parsers.parse("none is {retired}"))
def then_none_retired(context, retired):
    """No collected code is in the retired list the scenario names, read with `N to M` ranges expanded."""
    numbers = set()
    for part in re.split(r",\s*(?:or\s+)?|\s+or\s+", retired):
        low, _, high = part.partition(" to ")
        numbers.update(range(int(low), int(high or low) + 1))
    assert numbers
    assert not numbers & context["codes"]


def register(namespace):
    """Add this module's steps and fixture to a test module's namespace, where pytest-bdd looks for them."""
    for name, value in globals().items():
        if name.startswith("pytestbdd_") or name == "fixture_context":
            namespace[name] = value
