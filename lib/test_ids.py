"""Ids, counters, citations, and the stored address form (R-LIB-013, R-LIB-014, R-LIB-015).

The scenarios of features/lib/file_envelope.feature that carry those ids run through steps/l10.py.
"When a tool writes the record" is defined by steps/l02.py, which is loaded as a plugin here.
"""

import importlib

import pytest
from pytest_bdd import scenario

address = importlib.import_module("agent_fleet_lib.address")
errors = importlib.import_module("agent_fleet_lib.errors")
ids = importlib.import_module("agent_fleet_lib.ids")
yaml_subset = importlib.import_module("agent_fleet_lib.yaml_subset")

FEATURE = "lib/file_envelope.feature"
pytest_plugins = ["tests.lib.steps.l02", "tests.lib.steps.l10"]


@scenario(FEATURE, "Identities resolve to the stored name@fleet form in lowercase")
def test_identities_resolve_to_lowercase_name_at_fleet():
    """R-LIB-013: a bare name and the configured fleet become a lowercase address."""


@scenario(FEATURE, "An unresolvable fleet is a usage error")
def test_an_unresolvable_fleet_is_a_usage_error():
    """R-LIB-013: no fleet exits 2."""


@scenario(FEATURE, "A counter field holds quoted hex digits and starts at 00")
def test_a_counter_field_holds_quoted_hex_and_starts_at_00():
    """R-LIB-013: the first counter is the quoted string 00."""


@scenario(FEATURE, "A field that holds no value is absent and never null")
def test_a_field_that_holds_no_value_is_absent():
    """R-LIB-013: an unset optional field is not written."""


@scenario(FEATURE, "Derived fields are not stored")
def test_derived_fields_are_not_stored():
    """R-LIB-013: a count that the items give is not written."""


@scenario(FEATURE, "A typed reference is a record")
def test_a_typed_reference_is_a_record():
    """R-LIB-013: a pull request is stored as type and id."""


@scenario(FEATURE, "A short agent-only record is stored as NDJSON")
def test_a_short_agent_only_record_is_stored_as_ndjson():
    """R-LIB-013: a saved message is one JSON record on one line."""


@scenario(FEATURE, "A name or harness is never stored as an agent type")
def test_a_name_or_harness_is_never_stored_as_an_agent_type():
    """R-LIB-015: a harness name offered as a type is refused."""


@scenario(FEATURE, "An id has its prefix letter and a lowercase hex counter in digit pairs")
def test_an_id_has_its_prefix_and_a_hex_counter_in_digit_pairs():
    """R-LIB-014: the first id of each thing is the letter, a hyphen, and 01."""


@scenario(FEATURE, "A counter widens by a pair after ff")
def test_a_counter_widens_by_a_pair_after_ff():
    """R-LIB-014: the id after ff is T-0100."""


@scenario(FEATURE, "An id is never reused after its item is removed")
def test_an_id_is_never_reused_after_its_item_is_removed():
    """R-LIB-014: removing T-02 leaves the next id at T-03."""


@scenario(FEATURE, "Work-log entry ids restart each day")
def test_work_log_entry_ids_restart_each_day():
    """R-LIB-014: the first entry of a new day is W-01."""


@scenario(FEATURE, "A citation names its scope and splits at its last colon")
def test_a_citation_splits_at_its_last_colon():
    """R-LIB-014: the scope is the text before the last colon."""


@scenario(FEATURE, "A category field is named type")
def test_a_category_field_is_named_type():
    """R-LIB-015: a card category and a message category are type."""


@scenario(FEATURE, "A file kind field names only a file format")
def test_a_file_kind_field_names_only_a_file_format():
    """R-LIB-015: every kind value is a closed file format."""


@scenario(FEATURE, "Herdr keeps its own kind for an agent program")
def test_herdr_keeps_its_own_kind_for_an_agent_program():
    """R-LIB-015: the program switch is --kind."""


def test_counter_widens_after_ff_and_is_never_reused():
    """R-LIB-014: after ff the next task id is T-0100, and a removed T-02 is not issued again."""
    assert ids.assign("task", "ff") == ("T-0100", "0100")
    assert ids.assign("task", "02") == ("T-03", "03")
    assert ids.stored_counter("02", "01") == "02"


def test_a_higher_counter_is_kept_and_a_bad_counter_is_refused():
    """R-LIB-014: storing a higher counter moves forward, and a non-hex counter is refused."""
    assert ids.initial_counter() == "00"
    assert ids.next_counter("00") == "01"
    assert ids.next_counter("0f") == "10"
    assert ids.next_counter("ffff") == "010000"
    assert ids.stored_counter("ff", "0100") == "0100"
    assert ids.stored_counter("02", "02") == "02"
    assert ids.quoted_counter("0a") == '"0a"'
    for bad in ("FF", "0", "010", "", 1, None):
        with pytest.raises(ValueError):
            ids.next_counter(bad)
        with pytest.raises(ValueError):
            ids.quoted_counter(bad)
    with pytest.raises(ValueError):
        ids.stored_counter("02", "zz")
    with pytest.raises(ValueError):
        ids.stored_counter(None, "02")


def test_format_id_refuses_a_zero_or_an_unknown_prefix():
    """R-LIB-014: an id is a known prefix and a counter from 01."""
    assert ids.format_id("T", "01") == "T-01"
    assert ids.format_id("M", "0100") == "M-0100"
    with pytest.raises(ValueError):
        ids.format_id("T", "00")
    with pytest.raises(ValueError):
        ids.format_id("X", "01")
    with pytest.raises(ValueError):
        ids.format_id(1, "01")
    with pytest.raises(ValueError):
        ids.assign(None, "00")
    with pytest.raises(ValueError):
        ids.assign("note", "00")


def test_a_citation_with_a_code_in_its_scope_splits_at_the_last_colon():
    """R-LIB-014: a work-log citation may carry a code before the last colon."""
    assert ids.split_citation("2026-12-27@demo:W-03") == ("2026-12-27@demo", "W-03")
    assert ids.split_citation("a:b:D-01") == ("a:b", "D-01")
    for bad in (None, "log-1", ":D-01", "log-1:", "log-1:D-00", "log-1:D-0F", "log-1:X-01"):
        with pytest.raises(ValueError):
            ids.split_citation(bad)


def test_an_unset_field_is_absent_and_null_is_not_stored():
    """R-LIB-013: a field with no value is left out, and null is not written."""
    written = ids.omit_unset({"title": "a", "note": None, "count": 0, "open": False, "tag": ""})
    assert written == {"title": "a", "count": 0, "open": False, "tag": ""}
    assert None not in written.values()
    with pytest.raises(ValueError):
        ids.omit_unset([])


def test_a_derived_count_is_not_stored():
    """R-LIB-013: a count that can be derived from the items is not stored."""
    written = ids.drop_derived({"items": ["a", "b"], "count": 2, "title": "t"}, frozenset({"count"}))
    assert written == {"items": ["a", "b"], "title": "t"}
    assert ids.drop_derived({"title": "t"}, frozenset()) == {"title": "t"}
    with pytest.raises(ValueError):
        ids.drop_derived(["a"], frozenset({"count"}))
    with pytest.raises(ValueError):
        ids.drop_derived({}, ["count"])
    with pytest.raises(ValueError):
        ids.drop_derived({}, frozenset({1}))


def test_a_typed_reference_keeps_tracker_and_url_only_when_set():
    """R-LIB-013: tracker and url are stored only when they have a value, and an unknown type is refused."""
    full = ids.typed_reference("issue", "7", tracker="demo", url="https://example.test/7")
    assert full == {"type": "issue", "id": "7", "tracker": "demo", "url": "https://example.test/7"}
    added = ids.typed_reference("custom", "1", added=frozenset({"custom"}))
    assert added == {"type": "custom", "id": "1"}
    with pytest.raises(errors.FleetError) as caught:
        ids.typed_reference("nope", "1")
    assert caught.value.code == "unknown_ref_type"
    assert caught.value.subject == "nope"
    assert caught.value.exit_code == 10
    with pytest.raises(errors.FleetError) as empty:
        ids.typed_reference("", "1")
    assert empty.value.subject is None
    with pytest.raises(errors.FleetError) as number:
        ids.typed_reference(1, "1")
    assert number.value.subject is None
    for args in (
        ("pr", ""),
        ("pr", 1),
        ("pr", "1", ""),
        ("pr", "1", 1),
        ("pr", "1", None, ""),
        ("pr", "1", None, 1),
    ):
        with pytest.raises(ValueError):
            ids.typed_reference(*args)
    with pytest.raises(ValueError):
        ids.typed_reference("pr", "1", added=["custom"])
    with pytest.raises(ValueError):
        ids.typed_reference("pr", "1", added=frozenset({""}))


def test_ndjson_is_one_object_per_line_and_an_empty_list_is_empty():
    """R-LIB-013: NDJSON is one JSON object per line, and an empty list writes nothing."""
    with pytest.raises(ValueError):
        ids.ndjson({"from": "a"})
    with pytest.raises(ValueError):
        ids.ndjson(["hello"])
    assert not ids.ndjson([])
    assert ids.ndjson([{"text": "café"}]) == '{"text": "café"}\n'


def test_a_category_must_be_text_and_a_kind_must_be_a_file_format():
    """R-LIB-015: a category is a non-empty type, and kind rejects anything outside the closed list."""
    assert ids.category("decision") == {"type": "decision"}
    assert ids.check_file_kind("agent-fleet-message") == "agent-fleet-message"
    assert ids.herdr_program_switch() == "--kind"
    for bad in ("", 1, None):
        with pytest.raises(ValueError):
            ids.category(bad)
    for bad in ("decision", "", 1):
        with pytest.raises(ValueError):
            ids.check_file_kind(bad)


def test_a_quoted_counter_stays_text_when_a_plain_zero_would_be_a_number():
    """R-LIB-013: the counter is quoted because a plain 00 is a number."""
    loaded = yaml_subset.load("last_id: " + ids.quoted_counter("00") + "\n")
    plain = yaml_subset.load("last_id: 00\n")
    assert loaded["last_id"] == "00"
    assert isinstance(loaded["last_id"], str)
    assert isinstance(plain["last_id"], int)
    assert not plain["last_id"]


def test_addresses_fold_case_and_a_missing_fleet_exits_2():
    """R-LIB-013: stored addresses are lowercase, and a missing fleet is identity_invalid."""
    assert address.format_address("Alpha", "Demo") == "alpha@demo"
    assert address.parse_address("Alpha@Demo") == ("alpha", "demo")
    assert address.resolve_address("Alpha", "Demo") == "alpha@demo"
    assert address.format_address("operator", "demo") == "operator@demo"
    assert address.format_address("fleet-monitor", "demo") == "fleet-monitor@demo"
    long_name = "a" + "b" * 31
    assert address.check_name(long_name) == long_name
    with pytest.raises(errors.FleetError) as missing:
        address.resolve_address("alpha", None)
    assert (missing.value.code, missing.value.exit_code, missing.value.subject) == ("identity_invalid", 2, "alpha")
    with pytest.raises(errors.FleetError) as blank:
        address.resolve_address("", "")
    assert blank.value.subject == "fleet"
    with pytest.raises(errors.FleetError) as unnamed:
        address.resolve_address(None, None)
    assert unnamed.value.subject == "fleet"
    with pytest.raises(errors.FleetError) as bad_fleet:
        address.resolve_address("alpha", "!!")
    assert bad_fleet.value.exit_code == 2
    assert "fleet" in bad_fleet.value.message


def test_parse_address_refuses_a_value_that_is_not_one_address():
    """R-LIB-013: an address is one name, one @, and one fleet."""
    for bad in (None, "", "ab", "a@b@c", "@b", "a@", "!!!@demo", "alpha@!!"):
        with pytest.raises(errors.FleetError) as caught:
            address.parse_address(bad)
        assert caught.value.code == "identity_invalid"
    with pytest.raises(errors.FleetError) as empty_name:
        address.check_name("")
    assert empty_name.value.subject == "name"
    with pytest.raises(errors.FleetError) as symbols:
        address.check_name("!!!")
    assert symbols.value.subject == "!!!"
    with pytest.raises(errors.FleetError) as number:
        address.check_name(1, "fleet")
    assert number.value.subject == "fleet"
    with pytest.raises(ValueError):
        address.check_name("alpha", "title")
    with pytest.raises(errors.FleetError):
        address.check_name("a" + "b" * 32)


def test_reserved_senders_match_ignoring_case():
    """R-LIB-013: operator* and fleet-monitor are reserved, and any other name is not."""
    assert address.is_reserved("Operator") is True
    assert address.is_reserved("operator-west") is True
    assert address.is_reserved("Fleet-Monitor") is True
    assert address.is_reserved("alpha") is False
    with pytest.raises(errors.FleetError):
        address.is_reserved("!!!")


def test_agent_types_accept_built_ins_and_defined_stems_only():
    """R-LIB-015: a built-in or a defined stem is stored lowercase; a name or a harness is refused."""
    assert address.store_agent_type("Captain") == "captain"
    assert address.store_agent_type("Reviewer", defined=frozenset({"reviewer"})) == "reviewer"
    assert address.store_agent_type("Captain", harnesses=frozenset({"Codex"})) == "captain"
    with pytest.raises(errors.FleetError) as harness:
        address.store_agent_type("Codex", harnesses=frozenset({"codex"}))
    assert harness.value.message == "A harness is never an agent type."
    with pytest.raises(errors.FleetError) as named:
        address.store_agent_type("captain", names=frozenset({"Captain"}))
    assert named.value.message == "A name is never an agent type."
    with pytest.raises(errors.FleetError) as unknown:
        address.store_agent_type("nope")
    assert unknown.value.subject == "nope"
    assert unknown.value.message == "The agent type is not a built-in type or a defined agent type."
    for bad in ("", 1):
        with pytest.raises(errors.FleetError) as caught:
            address.store_agent_type(bad)
        assert caught.value.subject == "type"
    with pytest.raises(ValueError):
        address.store_agent_type("captain", names=["captain"])
    with pytest.raises(ValueError):
        address.store_agent_type("captain", names=frozenset({1}))
    with pytest.raises(ValueError):
        address.store_agent_type("captain", harnesses=frozenset({""}))


def test_an_identity_record_omits_an_absent_harness():
    """R-LIB-013: an identity is name, fleet, and type, and harness is stored only when it is set."""
    bare = address.identity_record("Alpha", "Demo", "captain")
    assert bare == {"name": "alpha", "fleet": "demo", "type": "captain"}
    assert "harness" not in bare
    full = address.identity_record("Alpha", "Demo", "lane", "Codex")
    assert full["harness"] == "codex"
    with pytest.raises(errors.FleetError):
        address.identity_record("Alpha", "Demo", "codex", harnesses=frozenset({"codex"}))
    with pytest.raises(errors.FleetError):
        address.identity_record("Alpha", "Demo", "captain", "!!!")


def test_definition_files_count_only_when_the_front_matter_name_matches_the_stem():
    """R-LIB-013: README and a mismatched or unreadable definition are skipped with source_ignored."""
    counted, notes = address.defined_types([
        ("README.md", "---\nname: README\n---\n"),
        ("Reviewer.md", "---\nname: reviewer\n---\nbody\n"),
        ("other.md", "---\nname: reviewer\n---\n"),
        ("bad.md", None),
        ("plain.md", "hello"),
        ("open.md", "---\nname: open\n"),
        ("broken.md", "---\nname: *x\n---\n"),
        ("list.md", "---\n- a\n---\n"),
        ("number.md", "---\nname: 1\n---\n"),
    ])
    assert counted == frozenset({"reviewer"})
    assert notes == (
        {"code": "source_ignored", "file": "README.md", "from": "readme"},
        {"code": "source_ignored", "file": "bad.md", "from": "unreadable"},
        {"code": "source_ignored", "file": "broken.md", "from": "name_mismatch"},
        {"code": "source_ignored", "file": "list.md", "from": "name_mismatch"},
        {"code": "source_ignored", "file": "number.md", "from": "name_mismatch"},
        {"code": "source_ignored", "file": "open.md", "from": "name_mismatch"},
        {"code": "source_ignored", "file": "other.md", "from": "name_mismatch"},
        {"code": "source_ignored", "file": "plain.md", "from": "name_mismatch"},
    )
    assert address.defined_types([]) == (frozenset(), ())
    with pytest.raises(ValueError):
        address.defined_types(None)
    for bad in ("nope", ("only.md",), (None, "text"), ("", "text")):
        with pytest.raises(ValueError, match="filename"):
            address.defined_types([bad])
    with pytest.raises(ValueError, match="markdown"):
        address.defined_types([("note.txt", "text")])


def test_load_definitions_reads_a_folder_and_skips_what_it_cannot_read(tmp_path):
    """R-LIB-013: definitions are the markdown files in a folder; a missing folder is empty."""
    (tmp_path / "README.md").write_text("---\nname: README\n---\n", encoding="utf-8")
    (tmp_path / "reviewer.md").write_text("---\nname: Reviewer\n---\n", encoding="utf-8")
    (tmp_path / "other.md").write_text("---\nname: nope\n---\n", encoding="utf-8")
    (tmp_path / "bad.md").write_bytes(b"\xff")
    (tmp_path / "skip.md").mkdir()
    loaded = address.load_definitions(tmp_path)
    assert [name for name, _text in loaded] == ["README.md", "bad.md", "other.md", "reviewer.md", "skip.md"]
    counted, notes = address.defined_types(loaded)
    assert counted == frozenset({"reviewer"})
    reasons = {item["file"]: item["from"] for item in notes}
    assert reasons == {
        "README.md": "readme",
        "bad.md": "unreadable",
        "other.md": "name_mismatch",
        "skip.md": "unreadable",
    }
    assert not address.load_definitions(tmp_path / "missing")
    empty = tmp_path / "empty"
    empty.mkdir()
    assert not address.load_definitions(empty)
    with pytest.raises(ValueError):
        address.load_definitions(tmp_path / "reviewer.md")
    with pytest.raises(ValueError):
        address.load_definitions("folder")


def _cycle():
    """Return a record that holds itself."""
    record = {"a": 1}
    record["self"] = record
    return record


@pytest.mark.parametrize(
    "records",
    [
        [{("a", "b"): 1}],
        [{1: "x"}],
        [{"nested": {2: "x"}}],
        [{"rows": [{"ok": 1}, {3: "x"}]}],
        [{"s": {1, 2}}],
        [_cycle()],
        [{"n": float("nan")}],
        [{"n": float("inf")}],
    ],
    ids=["tuple-key", "int-key", "nested-int-key", "key-in-list", "set-value", "cycle", "nan", "infinity"],
)
def test_ndjson_rejects_what_json_cannot_hold_as_written(records):
    """R-LIB-013: a non-text key or a non-JSON value is a ValueError, never a changed or invalid line."""
    with pytest.raises(ValueError, match="ndjson"):
        ids.ndjson(records)
