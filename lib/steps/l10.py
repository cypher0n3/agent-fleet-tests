"""Steps for addresses, counters, ids, and kind versus type (R-LIB-013, R-LIB-014, R-LIB-015)."""

import importlib
import json

from pytest_bdd import given, parsers, then, when

address = importlib.import_module("agent_fleet_lib.address")
closed_lists = importlib.import_module("agent_fleet_lib.closed_lists")
errors = importlib.import_module("agent_fleet_lib.errors")
ids = importlib.import_module("agent_fleet_lib.ids")
yaml_subset = importlib.import_module("agent_fleet_lib.yaml_subset")


def _new_thing(context, thing):
    """Start one new item at the counter stored before its first id."""
    context["thing"] = thing
    context["last"] = ids.initial_counter()


@given("the fleet named in the configuration")
def given_fleet(context):
    """The configuration names a fleet, in mixed case, so the stored form can show the folding."""
    context["fleet"] = "Demo"


@when("I resolve the bare name Alpha")
def when_resolve_alpha(context):
    """Resolve Alpha against the configured fleet."""
    context["address"] = address.resolve_address("Alpha", context["fleet"])


@then("the stored address is alpha@ followed by the fleet name in lowercase")
def then_stored_address(context):
    """The stored address is the lowercase name, @, and the lowercase fleet."""
    assert context["address"] == "alpha@" + context["fleet"].casefold()


@given("a bare name and no resolvable fleet")
def given_no_fleet(context):
    """A bare name with no fleet from the configuration or the environment."""
    context["name"] = "alpha"
    context["fleet"] = None


@when("I resolve the bare name")
def when_resolve_bare(context):
    """Resolve the bare name and keep the exit status."""
    try:
        address.resolve_address(context["name"], context["fleet"])
        context["result"] = 0
    except errors.FleetError as error:
        context["result"] = error.exit_code


@then("the tool exits 2")
def then_exits_2(context):
    """A missing fleet is a usage error."""
    assert context["result"] == 2


@given("a new task board")
def given_new_board(context):
    """A new board stores the counter from before any id, as a quoted scalar."""
    context["last_id"] = ids.quoted_counter(ids.initial_counter())


@when("I read meta.last_id")
def when_read_last_id(context):
    """Read the counter the board stored."""
    context["value"] = context["last_id"]


@then("the value is the quoted string 00")
def then_quoted_zero(context):
    """The counter is the quoted string 00, which loads back as text."""
    assert context["value"] == '"00"'
    loaded = yaml_subset.load("last_id: " + context["value"] + "\n")
    assert loaded["last_id"] == "00"
    assert isinstance(loaded["last_id"], str)


@given("a task with a reference to a pull request")
def given_pull_request(context):
    """A task points at a pull request by the built-in reference type."""
    context["reference"] = ids.typed_reference("pr", "14")


@when("a tool writes the task")
def when_write_task(context):
    """Write the task with its reference."""
    context["written"] = {"refs": [context["reference"]]}


@then("the reference is stored as a record with type and id")
def then_reference_record(context):
    """The reference is a record of type and id, not a bare string."""
    stored = context["written"]["refs"][0]
    assert stored == {"type": "pr", "id": "14"}


@given("a saved message")
def given_saved_message(context):
    """One short saved message, the agent-only record stored as NDJSON."""
    context["message"] = {"from": "alpha@demo", "text": "hello"}


@when("a tool stores it")
def when_store_message(context):
    """Store the message as NDJSON."""
    context["file"] = ids.ndjson([context["message"]])


@then("the file holds one JSON record per line")
def then_one_json_line(context):
    """The file is one JSON object and ends that line."""
    lines = context["file"].splitlines()
    assert lines == [json.dumps(context["message"])]
    assert context["file"].endswith("\n")


@given("a definition that gives a harness name as an agent type")
def given_harness_as_type(context):
    """The value offered as a type is a harness name."""
    context["agent_type"] = "codex"
    context["harnesses"] = frozenset({"codex"})


@when("a tool stores the type")
def when_store_type(context):
    """Store the type, keeping a refusal when the value is not a type."""
    try:
        address.store_agent_type(context["agent_type"], harnesses=context["harnesses"])
        context["refused"] = False
    except errors.FleetError as error:
        context["refused"] = True
        context["error"] = error


@then("the type is refused")
def then_type_refused(context):
    """A harness is not stored as an agent type."""
    assert context["refused"] is True
    assert context["error"].code == "agent_type_unknown"


@given("a new task")
def given_new_task(context):
    """A new task has no id yet."""
    _new_thing(context, "task")


@given("a new decision card")
def given_new_card(context):
    """A new decision card has no id yet."""
    _new_thing(context, "decision card")


@given("a new ruling")
def given_new_ruling(context):
    """A new ruling has no id yet."""
    _new_thing(context, "ruling")


@given("a new work-log entry")
def given_new_entry(context):
    """A new work-log entry has no id yet."""
    _new_thing(context, "work-log entry")


@given("a new saved message")
def given_new_saved_message(context):
    """A new saved message has no id yet."""
    _new_thing(context, "saved message")


@when("a tool assigns its id")
def when_assign_id(context):
    """Assign the first id for the new item."""
    context["assigned"], context["last"] = ids.assign(context["thing"], context["last"])


@then(parsers.parse("the id is {expected}"))
def then_id_is(context, expected):
    """The assigned id is the one the scenario names."""
    assert context["assigned"] == expected


@given("a task board whose last id is ff")
def given_last_ff(context):
    """The board's counter is ff, the last value of one digit pair."""
    context["last"] = "ff"


@when("a tool assigns the next task id")
def when_next_task(context):
    """Assign the next task id from that counter."""
    context["assigned"], context["last"] = ids.assign("task", context["last"])


@given("a task board whose task T-02 was removed and whose last id is 02")
def given_removed_task(context):
    """T-02 is gone, and the counter stays 02 because a counter is never reduced."""
    context["removed"] = "T-02"
    context["last"] = ids.stored_counter("02", "02")


@when("a tool adds a task")
def when_add_task(context):
    """Add a task from the counter the board still holds."""
    context["assigned"], context["last"] = ids.assign("task", context["last"])


@then("the new id is T-03")
def then_new_id(context):
    """The removed id is not issued again."""
    assert context["assigned"] == "T-03"
    assert context["assigned"] != context["removed"]


@given("a work log with entries on one day")
def given_one_day(context):
    """One day already has entries, so its counter is past the start."""
    context["yesterday"] = "ff"


@when("a tool adds the first entry on the next day")
def when_next_day(context):
    """The next day starts its own counter at the beginning."""
    context["assigned"], _counter = ids.assign("work-log entry", ids.initial_counter())


@then("its id is W-01")
def then_restarts(context):
    """The new day's first entry is W-01, and yesterday's counter is untouched."""
    assert context["assigned"] == "W-01"
    assert context["yesterday"] == "ff"


@given(parsers.parse("a citation {citation}"))
def given_citation(context, citation):
    """The citation the scenario names."""
    context["citation"] = citation


@when("a tool splits it")
def when_split(context):
    """Split the citation at its last colon."""
    context["scope"], context["item_id"] = ids.split_citation(context["citation"])


@then(parsers.parse("the scope is {scope} and the id is {item_id}"))
def then_split(context, scope, item_id):
    """The scope is everything before the last colon, and the id is the rest."""
    assert context["scope"] == scope
    assert context["item_id"] == item_id


@given("a decision card and an inbox message")
def given_card_and_message(context):
    """A card category and a message category."""
    context["records"] = (ids.category("decision"), ids.category("message"))


@when("I read their category fields")
def when_read_categories(context):
    """Read the field names of each category."""
    context["fields"] = [list(record) for record in context["records"]]


@then("each is named type and none is named kind")
def then_named_type(context):
    """A category field is type."""
    assert context["fields"] == [["type"], ["type"]]


@given("the files of every format")
def given_every_format(context):
    """Every file format the closed list names."""
    context["kinds"] = sorted(closed_lists.KINDS)


@when("I read each kind value")
def when_read_kinds(context):
    """Read each value as a file kind."""
    context["read"] = [ids.check_file_kind(kind) for kind in context["kinds"]]


@then("each kind value is a file format from the closed list")
def then_kinds_are_formats(context):
    """Each kind is one of the closed file formats."""
    assert context["read"] == context["kinds"]
    assert set(context["read"]) == set(closed_lists.KINDS)


@given("a send to a herdr agent program")
def given_herdr_send(context):
    """A send that names the agent program."""
    context["switch"] = ids.herdr_program_switch()


@when("I read the switch that names the program")
def when_read_switch(context):
    """Read that switch."""
    context["read_switch"] = context["switch"]


@then("the switch is --kind")
def then_switch_is_kind(context):
    """Herdr's own name for an agent program is the kind switch."""
    assert context["read_switch"] == "--kind"


@given("a record with an optional field that has no value")
def given_optional_unset(context):
    """A record whose optional note is unset."""
    context["record"] = {"title": "a", "note": None}


@then("the field is absent from the file")
def then_field_absent(context):
    """The stored form has no note key, and no key holds null."""
    stored = ids.omit_unset(context["record"])
    assert "note" not in stored
    assert stored["title"] == "a"
    assert all(value is not None for value in stored.values())


@given("a record whose count could be derived from its items")
def given_derivable_count(context):
    """A record that carries its items and a count the items give."""
    context["record"] = {"items": ["a", "b"], "count": 2}


@then("the file holds no count field")
def then_no_count(context):
    """The stored form drops the derived count and keeps the items."""
    stored = ids.drop_derived(context["record"], frozenset({"count"}))
    assert "count" not in stored
    assert stored["items"] == ["a", "b"]
