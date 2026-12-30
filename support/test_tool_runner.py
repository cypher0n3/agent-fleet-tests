"""The in-process tool runner returns status, output, and the YAML document of a tool's main."""

import os
import sys

from tests.support.tool_runner import run_tool


def echo_main(argv):
    """A tool that prints its arguments and one environment value, and warns on standard error."""
    print("args:", ",".join(argv))
    print("home:", os.environ.get("TOOL_HOME", "none"))
    print("warn", file=sys.stderr)
    return 0


def load_pairs(text):
    """A loader that reads `key: value` lines, as the tests' stand-in for the YAML loader."""
    return dict(line.split(": ", 1) for line in text.splitlines())


def test_run_captures_output_status_and_environment():
    """The tool sees the given environment and its arguments; output and status come back."""
    result = run_tool(echo_main, ["a", "b"], {"TOOL_HOME": "/x"}, load_pairs)
    assert result.status in (0,)
    assert result.err == "warn\n"
    assert result.doc == {"args": "a,b", "home": "/x"}


def test_environment_is_restored_after_the_run():
    """The process environment is the same after the run as before."""
    os.environ["TOOL_HOME"] = "before"
    run_tool(echo_main, [], {"TOOL_HOME": "inside"}, load_pairs)
    assert os.environ["TOOL_HOME"] == "before"
    del os.environ["TOOL_HOME"]
    run_tool(echo_main, [], {"TOOL_HOME": "inside"}, load_pairs)
    assert "TOOL_HOME" not in os.environ


def test_system_exit_gives_its_code():
    """A tool that exits reports the exit code as the status; no code means 0, text means 1."""

    def exits(argv):
        raise SystemExit(int(argv[0]) if argv and argv[0].isdigit() else (argv[0] if argv else None))

    assert run_tool(exits, ["13"], {}, load_pairs).status == 13
    assert run_tool(exits, [], {}, load_pairs).status in (0,)
    assert run_tool(exits, ["bad"], {}, load_pairs).status == 1


def test_none_return_means_success():
    """A main that returns nothing is a success."""
    assert run_tool(lambda argv: None, [], {}, load_pairs).status in (0,)
