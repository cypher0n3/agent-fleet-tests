"""Steps of the bootstrap scenarios (R-LIB-002): a generated tool run as a real program."""

import subprocess
import sys

from pytest_bdd import given, then, when

from agent_fleet_lib import bootstrap_blocks as blocks

LIB_SCRIPTS = "agent-fleet-lib/scripts"


def write_tool(folder, body):
    """Write a tool that holds the generated bootstrap block, then `body`; return its path."""
    folder.mkdir(parents=True, exist_ok=True)
    tool = folder / "tool.py"
    tool.write_text(f"{blocks.render_block(blocks.source_text())}\n{body}\n", encoding="utf-8")
    return tool


@given("a copy of a tool in a skills root with no agent-fleet-lib folder", target_fixture="tool")
def _tool_without_the_library(tmp_path):
    return write_tool(tmp_path / "skills" / "herdr" / "scripts", 'print("ran")')


@given("a skills root that holds agent-fleet-lib and a tool reached through a symbolic link from another folder",
       target_fixture="tool")
def _tool_behind_a_link(tmp_path):
    root = (tmp_path / "skills").resolve()
    (root / "agent-fleet-lib" / "scripts").mkdir(parents=True)
    (root / "agent-fleet-lib" / "SKILL.md").write_text("skill", encoding="utf-8")
    real = write_tool(root / "herdr" / "scripts", "import sys\nprint(sys.path[0])")
    link = tmp_path.resolve() / "links" / "one" / "tool.py"
    link.parent.mkdir(parents=True)
    link.symlink_to(real)
    return link


@when("I run the tool", target_fixture="outcome")
def _run_the_tool(tool):
    return subprocess.run([sys.executable, str(tool)], capture_output=True, text=True, check=False)


@then("the exit code is 13")
def _exit_13(outcome):
    assert outcome.returncode == 13


@then("standard output is a YAML record with code skill_missing and retryable false")
def _record_fields(outcome):
    lines = outcome.stdout.splitlines()
    assert lines[0] == "error:"
    assert "  code: skill_missing" in lines
    assert "  retryable: false" in lines


@then("the message names agent-fleet-lib and says to install the agent-fleet skills with dotagents")
def _record_message(outcome):
    message = next(line for line in outcome.stdout.splitlines() if line.startswith("  message: "))
    assert "agent-fleet-lib" in message
    assert "install the agent-fleet skills with dotagents" in message


@then("the record has no terminal Error line")
def _no_error_line(outcome):
    assert "Error" not in outcome.stdout
    assert not outcome.stderr


@then("the tool starts with agent-fleet-lib scripts first on its module path")
def _library_first(outcome, tool):
    assert not outcome.returncode, outcome.stderr
    expected = tool.resolve().parents[2] / LIB_SCRIPTS
    assert outcome.stdout.strip() == str(expected)
