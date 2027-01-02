"""Steps for the file-envelope scenarios (R-LIB-010, R-LIB-011, R-LIB-041)."""

import importlib

from pytest_bdd import given, then, when

errors = importlib.import_module("agent_fleet_lib.errors")
envelope = importlib.import_module("agent_fleet_lib.envelope")
file_check = importlib.import_module("agent_fleet_lib.file_check")
file_kinds = importlib.import_module("agent_fleet_lib.file_kinds")

SENT = "2026-12-27T15:04:05-05:00"
MESSAGE = "agent-fleet-message"
RENAME = "agent-fleet-fleet-rename"
TODO = "agent-fleet-todo"
DECISION = "agent-fleet-decision-log"
CONFIG = "agent-fleet-config"
SAVED = "agent-fleet-saved-message"
yaml_header = importlib.import_module("agent_fleet_lib.yaml_header")
TOOL = yaml_header.Tool("agent-fleet", "fleet_agents.py")


def _remember(context, path, kind):
    """Remember one file, the kind a tool expects, and the bytes already on disk."""
    context["path"] = path
    context["kind"] = kind
    context["before"] = path.read_bytes()


def _read(context):
    """Read the remembered file and keep the exit status. The bytes on disk stay as they were."""
    try:
        context["result"] = file_check.read_header(context["path"], context["kind"])
        context["error"] = None
    except errors.FleetError as error:
        context["error"] = error
        context["result"] = error.exit_code
    assert context["path"].read_bytes() == context["before"]


def _call(context, action):
    """Run one mutating call and keep its error. A failure leaves the file bytes as they were."""
    try:
        context["returned"] = action()
        context["error"] = None
    except errors.FleetError as error:
        context["error"] = error
        context["result"] = error.exit_code
    assert context["path"].read_bytes() == context["before"]


def _saved(text):
    """Return the body of one current saved-message record."""
    return {
        "id": "M-01", "state": "sent", "target": "builder1@demo", "pane": "p-3", "from": "captain@demo", "text": text,
        "digest": "0123456789abcdef", "created_at": SENT, "expires_at": SENT, "attempts": 0,
        "disable_working": False, "raw_fallback": False}


def _message():
    """Return a current message document."""
    return f"schema: 1\nkind: {MESSAGE}\nfrom: captain@demo\nsent: {SENT}\n"


@given("a file written by a tool")
def given_written(context, tmp_path):
    """A tool has written a current message file."""
    path = tmp_path / "message.yaml"
    envelope.save(path, MESSAGE, {"from": "captain@demo", "sent": SENT})
    _remember(context, path, MESSAGE)


@when("I read its first two fields")
def when_fields(context):
    """Load the file and keep the mapping in the order it was stored."""
    context["document"] = envelope.load(context["path"], context["kind"])


@then("the first field is schema with the integer 1")
def then_schema_first(context):
    """The first stored field is schema, and its value is the integer 1."""
    assert list(context["document"])[0] == "schema"
    assert context["document"]["schema"] == 1


@then("the second field is kind with a file type from the closed list")
def then_kind_second(context):
    """The second stored field is a kind the index publishes."""
    assert list(context["document"])[1] == "kind"
    assert context["document"]["kind"] in file_kinds.kinds()


@given("a file whose kind is not in the closed list of file kinds")
def given_unknown_kind(context, tmp_path):
    """The file names a kind the index does not publish."""
    path = tmp_path / "custom.yaml"
    path.write_text("schema: 1\nkind: agent-fleet-nope\n", encoding="utf-8")
    _remember(context, path, "agent-fleet-nope")


@when("a tool loads the file")
def when_load(context):
    """Load the file as the kind it names."""
    try:
        envelope.load(context["path"], context["kind"])
        context["error"] = None
    except (ValueError, errors.FleetError) as error:
        context["error"] = error


@then("the load is refused")
def then_load_refused(context):
    """The load raises, and the file is not rewritten."""
    assert context["error"] is not None
    assert context["path"].read_bytes() == context["before"]


@given("the list of file kinds")
def given_kind_list(context):
    """The closed list is the index of kinds."""
    context["kinds"] = file_kinds.kinds()


@when("I ask for the schema file of each kind")
def when_schema_files(context):
    """Ask for each kind's schema path, and keep the index rows beside it."""
    context["schemas"] = [(kind, file_kinds.schema_file(kind)) for kind in context["kinds"]]
    context["index"] = file_kinds.index()


@then("each kind returns a path to a schema in the owning skill's assets folder")
def then_schema_paths(context):
    """Each path names a schema file that sits in a skill assets folder and is on disk."""
    for kind, path in context["schemas"]:
        assert path.name.endswith("-schema.yaml")
        assert "assets" in path.parts
        assert path.is_file()
        assert kind in file_kinds.kinds()


@then("the schema index lists the kind, its version, and its path")
def then_index(context):
    """Every kind appears once, with the version the tools implement and the schema path."""
    assert [row["kind"] for row in context["index"]] == list(dict.fromkeys(row["kind"] for row in context["index"]))
    assert set(context["kinds"]) == {row["kind"] for row in context["index"]}
    assert len(context["kinds"]) == len(context["index"])
    for row in context["index"]:
        assert file_kinds.version(row["kind"]) == row["version"]
        assert isinstance(row["version"], int) and not isinstance(row["version"], bool)
        assert str(row["path"]).endswith("-schema.yaml")
        assert file_kinds.schema_file(row["kind"]).as_posix().endswith(str(row["path"]))


@given("a file on disk and a change that breaks its schema")
def given_breaking_change(context, tmp_path):
    """A current rename file is on disk, and the change drops a required field."""
    path = tmp_path / "rename.yaml"
    envelope.save(path, RENAME, {"old": "alpha", "new": "beta", "started_at": SENT}, TOOL)
    _remember(context, path, RENAME)

    def _drop_new(document):
        del document["new"]

    context["change"] = _drop_new


@when("a tool writes the change")
def when_write(context):
    """Apply the change through the update that checks the schema before it writes."""
    _call(context, lambda: envelope.update(context["path"], context["kind"], context["change"], TOOL))


@then("the file on disk is unchanged")
def then_file_unchanged(context):
    """The original bytes are still the only file in the directory."""
    assert context["path"].read_bytes() == context["before"]
    assert [item.name for item in context["path"].parent.iterdir()] == [context["path"].name]


@then("the error code is validation_failed with the schema path")
def then_validation_failed(context):
    """The error names validation_failed and the schema path from the index."""
    shown = next(str(row["path"]) for row in file_kinds.index() if row["kind"] == context["kind"])
    assert context["error"].code == "validation_failed"
    assert context["error"].message == f"The change does not fit the schema {shown}."


@given("a saved-message file with two records")
def given_saved_messages(context, tmp_path):
    """Two saved-message records are on disk."""
    path = tmp_path / "saved.ndjson"
    envelope.save_records(path, SAVED, [_saved("one"), _saved("two")])
    _remember(context, path, SAVED)


@when("I read the records")
def when_records(context):
    """Load the NDJSON records."""
    context["records"] = envelope.load_records(context["path"], context["kind"])


@then("each record holds schema and kind")
def then_each_record(context):
    """Both records carry the schema version and the saved-message kind."""
    assert len(context["records"]) == 2
    for record in context["records"]:
        assert record["schema"] == 1
        assert record["kind"] == SAVED


@given("a file in a format the specifications no longer list")
def given_old_format(context, tmp_path):
    """A file with no schema and no kind is the format the specifications no longer list."""
    path = tmp_path / "legacy.yaml"
    path.write_text("title: legacy\n", encoding="utf-8")
    _remember(context, path, DECISION)


@when("a tool reads the file")
def when_tool_reads(context):
    """Read the file as its expected kind."""
    _read(context)


@then("the tool exits 11")
def then_exits_11(context):
    """The exit status is 11."""
    assert context["result"] == 11


@then("the remedy names agent-fleet-migrate")
def then_migrate(context):
    """The remedy names the migrate skill and passes the file name."""
    remedy = context["error"].remedies[0]
    assert remedy["label"] == "Convert the file with agent-fleet-migrate."
    assert remedy["command"] == ["agent-fleet-migrate", context["path"].name]


@given("a file whose schema is a version the tool does not implement")
def given_unimplemented(context, tmp_path):
    """The file's schema number is higher than the version the tools implement."""
    path = tmp_path / "message.yaml"
    path.write_text(_message().replace("schema: 1\n", "schema: 2\n", 1), encoding="utf-8")
    _remember(context, path, MESSAGE)


@then('the read is refused with the error "unsupported_file"')
def then_unsupported_read(context):
    """The read raises unsupported_file."""
    assert context["error"].code == "unsupported_file"


@given("three files of which two are in an old format")
def given_three_files(context, tmp_path):
    """One current message and two old files."""
    current = tmp_path / "message.yaml"
    envelope.save(current, MESSAGE, {"from": "captain@demo", "sent": SENT})
    first = tmp_path / "legacy.yaml"
    first.write_text("title: legacy\n", encoding="utf-8")
    second = tmp_path / "decisions.yaml"
    second.write_text(f"schema: 0\nkind: {DECISION}\n", encoding="utf-8")
    context["files"] = [(current, MESSAGE), (first, TODO), (second, DECISION)]
    context["befores"] = [(path, path.read_bytes()) for path, _kind in context["files"]]
    context["directory"] = tmp_path


@when("a tool reads all three")
def when_read_all(context):
    """Read every file and collect the refusals."""
    context["report"] = envelope.read_files(context["files"])
    context["result"] = context["report"]["code"]
    for path, before in context["befores"]:
        assert path.read_bytes() == before


@then("the report names what it read")
def then_report_names(context):
    """The report names each file, including the current one, and both old-format refusals."""
    assert context["report"]["read"] == [path.name for path, _kind in context["files"]]
    assert [item["code"] for item in context["report"]["errors"]] == ["old_format", "old_format"]
    names = sorted(item.name for item in context["directory"].iterdir())
    assert names == sorted(path.name for path, _kind in context["files"])


@given("a task file whose header lacks the schema and kind")
def given_task_without_header(context, tmp_path):
    """A task file has neither schema nor kind."""
    path = tmp_path / "todos.yaml"
    path.write_text("title: demo\n", encoding="utf-8")
    _remember(context, path, TODO)


@when("I run any command that reads it")
def when_any_read(context):
    """Run a command that reads the file."""
    _read(context)


@then("the error code is old_format and the subject is the path")
def then_old_subject(context):
    """The error is old_format and its subject is the file path."""
    assert context["error"].code == "old_format"
    assert context["error"].subject == str(context["path"])


@then("the file is unchanged, with no lock and no copy")
def then_no_lock(context):
    """The directory still holds only the original file."""
    assert context["path"].read_bytes() == context["before"]
    assert [item.name for item in context["path"].parent.iterdir()] == [context["path"].name]


@given("a decision log whose schema number is lower than the supported one")
def given_lower_schema(context, tmp_path):
    """The decision log's schema number is lower than the implemented version."""
    path = tmp_path / "decisions.yaml"
    path.write_text(f"schema: 0\nkind: {DECISION}\n", encoding="utf-8")
    _remember(context, path, DECISION)


@then("the exit code is 11 and the error code is old_format")
def then_lower_is_old(context):
    """The exit status is 11 and the error code is old_format."""
    assert context["result"] == 11
    assert context["error"].code == "old_format"


@given("a decision log whose schema number is higher than the supported one")
def given_higher_schema(context, tmp_path):
    """The decision log's schema number is higher than the implemented version."""
    path = tmp_path / "decisions.yaml"
    path.write_text(f"schema: 2\nkind: {DECISION}\n", encoding="utf-8")
    _remember(context, path, DECISION)


@then("the error code is unsupported_file and is permanent")
def then_unsupported_permanent(context):
    """unsupported_file is not retryable."""
    assert context["error"].code == "unsupported_file"
    assert context["error"].retryable is False


@then("the error names the supported schema and the file's kind")
def then_names_schema_and_kind(context):
    """The message names the implemented schema version and the kind stored in the file."""
    supported = file_kinds.version(context["kind"])
    message = f"The supported schema is {supported} and the file kind is {context['kind']}."
    assert context["error"].message == message


@given("a task file that carries the kind of a decision log")
def given_wrong_kind(context, tmp_path):
    """The file is a decision log, and the command expects a task file."""
    path = tmp_path / "todos.yaml"
    path.write_text(f"schema: 1\nkind: {DECISION}\ntitle: demo\n", encoding="utf-8")
    _remember(context, path, TODO)


@when("I run a task command that reads it")
def when_task_reads(context):
    """Run the task command that reads the file."""
    _read(context)


@then("the error code is unsupported_file")
def then_unsupported_code(context):
    """The error code is unsupported_file."""
    assert context["error"].code == "unsupported_file"


@given("a file with a current header and a record missing a required field")
def given_gap(context, tmp_path):
    """The header is current and a required field is absent."""
    path = tmp_path / "rename.yaml"
    path.write_text(f"schema: 1\nkind: {RENAME}\nold: alpha\n", encoding="utf-8")
    _remember(context, path, RENAME)


@when("I run a mutating command on it")
def when_mutate(context):
    """Run an update. The schema check refuses it before any write."""
    def _touch(document):
        document["note"] = "x"

    _call(context, lambda: envelope.update(context["path"], context["kind"], _touch, TOOL))


@then("the error is a schema failure and not old_format")
def then_damage(context):
    """A current header with a missing field is damage, not an old format."""
    assert context["error"].code == "file_invalid"
    assert "schema" in context["error"].message


@given("a running monitor and an old-format file in its file set")
def given_monitor(context, tmp_path):
    """The file set holds one old file and one current file. The old file is not policy or state."""
    current = tmp_path / "message.yaml"
    envelope.save(current, MESSAGE, {"from": "captain@demo", "sent": SENT})
    old = tmp_path / "decisions.yaml"
    old.write_text(f"schema: 0\nkind: {DECISION}\n", encoding="utf-8")
    context["files"] = [(old, DECISION), (current, MESSAGE)]
    context["old"] = old


@when("the monitor reads the file set")
def when_monitor_reads(context):
    """The monitor reads every file in the set."""
    context["report"] = envelope.read_files(context["files"], monitor=True)


@then("the monitor reports the degraded condition old_format_file")
def then_degraded(context):
    """The old file is reported as old_format_file."""
    found = [item for item in context["report"]["conditions"] if item["code"] == "old_format_file"]
    assert [item["subject"] for item in found] == [str(context["old"])]


@then("the monitor keeps running")
def then_keeps_running(context):
    """The run exits 0 and the report names every file it read."""
    assert not context["report"]["code"]
    assert context["report"]["read"] == [path.name for path, _kind in context["files"]]


@given("a fleet config with a current header and agent entries none of which has a role key")
def given_config_without_roles(context, tmp_path):
    """The header is current, and every agent entry lacks a role key."""
    path = tmp_path / "config.yaml"
    path.write_text(
        f"schema: 1\nkind: {CONFIG}\nagents:\n  alpha:\n    model: demo\n  worker:\n    model: demo\n",
        encoding="utf-8")
    _remember(context, path, CONFIG)


@when("I run a tool that reads the config")
def when_read_config(context):
    """Read the fleet config."""
    _read(context)


@then("the error code is old_format")
def then_old_code(context):
    """The error code is old_format."""
    assert context["error"].code == "old_format"
