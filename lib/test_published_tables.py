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


# Machine items (R-LIB-060). The library specification publishes each machine as `Machine: module.TABLE`,
# states as `- `state`: meaning.` (a final one ends `Final.`), transitions as `- `a` to `b` on `event`:`,
# and a waiting state ends `Waits:`. `or` joins states and `*` means every state.

_NAME = re.compile(r"`([\w*]+)`")
_GROUP = r"((?:`[\w*]+`(?:,\s+or\s+|,\s+| or )?)+)"
_TRANSITION = re.compile(rf"^- {_GROUP} to {_GROUP} on {_GROUP}")
_MACHINE_KEYS = {
    "models.TASK", "claims.CLAIM", "outcomes.SEND_OUTCOME", "pending.SAVED_MESSAGE",
    "backends.BACKEND", "states.CARD",
}
_FIXTURE = """# Doc

Machine: `m.TABLE`.

- `early`: skipped because it is before the state list.

The states are

- `a`: first.
  Waits: someone.
- `b`: second.
  Final.
- `c`: third.
- `available`: open.
- `reserved`: held.
- `away`: gone.

The transitions are:

- `absent` to `a` on `create`: start.
- `a` or `c` to `b` on `end` or `stop`: finish.
- `*` to `c` on `reset`.
- `available`, `reserved`, or `away` to `reserved` on `hold`.

## Next

- `z`: not part of the machine.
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

    State items after a line `The states are` are the machine; a section with no such line is read whole.
    A repeated state name is the first mention.
    """
    states, final, waiting, pending = [], set(), set(), []
    start = next((number for number, line in enumerate(lines) if line.startswith("The states are")), 0)
    for item in list_items(lines[start:]):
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
    return tuple(states), final, waiting, transitions, entries


def test_published_machine_form_parses_states_transitions_and_waiting():
    """The parser reads the published form: states, final, waiting, `or`, `*`, entries, and continuations."""
    sections = machine_sections(_FIXTURE)
    assert list(sections) == ["m.TABLE"]
    states, final, waiting, transitions, entries = parse_machine(sections["m.TABLE"])
    assert states == ("a", "b", "c", "available", "reserved", "away")
    assert "early" not in states
    assert final == {"b"}
    assert waiting == {"a"}
    assert entries == {("create", "a")}
    assert ("a", "b", "end") in transitions
    assert ("c", "b", "stop") in transitions
    assert ("b", "c", "reset") in transitions
    assert ("available", "reserved", "hold") in transitions
    assert ("away", "reserved", "hold") in transitions
    assert "z" not in states


def test_specification_machine_items_are_found():
    """Every `Machine:` item in the specifications is found, and a second mention of a state is skipped."""
    assert set(published_machines()) == _MACHINE_KEYS
    text = "Machine: `m.TABLE`\n\n- `a`: one.\n- `a`: two. Final.\n"
    states, final, _, _, _ = parse_machine(machine_sections(text)["m.TABLE"])
    assert states == ("a",)
    assert final == set()
