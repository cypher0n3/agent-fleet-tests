"""Steps for the error, note, and service-log scenarios (R-LIB-021, R-LIB-022).

The check-report scenario shares its Given and When with the exit-code steps. This module adds only the
steps those scenarios do not already define.
"""

import importlib

from pytest_bdd import given, then, when

errors = importlib.import_module("agent_fleet_lib.errors")
records = importlib.import_module("agent_fleet_lib.records")


@given("a result whose value is unknown")
def given_unknown(context):
    """A missing value is a status, with no value stored beside it."""
    context["printed"] = records.missing_value()


@when("a tool prints it")
def when_prints(context):
    """Printing keeps the record the previous step built."""
    assert "value" not in context["printed"]


@then("a separate status field says unknown and the value field is absent")
def then_unknown(context):
    """The status says unknown and no value field was added."""
    assert context["printed"] == {"status": "unknown"}
    assert "value" not in context["printed"]


@given("a command that fails")
def given_fails(context):
    """A failed command carries one error from the closed list."""
    context["error"] = errors.FleetError("session_pending", subject="seat")


@when("I read its error record")
def when_read_error(context):
    """Read the error record."""
    context["record"] = context["error"].record()


@then("it has a code from the closed error list, a one-sentence message, a subject, and retryable")
def then_error_record(context):
    """The record holds a closed code, one sentence, a subject, and retryable."""
    record = context["record"]
    message = record["message"]
    assert record["code"] in errors.BY_CODE
    assert message.endswith(".") and message.count(".") == 1
    assert "?" not in message and "!" not in message
    assert record["subject"] == "seat"
    assert isinstance(record["retryable"], bool)


@given("an error that offers a remedy")
def given_remedy(context):
    """The error offers one remedy whose command is an argument list."""
    context["error"] = errors.FleetError(
        "lib_missing", subject="agent-fleet-lib",
        remedies=[errors.remedy("install the suite", ["install", "agent-fleet"])])


@when("I read the remedy")
def when_read_remedy(context):
    """Read the first remedy."""
    context["remedy"] = context["error"].record()["remedies"][0]


@then("it has a label and a command that is a list of arguments")
def then_remedy(context):
    """The remedy is a label plus a list of strings."""
    remedy = context["remedy"]
    assert remedy["label"] == "install the suite"
    assert isinstance(remedy["command"], list)
    assert remedy["command"] == ["install", "agent-fleet"]


@given("a refused command")
def given_refused(context):
    """A refusal keeps its reason code and its remedy in different fields."""
    context["refusal"] = records.refusal("force_required", errors.remedy("ask first", ["--force"]))


@when("I read the refusal")
def when_read_refusal(context):
    """Read the refusal record."""
    context["read"] = context["refusal"]


@then("the reason is a closed code and the remedy is its own field")
def then_refusal(context):
    """The reason is a closed code and the remedy is not part of that code."""
    found = context["read"]
    assert set(found) == {"reason", "remedy"}
    assert found["reason"] in errors.BY_CODE
    assert found["remedy"]["command"] == ["--force"]


@given("two records that differ only in the wording of their message")
def given_wording(context):
    """Two records share every field except the message text."""
    context["left"] = {"code": "session_pending", "message": "Wait for the exit."}
    context["right"] = {"code": "session_pending", "message": "The exit is still open."}


@when("a tool reads them")
def when_reads(context):
    """Read both records without using the message wording."""
    context["same"] = records.same_aside_from_message(context["left"], context["right"])


@then("it treats both the same")
def then_same(context):
    """The two messages differ, and the reader still treats the records as the same."""
    assert context["left"]["message"] != context["right"]["message"]
    assert context["same"] is True


@given("a running service that logs an event")
def given_service(context):
    """A service writes one log line for one event from its closed list."""
    context["line"] = records.service_log_line(
        "seat-watch", "seat_new", frozenset({"seat_new", "error"}))


@when("I read the log line")
def when_read_line(context):
    """Read that line."""
    context["read"] = context["line"]


@then("it is one line holding a YAML flow mapping with component and event")
def then_log_line(context):
    """The line is one flow mapping and names the component and the event."""
    line = context["read"]
    assert "\n" not in line
    assert line.startswith("{") and line.endswith("}")
    assert "component: " in line and "event: " in line


@then("the findings are in the YAML document and not in free text")
def then_check_document(context):
    """Findings are records in the document, and the run result is a mapping."""
    report = records.check_document([{"code": "needs_attention", "subject": "row"}])
    assert list(report) == ["findings"]
    assert report["findings"] == [{"code": "needs_attention", "subject": "row"}]
    assert isinstance(context["result"], dict)
    assert isinstance(context["result"].get("meaning"), str)
