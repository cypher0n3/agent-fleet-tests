"""A scripted `herdr` command line for offline tests.

It runs in process: tools take a runner, and a test hands them `FakeHerdr.run`.
Later herdr units extend it with `agent get`, a queue of screens for each pane, and a `FakeClock`.

Satisfies the offline-tests rule of the library specification (Repository and Loading): tests run a fake of the
herdr command line, never a server.
"""

from __future__ import annotations

import json
import subprocess


def row(pane: str = "w1:p2", name: str = "worker", kind: str = "claude", status: str = "idle", seq: int = 1,
        **extra: object) -> dict:
    """Return one `agent list` row.

    pre: ":" in pane
    post: __return__["workspace_id"] == pane.split(":")[0]
    """
    return {"pane_id": pane, "name": name, "agent": kind, "agent_status": status, "interactive_ready": True,
            "state_change_seq": seq, "workspace_id": pane.split(":")[0], **extra}


class FakeHerdr:
    """The herdr command line answering from scripted agents, workspaces, and replies; it records every call."""

    def __init__(self, agents: list[dict] | None = None, workspaces: list[dict] | None = None) -> None:
        """Start with the rows `agent list` and `workspace list` answer.

        pre: agents is None or all("pane_id" in item for item in agents)
        post: self.calls == []
        """
        self.agents = list(agents or [])
        self.workspaces = list(workspaces or [])
        self.calls: list[list[str]] = []
        self.replies: dict[tuple[str, ...], tuple[int, str, str]] = {}

    def script(self, prefix: list[str], out: str = "", status: int = 0, err: str = "") -> None:
        """Answer every command that starts with `prefix` with this reply; a longer prefix wins.

        pre: len(prefix) > 0
        post: tuple(prefix) in self.replies
        """
        self.replies[tuple(prefix)] = (status, out, err)

    def run(self, argv: list[str]) -> subprocess.CompletedProcess:
        """Answer one command line and record it; a command nobody scripted exits 2.

        pre: len(argv) > 0
        post: self.calls[-1] == argv
        """
        self.calls.append(list(argv))
        scripted = [prefix for prefix in self.replies if tuple(argv[:len(prefix)]) == prefix]
        if scripted:
            status, out, err = self.replies[max(scripted, key=len)]
        elif argv[:2] == ["agent", "list"]:
            status, out, err = 0, json.dumps({"result": {"agents": self.agents}}), ""
        elif argv[:2] == ["workspace", "list"]:
            status, out, err = 0, json.dumps({"result": {"workspaces": self.workspaces}}), ""
        else:
            status, out, err = 2, "", f"fake herdr: no reply scripted for: {' '.join(argv)}\n"
        return subprocess.CompletedProcess(["herdr", *argv], status, out, err)
