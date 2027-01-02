"""Steps for the tolerant-input scenarios (R-LIB-031, R-LIB-032, R-LIB-034, R-LIB-066).

Each step runs the shared input repair in process. The exit-code step and "I run it" live in the shared modules.
"""

import importlib
from datetime import datetime, timezone

from pytest_bdd import given, parsers, then, when

errors = importlib.import_module("agent_fleet_lib.errors")
input_repair = importlib.import_module("agent_fleet_lib.input_repair")
time_forms = importlib.import_module("agent_fleet_lib.time_forms")


def _instant(text):
    """Return the host-local stored form of a UTC instant written as ``YYYY-MM-DD HH:MM:SS UTC``."""
    moment = datetime.strptime(text, "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)
    return moment.astimezone().isoformat(timespec="seconds")


@given("a tool with a switch whose values are a closed list of lowercase words")
def given_closed_words(context):
    """The status switch accepts the lowercase words pending, done, and cancelled."""
    context["spec"] = input_repair.CommandSpec("tool", (
        input_repair.Field("status", allowed=("pending", "done", "cancelled")),
    ))


@when("I run a command giving one of the words in upper case")
def when_upper_word(context):
    """Give DONE where the listed word is done."""
    context["repaired"] = input_repair.repair(context["spec"], {"status": "DONE"})


@then("the command runs with the listed word")
def then_listed_word(context):
    """The stored status is the listed spelling."""
    assert context["repaired"].arguments["status"] == "done"


@then("a normalized note reports the case fold")
def then_case_fold(context):
    """The case fold is one normalized note."""
    notes = [item for item in context["repaired"].notes if item.get("step") == "case_fold"]
    assert notes == [{
        "code": "normalized", "step": "case_fold", "switch": "status", "from": "DONE", "to": "done",
    }]


@given("a tool with an option whose letters are A, B, and C")
def given_letters(context):
    """The option letter under test is b."""
    context["letter"] = "b"


@when("I run a command giving the letter b")
def when_letter(context):
    """Fold the option letter."""
    context["folded"] = input_repair.fold_letter(context["letter"])


@then("the command runs with the letter B")
def then_letter(context):
    """A lower-case option letter is read as its upper-case letter."""
    assert context["folded"] == "B"


@given("a tool that takes a decision card id")
def given_card_id(context):
    """The id under test is d-0F."""
    context["given_id"] = "d-0F"


@when("I run a command giving the id d-0F")
def when_card_id(context):
    """Fold the id's prefix and hex digits."""
    context["folded"] = input_repair.fold_id(context["given_id"])


@then("the command runs with the id D-0f")
def then_card_id(context):
    """The prefix is upper case and the hex digits are lower case."""
    assert context["folded"] == "D-0f"


@given("a closed list with two entries that differ only by case")
def given_two_case(context):
    """Done and done are one choice written two ways."""
    context["spec"] = input_repair.CommandSpec("tool", (
        input_repair.Field("status", allowed=("Done", "done")),
    ))


@when("I run a command giving a value that matches both ignoring case")
def when_matches_both(context):
    """Give DONE, which matches both entries, and keep the exit code."""
    try:
        input_repair.repair(context["spec"], {"status": "DONE"})
    except errors.FleetError as error:
        context["error"] = error
        context["result"] = error.exit_code


@then("the error names both entries as candidates")
def then_both_candidates(context):
    """The refusal names every case variant."""
    assert set(context["error"].candidates) == {"Done", "done"}


@given("a task file with no tasks")
def given_no_tasks(context):
    """A new task has a title and a status whose declared default is pending."""
    context["spec"] = input_repair.CommandSpec("add", (
        input_repair.Field("title"),
        input_repair.Field("status", allowed=("pending", "done", "cancelled"), default="pending"),
    ))


@when("I add a task with a title and no status")
def when_add_task(context):
    """Add a task that names a title and leaves the status out."""
    context["repaired"] = input_repair.repair(context["spec"], {"title": "Write the report"})


@then("the stored task has the status pending")
def then_pending(context):
    """The missing status is the declared default."""
    assert context["repaired"].arguments["status"] == "pending"
    assert context["repaired"].arguments["title"] == "Write the report"


@then('a note with the step "default" is reported')
def then_default_step(context):
    """The fill is reported with the default step."""
    assert any(item.get("step") == "default" and item["code"] == "defaulted" for item in context["repaired"].notes)


@given("a tool whose caller can be derived from the environment")
def given_derived_caller(context):
    """The caller comes from the named environment source when the switch is left out."""
    context["source"] = "AGENT_FLEET_AGENT"
    context["caller"] = "ada"
    context["spec"] = input_repair.CommandSpec("tool", (
        input_repair.Field("caller", derived=context["source"]),
    ))


@when("I run a command that gives no caller switch")
def when_no_caller(context):
    """Run with the source set and the caller switch absent."""
    context["repaired"] = input_repair.repair(
        context["spec"], {}, sources={context["source"]: context["caller"]})


@then("the command runs with the derived caller")
def then_derived_caller(context):
    """The stored caller is the value the source named."""
    assert context["repaired"].arguments["caller"] == context["caller"]


@then("a defaulted note names the source of the value")
def then_source_named(context):
    """The defaulted note names the source the value came from."""
    notes = [item for item in context["repaired"].notes if item.get("step") == "derived"]
    assert len(notes) == 1
    assert notes[0]["code"] == "defaulted"
    assert notes[0]["from"] == context["source"]
    assert notes[0]["to"] == context["caller"]


@given("a tool with a timestamp switch")
def given_timestamp_switch(context):
    """The tool accepts one timestamp switch."""
    context["error"] = None


@when(parsers.parse('I run a command giving the timestamp "{text}"'))
def when_timestamp(context, text):
    """Store the timestamp in the host's local offset."""
    parsed = input_repair.read_timestamp(text)
    context["given"] = text
    context["stored"] = parsed.instant
    context["note"] = parsed.note


@then(parsers.parse("the command stores the instant {instant} with the host's local offset"))
def then_stored_instant(context, instant):
    """The stored text is that UTC instant at the host offset, to the second."""
    assert context["stored"] == _instant(instant)


@then("a defaulted note reports the input when its form was not canonical")
def then_timestamp_note(context):
    """A non-canonical input is reported; a canonical one has no note."""
    if context["given"] == context["stored"]:
        assert context["note"] is None
        return
    assert context["note"]["code"] == "defaulted"
    assert context["note"]["from"] == context["given"]
    assert context["note"]["to"] == context["stored"]


@when("I run a command giving the value 2026-03-04 as the timestamp")
def when_date_alone(context):
    """A date with no time is a usage error."""
    try:
        input_repair.read_timestamp("2026-03-04")
    except errors.UsageError as error:
        context["error"] = error
        context["result"] = error.exit_code


@then("the error names the accepted timestamp form")
def then_accepted_form(context):
    """The message names the accepted form."""
    assert time_forms.ACCEPTED_FORM in context["error"].message


@given("a tool with a free-text switch")
def given_free_text(context):
    """The free-text switch is named text."""
    context["switch"] = "text"


@when(parsers.parse('I run a command giving the text "{text}"'))
def when_free_text(context, text):
    """Expand escaped line breaks in the switch value."""
    context["stored"], context["notes"] = input_repair.free_text(context["switch"], text)


@then("the stored text has two lines, first and second")
def then_two_lines(context):
    """The escaped break is a line feed between the two words."""
    assert context["stored"] == "first\nsecond"


@then("one normalized note names the switch")
def then_one_normalized(context):
    """One normalized note names the switch that changed."""
    assert len(context["notes"]) == 1
    assert context["notes"][0]["code"] == "normalized"
    assert context["notes"][0]["switch"] == context["switch"]


@given("a tool with a free-text switch that reads standard input")
def given_stdin_text(context):
    """The same switch, filled from standard input, does not expand escapes."""
    context["switch"] = "text"


@when(parsers.parse('I pipe the text "{text}" to the tool as that switch\'s value'))
def when_pipe_text(context, text):
    """Read the piped value without expanding it."""
    context["stored"], context["notes"] = input_repair.free_text(
        context["switch"], text, from_stream=True)


@then("the stored text is the one line first\\nsecond")
def then_literal_break(context):
    """The stored value keeps the backslash and the n, on one line."""
    assert context["stored"] == "first\\nsecond"
    assert "\n" not in context["stored"]
    assert context["notes"] == ()


@given("a tool that records an event with a detail text")
def given_event_detail(context):
    """Nothing is recorded until the detail is accepted."""
    context["recorded"] = False
    context["error"] = None


@when("I record an event whose detail has two lines")
def when_two_detail_lines(context):
    """Fold a two-line detail into the stored event."""
    context["stored"], context["notes"] = input_repair.fold_breaks("detail", "first\nsecond")
    context["recorded"] = True


@then('the stored detail is one line with the lines joined by " / "')
def then_joined_detail(context):
    """The two lines are one line joined by the fold marker."""
    assert context["stored"] == "first / second"


@then("a folded_breaks note is reported")
def then_folded_note(context):
    """The fold is one folded_breaks note."""
    assert len(context["notes"]) == 1
    assert context["notes"][0]["code"] == "folded_breaks"
    assert context["notes"][0]["switch"] == "detail"


@when("I record an event whose detail holds only line breaks and spaces")
def when_blank_detail(context):
    """Refuse a detail that folds away to nothing."""
    try:
        input_repair.fold_breaks("detail", " \n ")
    except errors.UsageError as error:
        context["error"] = error
        return
    context["recorded"] = True


@then("the value is refused")
def then_value_refused(context):
    """The refusal is a usage error."""
    assert isinstance(context["error"], errors.UsageError)
    assert context["error"].exit_code == 2


@then("nothing is recorded")
def then_nothing_recorded(context):
    """A refused detail is not stored."""
    assert context["recorded"] is False


@given("a message longer than the inline limit")
def given_long_message(context):
    """The message is one character over the inline limit, for one target."""
    context["target"] = "ada"
    context["text"] = "x" * (input_repair.INLINE_LIMIT + 1)
    context["inbox"] = "inbox/message.md"


@when("I send it in one call")
def when_send_one_call(context):
    """Plan the delivery in this call, including an inbox path the library does not write."""
    context["plan"] = input_repair.plan_long_message(
        context["text"], context["target"], inbox_path=context["inbox"])


@then("it is delivered to the same target as an inbox file with a pointer or as ordered parts")
def then_same_target(context):
    """The plan keeps the target and is either an inbox pointer or ordered parts."""
    plan = context["plan"]
    assert plan["target"] == context["target"]
    if plan["mode"] == "inbox":
        assert plan["pointer"] == context["inbox"]
        return
    assert plan["mode"] == "parts"
    assert len(plan["parts"]) > 1


@then("a note reports the handling")
def then_handling_note(context):
    """Oversized handling leaves a note."""
    assert context["plan"]["notes"]


@given("a command that is given a switch by a synonym")
def given_synonym_switch(context):
    """desc is a synonym of description, and the command has not run yet."""
    spec = input_repair.CommandSpec(
        "tool", (input_repair.Field("description"),), synonyms={"desc": "description"})
    arguments = {"desc": "hello"}
    context["runs"] = 0

    def run():
        context["runs"] += 1
        return input_repair.repair(spec, arguments)

    context["run"] = run


@then("it runs once with the canonical switch")
def then_runs_once(context):
    """The one run stored the value under the canonical switch."""
    assert context["runs"] == 1
    assert context["result"].arguments == {"description": "hello"}


@then("a normalized note reports the alias")
def then_alias_note(context):
    """The synonym resolution is one normalized note."""
    notes = [item for item in context["result"].notes if item.get("step") == "key_synonym"]
    assert notes == [{
        "code": "normalized", "step": "key_synonym", "switch": "desc", "from": "desc", "to": "description",
    }]


@given("a command given two values that contradict each other")
def given_contradiction(context):
    """state and st name one field and carry different values."""
    spec = input_repair.CommandSpec(
        "tool", (input_repair.Field("status"),), synonyms={"state": "status", "st": "status"})
    arguments = {"state": "done", "st": "pending"}
    context["arguments"] = arguments
    context["snapshot"] = dict(arguments)

    def run():
        try:
            return input_repair.repair(spec, arguments)
        except errors.UsageError as error:
            context["error"] = error
            return error.exit_code

    context["run"] = run


@then("nothing is changed")
def then_nothing_changed(context):
    """The refused call leaves the given arguments as they were."""
    assert context["arguments"] == context["snapshot"]
    assert context["error"].exit_code == 2
