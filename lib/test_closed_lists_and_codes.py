"""Tests of the shared data reader, the exit-code table, its help lookup, and the closed lists (R-LIB-024)."""

import copy
import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agent-fleet-lib" / "scripts"))
assets = importlib.import_module("agent_fleet_lib.assets")
closed_lists = importlib.import_module("agent_fleet_lib.closed_lists")
exit_codes = importlib.import_module("agent_fleet_lib.exit_codes")
exit_help = importlib.import_module("agent_fleet_lib.exit_help")


def test_parse_reads_lists_of_scalars_and_flat_mappings():
    """Scalars, quoted strings with an escaped quote, and mapping items parse; comments and blanks are skipped."""
    text = ("# note\nnames:\n  - one\n  - 'it''s: ok'\n  - 7\n  - true\n\n"
            "rows:\n  - code: -1\n    name: x\n    flag: false\n")
    assert assets.parse(text) == {"names": ["one", "it's: ok", 7, True],
                                  "rows": [{"code": -1, "name": "x", "flag": False}]}


@pytest.mark.parametrize("text", [
    "key: value\n", "  - orphan\n", "just text\n", "a:\n  - k:v: w\n    bad\n", "a:\n    - x\n"])
def test_parse_refuses_a_shape_it_does_not_read_and_names_the_line(text):
    """A line outside the file shape raises ValueError with its number."""
    with pytest.raises(ValueError, match="line "):
        assets.parse(text)


def test_load_asset_reads_the_shipped_file():
    """A shipped data file loads as a mapping."""
    assert "kinds" in assets.load_asset("closed-lists.yaml")


def test_the_shipped_table_has_the_published_fixed_codes_and_every_reason():
    """Fixed codes keep their names, every reason is present, and each row is filled."""
    codes = exit_codes.CODES
    assert {name: codes[name] for name in exit_codes.FIXED.values()} == {
        "success": 0, "general_error": 1, "usage_error": 2, "interrupted": 130, "terminated": 143}
    assert set(exit_codes.REASONS) <= set(codes)
    assert all(row["meaning"] and row["remedy"] for row in exit_codes.TABLE["codes"])


def _changed(change):
    """Return a copy of the shipped table after `change` edits its rows."""
    table = copy.deepcopy(exit_codes.TABLE)
    change(table["codes"])
    return table


@pytest.mark.parametrize("change", [
    lambda rows: rows.append({**rows[3], "name": "other"}),
    lambda rows: rows.append({**rows[3], "code": 99}),
    lambda rows: rows[0].update(name="fine"),
    lambda rows: rows[3].update(code=256),
    lambda rows: rows[3].update(code="10"),
    lambda rows: rows[3].update(code=True),
    lambda rows: rows[3].update(extra=1),
    lambda rows: rows[3].pop("remedy"),
    lambda rows: rows.pop(4),
])
def test_validate_refuses_each_defect(change):
    """Each defect of a table raises ValueError."""
    with pytest.raises(ValueError):
        exit_codes.validate(_changed(change))


def test_lookup_by_code_name_and_all():
    """A code, a name in any case with hyphens, and no query each find their rows."""
    assert len(exit_help.lookup()) == len(exit_codes.TABLE["codes"])
    assert exit_help.lookup("17")[0]["name"] == "approval_required"
    assert exit_help.lookup(" Old-Format ")[0]["code"] == 11
    assert list(exit_help.lookup("lock_held")[0]) == list(exit_codes.FIELDS)
    assert exit_help.help_document("0")["exit_codes"][0]["name"] == "success"


def test_lookup_refuses_an_unknown_query_and_lists_the_choices():
    """An unknown query raises ValueError that names the choices."""
    with pytest.raises(ValueError, match="11 old_format"):
        exit_help.lookup("nope")


def test_closed_lists_have_no_repeat_and_the_named_sets_match():
    """No list repeats a value, and the named sets are the lists."""
    for name, values in closed_lists.ALL.items():
        assert len(values) == len(set(values)), name
    assert closed_lists.RESERVED_NAMES == {"operator", "fleet-monitor"}
    assert closed_lists.AGENT_TYPES == {"captain", "admiral", "watcher", "human", "lane"}
    assert "would_repair" in closed_lists.OUTCOMES
    assert "zone_differs" in closed_lists.NOTE_CODES
    assert "close_match" in closed_lists.REPAIR_STEPS
    assert "plot-thread" in closed_lists.REF_TYPES
    assert "command_timeout" in closed_lists.METER_ERROR_CODES
    assert all(kind.startswith("agent-fleet-") for kind in closed_lists.KINDS)
