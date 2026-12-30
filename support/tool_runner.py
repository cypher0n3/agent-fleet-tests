"""Run a tool's `main` in process with an environment and return what it printed.

Satisfies the offline-tests rule of the library specification (Repository and Loading).
"""

from __future__ import annotations

import contextlib
import io
import os
from collections.abc import Callable, Iterator, Mapping
from typing import Any


class Run:
    """What one run printed, its exit status, and the document parsed from standard output."""

    def __init__(self, status: int, out: str, err: str, load: Callable[[str], Any]) -> None:
        """Keep the status and both streams; `load` parses the output when `doc` is read.

        pre: callable(load)
        post: self.status == status and self.out == out and self.err == err
        """
        self.status, self.out, self.err, self._load = status, out, err, load

    @property
    def doc(self) -> Any:
        """The YAML document on standard output.

        pre: isinstance(self.out, str)
        post: __return__ == self._load(self.out)
        """
        return self._load(self.out)


@contextlib.contextmanager
def _environment(environ: Mapping[str, str]) -> Iterator[None]:
    """Put `environ` in the process environment for the block, then restore what was there."""
    saved = {key: os.environ.get(key) for key in environ}
    os.environ.update(environ)
    try:
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _exit_status(code: object) -> int:
    """Return the exit status a `SystemExit` code means: none is 0, a number is itself, anything else is 1."""
    if code is None:
        return 0
    return code if isinstance(code, int) else 1


def run_tool(main: Callable[[list[str]], int | None], argv: list[str], environ: Mapping[str, str],
             load: Callable[[str], Any]) -> Run:
    """Run `main(argv)` with `environ` set, capture both streams, and return the status, streams, and document.

    `load` is the YAML loader the caller's skill ships, so this support stays standard library only.

    pre: all(isinstance(item, str) for item in argv)
    post: isinstance(__return__.status, int)
    """
    out, err = io.StringIO(), io.StringIO()
    with _environment(environ), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            status = _exit_status(main(argv))
        except SystemExit as stop:
            status = _exit_status(stop.code)
    return Run(status, out.getvalue(), err.getvalue(), load)
