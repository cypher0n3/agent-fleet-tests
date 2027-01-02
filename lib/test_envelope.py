"""File envelope and old-format refusal (R-LIB-010, R-LIB-011, R-LIB-041)."""

import importlib
import math

import pytest
from pytest_bdd import scenario

errors = importlib.import_module("agent_fleet_lib.errors")
envelope = importlib.import_module("agent_fleet_lib.envelope")
file_check = importlib.import_module("agent_fleet_lib.file_check")
file_kinds = importlib.import_module("agent_fleet_lib.file_kinds")

pytest_plugins = ["tests.lib.steps.l09"]
ENVELOPE = "lib/file_envelope.feature"
REPAIR = "lib/repair_yaml_locks.feature"
SENT = "2026-12-27T15:04:05-05:00"
MESSAGE = "agent-fleet-message"
RENAME = "agent-fleet-fleet-rename"
DECISION = "agent-fleet-decision-log"
CONFIG = "agent-fleet-config"
SAVED = "agent-fleet-saved-message"
POLICY = "agent-fleet-policy"
STATE = "agent-fleet-monitor-state"


def _message():
    """Return a current message document."""
    return f"schema: 1\nkind: {MESSAGE}\nfrom: captain@demo\nsent: {SENT}\n"


def _write(path, text):
    """Write one UTF-8 file and return it."""
    path.write_text(text, encoding="utf-8")
    return path


def _refuse(path, kind):
    """Return the FleetError raised by reading path as kind."""
    with pytest.raises(errors.FleetError) as caught:
        file_check.read_header(path, kind)
    return caught.value


CURRENT = [
    (MESSAGE, _message()),
    (MESSAGE, "# note\n\n" + _message()),
    (MESSAGE, "\ufeff" + _message()),
    (MESSAGE, "--- # note\n" + _message() + "---\nignored: true\n"),
    (MESSAGE, "---\n" + _message()),
    (CONFIG, f"schema: 1\nkind: {CONFIG}\n"),
    (CONFIG, f"schema: 1\nkind: {CONFIG}\nagents: {{}}\n"),
    (CONFIG, f"schema: 1\nkind: {CONFIG}\nagents: none\n"),
    (CONFIG, f"schema: 1\nkind: {CONFIG}\nagents:\n  alpha:\n    role: captain\n"),
]

REFUSED = [
    (DECISION, "schema: true\nkind: agent-fleet-decision-log\n", "old_format"),
    (DECISION, "schema: \"no\"\nkind: agent-fleet-decision-log\n", "old_format"),
    (DECISION, "schema: 1\nkind: 1\n", "old_format"),
    (DECISION, "schema: 1\nkind: \"\"\n", "old_format"),
    (DECISION, "kind: agent-fleet-decision-log\nschema: 1\n", "old_format"),
    (DECISION, "schema: 1\n", "old_format"),
    (DECISION, "hello\n", "old_format"),
    (DECISION, "", "old_format"),
    (DECISION, "# only\n", "old_format"),
    (MESSAGE, f"schema: 1\nkind: {DECISION}\n", "unsupported_file"),
    (MESSAGE, f"schema: 1\nkind: {MESSAGE}\nfrom: captain@demo\n", "file_invalid"),
    (CONFIG, f"schema: 1\nkind: {CONFIG}\nagents:\n  alpha:\n    model: demo\n  worker: hello\n", "old_format"),
]

BROKEN = [
    ("\n# note\n---\nschema: 0\nkind: agent-fleet-decision-log\n\"open\n", DECISION, "old_format"),
    ("schema: one\nkind: agent-fleet-message\n\"open\n", MESSAGE, "old_format"),
    ("hello: 1\n\"open\n", MESSAGE, "old_format"),
    ("schema: 1\n\"open\n", MESSAGE, "old_format"),
    ("kind: agent-fleet-message\nschema: 1\n\"open\n", MESSAGE, "old_format"),
    ("\"open\n", MESSAGE, "old_format"),
    ("schema: 2\nkind: agent-fleet-decision-log\n\"open\n", DECISION, "unsupported_file"),
    ("schema: 1\nkind: agent-fleet-message\n\"open\n", MESSAGE, "yaml_invalid"),
    ("schema: 1\nkind: agent-fleet-config\n\"open\n", CONFIG, "yaml_invalid"),
]


@scenario(ENVELOPE, "A tool-maintained file starts with schema then kind")
def test_a_tool_maintained_file_starts_with_schema_then_kind():
    """R-LIB-010: schema and kind are the first two fields."""


@scenario(ENVELOPE, "A load of a file whose kind is outside the closed list is refused")
def test_a_load_of_a_file_whose_kind_is_outside_the_closed_list_is_refused():
    """R-LIB-010: a kind outside the closed list is refused."""


@scenario(ENVELOPE, "Every file kind has a generated schema that ships with the format")
def test_every_file_kind_has_a_generated_schema_that_ships_with_the_format():
    """R-LIB-010: each kind has a schema file and an index row."""


@scenario(ENVELOPE, "A write that fails its schema changes nothing")
def test_a_write_that_fails_its_schema_changes_nothing():
    """R-LIB-010: a schema failure writes nothing."""


@scenario(ENVELOPE, "Every record of an NDJSON file holds schema and kind")
def test_every_record_of_an_ndjson_file_holds_schema_and_kind():
    """R-LIB-010: each saved-message record holds schema and kind."""


@scenario(ENVELOPE, "A file in an old format is refused with a named fix")
def test_a_file_in_an_old_format_is_refused_with_a_named_fix():
    """R-LIB-011: an old file exits 11 and names agent-fleet-migrate."""


@scenario(ENVELOPE, "A tool reads only the schema versions it implements")
def test_a_tool_reads_only_the_schema_versions_it_implements():
    """R-LIB-011: a schema version the tool does not implement is unsupported_file."""


@scenario(ENVELOPE, "A command that reads many files collects each refusal")
def test_a_command_that_reads_many_files_collects_each_refusal():
    """R-LIB-011: every file is named and an old file exits 11."""


@scenario(REPAIR, "A file with no schema or kind in its header is refused as an old format")
def test_a_file_with_no_schema_or_kind_in_its_header_is_refused_as_an_old_format():
    """R-LIB-041: a missing header is old_format, and the file is left alone."""


@scenario(REPAIR, "A schema number lower than supported is an old format")
def test_a_schema_number_lower_than_supported_is_an_old_format():
    """R-LIB-041: a lower schema number is old_format."""


@scenario(REPAIR, "A schema number higher than supported is an unsupported file")
def test_a_schema_number_higher_than_supported_is_an_unsupported_file():
    """R-LIB-041: a higher schema number is a permanent unsupported_file."""


@scenario(REPAIR, "A file of a different kind is an unsupported file")
def test_a_file_of_a_different_kind_is_an_unsupported_file():
    """R-LIB-041: a different kind is unsupported_file."""


@scenario(REPAIR, "A migrated file with a gap is damage, not an old format")
def test_a_migrated_file_with_a_gap_is_damage_not_an_old_format():
    """R-LIB-041: a current header with a missing field is a schema failure."""


@scenario(REPAIR, "The monitor keeps running when it meets an old file")
def test_the_monitor_keeps_running_when_it_meets_an_old_file():
    """R-LIB-041: an old file that is not policy or state is a degraded condition."""


@scenario(REPAIR, "A fleet config with agents and no role key is old despite its header")
def test_a_fleet_config_with_agents_and_no_role_key_is_old_despite_its_header():
    """R-LIB-041: agent entries with no role key are old_format."""


def test_lower_schema_header_is_old_format_exit_11(tmp_path):
    """R-LIB-011, R-LIB-041: a schema number lower than supported is old_format and exits 11."""
    path = tmp_path / "decisions.yaml"
    text = f"schema: 0\nkind: {DECISION}\n"
    _write(path, text)
    error = _refuse(path, DECISION)
    assert (error.code, error.exit_code) == ("old_format", 11)
    assert error.subject == str(path)
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("kind, text", CURRENT)
def test_a_current_header_returns_the_supported_version(tmp_path, kind, text):
    """R-LIB-010: a current header returns the implemented version and is not rewritten."""
    path = _write(tmp_path / "file.yaml", text)
    assert file_check.read_header(path, kind) == 1
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("kind, text, code", REFUSED)
def test_a_bad_header_is_refused_and_the_file_is_unchanged(tmp_path, kind, text, code):
    """R-LIB-011, R-LIB-041: a bad header is refused and the bytes stay put."""
    path = _write(tmp_path / "file.yaml", text)
    assert _refuse(path, kind).code == code
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("text, kind, code", BROKEN)
def test_a_file_that_fails_to_parse_is_classified_from_its_header(tmp_path, text, kind, code):
    """R-LIB-041: a parse failure uses the header when it has one, and is old when it does not."""
    path = _write(tmp_path / "file.yaml", text)
    assert _refuse(path, kind).code == code
    assert path.read_text(encoding="utf-8") == text


def test_unsupported_file_keeps_schema_and_kind_on_the_remedy(tmp_path):
    """R-LIB-041: a kind that cannot share the sentence still names schema and kind on the remedy."""
    path = _write(tmp_path / "odd.yaml", 'schema: 1\nkind: "bad. kind"\n')
    error = _refuse(path, MESSAGE)
    assert error.message == "The supported schema is 1."
    assert error.exit_code == 1
    assert error.retryable is False
    assert error.remedies[0]["schema"] == "1"
    assert error.remedies[0]["kind"] == "bad. kind"


def test_missing_unreadable_and_undecodable_files(tmp_path):
    """R-LIB-011: a missing file, a directory, and bytes that are not UTF-8 each have their own refusal."""
    missing = tmp_path / "gone.yaml"
    assert _refuse(missing, MESSAGE).code == "file_missing"
    folder = tmp_path / "sub"
    folder.mkdir()
    assert _refuse(folder, MESSAGE).code == "file_unreadable"
    binary = tmp_path / "bin.yaml"
    binary.write_bytes(b"\xff")
    assert _refuse(binary, MESSAGE).code == "old_format"
    assert binary.read_bytes() == b"\xff"


def test_ndjson_headers_are_checked_on_every_record(tmp_path):
    """R-LIB-010, R-LIB-041: each NDJSON record is classified, and a later broken line is ndjson_invalid."""
    path = tmp_path / "saved.ndjson"
    good = '{"schema": 1, "kind": "agent-fleet-saved-message", "text": "one"}'
    _write(path, f"\n{good}\n   \n{good}\n")
    assert file_check.read_header(path, SAVED) == 1
    assert _refuse(_write(path, f"{good}\nnot json\n"), SAVED).code == "ndjson_invalid"
    assert _refuse(_write(path, "{\n"), SAVED).code == "old_format"
    assert _refuse(_write(path, good + "\n[1]\n"), SAVED).code == "ndjson_invalid"
    swapped = '{"kind": "agent-fleet-saved-message", "schema": 1}\n'
    assert _refuse(_write(path, swapped), SAVED).code == "old_format"
    second = '{"schema": 0, "kind": "agent-fleet-saved-message"}\n'
    assert _refuse(_write(path, good + "\n" + second), SAVED).code == "old_format"
    higher = '{"schema": 2, "kind": "agent-fleet-saved-message"}\nnot json\n'
    assert _refuse(_write(path, higher), SAVED).code == "unsupported_file"


def test_mapping_text_and_json_records_follow_the_file_shape():
    """R-LIB-010: front matter contributes its block, and JSON records stop at the first broken line."""
    plain = "schema: 1\n"
    assert file_check.mapping_text(plain) == plain
    block = "---\nschema: 1\nkind: agent-fleet-message\n---\n"
    assert file_check.mapping_text(block) == "schema: 1\nkind: agent-fleet-message\n"
    records, broken = file_check.json_records('\n{"a": 1}\n\n{"b": 2}\n')
    assert records == [{"a": 1}, {"b": 2}] and broken is False
    records, broken = file_check.json_records('{"a": 1}\nnope\n')
    assert records == [{"a": 1}] and broken is True
    records, broken = file_check.json_records('{"a": 1}\n[1]\n')
    assert records == [{"a": 1}] and broken is True
    records, broken = file_check.json_records("{")
    assert records == [] and broken is True


def test_front_matter_load_ignores_the_body(tmp_path):
    """R-LIB-010: a load reads the front-matter block and not the text after it."""
    path = _write(tmp_path / "message.yaml", "--- # note\n" + _message() + "---\nignored: true\n")
    document = envelope.load(path, MESSAGE)
    assert document["from"] == "captain@demo"
    assert "ignored" not in document


def test_every_kind_ships_a_schema_and_an_unknown_kind_is_refused():
    """R-LIB-010: the index, the version, and the schema file agree, and an unknown kind is refused."""
    rows = file_kinds.index()
    assert set(file_kinds.kinds()) == {row["kind"] for row in rows}
    assert len(file_kinds.kinds()) == len(rows)
    for row in rows:
        path = file_kinds.schema_file(row["kind"])
        assert path.as_posix().endswith(str(row["path"]))
        assert path.is_file()
        assert file_kinds.version(row["kind"]) == row["version"]
    assert isinstance(file_kinds.load_schema(MESSAGE), dict)
    assert file_kinds.load_schema(DECISION) is None
    with pytest.raises(ValueError):
        file_kinds.version("agent-fleet-nope")
    with pytest.raises(ValueError):
        file_kinds.schema_file("agent-fleet-nope")
    with pytest.raises(ValueError):
        file_kinds.load_schema("agent-fleet-nope")


def test_a_message_record_that_fails_its_schema_is_damage(tmp_path):
    """R-LIB-041: an NDJSON message that fails its schema is file_invalid, not old_format."""
    path = tmp_path / "message.ndjson"
    line = '{"schema": 1, "kind": "agent-fleet-message", "from": "captain@demo"}'
    error = _refuse(_write(path, line + "\n"), MESSAGE)
    assert error.code == "file_invalid"
    assert error.message == "The file fails its schema."


def test_read_files_collects_later_errors_without_replacing_the_first(tmp_path):
    """R-LIB-011: the first non-old exit stands, and an old file makes the whole read exit 11."""
    missing = tmp_path / "gone.yaml"
    folder = tmp_path / "dir"
    folder.mkdir()
    report = envelope.read_files([(missing, MESSAGE), (folder, MESSAGE)])
    assert report["code"] == errors.FleetError("file_missing", subject="x").exit_code
    assert [item["code"] for item in report["errors"]] == ["file_missing", "file_unreadable"]
    assert report["conditions"] == []
    old = _write(tmp_path / "old.yaml", f"schema: 0\nkind: {DECISION}\n")
    mixed = envelope.read_files([(old, DECISION), (missing, MESSAGE)])
    assert mixed["code"] == 11
    assert mixed["read"] == ["old.yaml", "gone.yaml"]


@pytest.mark.parametrize("kind", [POLICY, STATE])
def test_the_monitor_exits_11_for_its_own_old_file(tmp_path, kind):
    """R-LIB-041: the monitor exits 11 when its own policy or state file is old."""
    path = _write(tmp_path / "own.yaml", f"schema: 0\nkind: {kind}\n")
    report = envelope.read_files([(path, kind)], monitor=True)
    assert report["code"] == 11
    assert report["conditions"] == []
    assert report["read"] == ["own.yaml"]


def test_update_of_an_old_file_does_not_write(tmp_path):
    """R-LIB-041: updating an old file leaves the bytes alone and adds no lock or copy."""
    path = _write(tmp_path / "old.yaml", f"schema: 0\nkind: {DECISION}\n")
    before = path.read_bytes()

    def _change(document):
        document["note"] = "x"

    with pytest.raises(errors.FleetError) as caught:
        envelope.update(path, DECISION, _change)
    assert caught.value.code == "old_format"
    assert path.read_bytes() == before
    assert [item.name for item in tmp_path.iterdir()] == ["old.yaml"]


def test_update_writes_a_current_file_after_the_change(tmp_path):
    """R-LIB-010: a current file is loaded, changed, and written with schema and kind first."""
    path = tmp_path / "config.yaml"
    envelope.save(path, CONFIG, {"title": "one", "gone": None, "schema": 9})

    def _change(document):
        document["title"] = "two"

    updated = envelope.update(path, CONFIG, _change)
    assert updated["title"] == "two"
    assert envelope.load(path, CONFIG)["title"] == "two"
    text = path.read_text(encoding="utf-8")
    assert text.startswith(f'schema: 1\nkind: "{CONFIG}"\n')
    assert "gone" not in text


def test_save_round_trips_the_values_the_subset_stores(tmp_path):
    """R-LIB-010: a written file loads back with schema and kind first and the stored values unchanged."""
    path = tmp_path / "config.yaml"
    body = {
        "": "empty", "*": "star", "1a": "digit", "a: b": "colon-space", "ab:": "colon-end",
        "a # b": "hash", "true": "bool-word", "null": "null-word", "note": "plain",
        "flag": True, "other": False, "count": 3, "ratio": 2.5, "title": "a: b",
        "empty_map": {}, "empty_list": [], "gone": None, "shell": {"gone": None},
        "nested": {"inner": 1, "also": 2},
        "items": ["x", None, {}, {"name": "a"}, {"name": "b", "note": "c"}],
    }
    envelope.save(path, CONFIG, body)
    loaded = envelope.load(path, CONFIG)
    assert list(loaded)[:2] == ["schema", "kind"]
    assert loaded["schema"] == 1 and loaded["kind"] == CONFIG
    for key in ("", "*", "1a", "a: b", "ab:", "a # b", "true", "null", "note"):
        assert loaded[key] == body[key]
    assert loaded["flag"] is True and loaded["other"] is False
    assert loaded["count"] == 3 and loaded["ratio"] == 2.5
    assert loaded["title"] == "a: b"
    assert loaded["empty_map"] == {} and not list(loaded["empty_list"])
    assert "gone" not in loaded and loaded["shell"] == {}
    assert loaded["nested"]["inner"] == 1 and loaded["nested"]["also"] == 2
    items = list(loaded["items"])
    assert items[0] == "x" and items[1] is None and items[2] == {}
    assert items[3]["name"] == "a"
    assert items[4]["name"] == "b" and items[4]["note"] == "c"
    assert [item.name for item in tmp_path.iterdir()] == ["config.yaml"]


@pytest.mark.parametrize("body, match", [
    ({"items": [[1]]}, "sequence"),
    ({1: "a"}, "key"),
    ({"ratio": math.inf}, "finite"),
    ({"bad": {1}}, "set"),
])
def test_save_refuses_a_value_the_writer_cannot_store(tmp_path, body, match):
    """R-LIB-010: a value outside the subset is refused and no file is created."""
    path = tmp_path / "config.yaml"
    with pytest.raises(ValueError, match=match):
        envelope.save(path, CONFIG, body)
    assert not path.exists()
