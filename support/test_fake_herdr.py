"""The scripted herdr command line answers from its rows and replies, offline."""

import json

from tests.support.fake_herdr import FakeHerdr, row


def test_agent_list_returns_scripted_rows():
    """`agent list` answers the scripted rows in herdr's JSON envelope and records the call."""
    rows = [row("w1:p2", "worker"), row("w1:p3", "helper", status="working")]
    herdr = FakeHerdr(agents=rows)
    done = herdr.run(["agent", "list"])
    assert done.returncode in (0,)
    assert json.loads(done.stdout) == {"result": {"agents": rows}}
    assert herdr.calls == [["agent", "list"]]


def test_workspace_list_returns_scripted_workspaces():
    """`workspace list` answers the scripted workspaces."""
    herdr = FakeHerdr(workspaces=[{"workspace_id": "w1", "label": "Demo"}])
    done = herdr.run(["workspace", "list"])
    assert json.loads(done.stdout)["result"]["workspaces"][0]["label"] == "Demo"


def test_scripted_reply_wins_by_longest_prefix():
    """A reply scripted for a longer command prefix beats a shorter one and the built-in answer."""
    herdr = FakeHerdr(agents=[row()])
    herdr.script(["agent"], out="short")
    herdr.script(["agent", "list"], out="long", status=3, err="boom")
    done = herdr.run(["agent", "list"])
    assert (done.returncode, done.stdout, done.stderr) == (3, "long", "boom")
    assert herdr.run(["agent", "read", "w1:p2"]).stdout == "short"


def test_unscripted_command_fails_loudly():
    """A command nobody scripted exits 2 with a message, so a test never passes on a silent default."""
    done = FakeHerdr().run(["pane", "send", "w1:p2", "hi"])
    assert done.returncode == 2
    assert "pane send" in done.stderr


def test_row_defaults_and_overrides():
    """`row` builds one `agent list` row; the workspace id comes from the pane id."""
    built = row("w7:p1", "x", kind="codex", status="idle", seq=4, extra=1)
    assert built["workspace_id"] == "w7"
    assert built["agent"] == "codex"
    assert built["state_change_seq"] == 4
    assert built["extra"] == 1
