"""Steps for the profile and fixture scenarios (R-SEND-004).

Each profile in the shipped table is pinned by a screen captured from the real agent. A profile that names no
signal a draft cannot fake keeps the pasted-rule gap, and the skill text in herdr/references/safe-send.md says so.
"""

import importlib
import re
import sys
from pathlib import Path

from pytest_bdd import given, then, when

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SAFE_SEND = ROOT / "herdr" / "references" / "safe-send.md"
PASTED_RULE = re.compile(r"rule pasted\b.*within 5 columns of the pane width still passes\b.*top rule")


def _profiles():
    """The profiles module, loaded from the skill's scripts folder."""
    scripts = str(ROOT / "herdr" / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    return importlib.import_module("herdr_lib.profiles")


ANSI = re.compile(r"\x1b\[[0-9;:]*m")
# Which captures show which state, by file name. A capture in neither set shows some other state.
EMPTY_CAPTURES = {
    "agy": ("agy_idle.txt",),
    "claude": ("claude_empty.ansi", "claude_live_empty.ansi"),
    "codex": ("codex_57cols_idle.txt",),
    "cursor": ("cursor_steady_57cols.txt",),
    "grok": ("grok_idle.txt", "grok_named_idle.txt", "grok_launch_ready.txt", "grok_welcome.txt"),
    "pi": ("pi_idle.txt", "pi_live_idle.txt"),
    "xorc": ("xorc_idle.txt", "xorc_welcome.txt", "xorc_narrow_idle.txt", "xorc_working.txt", "xorc_after_bang.txt",
             "xorc_bang_done.txt"),
}
TYPED_CAPTURES = {
    "claude": ("claude_typed.ansi", "claude_live_typed.ansi", "claude_typed_after_suggestion.ansi"),
    "grok": ("grok_typed.txt", "grok_named_typed.txt", "grok_narrow_typed.txt"),
    "pi": ("pi_live_typed.txt",),
    "xorc": ("xorc_typed.txt", "xorc_narrow_typed.txt", "xorc_multiline.txt", "xorc_dialog_resume.txt",
             "xorc_typed_bang.txt", "xorc_typed_bangbang.txt"),
}
UNSAFE_CAPTURES = {"grok": ("grok_queued.txt",), "xorc": ("xorc_queued.txt", "xorc_queued_two.txt", "xorc_dialog.txt")}


def screen_lines(name):
    """The lines of a capture, without styling."""
    return ANSI.sub("", (FIXTURES / name).read_text(encoding="utf-8")).splitlines()


def input_rows(profile, name):
    """The rows a capture holds for the input: the lines in the last box, or the lines the prompt pattern matches."""
    lines = screen_lines(name)
    shape = profile.screen.frame
    if shape is None:
        return [line for line in lines if profile.screen.prompt.match(line)]
    rules = [index for index, line in enumerate(lines) if shape.pattern.match(line)]
    return lines[rules[-2] + 1:rules[-1]] if len(rules) >= 2 else []


def reads_empty(profile, name):
    """Whether the capture's input is exactly one row that an idle shape matches."""
    rows = input_rows(profile, name)
    return len(rows) == 1 and any(shape.match(rows[0]) for shape in profile.screen.idle)


def reads_unsafe(profile, name):
    """Whether the capture shows an unsafe sign (whole screen) or a dialog sign (last rows), as the engine reads it."""
    lines = screen_lines(name)
    module = _profiles()
    return module.unsafe_shown(profile.screen, lines) or module.dialog_shown(profile.screen, lines)


def _pins(kind, profile, fixtures):
    """The captures pin `kind` when empty ones read empty, typed ones do not, and unsafe shapes match only theirs."""
    present = {path.name for path in fixtures}
    empty, typed = EMPTY_CAPTURES.get(kind, ()), TYPED_CAPTURES.get(kind, ())
    if not empty or not present.issuperset(empty + typed):
        return False
    unsafe = {name for name in present if name.startswith(f"{kind}_") and reads_unsafe(profile, name)}
    return (
        all(reads_empty(profile, name) for name in empty)
        and not any(reads_empty(profile, name) for name in typed)
        and unsafe == set(UNSAFE_CAPTURES.get(kind, ())))


@given("the table of kind profiles", target_fixture="profiles")
def given_profiles():
    """The shipped kind profiles."""
    return _profiles().load_profiles()


@when("I list the captured fixtures", target_fixture="fixtures")
def when_fixtures():
    """The captured screen files."""
    assert FIXTURES.is_dir()
    return sorted(path for path in FIXTURES.iterdir() if path.is_file())


@then("each profile has a fixture captured from the real agent")
def then_each_profile_is_pinned(profiles, fixtures):
    """Each kind's empty captures read empty, its typed ones do not, and its unsafe state shows only where captured."""
    assert profiles
    missing = [kind for kind, profile in profiles.items() if not _pins(kind, profile, fixtures)]
    assert not missing


@given("a profile that names no signal a draft cannot fake", target_fixture="profile")
def given_no_signal():
    """A shipped profile that leaves the pasted-rule gap in place."""
    found = [item for item in _profiles().load_profiles().values() if not item.names_signal()]
    assert found
    return found[0]


@when("I read the skill documentation", target_fixture="documentation")
def when_documentation():
    """The safe-send reference, which is the skill text that states the gap."""
    return SAFE_SEND.read_text(encoding="utf-8")


@then("the documentation says a rule pasted within 5 columns of the pane width still passes as the top rule")
def then_pasted_rule_gap(profile, documentation):
    """The profile names no signal, and the reference states the width-check gap."""
    assert not profile.names_signal()
    assert PASTED_RULE.search(documentation)
