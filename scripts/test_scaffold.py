"""The test repository's coverage settings hold the bar the gate requires."""

import configparser
from pathlib import Path

COVERAGE_RC = Path(__file__).resolve().parents[1] / ".coveragerc"


def test_coverage_floor_is_one_hundred_with_branch():
    """Line and branch coverage must reach 100 percent, or the gate fails."""
    config = configparser.ConfigParser()
    assert config.read(COVERAGE_RC), f"missing coverage config: {COVERAGE_RC}"
    assert config.getboolean("run", "branch")
    assert config.getint("report", "fail_under") == 100
