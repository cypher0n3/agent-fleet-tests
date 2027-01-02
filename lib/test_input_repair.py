"""Tolerant input repair (R-LIB-031, R-LIB-032, R-LIB-034, R-LIB-066).

Close match applies one value only in the case the specification allows. The scenarios of
features/lib/tolerant_input.feature and features/lib/state_and_derived.feature that carry these ids run
through the steps of steps/l12.py.
"""

import importlib
from datetime import datetime, timezone

import pytest
from pytest_bdd import scenario

errors = importlib.import_module("agent_fleet_lib.errors")
input_repair = importlib.import_module("agent_fleet_lib.input_repair")
time_forms = importlib.import_module("agent_fleet_lib.time_forms")

pytest_plugins = ["tests.lib.steps.l01", "tests.lib.steps.l12"]
TOLERANT = "lib/tolerant_input.feature"
DERIVED = "lib/state_and_derived.feature"


@scenario(TOLERANT, "A choice value in the wrong case is accepted")
def test_choice_value_in_the_wrong_case_is_accepted():
    """R-LIB-031: a closed-list word in the wrong case runs as the listed word."""


@scenario(TOLERANT, "An option letter in lower case is read as its upper-case letter")
def test_option_letter_in_lower_case_is_read_as_upper_case():
    """R-LIB-031: an option letter of only ASCII letters is upper-cased."""


@scenario(TOLERANT, "An id prefix folds to upper case and its hex digits to lower case")
def test_id_prefix_folds_to_upper_case_and_hex_to_lower_case():
    """R-LIB-031: an id prefix is upper case and its hex digits are lower case."""


@scenario(TOLERANT, "Two choices equal ignoring case are an error naming every candidate")
def test_two_choices_equal_ignoring_case_name_every_candidate():
    """R-LIB-031: two choices that differ only by case are an error naming both."""


@scenario(TOLERANT, "A task added with no status becomes pending")
def test_task_added_with_no_status_becomes_pending():
    """R-LIB-032: a missing status is the declared default, reported with the default step."""


@scenario(TOLERANT, "A derivable switch left out is filled and reported")
def test_derivable_switch_left_out_is_filled_and_reported():
    """R-LIB-032: a missing derivable switch is filled and the source is named."""


@scenario(TOLERANT, "The common timestamp forms are accepted")
def test_common_timestamp_forms_are_accepted():
    """R-LIB-032: the common timestamp forms store the host offset, to the second."""


@scenario(TOLERANT, "A date alone given as a timestamp is a usage error naming the accepted form")
def test_date_alone_as_timestamp_names_the_accepted_form():
    """R-LIB-032: a date with no time is a usage error naming the accepted form."""


@scenario(TOLERANT, "An escaped line break in free text is read as a line break")
def test_escaped_line_break_in_free_text_is_a_line_break():
    """R-LIB-034: an escaped line break in free text becomes a line feed, with one note."""


@scenario(TOLERANT, "Text read from standard input keeps its backslash-n unchanged")
def test_text_from_standard_input_keeps_backslash_n():
    """R-LIB-034: text from standard input keeps a backslash-n as two characters."""


@scenario(TOLERANT, "Event text is folded to one line")
def test_event_text_is_folded_to_one_line():
    """R-LIB-034: event detail folds line breaks to one line."""


@scenario(TOLERANT, "Event text left empty after folding is refused")
def test_event_text_left_empty_after_folding_is_refused():
    """R-LIB-034: event text that folds away to nothing is refused and not recorded."""


@scenario(DERIVED, "A message over the inline limit is delivered in the same call")
def test_message_over_the_inline_limit_is_delivered_in_the_same_call():
    """R-LIB-066: an oversized message is an inbox pointer or ordered parts, in the same call."""


@scenario(DERIVED, "A switch alias is resolved and reported and not refused")
def test_switch_alias_is_resolved_and_reported():
    """R-LIB-066: a synonym switch runs once as the canonical switch, with a note."""


@scenario(DERIVED, "A real contradiction is still refused")
def test_real_contradiction_is_still_refused():
    """R-LIB-066: two values for one field are a usage error and the input is unchanged."""


def test_close_match_applies_only_when_one_candidate_is_one_edit_away():
    """Apply a value only when it has at least 5 characters and exactly one choice is one edit away."""
    choices = ["pending", "done", "cancelled"]
    for typo in ("pendng", "pendding", "pendinq", "pedning"):
        match = input_repair.close_match(typo, choices, switch="status", fuzzy=True)
        assert match.applied is True
        assert match.value == "pending"
        assert match.note == {
            "code": "repaired", "step": "close_match", "switch": "status", "from": typo, "to": "pending",
        }
    two = input_repair.close_match("alpha3", ["alpha1", "alpha2"], fuzzy=True)
    assert two.applied is False
    assert two.value is None
    assert two.candidates == ("alpha1", "alpha2")
    assert two.ambiguous is True
    short = input_repair.close_match("doen", ["done", "pending"], fuzzy=True)
    assert short.applied is False
    blocked = input_repair.close_match("pendin", ["pending"], fuzzy=False)
    assert blocked.applied is False
    assert blocked.value is None
    none = input_repair.close_match("zzzzz", ["pending", "done"], fuzzy=True)
    assert none.applied is False
    assert none.ambiguous is False
    assert none.candidates == ("pending", "done")


def test_one_edit_is_insert_delete_substitute_or_adjacent_swap():
    """One edit is an insert, a delete, a substitution, or an adjacent swap, after case folding."""
    folded = input_repair.close_match("PENDNG", ["pending"], switch="status", fuzzy=True)
    assert folded.applied is True and folded.value == "pending"
    deleted = input_repair.close_match("pending", ["pendin"], fuzzy=True)
    assert deleted.applied is True and deleted.value == "pendin"
    substituted = input_repair.close_match("pendinx", ["pending"], fuzzy=True)
    assert substituted.applied is True and substituted.value == "pending"
    assert input_repair.close_match("pending", ["pending"], fuzzy=True).applied is False
    assert input_repair.close_match("ab", ["abcde"], fuzzy=True).applied is False
    assert input_repair.close_match("abc", ["wxyz"], fuzzy=True).applied is False
    assert input_repair.close_match("wxyz", ["abc"], fuzzy=True).applied is False
    assert input_repair.close_match("abcde", ["xbcye"], fuzzy=True).applied is False
    assert input_repair.close_match("abcde", ["xyzde"], fuzzy=True).applied is False
    assert input_repair.close_match("abcde", ["axyde"], fuzzy=True).applied is False
    assert input_repair.close_match("abcde", ["xacde"], fuzzy=True).ambiguous is False


def test_listed_candidates_keep_spelling_and_cap_the_list():
    """Close names keep the listed spelling; a short list with none close is listed whole."""
    assert input_repair.listed_candidates("pending", ["Pending", "pending", "done"]) == ["Pending"]
    assert input_repair.listed_candidates("colour", ["kind", "title"]) == ["kind", "title"]
    items = [f"item{index:02d}" for index in range(20)]
    found = input_repair.listed_candidates("item", items)
    assert len(found) == input_repair.MAX_CANDIDATES
    assert all(item in items for item in found)
    names = [f"name-{index:02d}-aaaa" for index in range(13)]
    assert input_repair.listed_candidates("zzzzzzzz", names) == []


def test_fold_letter_choice_and_id():
    """Letters of only ASCII fold to upper case; an id folds the part after the last colon."""
    assert input_repair.fold("A_B c") == "a-b c"
    assert input_repair.strip_wrappers(" (hello) ") == "hello"
    assert input_repair.strip_wrappers("hello") == "hello"
    assert input_repair.fold_letter("b") == "B"
    assert input_repair.fold_letter("Ab") == "AB"
    assert input_repair.fold_letter("b1") == "b1"
    blank = ""
    assert input_repair.fold_letter(blank) == blank
    assert input_repair.fold_letter("É") == "É"
    assert input_repair.fold_choice("b") == "B"
    assert input_repair.fold_choice("b1") == "b1"
    assert input_repair.fold_id("d-0F") == "D-0f"
    assert input_repair.fold_id("g-0f") == "G-0f"
    assert input_repair.fold_id("log:d-0F") == "log:D-0f"
    assert input_repair.fold_id("d-0F:u-07") == "d-0F:U-07"
    assert input_repair.fold_id("D-0f") == "D-0f"
    assert input_repair.fold_id("hello") == "hello"
    assert input_repair.fold_id("ab-zz") == "ab-zz"
    assert input_repair.fold_id(blank) == blank


def test_correct_choice_follows_exact_case_separator_then_alias():
    """The resolution order is exact, case, separator, then alias, and one step leaves one note."""
    assert input_repair.correct_choice("pending", ["pending"], "status") == ("pending", None)
    assert input_repair.correct_choice("pending", ["pending"], "status", {}) == ("pending", None)
    chosen, repaired = input_repair.correct_choice("DONE", ["pending", "done"], "status")
    assert chosen == "done"
    assert repaired["step"] == "case_fold"
    chosen, repaired = input_repair.correct_choice("task_status", ["task-status"], "name")
    assert chosen == "task-status" and repaired["step"] == "separator_fold"
    chosen, repaired = input_repair.correct_choice("WIP", ["pending", "done"], "status", {"wip": "pending"})
    assert chosen == "pending" and repaired["step"] == "alias"
    with pytest.raises(input_repair.Ambiguous, match="ambiguous status"):
        input_repair.correct_choice("DONE", ["Done", "done"], "status")
    with pytest.raises(input_repair.Ambiguous, match="ambiguous name"):
        input_repair.correct_choice("a_b_c", ["a_b-c", "a-b_c"], "name")


def test_correct_choice_strips_a_wrapper_before_close_match():
    """A wrapper is one strip_wrapper note, and close match notes the original text."""
    chosen, repaired = input_repair.correct_choice(" 'pending' ", ["pending", "done"], "status")
    assert chosen == "pending" and repaired["step"] == "strip_wrapper"
    assert repaired["from"] == " 'pending' "
    chosen, repaired = input_repair.correct_choice(" (DONE) ", ["pending", "done"], "status")
    assert chosen == "done" and repaired["step"] == "strip_wrapper"
    chosen, repaired = input_repair.correct_choice(
        " pendng ", ["pending", "done", "cancelled"], "status", fuzzy=True)
    assert chosen == "pending" and repaired["step"] == "close_match"
    assert repaired["from"] == " pendng "
    with pytest.raises(input_repair.Ambiguous) as ambiguous:
        input_repair.correct_choice("(alpha3)", ["alpha1", "alpha2"], "status", fuzzy=True)
    assert ambiguous.value.names == ("alpha1", "alpha2")
    with pytest.raises(input_repair.InputError):
        input_repair.correct_choice(" (zzzzz) ", ["pending", "done"], "status")
    with pytest.raises(input_repair.InputError) as unrecognized:
        input_repair.correct_choice("pendng", ["pending"], "agent")
    assert unrecognized.value.candidates == ["pending"]
    with pytest.raises(input_repair.InputError):
        input_repair.correct_choice("WIP", ["pending"], "status", {"wip": 1})
    with pytest.raises(input_repair.InputError):
        input_repair.correct_choice("WIP", ["pending"], "status", {"wip": "nope"})
    with pytest.raises(input_repair.InputError):
        input_repair.correct_choice("doen", ["done", "pending"], "status", fuzzy=True)


def test_check_dictionary_requires_a_version_and_folded_alias_keys():
    """An alias dictionary has an integer version, and every alias key is already folded."""
    good = {"version": 1, "values": {"status": {"wip": "pending"}}}
    assert input_repair.check_dictionary(good) is good
    empty = {"version": 1, "values": {}}
    assert input_repair.check_dictionary(empty) is empty
    aliases = {"version": 1, "values": {"status": {}}}
    assert input_repair.check_dictionary(aliases) is aliases
    extra = {"version": 1, "values": {}, "note": "x"}
    assert input_repair.check_dictionary(extra) is extra
    with pytest.raises(ValueError):
        input_repair.check_dictionary({})
    with pytest.raises(ValueError):
        input_repair.check_dictionary({"version": "1", "values": {}})
    with pytest.raises(ValueError):
        input_repair.check_dictionary({"values": {}})
    with pytest.raises(ValueError):
        input_repair.check_dictionary({"version": 1})
    with pytest.raises(ValueError):
        input_repair.check_dictionary({"version": 1, "values": []})
    with pytest.raises(ValueError):
        input_repair.check_dictionary({"version": 1, "values": {"status": []}})
    with pytest.raises(ValueError):
        input_repair.check_dictionary({"version": 1, "values": {"status": {1: "pending"}}})
    with pytest.raises(ValueError):
        input_repair.check_dictionary({"version": 1, "values": {"status": {"WIP": "pending"}}})
    with pytest.raises(ValueError):
        input_repair.check_dictionary({"version": 1, "values": {"status": {"wip": 1}}})


def test_free_text_expands_an_unescaped_break_only():
    """A backslash-n becomes a line feed unless a backslash precedes it or the text is a stream."""
    assert input_repair.free_text("text", "hello") == ("hello", ())
    converted, notes = input_repair.free_text("text", "first\\nsecond")
    assert converted == "first\nsecond"
    assert notes[0]["code"] == "normalized" and notes[0]["switch"] == "text"
    assert input_repair.free_text("text", "\\nsecond")[0] == "\nsecond"
    assert input_repair.free_text("text", "a\\n")[0] == "a\n"
    assert input_repair.free_text("text", "\\\\n") == ("\\\\n", ())
    assert input_repair.free_text("text", "abc\\") == ("abc\\", ())
    assert input_repair.free_text("text", "a\\t") == ("a\\t", ())
    assert input_repair.free_text("text", "first\\nsecond", from_stream=True) == ("first\\nsecond", ())


def test_fold_breaks_joins_middle_runs_and_one_line_collapses_controls():
    """A line-break run in the middle becomes ' / '; a control that is not a break is refused."""
    folded, notes = input_repair.fold_breaks("detail", "\na\nb\n")
    assert folded == "a / b" and notes[0]["code"] == "folded_breaks"
    assert input_repair.fold_breaks("detail", "a \n b")[0] == "a / b"
    assert input_repair.fold_breaks("detail", "abc") == ("abc", ())
    assert input_repair.fold_breaks("detail", " ") == (" ", ())
    with pytest.raises(errors.UsageError):
        input_repair.fold_breaks("detail", "")
    with pytest.raises(errors.UsageError):
        input_repair.fold_breaks("detail", "\n")
    with pytest.raises(errors.UsageError):
        input_repair.fold_breaks("detail", " \n ")
    with pytest.raises(errors.UsageError):
        input_repair.fold_breaks("detail", "\x07")
    with pytest.raises(errors.UsageError):
        input_repair.fold_breaks("detail", "\u200b")
    assert input_repair.one_line("a\nb\tc") == "a b c"
    assert input_repair.one_line("  a  ") == "a"
    nothing = ""
    assert input_repair.one_line("\n\t") == nothing
    assert input_repair.one_line("abc") == "abc"


def _stored(text):
    """Return the host-local stored form of a UTC instant."""
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone().isoformat(timespec="seconds")


def test_read_timestamp_names_the_form_and_backdate_rejects_the_future():
    """A timestamp stores the host offset; a date is the start of that UTC day and must not be in the future."""
    parsed = input_repair.read_timestamp("2026-03-04T05:06:07Z")
    assert parsed.instant == _stored("2026-03-04T05:06:07Z")
    assert time_forms.is_stored(parsed.instant)
    with pytest.raises(errors.UsageError) as dated:
        input_repair.read_timestamp("2026-03-04")
    assert time_forms.ACCEPTED_FORM in dated.value.message
    assert dated.value.subject == "2026-03-04"
    with pytest.raises(errors.UsageError) as blank:
        input_repair.read_timestamp("   ")
    assert blank.value.subject is None
    now = datetime(2026, 6, 1, tzinfo=timezone.utc)
    back = input_repair.read_backdate("  2026-03-04  ", now=now)
    assert back.instant == _stored("2026-03-04T00:00:00Z")
    assert back.note == {"code": "defaulted", "step": "default", "from": "  2026-03-04  ", "to": back.instant}
    stamped = input_repair.read_backdate("2026-03-04T05:06:07Z", now=now)
    assert stamped.instant == _stored("2026-03-04T05:06:07Z")
    with pytest.raises(errors.UsageError):
        input_repair.read_backdate("2026-06-01T00:00:01Z", now=now)
    past = input_repair.read_backdate("2000-01-01")
    assert past.instant == _stored("2000-01-01T00:00:00Z")
    with pytest.raises(errors.UsageError):
        input_repair.read_backdate("2099-01-01T12:00:00Z")
    with pytest.raises(ValueError):
        input_repair.read_backdate("2000-01-01", now=datetime(2026, 1, 1))


def test_plan_long_message_stays_inline_or_splits_in_one_call():
    """At the limit the text stays inline; over it, an inbox pointer or ordered parts carry the same target."""
    target = "ada"
    body = "x" * input_repair.INLINE_LIMIT
    assert input_repair.plan_long_message(body, target) == {
        "target": target, "mode": "inline", "text": body, "notes": (),
    }
    over = "y" * (input_repair.INLINE_LIMIT + 1)
    inbox = input_repair.plan_long_message(over, target, inbox_path="inbox/message.md")
    assert inbox["mode"] == "inbox" and inbox["pointer"] == "inbox/message.md"
    assert inbox["notes"] == ({"code": "created", "file": "inbox/message.md", "to": target},)
    parts = input_repair.plan_long_message(over, target)
    assert parts["target"] == target and parts["mode"] == "parts"
    assert parts["notes"] == ({"code": "split_message", "from": target, "to": len(parts["parts"])},)
    assert len(parts["parts"]) > 1
    assert parts["parts"][0].startswith("(part 1 of ")


def _chunk_limit(text, room):
    """Return a message limit whose part body is ``room`` characters."""
    overhead = len(f"(part {len(text)} of {len(text)}) ")
    return room + overhead


def test_plan_long_message_prefers_a_break_and_then_hard_cuts():
    """Parts break at a line, otherwise a space, otherwise a hard cut, and a tiny limit still advances."""
    lines = "ab\n" + ("cd " * 20)
    planned = input_repair.plan_long_message(lines, "ada", limit=_chunk_limit(lines, 4))
    assert planned["parts"][0].split(") ", 1)[1] == "ab"
    words = "ab " + ("cdef" * 20)
    planned = input_repair.plan_long_message(words, "ada", limit=_chunk_limit(words, 4))
    assert planned["parts"][0].split(") ", 1)[1] == "ab"
    solid = "x" * 40
    planned = input_repair.plan_long_message(solid, "ada", limit=_chunk_limit(solid, 3))
    assert planned["parts"][0].split(") ", 1)[1] == "xxx"
    tail = "abcd\n" * 6
    planned = input_repair.plan_long_message(tail, "ada", limit=_chunk_limit(tail, 4))
    assert [part.split(") ", 1)[1] for part in planned["parts"]] == ["abcd"] * 6
    tiny = input_repair.plan_long_message("abcdef", "ada", limit=1)
    assert tiny["mode"] == "parts" and tiny["parts"][0].endswith(" a")


def _repair(fields, arguments, synonyms=None, changes=False, dictionary=None, sources=None):
    """Repair one command built from the given fields."""
    spec = input_repair.CommandSpec("tool", fields, synonyms=synonyms or {}, changes=changes)
    return input_repair.repair(spec, arguments, dictionary=dictionary, sources=sources)


def test_repair_fills_defaults_and_repairs_closed_values():
    """A declared default fills a gap, a closed value is repaired, and the caller's mapping is not mutated."""
    given = {"title": "Write the report"}
    filled = _repair(
        (input_repair.Field("title"), input_repair.Field("status", default="pending")), given)
    assert filled.arguments == {"title": "Write the report", "status": "pending"}
    assert any(item.get("step") == "default" for item in filled.notes)
    assert not any(item.get("step") == "key_order" for item in filled.notes)
    assert given == {"title": "Write the report"}
    moved = _repair(
        (input_repair.Field("status", default="pending"), input_repair.Field("title")), {"title": "a"})
    assert list(moved.arguments) == ["status", "title"]
    assert not any(item.get("step") == "key_order" for item in moved.notes)
    exact = _repair((input_repair.Field("status", allowed=("pending", "done")),), {"status": "pending"})
    assert exact.arguments == {"status": "pending"} and exact.notes == ()
    cased = _repair((input_repair.Field("status", allowed=("pending", "done")),), {"status": "DONE"})
    assert cased.arguments == {"status": "done"} and cased.notes[0]["step"] == "case_fold"
    free = _repair((input_repair.Field("title"), input_repair.Field("note")), {"title": "Hello"})
    assert free.arguments == {"title": "Hello"} and free.notes == ()


def test_repair_uses_the_alias_dictionary_and_refuses_a_destructive_typo():
    """The caller supplies the alias dictionary; a destructive field and a non-string value are refused."""
    field = input_repair.Field("status", allowed=("pending", "done"), alias_domain="status")
    dictionary = {"version": 1, "values": {"status": {"wip": "pending"}}}
    aliased = _repair((field,), {"status": "WIP"}, dictionary=dictionary)
    assert aliased.arguments == {"status": "pending"} and aliased.notes[0]["step"] == "alias"
    with pytest.raises(input_repair.InputError):
        _repair((field,), {"status": "WIP"}, dictionary={"version": 1, "values": {}})
    with pytest.raises(input_repair.InputError):
        _repair((field,), {"status": "WIP"}, dictionary={"version": 1, "values": {"status": {"wip": "nope"}}})
    with pytest.raises(input_repair.InputError) as bad_type:
        _repair((input_repair.Field("status", allowed=("pending", "done")),), {"status": 1})
    assert bad_type.value.candidates == ["pending", "done"]
    with pytest.raises(input_repair.InputError) as destructive:
        _repair((input_repair.Field("agent", allowed=("alpha",)),), {"agent": "alpah"})
    assert destructive.value.code == "input_unrecognized"
    with pytest.raises(input_repair.InputError) as short:
        _repair((input_repair.Field("status", allowed=("done", "pending"), fuzzy=True),), {"status": "doen"})
    record = short.value.record()
    assert short.value.exit_code == 10
    assert record["steps_tried"] == list(input_repair.VALUE_STEPS)
    assert record["reason"] == "refused_retryable"
    bare = input_repair.InputError("usage", "The value is not one of the choices.")
    assert bare.steps_tried == []
    assert bare.record()["reason"] == "usage_error"
    assert "subject" not in bare.record()
    bare.remedies = []
    assert "remedies" not in bare.record()
    spec = input_repair.CommandSpec("tool", (input_repair.Field("title"),))
    with pytest.raises(ValueError):
        input_repair.repair(spec, {}, dictionary={0: 0})
    ambiguous = input_repair.Ambiguous("status", ["Done", "done"])
    assert str(ambiguous) == "ambiguous status: Done, done"


def test_repair_resolves_keys_and_refuses_a_contradiction():
    """A key folds, a synonym yields to the canonical name, and two synonyms that disagree are a usage error."""
    status = input_repair.Field("task-status", allowed=("pending",))
    folded = _repair((status,), {"Task-Status": "pending"})
    assert folded.arguments == {"task-status": "pending"} and folded.notes[0]["step"] == "case_fold"
    separated = _repair((status,), {"task_status": "pending"})
    assert separated.notes[0]["step"] == "separator_fold"
    wrapped = _repair((status,), {" task-status ": "pending"})
    assert wrapped.notes[0]["step"] == "strip_wrapper"
    described = input_repair.Field("description")
    synonym = _repair((described,), {"desc": "hello"}, synonyms={"desc": "description"})
    assert synonym.arguments == {"description": "hello"} and synonym.notes[0]["step"] == "key_synonym"
    wrapped_synonym = _repair((described,), {" desc ": "hello"}, synonyms={"desc": "description"})
    assert wrapped_synonym.notes[0]["step"] == "strip_wrapper"
    arguments = {"state": "done", "status": "pending"}
    canonical = _repair(
        (input_repair.Field("status"),), arguments, synonyms={"state": "status"})
    assert canonical.arguments == {"status": "pending"}
    assert any(item["code"] == "dropped" and item["switch"] == "state" for item in canonical.notes)
    assert arguments == {"state": "done", "status": "pending"}
    later = _repair(
        (input_repair.Field("status"),), {"status": "done", "state": "pending"}, synonyms={"state": "status"})
    assert later.arguments == {"status": "done"}
    same = _repair(
        (input_repair.Field("status"),),
        {"state": "done", "st": "done"},
        synonyms={"state": "status", "st": "status"})
    assert same.arguments == {"status": "done"}
    assert any(item["switch"] == "st" and item["code"] == "dropped" for item in same.notes)
    conflict = {"state": "done", "st": "pending"}
    with pytest.raises(errors.UsageError):
        _repair((input_repair.Field("status"),), conflict, synonyms={"state": "status", "st": "status"})
    assert conflict == {"state": "done", "st": "pending"}
    with pytest.raises(input_repair.InputError) as both:
        _repair((input_repair.Field("status", allowed=("Done", "done")),), {"status": "DONE"})
    assert both.value.candidates == ["Done", "done"]
    with pytest.raises(ValueError):
        input_repair.CommandSpec("tool", (input_repair.Field("status"),), synonyms={"st": "state"})
    with pytest.raises(ValueError):
        input_repair.CommandSpec("tool", (input_repair.Field("status"),), synonyms={"ST": "status"})


def test_repair_strips_unknown_and_null_keys_and_orders_fields():
    """A mutating command refuses an unknown key first; a read-only command strips it, and nulls are dropped."""
    status = input_repair.Field("status", allowed=("pending",))
    with pytest.raises(input_repair.InputError) as unknown:
        _repair((status,), {"status": "nope", "typo": "x"}, changes=True)
    assert unknown.value.code == "unknown_switch"
    assert unknown.value.subject == "typo"
    assert unknown.value.exit_code == 2
    assert unknown.value.reason == "usage_error"
    assert unknown.value.record()["steps_tried"] == list(input_repair.KEY_STEPS)
    with pytest.raises(input_repair.InputError) as null_unknown:
        _repair((input_repair.Field("title", required=True),), {"title": "a", "dry-run": None}, changes=True)
    assert null_unknown.value.code == "unknown_switch"
    changed = _repair((input_repair.Field("title"),), {"title": "a"}, changes=True)
    assert changed.arguments == {"title": "a"} and changed.notes == ()
    read = _repair(
        (input_repair.Field("status", allowed=("pending", "done")),),
        {"status": "DONE", "extra": "x"})
    assert read.arguments == {"status": "done"}
    stripped = [item for item in read.notes if item["code"] == "unknown_key_stripped"]
    assert stripped == [{"code": "unknown_key_stripped", "step": "strip_unknown", "switch": "extra"}]
    wrapped_unknown = _repair((input_repair.Field("title"),), {" (nope) ": "x", "title": "a"})
    assert wrapped_unknown.arguments == {"title": "a"}
    assert any(item["step"] == "strip_unknown" for item in wrapped_unknown.notes)
    nulled = _repair((input_repair.Field("title"), input_repair.Field("note")), {"title": "a", "note": None})
    assert nulled.arguments == {"title": "a"}
    assert any(item["step"] == "strip_null" and item["code"] == "dropped" for item in nulled.notes)
    with pytest.raises(errors.UsageError) as missing:
        _repair((input_repair.Field("title", required=True),), {"title": None})
    assert missing.value.subject == "title"
    ordered = _repair(
        (input_repair.Field("status"), input_repair.Field("title")),
        {"title": "a", "status": "pending"})
    assert list(ordered.arguments) == ["status", "title"]
    assert any(item.get("step") == "key_order" for item in ordered.notes)
    kept = _repair(
        (input_repair.Field("status"), input_repair.Field("title")),
        {"status": "pending", "title": "a"})
    assert not any(item.get("step") == "key_order" for item in kept.notes)


def test_repair_fills_a_derived_value_and_keeps_a_given_one():
    """A derived field is filled from its source, and a value the caller gave is left as given."""
    caller = input_repair.Field("caller", derived="AGENT_FLEET_AGENT")
    filled = _repair((caller,), {}, sources={"AGENT_FLEET_AGENT": "ada"})
    assert filled.arguments == {"caller": "ada"}
    assert filled.notes[0]["step"] == "derived" and filled.notes[0]["from"] == "AGENT_FLEET_AGENT"
    given = _repair((caller,), {"caller": "bea"}, sources={"AGENT_FLEET_AGENT": "ada"})
    assert given.arguments == {"caller": "bea"} and given.notes == ()
    with pytest.raises(errors.UsageError) as absent:
        _repair((caller,), {})
    assert absent.value.subject == "AGENT_FLEET_AGENT"
    with pytest.raises(errors.UsageError) as empty:
        _repair((caller,), {}, sources={"AGENT_FLEET_AGENT": None})
    assert empty.value.subject == "AGENT_FLEET_AGENT"
    with pytest.raises(errors.UsageError) as required:
        _repair((input_repair.Field("title", required=True),), {})
    assert required.value.subject == "title"
    optional = _repair((input_repair.Field("title"), input_repair.Field("note")), {"title": "a"})
    assert optional.arguments == {"title": "a"}


def test_default_appended_after_the_given_keys_is_not_a_reorder():
    """key_order reports only a change to the order the caller gave, so an appended default is no reorder."""
    fields = (input_repair.Field("status", default="pending"), input_repair.Field("title"))
    appended = _repair(fields, {"title": "x"})
    assert list(appended.arguments) == ["status", "title"]
    assert not any(item.get("step") == "key_order" for item in appended.notes)
    moved = _repair(fields, {"title": "x", "status": "done"})
    assert [item["step"] for item in moved.notes] == ["key_order"]


def test_repair_refuses_two_close_candidates_with_the_refusal_record():
    """Two candidates one edit away refuse with sorted candidates, the steps tried, the reason, and exit 2."""
    field = input_repair.Field("status", allowed=("alpha2", "alpha1"), fuzzy=True)
    with pytest.raises(input_repair.InputError) as two:
        _repair((field,), {"status": "alpha3"})
    assert two.value.code == "usage"
    assert two.value.candidates == ["alpha1", "alpha2"]
    assert two.value.subject == "status"
    assert two.value.exit_code == 2
    record = two.value.record()
    assert record["steps_tried"] == list(input_repair.VALUE_STEPS)
    assert record["reason"] == "usage_error"
    assert record["candidates"] == ["alpha1", "alpha2"]


def test_repair_refuses_two_keys_equal_after_folding_with_the_key_steps():
    """Two field names that fold alike refuse a key with the key steps and sorted candidates."""
    fields = (input_repair.Field("status"), input_repair.Field("Status"))
    with pytest.raises(input_repair.InputError) as clash:
        _repair(fields, {"STATUS": "x"})
    assert clash.value.candidates == ["Status", "status"]
    assert clash.value.exit_code == 2
    assert clash.value.record()["steps_tried"] == list(input_repair.KEY_STEPS)


def test_close_match_is_opt_in_for_a_field():
    """An unmarked closed-list field refuses a one-edit typo; a field marked fuzzy takes it."""
    plain = input_repair.Field("status", allowed=("pending", "done"))
    with pytest.raises(input_repair.InputError) as refused:
        _repair((plain,), {"status": "pendng"})
    assert refused.value.candidates == ["pending"]
    fuzzy = input_repair.Field("status", allowed=("pending", "done"), fuzzy=True)
    taken = _repair((fuzzy,), {"status": "pendng"})
    assert taken.arguments == {"status": "pending"} and taken.notes[0]["step"] == "close_match"
    cased = _repair((plain,), {"status": "DONE"})
    assert cased.arguments == {"status": "done"}


def test_close_match_ignores_a_repeated_choice():
    """A choice listed twice is one candidate, so it is not ambiguous."""
    match = input_repair.close_match("pendng", ["pending", "pending", "done"], fuzzy=True)
    assert match.applied is True and match.value == "pending" and match.ambiguous is False


def test_the_repaired_note_is_the_same_from_close_match_and_correct_choice():
    """Both paths build the repaired note in one place."""
    direct = input_repair.close_match("pendng", ["pending"], switch="status", fuzzy=True).note
    _chosen, through = input_repair.correct_choice("pendng", ["pending"], "status", fuzzy=True)
    assert through == direct


def test_a_non_string_dictionary_key_is_named_as_such():
    """A dictionary key that is not a string is not reported as a missing version."""
    spec = input_repair.CommandSpec("tool", (input_repair.Field("title"),))
    with pytest.raises(ValueError, match="keys must be strings"):
        input_repair.repair(spec, {}, dictionary={0: 0})


def test_a_dropped_synonym_keeps_no_key_synonym_note():
    """A synonym that loses to the canonical key reports the drop only, whichever key came first."""
    spec_fields = (input_repair.Field("status"),)
    for given in ({"state": "done", "status": "pending"}, {"status": "pending", "state": "done"}):
        out = _repair(spec_fields, given, synonyms={"state": "status"})
        assert out.arguments == {"status": "pending"}
        assert [(item["code"], item["switch"]) for item in out.notes] == [("dropped", "state")]


def test_unicode_line_separators_fold_like_line_breaks():
    """U+2028 and U+2029 are line breaks: event text folds them and one_line makes them a space."""
    folded, notes = input_repair.fold_breaks("detail", "a\u2028b\u2029 c")
    assert folded == "a / b / c" and notes[0]["code"] == "folded_breaks"
    with pytest.raises(errors.UsageError):
        input_repair.fold_breaks("detail", "\u2028")
    assert input_repair.one_line("a\u2028b\u2029\u2029c") == "a b c"
    nothing = ""
    assert input_repair.one_line("\u2028") == nothing


def test_close_match_needs_the_fuzzy_flag_to_apply():
    """Without fuzzy, close_match lists the candidate and applies nothing, even for one clear typo."""
    off = input_repair.close_match("pendng", ["pending", "done"])
    assert off.applied is False and off.value is None and off.note is None
    assert off.candidates == ("pending",)
    two = input_repair.close_match("alpha3", ["alpha1", "alpha2"])
    assert two.applied is False and two.ambiguous is False


def test_correct_choice_needs_the_fuzzy_flag_to_close_match():
    """Without fuzzy, correct_choice refuses a one-edit typo; the non-fuzzy steps still resolve."""
    with pytest.raises(input_repair.InputError) as refused:
        input_repair.correct_choice("pendng", ["pending", "done"], "status")
    assert refused.value.candidates == ["pending"]
    with pytest.raises(input_repair.InputError):
        input_repair.correct_choice("alpha3", ["alpha1", "alpha2"], "status")
    assert input_repair.correct_choice("DONE", ["pending", "done"], "status")[0] == "done"
    chosen, repaired = input_repair.correct_choice("pendng", ["pending"], "status", fuzzy=True)
    assert chosen == "pending" and repaired["step"] == "close_match"
