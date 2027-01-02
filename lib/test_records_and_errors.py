"""Error records, notes, refusals, and service logs (R-LIB-021, R-LIB-022).

The scenarios of features/lib/output_and_exit_codes.feature that carry those ids run through steps/l07.py.
The check-report scenario reuses the exit-code Given and When, which steps/l01.py already defines.
"""

import copy
import importlib
import pickle

import pytest
from pytest_bdd import scenario

FEATURE = "lib/output_and_exit_codes.feature"
pytest_plugins = ["tests.lib.steps.l01", "tests.lib.steps.l07"]
errors = importlib.import_module("agent_fleet_lib.errors")
records = importlib.import_module("agent_fleet_lib.records")


def test_error_record_has_closed_code_and_command_as_argument_list():
    """An error code comes from the closed list, and a remedy command is an argument list (R-LIB-021)."""
    error = errors.FleetError(
        "lib_missing", subject="agent-fleet-lib",
        remedies=[errors.remedy("install the suite", ["install", "agent-fleet"])])
    record = error.record()
    assert record["code"] == "lib_missing"
    assert record["code"] in errors.BY_CODE
    assert record["retryable"] is False
    assert error.exit_code == 13
    assert error.reason == "missing_skill"
    assert record["remedies"] == [{"label": "install the suite", "command": ["install", "agent-fleet"]}]
    with pytest.raises(ValueError):
        errors.FleetError("made_up_code")


@pytest.mark.parametrize("clone", [copy.copy, copy.deepcopy, lambda item: pickle.loads(pickle.dumps(item))])
def test_an_error_copies_with_its_code_message_subject_remedies_and_candidates(clone):
    """R-LIB-021: a tool that copies or pickles an error, as CrossHair does, gets an equal one back."""
    original = errors.FleetError(
        "file_unreadable", "The file cannot be read here.", subject="a.yaml",
        remedies=[errors.remedy("retry", ["retry", "a.yaml"])], candidates=["b.yaml"])
    copied = clone(original)
    assert copied.__class__ is errors.FleetError
    assert copied.record() == original.record()
    usage = clone(errors.UsageError("Use one flag.", subject="--x"))
    assert usage.__class__ is errors.UsageError
    assert usage.record() == errors.UsageError("Use one flag.", subject="--x").record()


def test_default_message_is_one_sentence_and_a_caller_may_replace_it():
    """The table supplies one sentence, and a caller may pass another single sentence."""
    default = errors.FleetError("lib_missing")
    assert "agent-fleet-lib" in default.message
    assert "dotagents" in default.message
    assert default.message.endswith(".") and default.message.count(".") == 1
    custom = errors.FleetError("session_pending", "Wait for the exit.")
    assert custom.message == "Wait for the exit."
    assert custom.retryable is True
    assert str(custom) == "Wait for the exit."
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", "Wait. Then retry.")
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", 5)


def test_record_keeps_only_the_fields_that_apply():
    """Subject, candidates, and remedies appear only when the error has them."""
    bare = errors.FleetError("session_pending")
    assert list(bare.record()) == ["code", "message", "retryable"]
    assert list(errors.FleetError("session_pending", subject="s").record()) == [
        "code", "message", "subject", "retryable"]
    full = errors.FleetError(
        "session_pending", subject="seat", candidates=["a", "b"],
        remedies=[errors.remedy("retry", ["run"], {"skill": "agent-fleet"})])
    assert list(full.record()) == ["code", "message", "subject", "candidates", "remedies", "retryable"]
    assert full.record()["candidates"] == ["a", "b"]
    assert full.record()["remedies"][0]["skill"] == "agent-fleet"
    assert list(errors.FleetError("session_pending", candidates=[]).record()) == [
        "code", "message", "candidates", "retryable"]
    for bad in ({"subject": ""}, {"candidates": [""]}, {"candidates": [1]}, {"candidates": ["a", None]}):
        with pytest.raises(ValueError):
            errors.FleetError("session_pending", **bad)
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", remedies="retry")
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", candidates="a")
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", remedies=[{"command": ["run"]}])
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", remedies=["nope"])
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", remedies=[{"label": 1}])
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", remedies=[{"label": "go", "Nope": 1}])
    with pytest.raises(ValueError):
        errors.FleetError("session_pending", remedies=[{"label": "go", 1: "x"}])


def test_usage_error_is_the_usage_code():
    """A usage error is the closed `usage` code and exits 2."""
    error = errors.UsageError(subject="argv")
    assert error.code == "usage"
    assert error.exit_code == 2
    assert error.record()["subject"] == "argv"


def test_remedy_rejects_a_command_that_is_not_an_argument_list():
    """A command is a non-empty list of strings, and an id is its own field (R-LIB-021)."""
    assert errors.remedy("look") == {"label": "look"}
    assert errors.remedy("look", ["show", "item"])["command"] == ["show", "item"]
    assert errors.remedy("look", ids={}) == {"label": "look"}
    assert errors.remedy("look", ["show"], {"skill": "agent-fleet"}) == {
        "label": "look", "command": ["show"], "skill": "agent-fleet"}
    for command in ("show", [], ["show", 1], [""]):
        with pytest.raises(ValueError):
            errors.remedy("look", command)
    with pytest.raises(ValueError):
        errors.remedy("")
    for ids in ({1: "x"}, ["skill"], {"Bad": "x"}, {"label": "other"}):
        with pytest.raises(ValueError):
            errors.remedy("look", ids=ids)


def _row(table, code):
    """Return the row with `code` from a copied table."""
    return next(item for item in table["codes"] if item["code"] == code)


def test_validate_accepts_the_shipped_table_and_refuses_a_broken_one():
    """Every shipped row matches the spec pins, and each broken table is refused."""
    assert set(errors.validate(errors.TABLE)) == set(errors.BY_CODE)
    for row in errors.BY_CODE.values():
        assert errors.one_sentence(row["message"])
        assert "condition was reported" not in row["message"]
    assert (errors.BY_CODE["unsupported_file"]["exit"], errors.BY_CODE["unsupported_file"]["retryable"]) == (1, False)
    for code, exit_code in (("file_invalid", 16), ("lib_missing", 13), ("tool_failed", 1), ("old_format", 11),
                            ("force_required", 17), ("lock_timeout", 12), ("identity_invalid", 2)):
        assert errors.BY_CODE[code]["exit"] == exit_code
    defects = {
        "not a table": lambda table: table.pop("codes"),
        "missing field": lambda table: _row(table, "usage").pop("message"),
        "extra field": lambda table: _row(table, "usage").update(extra=1),
        "duplicate code": lambda table: table["codes"].append(dict(_row(table, "usage"))),
        "bad code": lambda table: _row(table, "usage").update(code="Usage"),
        "code type": lambda table: _row(table, "usage").update(code=1),
        "not a row": lambda table: table["codes"].append("usage"),
        "two sentences": lambda table: _row(table, "usage").update(message="Bad. Worse."),
        "no period": lambda table: _row(table, "usage").update(message="Bad"),
        "newline": lambda table: _row(table, "usage").update(message="Bad\n."),
        "question": lambda table: _row(table, "usage").update(message="Bad?."),
        "bang": lambda table: _row(table, "usage").update(message="Bad!."),
        "unknown exit": lambda table: _row(table, "usage").update(exit=99),
        "bool exit": lambda table: _row(table, "usage").update(exit=True),
        "text exit": lambda table: _row(table, "usage").update(exit="2"),
        "text retryable": lambda table: _row(table, "usage").update(retryable="yes"),
        "missing member": lambda table: table["codes"].remove(_row(table, "session_pending")),
        "wrong exit": lambda table: _row(table, "needs_trust").update(exit=1),
        "exit table names another exit": lambda table: _row(table, "file_invalid").update(exit=2),
        "exit table names lock": lambda table: _row(table, "lock_timeout").update(exit=10),
        "unsupported file is exit 16": lambda table: _row(table, "unsupported_file").update(exit=16),
        "unsupported file retryable": lambda table: _row(table, "unsupported_file").update(retryable=True),
        "unknown switch not retryable": lambda table: _row(table, "unknown_switch").update(retryable=False),
        "caller unnamed exit": lambda table: _row(table, "caller_unnamed").update(exit=10),
        "write failed exit": lambda table: _row(table, "write_failed").update(exit=2),
        "dotted name alone": lambda table: _row(table, "usage").update(message="See a.b. Then go."),
        "permanent made retryable": lambda table: _row(table, "old_format").update(retryable=True),
    }
    for change in defects.values():
        table = copy.deepcopy(errors.TABLE)
        change(table)
        with pytest.raises(ValueError):
            errors.validate(table)
    with pytest.raises(ValueError):
        errors.validate("nope")


def test_the_table_holds_the_codes_other_specs_name():
    """Codes that other specifications name are in the table with the exit those lines state."""
    expected = {
        "caller_unnamed": 2, "card_missing": 1, "invalid_file": 1, "parse_error": 1, "read_error": 1,
        "write_failed": 1, "repair_failed": 1, "unsupported_file": 1}
    for code, exit_code in expected.items():
        assert errors.BY_CODE[code]["exit"] == exit_code, code
    assert errors.BY_CODE["caller_unnamed"]["retryable"] is True


def test_one_sentence_allows_dots_inside_a_sentence():
    """A dotted file name or a decimal is not a sentence end; a line break or a second sentence is."""
    for text in ("The file config.yaml fails an integrity check.", "The value is 1.5 units.",
                 "Run agent-fleet-lib.py now."):
        assert errors.one_sentence(text), text
    for text in ("", ".", "No period", "Two. Sentences.", "Line\nbreak.", "Line\rbreak.", "Why?", "Stop!",
                 "First sentence. second", 5, None, "Ends twice..", "Ends. "):
        assert not errors.one_sentence(text), text


def test_note_records_what_the_tool_changed():
    """A note holds its code and only the switch, file, change, or repair step that applies (R-LIB-021)."""
    assert records.note("defaulted", switch="--limit", old=None, new=20) == {
        "code": "defaulted", "switch": "--limit", "to": 20}
    assert records.note("created", path="/board") == {"code": "created", "file": "/board"}
    assert records.note("repaired", switch="--kind", old="Task", new="task", step="case_fold") == {
        "code": "repaired", "step": "case_fold", "switch": "--kind", "from": "Task", "to": "task"}
    assert records.note("dropped", old=1, new=None) == {"code": "dropped", "from": 1}
    assert records.note("dropped", old=0, new=False) == {"code": "dropped", "from": 0, "to": False}
    assert "from" not in records.note("ignored") and "to" not in records.note("ignored")
    with pytest.raises(ValueError):
        records.note("whatever")
    with pytest.raises(ValueError):
        records.note("repaired", step="guess")


def test_result_record_names_its_outcome_and_type():
    """A result names a closed outcome and a type, and its changes are records (R-LIB-021)."""
    changed = records.result_record(
        "updated", "task", 3, "/board", [records.change("status", "pending", "done")])
    assert changed["type"] == "task"
    assert changed["changes"] == [{"field": "status", "old": "pending", "new": "done"}]
    assert records.result_record("unchanged", "task", "T-01", "/board")["changes"] == []
    with pytest.raises(ValueError):
        records.result_record("exploded", "task", 3, "/board")
    with pytest.raises(ValueError):
        records.result_record("updated", "", 3, "/board")
    with pytest.raises(ValueError):
        records.result_record("updated", 1, 3, "/board")
    with pytest.raises(ValueError):
        records.result_record("updated", "task", 3, "/board", changes="nope")
    with pytest.raises(ValueError):
        records.result_record("updated", "task", 3, "/board", changes=["x"])
    with pytest.raises(ValueError):
        records.change("", "a", "b")
    with pytest.raises(ValueError):
        records.change(1, "a", "b")


def test_refusal_keeps_the_reason_and_the_remedy_apart():
    """A refusal is a closed reason plus a remedy record, and the command is an argument list (R-LIB-021)."""
    refused = records.refusal("old_format", {"label": "convert", "command": ["migrate"]})
    assert refused == {"reason": "old_format", "remedy": {"label": "convert", "command": ["migrate"]}}
    assert records.refusal("usage", {"label": "fix"})["remedy"] == {"label": "fix"}
    with pytest.raises(ValueError):
        records.refusal("made_up", {"label": "fix"})
    for remedy in (
            "fix", {"label": ""}, {"label": 1}, {"command": ["fix"]},
            {"label": "fix", "command": "fix"}, {"label": "fix", "command": []},
            {"label": "fix", "command": [1]}, {"label": "fix", "command": [""]}):
        with pytest.raises(ValueError):
            records.refusal("usage", remedy)


def test_warning_and_missing_value_are_records():
    """A warning is a code, a subject, and one sentence; a missing value has a status and no value (R-LIB-021)."""
    assert records.warning("clock_skew", "host", "The clock moved.") == {
        "code": "clock_skew", "subject": "host", "message": "The clock moved."}
    for code, subject, message in (
            (1, "host", "The clock moved."), ("Clock", "host", "The clock moved."),
            ("clock_skew", 1, "The clock moved."), ("clock_skew", "", "The clock moved."),
            ("clock_skew", "host", "Wait?."), ("clock_skew", "host", "Wait!."),
            ("clock_skew", "host", "Wait"), ("clock_skew", "host", "The clock moved. Again.")):
        with pytest.raises(ValueError):
            records.warning(code, subject, message)
    assert records.missing_value() == {"status": "unknown"}
    assert records.missing_value("stale") == {"status": "stale"}
    assert "value" not in records.missing_value()
    with pytest.raises(ValueError):
        records.missing_value("")
    with pytest.raises(ValueError):
        records.missing_value(1)


def test_records_that_differ_only_in_message_text_are_the_same():
    """A reader ignores message wording, including a message nested in a list (R-LIB-022)."""
    left = {"code": "usage", "message": "One.", "items": [{"message": "a", "n": 1}]}
    right = {"code": "usage", "message": "Two.", "items": [{"message": "b", "n": 1}]}
    assert records.same_aside_from_message(left, right) is True
    assert records.same_aside_from_message({"code": "usage"}, {"code": "usage"}) is True
    assert records.same_aside_from_message({"code": "usage", "message": "One."}, {"code": "old_format"}) is False
    with pytest.raises(ValueError):
        records.same_aside_from_message(["code"], {"code": "usage"})
    with pytest.raises(ValueError):
        records.same_aside_from_message({"code": "usage"}, ["code"])


def test_service_log_line_is_one_flow_mapping():
    """A service log line is one YAML flow mapping and its event is in the caller's closed list (R-LIB-022)."""
    events = frozenset({"seat_new", "error"})
    assert records.service_log_line("seat-watch", "seat_new", events) == (
        "{component: 'seat-watch', event: 'seat_new'}")
    assert records.service_log_line(
            "seat-watch", "error", events,
            {"count": 2, "flag": False, "note": "it's", "ok": True}, message="booted") == (
        "{component: 'seat-watch', event: 'error', count: 2, flag: false, note: 'it''s', ok: true, "
        "message: 'booted'}")
    with pytest.raises(ValueError):
        records.service_log_line("", "seat_new", events)
    with pytest.raises(ValueError):
        records.service_log_line(1, "seat_new", events)
    with pytest.raises(ValueError):
        records.service_log_line("a\nb", "seat_new", events)
    with pytest.raises(ValueError):
        records.service_log_line("seat-watch", "other", events)
    with pytest.raises(ValueError):
        records.service_log_line("seat-watch", "seat_new", "seat_new")
    with pytest.raises(ValueError):
        records.service_log_line("seat-watch", "error", events, {"Bad": 1})
    with pytest.raises(ValueError):
        records.service_log_line("seat-watch", "error", events, {1: "x"})
    with pytest.raises(ValueError):
        records.service_log_line("seat-watch", "error", events, ["count"])
    with pytest.raises(ValueError):
        records.service_log_line("seat-watch", "error", events, {"note": "a\nb"})
    with pytest.raises(ValueError):
        records.service_log_line("seat-watch", "error", events, {"note": 1.5})
    with pytest.raises(ValueError):
        records.service_log_line("seat-watch", "error", events, message=1)
    for name in ("component", "event", "message"):
        with pytest.raises(ValueError):
            records.service_log_line("seat-watch", "error", events, {name: "x"})
    for splitter in ("\r", "\u2028", "\u2029", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\n"):
        text = f"a{splitter}b"
        assert len(text.splitlines()) == 2
        with pytest.raises(ValueError):
            records.service_log_line("seat-watch", "error", events, {"note": text})
        with pytest.raises(ValueError):
            records.service_log_line("seat-watch", "error", events, message=text)
        with pytest.raises(ValueError):
            records.service_log_line(text, "error", events)
    line = records.service_log_line("seat-watch", "error", events, {"note": "tab\there"})
    assert len(line.splitlines()) == 1


def test_check_document_holds_findings_inside_the_document():
    """A check report is a document whose findings are records, not free text (R-LIB-022)."""
    assert records.check_document([]) == {"findings": []}
    report = records.check_document([{"code": "needs_attention"}])
    assert report == {"findings": [{"code": "needs_attention"}]}
    assert not isinstance(report, str)
    with pytest.raises(ValueError):
        records.check_document("needs attention")
    with pytest.raises(ValueError):
        records.check_document(["needs attention"])


@scenario(FEATURE, "A field keeps one type")
def test_scenario_field_keeps_one_type():
    """Run the scenario."""


@scenario(FEATURE, "An error is a record with a code from the closed list")
def test_scenario_error_is_a_record():
    """Run the scenario."""


@scenario(FEATURE, "A remedy gives its command as an argument list")
def test_scenario_remedy_command_is_a_list():
    """Run the scenario."""


@scenario(FEATURE, "A refusal reason is a closed code with the remedy in a separate field")
def test_scenario_refusal_reason_is_a_closed_code():
    """Run the scenario."""


@scenario(FEATURE, "A tool does not act on the wording of a message")
def test_scenario_message_wording_is_ignored():
    """Run the scenario."""


@scenario(FEATURE, "A service log line is one YAML flow mapping")
def test_scenario_service_log_line():
    """Run the scenario."""


@scenario(FEATURE, "A check report is a document")
def test_scenario_check_report_is_a_document():
    """Run the scenario."""


@pytest.mark.parametrize("code", sorted(errors.BY_CODE))
def test_a_plain_error_takes_its_exit_and_retryable_flag_from_the_table(code):
    """Every code's error reports the exit status and retryable flag that the closed table gives it."""
    error = errors.FleetError(code)
    assert error.exit_code == errors.BY_CODE[code]["exit"]
    assert error.retryable == errors.BY_CODE[code]["retryable"]
