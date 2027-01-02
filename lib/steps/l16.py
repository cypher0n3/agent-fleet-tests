"""Steps for the state-machine scenarios (R-LIB-060, R-LIB-063, R-LIB-065).

The scenarios live in features/lib/state_and_derived.feature. Each step uses the shared machine core and
asserts an observable result: an error record, an unchanged item or record, or a derived note.
"""

from copy import deepcopy

from pytest_bdd import given, then, when

from agent_fleet_lib.errors import UsageError
from agent_fleet_lib.machine import ABSENT, Effect, Machine, MachineError, is_count_or_time, rule, table_defects
from agent_fleet_lib.machine import PUBLISHED

from ..test_published_tables import parse_machine, published_machines


def _task():
    """A task-shaped machine: the core effects the state scenarios exercise."""
    return Machine(
        "task",
        ("pending", "blocked", "in_progress", "done"),
        ("done",),
        (
            rule("pending", ("blocked", "in_progress", "done"), "status_set"),
            rule("blocked", ("pending", "in_progress"), "status_set"),
            rule("in_progress", ("blocked", "pending", "done"), "status_set"),
            rule("done", "pending", "reopen", guarded=True),
        ),
        {"blocked": "an operator changes the status"},
        (Effect(target="done", sets=("completed_at", "reason")),),
    )


def _hold(context, item, requested):
    """Remember the item and the move the when-step will request."""
    context["machine"] = _task()
    context["item"] = item
    context["before"] = deepcopy(item)
    context["requested"] = requested
    context["subject"] = "task"
    context["field"] = "status"


def _request(context):
    """Apply the prepared move and keep the error or the notes."""
    try:
        context["notes"] = context["machine"].transition(
            context["item"], context["requested"], field=context["field"], subject=context["subject"],
            guard=context.get("guard"), event=context.get("event"), assigns=context.get("assigns"))
        context["error"] = None
        context["result"] = 0
    except (MachineError, UsageError) as error:
        context["notes"] = []
        context["error"] = error
        context["result"] = error.exit_code


def _derived(context, field):
    """Return the derived notes that name `field`."""
    return [item for item in context["notes"] if item.get("step") == "derived" and item.get("switch") == field]


@given("a stored item whose state allows only some next states")
def given_some_next(context):
    """A blocked task may go to pending or in progress, not to done."""
    _hold(context, {"status": "blocked", "blocked_reason": "need a file"}, "done")


@when("I request a transition to a state that is not allowed from it")
def when_disallowed(context):
    """Request the prepared state."""
    _request(context)


@then("the error code is transition_refused")
def then_transition_refused(context):
    """The refusal uses the closed code."""
    assert context["error"].record()["code"] == "transition_refused"


@then("the error names the subject, the current state, the requested state, and the allowed states sorted")
def then_names_transition(context):
    """The record holds the subject, both states, and the allowed states in order."""
    record = context["error"].record()
    assert record["subject"] == context["subject"]
    assert record["current"] == "blocked"
    assert record["requested"] == "done"
    assert record["allowed"] == ["in_progress", "pending"]


@then("the stored state is unchanged")
def then_stored_unchanged(context):
    """The refused move wrote nothing."""
    assert context["item"] == context["before"]


@given("a stored item whose requested transition is refused until another change happens")
def given_later(context):
    """Done is not allowed from blocked, and it is allowed once the task has left blocked."""
    _hold(context, {"status": "blocked", "blocked_reason": "need a file"}, "done")


@when("I request that transition")
def when_that_transition(context):
    """Request the prepared state."""
    _request(context)


@given("a file whose state field holds a value that is no state and no near miss")
def given_unknown_file(context, tmp_path):
    """The file's state is not a state of the machine and not one edit from one."""
    path = tmp_path / "item.yaml"
    path.write_text("state: not-a-state\n", encoding="utf-8")
    context["path"] = path
    context["machine"] = _task()


@when("I run a command that reads it")
def when_read_file(context):
    """Load the file into a record, keep a copy, and read the state field from the record."""
    text = context["path"].read_text(encoding="utf-8")
    value = text.split(":", 1)[1].strip()
    context["record"] = {"state": value}
    context["before"] = deepcopy(context["record"])
    try:
        context["machine"].read_state(context["record"], subject="item")
        context["error"] = None
    except MachineError as error:
        context["error"] = error


@then("the error code is state_unknown_value")
def then_unknown_code(context):
    """The stored value is not a state."""
    assert context["error"].record()["code"] == "state_unknown_value"


@then("the error names the subject, the value, and the allowed states")
def then_names_unknown(context):
    """The record names the subject, the stored value, and every state."""
    record = context["error"].record()
    assert record["subject"] == "item"
    assert record["value"] == "not-a-state"
    assert record["allowed"] == ["blocked", "done", "in_progress", "pending"]


@then("the file is unchanged")
def then_file_unchanged(context):
    """Reading a bad state writes nothing to the record the library was given, and it raised."""
    assert context["error"] is not None
    assert context["record"] == context["before"]


@given("a file whose state field holds a state name in upper case")
def given_upper(context, tmp_path):
    """The file spells a real state in upper case."""
    path = tmp_path / "item.yaml"
    path.write_text("state: BLOCKED\n", encoding="utf-8")
    context["path"] = path
    context["machine"] = _task()


@when("a mutating command loads it")
def when_load(context):
    """Load the state field."""
    text = context["path"].read_text(encoding="utf-8")
    value = text.split(":", 1)[1].strip()
    context["state"] = context["machine"].read_state({"state": value}, subject="item")


@then("the state is read as the lowercase state")
def then_lowercase(context):
    """Case folding yields the state's spelling in the table."""
    assert context["state"] == "blocked"


@given("the published machine items in the specification")
def given_published(context):
    """Read every `Machine:` item in the specifications."""
    context["published"] = published_machines()


@when("the gate compares them with the machine tables in the code")
def when_compare(context):
    """Pair each registered table with the item of the same name."""
    pairs = []
    for key, table in PUBLISHED.items():
        states, _final, waiting, transitions, _entries = parse_machine(context["published"][key])
        pairs.append((table, states, waiting, transitions))
    context["pairs"] = pairs


@then("the states, transitions, and waiting states are equal")
def then_tables_equal(context):
    """Every registered table matches its published item, and the specifications publish at least one."""
    assert context["published"]
    assert set(PUBLISHED) <= set(context["published"])
    for table, states, waiting, transitions in context["pairs"]:
        assert table.states == states
        assert set(table.waiting) == waiting
        assert {(item.source, item.target, item.event) for item in table.transitions} == transitions


@given("a machine table with a non-final state that has no transition and no waiting entry")
def given_stuck(context):
    """`idle` is not final, has no exit, and does not wait."""
    context["stuck"] = "idle"
    context["args"] = (
        "demo", ("idle", "gone"), ("gone",), (rule(ABSENT, "gone", "create"),), None)


@when("the table test runs")
def when_table_test(context):
    """Run the table test on that table."""
    context["defects"] = table_defects(*context["args"])


@then("it reports that state as a defect")
def then_defect(context):
    """The report names the stuck state."""
    assert context["stuck"] in context["defects"]


@given("a stored item whose log entries disagree with its stored state")
def given_log(context):
    """The stored state is pending and the log says done."""
    context["machine"] = _task()
    context["item"] = {"state": "pending", "log": [{"state": "done"}]}


@when("I read the item's state")
def when_read_item_state(context):
    """Read the state field."""
    context["state"] = context["machine"].read_state(context["item"], subject="item")


@then("the state is the stored value")
def then_stored_value(context):
    """The stored field wins over the log."""
    assert context["state"] == context["item"]["state"]
    assert context["item"]["log"][0]["state"] == "done"


@given("the machine tables of the suite")
def given_suite(context):
    """The tables registered by the owning modules."""
    context["tables"] = tuple(PUBLISHED.values())


@when("I list their states")
def when_list_states(context):
    """List every state of those tables."""
    context["states"] = [state for table in context["tables"] for state in table.states]


@then("no state is named for a count or a time")
def then_no_count_or_time(context):
    """No listed state is a count or a time."""
    assert not [state for state in context["states"] if is_count_or_time(state)]


@given("a task in the status blocked with a blocked reason")
def given_blocked(context):
    """A blocked task holds a blocked reason."""
    _hold(context, {"status": "blocked", "blocked_reason": "need a file"}, "in_progress")


@when("I change its status to in_progress")
def when_in_progress(context):
    """Move the task to in progress."""
    _request(context)


@then("the blocked reason is cleared")
def then_reason_cleared(context):
    """The blocked reason is gone and the status is in progress."""
    assert "blocked_reason" not in context["item"]
    assert context["item"]["status"] == "in_progress"


@then("a derived note names the cleared field")
def then_note_names_field(context):
    """A derived note names blocked_reason."""
    assert _derived(context, "blocked_reason")


@given("a claimed task")
def given_claimed(context):
    """An in-progress task holds a claim."""
    _hold(context, {"status": "in_progress", "claim": "ada"}, "done")


@when("I change its status to done")
def when_done(context):
    """Move the task to done."""
    _request(context)


@then("the claim is released")
def then_claim_released(context):
    """The claim is gone and the status is done."""
    assert "claim" not in context["item"]
    assert context["item"]["status"] == "done"


@then("a derived note reports it")
def then_note_reports_claim(context):
    """A derived note names the claim."""
    assert _derived(context, "claim")


@given("a done task")
def given_done(context):
    """A done task holds the fields that entering done sets."""
    _hold(context, {"status": "done", "completed_at": "t", "reason": "shipped"}, "pending")
    context["guard"] = "reopen"
    context["done_fields"] = ("completed_at", "reason")


@when("I reopen it")
def when_reopen(context):
    """Reopen the task, naming the guard."""
    _request(context)


@then("the fields that done set are cleared")
def then_done_fields_cleared(context):
    """Those fields are gone and the status is pending."""
    for field in context["done_fields"]:
        assert field not in context["item"]
    assert context["item"]["status"] == "pending"


@then("a derived note reports each")
def then_note_each(context):
    """Each cleared field has its own derived note."""
    for field in context["done_fields"]:
        assert _derived(context, field)


@given("a task")
def given_task(context):
    """A pending task."""
    _hold(context, {"status": "pending"}, "in_progress")
    context["assigns"] = {"blocked_reason": "need a file"}


@when("I set the status in_progress together with a blocked reason")
def when_contradiction(context):
    """Request in progress and a blocked reason in the same call."""
    _request(context)


@then("the task is unchanged")
def then_task_unchanged(context):
    """The contradictory request wrote nothing."""
    assert context["item"] == context["before"]
