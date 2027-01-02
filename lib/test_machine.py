"""The state-machine core (R-LIB-060, R-LIB-063, R-LIB-065).

A requested state outside the allowed set is refused, the allowed states are sorted, and nothing is written.
The stored field is the state. A transition applies the field changes it implies and refuses a contradiction.
"""

import pytest
from pytest_bdd import scenario

from agent_fleet_lib import machine as machine_module
from agent_fleet_lib.errors import UsageError
from agent_fleet_lib.machine import (
    ABSENT, Effect, Machine, MachineDefinitionError, MachineError, Transition, is_count_or_time, register,
    rule, table_defects,
)

FEATURE = "lib/state_and_derived.feature"
pytest_plugins = ["tests.lib.steps.l16"]


def _two_step():
    """A machine whose only open state can go to `b` or `c`, never to itself."""
    return Machine(
        "sample",
        ("a", "b", "c"),
        ("c",),
        (rule("a", ("b", "c"), "go"), rule("b", "c", "end")),
    )


def _line(states=("a", "b"), final=("b",), rules=None, waiting=None, effects=()):
    """Build a small machine; the default moves `a` to `b`."""
    chosen = (rule("a", "b", "go"),) if rules is None else rules
    return Machine("sample", states, final, chosen, waiting, effects)


def test_transition_outside_allowed_set_is_refused_with_sorted_allowed():
    """A state that is not a next state is transition_refused, and allowed is sorted (R-LIB-060)."""
    machine = _two_step()
    item = {"state": "a"}
    with pytest.raises(MachineError) as caught:
        machine.transition(item, "a", subject="item")
    record = caught.value.record()
    assert record["code"] == "transition_refused"
    assert record["subject"] == "item"
    assert record["current"] == "a"
    assert record["requested"] == "a"
    assert record["allowed"] == ["b", "c"]
    assert record["allowed"] == sorted(record["allowed"])
    assert item == {"state": "a"}
    assert caught.value.exit_code == 1
    assert caught.value.retryable is False


def test_a_broken_table_is_rejected():
    """Each way a table can break the machine rules is a definition error (R-LIB-060)."""
    valid = (rule("a", "b", "go"),)
    cases = (
        (("", ("a",), (), ()), {}, "a machine needs a name"),
        ((None, ("a",), (), ()), {}, "a machine needs a name"),
        (("sample", ["a"], ("a",), ()), {}, "states, final, and rules are tuples"),
        (("sample", ("a",), ["a"], ()), {}, "states, final, and rules are tuples"),
        (("sample", ("a", "b"), ("b",), [valid[0]]), {}, "states, final, and rules are tuples"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": ["nope"]}, "effects is a tuple of effects"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (object(),)}, "effects is a tuple of effects"),
        (("sample", ("a", "b"), ("b",), valid), {"waiting": ["a"]}, "waiting is a mapping"),
        (("sample", ("A", "b"), ("b",), valid), {}, "lowercase snake_case"),
        (("sample", (1, "b"), ("b",), valid), {}, "lowercase snake_case"),
        (("sample", ("retry_count", "b"), ("b",), valid), {}, "count or a time"),
        (("sample", ("a", "a", "b"), ("b",), valid), {}, "listed twice"),
        (("sample", ("a", "b"), ("c",), valid), {}, "are not states"),
        (("sample", ("a", "b"), ("b",), valid), {"waiting": {"b": "later"}}, "only a non-final"),
        (("sample", ("a", "b"), ("b",), valid), {"waiting": {"z": "later"}}, "only a non-final"),
        (("sample", ("a", "b"), ("b",), valid), {"waiting": {"a": ""}}, "needs a waiting limit"),
        (("sample", ("a", "b"), ("b",), valid), {"waiting": {"a": 1}}, "needs a waiting limit"),
        (("sample", ("a", "b"), ("b",), ("nope",)), {}, "a rule is sources"),
        (("sample", ("a", "b"), ("b",), (("a", "b", "go"),)), {}, "a rule is sources"),
        (("sample", ("a", "b"), ("b",), (("a", ("b",), "go", False),)), {}, "lists sources and targets"),
        (("sample", ("a", "b"), ("b",), ((("a",), "b", "go", False),)), {}, "lists sources and targets"),
        (("sample", ("a", "b"), ("b",), ((("a", 1), ("b",), "go", False),)), {}, "lists sources and targets"),
        (("sample", ("a", "b"), ("b",), ((("a",), (None,), "go", False),)), {}, "lists sources and targets"),
        (("sample", ("a", "b"), ("b",), ((("a",), ("b",), 1, False),)), {}, "names an event"),
        (("sample", ("a", "b"), ("b",), ((("a",), ("b",), "", False),)), {}, "names an event"),
        (("sample", ("a", "b"), ("b",), ((("a",), ("b",), "go", 1),)), {}, "names an event"),
        (("sample", ("a", "b"), ("b",), (rule("z", "a", "go"),)), {}, "outside the table"),
        (("sample", ("a", "b"), ("b",), (rule("a", "z", "go"),)), {}, "outside the table"),
        (("sample", ("a", "b"), ("b",), (rule(ABSENT, "z", "create"),)), {}, "which is not a state"),
        (("sample", ("a", "b"), ("b",), (rule(ABSENT, "a", "create"), rule(ABSENT, "b", "create"))), {}, "enters both"),
        (("sample", ("a", "b"), ("b",), (rule("b", "a", "back"),)), {}, "has an exit"),
        (("sample", ("a", "b"), ("b",), (rule("a", "b", "go"), rule("b", "b", "spin"))), {}, "has an exit"),
        (("sample", ("a", "b"), ("b",), (rule("a", "a", "spin"),)), {}, "way out"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (Effect(clear=["x"]),)}, "lists its fields"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (Effect(sets=["x"]),)}, "lists its fields"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (Effect(clear=("",)),)}, "names a field"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (Effect(clear=(1,)),)}, "names a field"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (Effect(source="nope"),)}, "which is not a state"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (Effect(target="nope"),)}, "which is not a state"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (Effect(event=""),)}, "names an event"),
        (("sample", ("a", "b"), ("b",), valid), {"effects": (Effect(event=1),)}, "names an event"),
    )
    for args, kwargs, text in cases:
        with pytest.raises(MachineDefinitionError, match=text):
            Machine(*args, **kwargs)


def test_a_stuck_state_is_named_and_a_valid_table_has_no_defect():
    """The table test names each non-final state with no way out, and accepts a sound table (R-LIB-060)."""
    with pytest.raises(MachineDefinitionError) as caught:
        _line(("idle", "gone", "also"), ("gone",), (rule(ABSENT, "gone", "create"),))
    assert caught.value.states == ("idle", "also")
    assert table_defects("sample", ("idle", "gone", "also"), ("gone",), (rule(ABSENT, "gone", "create"),)) == (
        "idle", "also")
    assert table_defects("sample", ("a", "b"), ("b",), (rule("a", "b", "go"),)) == ()
    with pytest.raises(MachineDefinitionError):
        table_defects("sample", ("retry_count",), (), ())


def test_waiting_a_guard_and_a_repeated_entry_are_a_sound_table():
    """A wait, a guarded exit from a final state, and the same entry twice are allowed (R-LIB-060)."""
    waiting = _line(("a", "b"), ("b",), (rule(ABSENT, "b", "create"),), {"a": "an operator"})
    assert waiting.waiting == {"a": "an operator"}
    assert waiting.entries == (("create", "b"),)
    guarded = _line(
        ("a", "b"), ("b",),
        (rule("a", "b", "go"), rule("b", "a", "reopen", guarded=True)),
    )
    assert guarded.check("b", "a", guard="reopen").guarded is True
    twice = _line(
        ("a", "b"), ("b",),
        (rule(ABSENT, "a", "create"), rule(ABSENT, "a", "create"), rule("a", "b", "go")),
    )
    assert twice.enter("create") == "a"


def test_known_allowed_and_read_state():
    """A state is known, its next states are sorted, and a read folds case without writing (R-LIB-060, R-LIB-063)."""
    machine = _two_step()
    assert machine.known("a") is True
    assert machine.known("z") is False
    assert machine.allowed("a") == ("b", "c")
    assert not machine.allowed("missing")
    item = {"state": "A", "log": [{"state": "c"}]}
    assert machine.read_state(item) == "a"
    assert item == {"state": "A", "log": [{"state": "c"}]}
    assert machine.read_state({"state": "b"}) == "b"
    with pytest.raises(MachineError) as missing:
        machine.read_state({}, subject="item")
    assert missing.value.record()["value"] is None
    with pytest.raises(MachineError) as unknown:
        machine.read_state({"state": "nope"})
    record = unknown.value.record()
    assert record["code"] == "state_unknown_value"
    assert record["subject"] == "sample"
    assert record["allowed"] == ["a", "b", "c"]
    record["allowed"].append("z")
    assert unknown.value.record()["allowed"] == ["a", "b", "c"]
    assert unknown.value.exit_code == 10
    assert unknown.value.retryable is True


def test_enter_check_and_the_sorted_event():
    """Enter names the first state, and a check folds case and takes the named event (R-LIB-060)."""
    machine = _line(
        ("a", "b", "c"), ("c",),
        (
            rule(ABSENT, "a", "create"), rule(ABSENT, "b", "open"),
            rule("a", "b", "move"), rule("a", "b", "go"),
            rule("b", "c", "end"),
        ),
    )
    assert machine.enter("create", subject="item") == "a"
    with pytest.raises(MachineError) as missed:
        machine.enter("nope", subject="item")
    missed_record = missed.value.record()
    assert missed_record["current"] == ABSENT
    assert missed_record["allowed"] == ["a", "b"]
    assert missed.value.exit_code == 10
    with pytest.raises(MachineError) as closed:
        _line().enter("create")
    assert closed.value.exit_code == 1
    assert closed.value.record()["subject"] == "sample"
    found = machine.check("A", "b", subject="item", event="go")
    assert found == Transition("a", "b", "go", False)
    with pytest.raises(MachineError) as unknown:
        machine.check("nope", "b")
    assert unknown.value.record()["code"] == "state_unknown_value"
    with pytest.raises(MachineError):
        machine.check("a", "c")


def test_a_refusal_writes_nothing_and_a_success_writes_the_state():
    """A refusal leaves the item as it was, even in case, and a taken move writes the state (R-LIB-060)."""
    machine = _two_step()
    folded = {"state": "A", "log": [{"state": "a"}]}
    with pytest.raises(MachineError) as refused:
        machine.transition(folded, "a")
    assert folded == {"state": "A", "log": [{"state": "a"}]}
    assert refused.value.record()["current"] == "a"
    assert refused.value.exit_code == 1
    unknown = {"state": "nope", "title": "keep"}
    with pytest.raises(MachineError):
        machine.transition(unknown, "b")
    assert unknown == {"state": "nope", "title": "keep"}
    item = {"state": "a", "title": "keep"}
    assert not machine.transition(item, "b")
    assert item == {"state": "b", "title": "keep"}


def test_a_requested_state_is_case_folded_like_the_stored_one():
    """`Done` is the state `done`, and the stored value takes the table's spelling (R-LIB-060)."""
    machine = _two_step()
    item = {"state": "A"}
    machine.transition(item, "B")
    assert item == {"state": "b"}
    assert machine.check("a", "C").target == "c"
    with pytest.raises(MachineError) as refused:
        machine.transition({"state": "a"}, "A")
    assert refused.value.record()["requested"] == "a"
    with pytest.raises(MachineError) as unknown:
        machine.transition({"state": "a"}, "Nope")
    assert unknown.value.record()["requested"] == "Nope"


def _joined():
    """Three events join `a` to `b`, and one guarded event joins `b` to `a`."""
    return _line(
        ("a", "b"), ("b",),
        (rule("a", "b", "move"), rule("a", "b", "go"), rule("a", "b", "end"),
         rule("b", "a", "reopen", guarded=True)),
        effects=(Effect(event="go", sets=("by",)),),
    )


def test_an_event_chooses_among_edges_that_join_the_same_states():
    """The named event picks its edge, and its own effects apply (R-LIB-060, R-LIB-065)."""
    machine = _joined()
    item = {"state": "a"}
    notes = machine.transition(item, "b", event="go", assigns={"by": "ada"})
    assert item == {"state": "b", "by": "ada"}
    assert [entry["switch"] for entry in notes] == ["by"]
    assert machine.check("a", "b", event="end").event == "end"
    assert machine.check("b", "a", guard="reopen", event="reopen").event == "reopen"
    single = _two_step()
    assert single.check("b", "c", event="end").event == "end"
    assert single.check("b", "c").event == "end"


def test_an_ambiguous_edge_needs_an_event_and_a_wrong_event_is_refused():
    """Several events on one edge refuse without an event, naming them sorted, and write nothing (R-LIB-060)."""
    machine = _joined()
    item = {"state": "A"}
    with pytest.raises(MachineError) as missing:
        machine.transition(item, "b", subject="item")
    record = missing.value.record()
    assert record["code"] == "transition_refused"
    assert record["events"] == ["end", "go", "move"]
    assert record["current"] == "a" and record["requested"] == "b"
    assert missing.value.exit_code == 10
    with pytest.raises(MachineError) as wrong:
        machine.transition(item, "b", event="nope")
    assert wrong.value.record()["events"] == ["end", "go", "move"]
    assert wrong.value.record()["code"] == "transition_refused"
    with pytest.raises(MachineError) as single:
        _two_step().transition(item, "c", event="nope")
    assert single.value.record()["events"] == ["go"]
    assert item == {"state": "A"}
    with pytest.raises(MachineError):
        machine.check("a", "b")
    with pytest.raises(MachineError):
        machine.check("b", "a", event="reopen")
    with pytest.raises(MachineError):
        machine.check("b", "b", event="go")


def test_a_wrong_event_on_a_guarded_only_edge_is_refused():
    """A named event must match the guarded edge too, and the refusal lists its event (R-LIB-060)."""
    machine = _joined()
    with pytest.raises(MachineError) as wrong:
        machine.check("b", "a", guard="reopen", event="bogus")
    assert wrong.value.record()["events"] == ["reopen"]
    assert wrong.value.record()["code"] == "transition_refused"
    item = {"state": "b"}
    with pytest.raises(MachineError):
        machine.transition(item, "a", guard="reopen", event="bogus")
    assert item == {"state": "b"}
    assert machine.check("b", "a", guard="reopen", event="reopen").event == "reopen"


def test_exit_follows_whether_a_later_call_can_reach_the_state():
    """Exit 10 when a guard or a later state can reach the request, and 1 when nothing can (R-LIB-060)."""
    guarded = _line(
        ("a", "b"), ("b",),
        (rule("a", "b", "go"), rule("b", "a", "reopen", guarded=True)),
    )
    with pytest.raises(MachineError) as later:
        guarded.transition({"state": "b"}, "a")
    assert later.value.exit_code == 10
    with pytest.raises(MachineError) as wrong_guard:
        guarded.check("b", "a", guard="other")
    assert wrong_guard.value.exit_code == 10
    assert guarded.check("b", "a", guard="reopen").event == "reopen"
    cycle = _line(
        ("a", "b", "c", "d"), ("d",),
        (rule("a", "b", "go"), rule("b", "a", "back"), rule("a", "d", "end"), rule("b", "d", "end"),
         rule("c", "d", "end")),
    )
    with pytest.raises(MachineError) as unreachable:
        cycle.transition({"state": "a"}, "c")
    assert unreachable.value.exit_code == 1
    waiting = _line(("a", "b"), ("b",), (rule(ABSENT, "b", "create"),), {"a": "later"})
    with pytest.raises(MachineError) as nowhere:
        waiting.transition({"state": "a"}, "b")
    assert nowhere.value.exit_code == 1
    with pytest.raises(MachineError) as absent:
        _two_step().transition({"state": "a"}, "nope")
    assert absent.value.exit_code == 1


def test_implied_fields_are_cleared_or_set_and_a_note_reports_each_change():
    """A move clears and sets the fields its effects name, and skips a value that did not change (R-LIB-065)."""
    machine = _line(
        ("pending", "blocked", "done"), ("done",),
        (
            rule("pending", ("blocked", "done"), "go"),
            rule("blocked", ("pending", "blocked"), "go"),
            rule("done", "pending", "reopen", guarded=True),
        ),
        {"blocked": "an operator"},
        (
            Effect(target="done", sets=("completed_at", "reason")),
            Effect(target="done", sets=("completed_at",)),
            Effect(event="other", clear=("extra",)),
            Effect(source="done", target="pending", clear=("reason",)),
            Effect(event="reopen", clear=("reason",)),
        ),
    )
    entered = {"status": "pending"}
    notes = machine.transition(entered, "blocked", field="status", assigns={"blocked_reason": "need a file"})
    assert entered["blocked_reason"] == "need a file"
    assert notes[0]["switch"] == "blocked_reason"
    assert "from" not in notes[0]
    assert notes[0]["to"] == "need a file"
    same = {"status": "pending", "blocked_reason": "need a file"}
    assert not machine.transition(same, "blocked", field="status", assigns={"blocked_reason": "need a file"})
    changed = {"status": "pending", "blocked_reason": "old"}
    replaced = machine.transition(changed, "blocked", field="status", assigns={"blocked_reason": "new"})
    assert replaced[0]["from"] == "old" and replaced[0]["to"] == "new"
    loop = {"status": "blocked", "blocked_reason": "old", "title": "keep"}
    looped = machine.transition(loop, "blocked", field="status", assigns={"blocked_reason": "new"})
    assert loop["blocked_reason"] == "new"
    assert loop["title"] == "keep"
    assert [item["switch"] for item in looped] == ["blocked_reason"]
    stray = {"status": "blocked", "blocked_reason": "old", "title": "keep"}
    with pytest.raises(UsageError):
        machine.transition(stray, "blocked", field="status", assigns={"blocked_reason": "new", "title": "drop"})
    assert stray == {"status": "blocked", "blocked_reason": "old", "title": "keep"}
    left = {"status": "blocked"}
    assert not machine.transition(left, "pending", field="status")
    assert left == {"status": "pending"}
    done = {"status": "done", "completed_at": "t", "reason": "shipped", "extra": "stay"}
    cleared = machine.transition(done, "pending", field="status", guard="reopen")
    assert "completed_at" not in done and "reason" not in done
    assert done["extra"] == "stay"
    assert {item["switch"] for item in cleared} == {"completed_at", "reason"}


def test_a_contradiction_or_a_bad_assign_writes_nothing():
    """A field the move does not set, and an assign that is not a mapping, write nothing (R-LIB-065)."""
    machine = _line(
        ("pending", "blocked"), (),
        (rule("pending", "blocked", "go"), rule("blocked", "pending", "go")),
        {"pending": "soon", "blocked": "an operator"},
    )
    folded = {"status": "BLOCKED", "blocked_reason": "need a file", "title": "keep"}
    with pytest.raises(UsageError) as caught:
        machine.transition(folded, "pending", field="status", assigns={"blocked_reason": "still"})
    assert caught.value.exit_code == 2
    assert folded == {"status": "BLOCKED", "blocked_reason": "need a file", "title": "keep"}
    item = {"status": "pending"}
    with pytest.raises(UsageError):
        machine.transition(item, "blocked", field="status", assigns=["blocked_reason"])
    with pytest.raises(UsageError):
        machine.transition(item, "blocked", field="status", assigns={"": "x"})
    with pytest.raises(UsageError):
        machine.transition(item, "blocked", field="status", assigns={1: "x"})
    assert item == {"status": "pending"}
    owned = {"status": "blocked", "blocked_reason": "need a file"}
    with pytest.raises(UsageError):
        machine.transition(owned, "pending", field="status", assigns={"blocked_reason": "still"})
    assert owned["blocked_reason"] == "need a file"


def test_a_count_or_a_time_is_not_a_state_name():
    """A count, a counter, a time, a timestamp, or a field ending `_at` is not a state (R-LIB-063)."""
    for name in ("count", "counter", "time", "timestamp", "retry_count", "created_at", "attempt_count"):
        assert is_count_or_time(name) is True
    for name in ("pending", "attempt", "started", "timeout", "counterattack", "in_progress", "at"):
        assert is_count_or_time(name) is False
    spread = _line(("a", "b"), (), (rule("*", "*", "spin"),))
    assert spread.allowed("a") == ("a", "b")
    assert rule(("a", "b"), ("b",), "go")[:2] == (("a", "b"), ("b",))
    assert rule("a", "b", "go", True)[3] is True


def test_register_fills_only_the_registry_it_is_given(monkeypatch):
    """Building a machine registers nothing; `register` adds it by name and refuses a second one (R-LIB-060)."""
    monkeypatch.setattr(machine_module, "PUBLISHED", {})
    table = _two_step()
    own: dict = {}
    assert register(table, own) is table
    assert register(table, own) is table
    assert own == {"sample": table}
    assert not machine_module.PUBLISHED
    assert register(table, machine_module.PUBLISHED) is table
    assert machine_module.PUBLISHED == {"sample": table}
    with pytest.raises(MachineDefinitionError, match="already registered"):
        register(_line(), own)
    assert own == {"sample": table}


@scenario(FEATURE, "A requested state outside the allowed set is refused and writes nothing")
def test_scenario_refused_transition_writes_nothing():
    """Run the scenario."""


@scenario(FEATURE, "A transition that a later call can clear exits 10")
def test_scenario_later_call_exits_10():
    """Run the scenario."""


@scenario(FEATURE, "A stored value outside the states is refused and the file is unchanged")
def test_scenario_unknown_state_leaves_the_file():
    """Run the scenario."""


@scenario(FEATURE, "A state name in the wrong case is repaired before refusal")
def test_scenario_wrong_case_is_read_lowercase():
    """Run the scenario."""


@scenario(FEATURE, "Every machine's published table matches its code")
def test_scenario_published_table_matches_code():
    """Run the scenario."""


@scenario(FEATURE, "A non-final state with no way out is reported by the table test")
def test_scenario_stuck_state_is_a_defect():
    """Run the scenario."""


@scenario(FEATURE, "State is read from the stored field and not rebuilt from a log")
def test_scenario_stored_field_is_the_state():
    """Run the scenario."""


@scenario(FEATURE, "A counter or a time is not a state")
def test_scenario_count_or_time_is_not_a_state():
    """Run the scenario."""


@scenario(FEATURE, "Leaving blocked clears the blocked reason and reports it")
def test_scenario_leaving_blocked_clears_the_reason():
    """Run the scenario."""


@scenario(FEATURE, "Done releases the claim and reports it")
def test_scenario_done_releases_the_claim():
    """Run the scenario."""


@scenario(FEATURE, "Reopening clears what done set")
def test_scenario_reopen_clears_what_done_set():
    """Run the scenario."""


@scenario(FEATURE, "Contradictory values in one request are refused as a usage error")
def test_scenario_contradictory_values_are_a_usage_error():
    """Run the scenario."""
