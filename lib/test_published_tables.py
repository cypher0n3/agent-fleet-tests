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
machine = importlib.import_module("agent_fleet_lib.machine")
Machine, rule = machine.Machine, machine.rule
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


# Machine items (R-LIB-060). The library specification publishes each machine as `Machine: module.TABLE`,
# states as `- `state`: meaning.` (a final one ends `Final.`), transitions as `- `a` to `b` on `event`:`,
# and a waiting state ends `Waits:`. `or` joins states and `*` means every state.
# The list ends at the first line that is not a list item, an indented continuation, or blank.

_NAME = re.compile(r"`([\w*]+)`")
_GROUP = r"((?:`[\w*]+`(?:,\s+or\s+|,\s+| or )?)+)"
_TRANSITION = re.compile(rf"^- {_GROUP} to {_GROUP} on {_GROUP}")
# Every published machine and the unit that builds its table. A key leaves this list when its module registers
# the machine in `PUBLISHED`; a key on neither the list nor `PUBLISHED` fails the ratchet below.
_OWNING_UNIT = {
    "models.TASK": "T04", "claims.CLAIM": "T05", "outcomes.SEND_OUTCOME": "H06",
    "pending.SAVED_MESSAGE": "H09", "backends.BACKEND": "K05", "states.CARD": "D03",
    "seat_state.SEAT_STATE": "L22", "grants.GRANT": "B10",
}
_MACHINE_KEYS = set(_OWNING_UNIT)
_FIXTURE = """# Doc

Machine: `m.TABLE`.

Prose before the list, with a `token`.

- `a`: first.
  Waits: someone.
- `b`: second.
  Final.
- `c`: third.
- `available`: open.
- `reserved`: held.
- `away`: gone.
- `absent` to `a` on `create`: start.
- `a` or `c` to `b` on `end` or `stop`: finish.
- `*` to `c` on `reset`.
- `available`, `reserved`, or `away` to `reserved` on `hold`.

Prose after the list.

- `z`: a later list that is not part of the machine.
- `a` to `z` on `go`.

## Next

- `y`: not part of the machine.
"""


def list_items(lines):
    """Return the list items of a section, each with its indented continuation joined on."""
    items = []
    for line in lines:
        if line.startswith("- "):
            items.append(line)
        elif items and line.startswith("  ") and line.strip():
            items[-1] += " " + line.strip()
    return items


def list_block(lines):
    """Return the machine's list: from the first list item to the first line that is not part of the list."""
    block, started = [], False
    for line in lines:
        if line.startswith("- "):
            started = True
        elif started and line.strip() and not line.startswith(" "):
            break
        if started:
            block.append(line)
    return block


def machine_sections(text):
    """Return `{module.NAME: lines}` for each `Machine:` line, up to the next heading or machine."""
    found, current = {}, None
    for line in text.splitlines():
        match = re.match(r"^Machine: `([\w.]+)`", line)
        if match:
            current = found.setdefault(match.group(1), [])
        elif line.startswith("#"):
            current = None
        elif current is not None:
            current.append(line)
    return found


def published_machines():
    """Return the `Machine:` sections of every specification, keyed by `module.TABLE`."""
    found = {}
    specs = ROOT / "docs" / "specs"
    for path in sorted(specs.glob("*.md")):
        found.update(machine_sections(path.read_text(encoding="utf-8")))
    return found


def _marks_final(item):
    """Return whether a state item says the state is final."""
    return "final." in item.lower()


def _state_names(item):
    """Return the state names at the start of a state item, before its meaning."""
    return re.findall(r"`([A-Za-z_][\w]*)`", item.split(":", 1)[0])


def _expand_moves(states, pending):
    """Return the transitions and the entries (`absent` and any other source that is not a state)."""
    transitions, entries = set(), set()
    for sources, targets, events in pending:
        source_names = states if "*" in sources else sources
        target_names = states if "*" in targets else targets
        for source in source_names:
            for target in target_names:
                for event in events:
                    if source in states:
                        transitions.add((source, target, event))
                    else:
                        entries.add((event, target))
    return transitions, entries


def parse_machine(lines):
    """Return the states, final states, waiting states, transitions, and entries of one section.

    The machine is the list that starts at the section's first list item and ends at the first line that is not
    part of it. A repeated state name is the first mention. A list with no states or no transitions is an error.
    """
    states, final, waiting, pending = [], set(), set(), []
    for item in list_items(list_block(lines)):
        move = _TRANSITION.match(item)
        if move:
            pending.append(tuple(_NAME.findall(part) for part in move.groups()))
            continue
        if not item.startswith("- `"):
            continue
        for name in _state_names(item):
            if name in states:
                continue
            states.append(name)
            if _marks_final(item):
                final.add(name)
            if "waits:" in item.lower():
                waiting.add(name)
    transitions, entries = _expand_moves(tuple(states), pending)
    if not states:
        raise ValueError("the machine item lists no states")
    if not transitions and not entries:
        raise ValueError("the machine item lists no transitions")
    return tuple(states), final, waiting, transitions, entries


def machine_differences(table, parsed):
    """Return the parts in which a machine table differs from its parsed `Machine:` item."""
    states, final, waiting, transitions, entries = parsed
    found = []
    if table.states != states:
        found.append("states")
    if set(table.final) != final:
        found.append("final")
    if set(table.waiting) != waiting:
        found.append("waiting")
    if {(item.source, item.target, item.event) for item in table.transitions} != transitions:
        found.append("transitions")
    if set(table.entries) != entries:
        found.append("entries")
    return found


def unaccounted(published, registered, listed):
    """Return the published keys that are neither registered nor on the owning-unit list, sorted."""
    return sorted(set(published) - set(registered) - set(listed))


def test_published_machine_form_parses_states_transitions_and_waiting():
    """The parser reads the published form: states, final, waiting, `or`, `*`, entries, and continuations."""
    sections = machine_sections(_FIXTURE)
    assert list(sections) == ["m.TABLE"]
    states, final, waiting, transitions, entries = parse_machine(sections["m.TABLE"])
    assert states == ("a", "b", "c", "available", "reserved", "away")
    assert final == {"b"}
    assert waiting == {"a"}
    assert entries == {("create", "a")}
    assert ("a", "b", "end") in transitions
    assert ("c", "b", "stop") in transitions
    assert ("b", "c", "reset") in transitions
    assert ("available", "reserved", "hold") in transitions
    assert ("away", "reserved", "hold") in transitions
    assert not {"z", "y", "token"} & set(states)
    assert not {item for item in transitions if "z" in item}


def test_a_table_is_compared_on_states_final_waiting_transitions_and_entries():
    """A registered table equal to its item has no difference; each changed part is named."""
    parsed = parse_machine(machine_sections(_FIXTURE)["m.TABLE"])
    states = ("a", "b", "c", "available", "reserved", "away")
    rules = (
        rule("absent", "a", "create"), rule("a", "b", "end"), rule("c", "b", "end"), rule("a", "b", "stop"),
        rule("c", "b", "stop"), rule(("a", "c", "available", "reserved", "away"), "c", "reset"),
        rule(("available", "reserved", "away"), "reserved", "hold"),
    )
    build = Machine("m", states, ("b",), rules, {"a": "someone"})
    # The item also resets from the final `b`, which the table cannot; the comparison names that difference.
    assert machine_differences(build, parsed) == ["transitions"]
    same = (parsed[0], {"b"}, {"a"}, {item for item in parsed[3] if item[0] != "b"}, parsed[4])
    assert not machine_differences(build, same)
    assert machine_differences(build, (states[:2], set(), set(), set(), set())) == [
        "states", "final", "waiting", "transitions", "entries"]


def test_the_list_ends_where_the_machine_ends():
    """The card machine is its eight list items, not the unrelated bullets that follow in the section."""
    lines = published_machines()["states.CARD"]
    states, final, waiting, transitions, _ = parse_machine(lines)
    assert states == ("open", "interim", "deferred", "answered", "withdrawn", "superseded", "duplicate")
    assert final == {"answered", "withdrawn", "superseded", "duplicate"}
    assert waiting == {"interim", "deferred"}
    assert ("answered", "superseded", "superseded") in transitions
    assert len(list_block(lines)) < len(lines)


def test_a_machine_item_without_states_or_transitions_is_an_error():
    """A `Machine:` item that yields no states, or no transitions, fails instead of passing empty."""
    with pytest.raises(ValueError, match="no states"):
        parse_machine(["Prose only.", ""])
    with pytest.raises(ValueError, match="no states"):
        parse_machine(["- `a` to `b` on `go`."])
    with pytest.raises(ValueError, match="no transitions"):
        parse_machine(["- `a`: one.", "- `b`: two.", "  Final."])


def test_specification_machine_items_are_found():
    """Every `Machine:` item in the specifications is found, parses, and a second mention is skipped."""
    published = published_machines()
    assert set(published) == _MACHINE_KEYS
    for key, lines in published.items():
        states, final, waiting, transitions, entries = parse_machine(lines)
        assert states, key
        assert transitions or entries, key
        assert final <= set(states) and waiting <= set(states), key
    text = "Machine: `m.TABLE`\n\n- `a`: one.\n- `a`: two. Final.\n- `a` to `a` on `go`.\n"
    states, final, _, _, _ = parse_machine(machine_sections(text)["m.TABLE"])
    assert states == ("a",)
    assert final == set()


def test_every_published_machine_is_registered_or_named_for_its_unit():
    """A published key needs a registered table or an owning unit; the list holds no stale or registered key."""
    published = published_machines()
    registered = machine.PUBLISHED
    assert unaccounted(published, registered, _OWNING_UNIT) == []
    assert unaccounted({"x.NEW": [], **published}, registered, _OWNING_UNIT) == ["x.NEW"]
    assert set(_OWNING_UNIT) <= set(published)
    assert not set(_OWNING_UNIT) & set(registered)
    assert all(unit for unit in _OWNING_UNIT.values())
