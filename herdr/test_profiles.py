"""Kind profiles and the captured screens that pin them (R-SEND-004).

The scenarios of features/herdr/checks_tiers_steering.feature tagged R-SEND-004 run through steps/h01.py.
"""

import importlib
import json
import re
import sys
from pathlib import Path

import pytest
from pytest_bdd import scenario

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "herdr" / "scripts"))
profiles = importlib.import_module("herdr_lib.profiles")

FEATURE = "herdr/checks_tiers_steering.feature"
pytest_plugins = ["tests.herdr.steps.h01"]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
CAPTURES = {
    "agy_idle.txt", "agy_quit.txt", "claude_empty.ansi", "claude_live_empty.ansi",
    "claude_live_suggestion.ansi", "claude_live_typed.ansi", "claude_suggestion.ansi", "claude_typed.ansi",
    "claude_typed_after_suggestion.ansi", "codex-goal-achieved.txt", "codex-goal-working.txt",
    "codex_57cols_idle.txt", "codex_57cols_working.txt", "codex_quit.txt", "codex_trust_dialog.txt",
    "cursor_followups_queued_113cols.txt", "cursor_followups_steering_113cols.txt", "cursor_reflow_a.txt",
    "cursor_reflow_b.txt", "cursor_steady_57cols.txt", "cursor_trust_dialog.txt",
    "cursor_working_no_task_row_56cols.txt", "cursor_working_task_row_113cols.txt",
    "cursor_working_task_row_56cols.txt", "grok_dialog.txt", "grok_effort_high_draft.txt",
    "grok_effort_high_empty.txt", "grok_idle.txt", "grok_launch_ready.txt", "grok_mode_plan_draft.txt",
    "grok_mode_plan_empty.txt", "grok_multiline.txt", "grok_named_done.txt", "grok_named_idle.txt",
    "grok_named_typed.txt", "grok_named_working.txt", "grok_narrow_typed.txt", "grok_narrow_welcome.txt",
    "grok_narrow_working.txt", "grok_queued.txt", "grok_resume_ready.txt", "grok_typed.txt", "grok_welcome.txt",
    "grok_working.txt", "pi_idle.txt", "pi_live_idle.txt", "pi_live_typed.txt", "pi_retrying.txt", "pi_working.txt",
    "xorc_dialog.txt", "xorc_dialog_resume.txt", "xorc_idle.txt", "xorc_multiline.txt", "xorc_narrow_idle.txt",
    "xorc_narrow_typed.txt", "xorc_queued.txt", "xorc_queued_two.txt", "xorc_typed.txt", "xorc_welcome.txt",
    "xorc_working.txt", "xorc_typed_bang.txt", "xorc_typed_bangbang.txt", "xorc_after_bang.txt",
    "xorc_bang_done.txt",
}
STEER = {
    "claude": "none_verified", "codex": "enter", "cursor": "enter_then_enter", "agy": "none_verified",
    "pi": "enter", "grok": "none_verified", "xorc": "none_verified",
}


def _frame(**changes):
    shape = {"rule_chars": "-", "left": "-", "right": "-", "min_run": 1, "indent": 0}
    shape.update(changes)
    return shape


BASE = {"steer": "enter", "idle": ["^$"], "frame": _frame()}


def _written(tmp_path, data):
    path = tmp_path / "profiles.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _load_one(tmp_path, raw, name="demo"):
    return profiles.load_profiles(_written(tmp_path, {name: raw}))[name]


@scenario(FEATURE, "Every profile is pinned by a captured fixture")
def test_every_profile_is_pinned_by_a_captured_fixture():
    """Each kind profile has a fixture captured from the real agent."""


@scenario(FEATURE, "The pasted-rule gap is documented")
def test_the_pasted_rule_gap_is_documented():
    """A profile with no pasted-rule signal keeps the gap the skill documentation states."""


def test_the_captured_fixtures_are_the_real_agent_screens():
    """The fixture directory is the captured set, and every file belongs to one shipped profile."""
    files = {path.name for path in FIXTURES.iterdir() if path.is_file()}
    assert files == CAPTURES
    loaded = profiles.load_profiles()
    for name in files:
        owners = [kind for kind in loaded if name.startswith(f"{kind}_") or name.startswith(f"{kind}-")]
        assert len(owners) == 1


def test_the_shipped_profiles_keep_the_observed_shapes():
    """The table holds the seven captured kinds, each with its steer method and its frame or prompt."""
    loaded = profiles.load_profiles()
    assert set(loaded) == set(STEER)
    assert profiles.profile_for("missing", None) is None
    for name, steer in STEER.items():
        profile = loaded[name]
        assert profile.name == name and profile.steer == steer and not profile.names_signal()
    assert loaded["claude"].faint_is_suggestion and loaded["claude"].multi_line
    assert loaded["claude"].screen.frame is not None and loaded["codex"].screen.frame is None
    assert loaded["codex"].screen.prompt.match("› ")
    assert loaded["cursor"].screen.reflow_tail == "ctrl+c to stop"
    assert loaded["grok"].screen.frame.indent == 4
    assert loaded["grok"].screen.unsafe_submit[0].match("▾ Queued 2")
    assert loaded["claude"].screen.idle[0].match("❯")
    assert len(loaded["pi"].screen.idle) == 2


def test_a_kind_with_no_profile_uses_the_box_drawing_fallback():
    """The fallback starts at column one, ends on a box-drawing rule, and needs a run of 20."""
    shape = profiles.FALLBACK_FRAME
    assert (shape.rule_chars, shape.left, shape.right, shape.min_run, shape.indent) == ("─━", "─━", "─━", 20, 0)
    rule = shape.pattern
    assert rule.match("─" * 30)
    assert rule.match("─" * 25 + " Label ─")
    assert rule.match("━" * 30)
    assert not rule.match("─" * 19)
    assert not rule.match("not a rule " + "─" * 30)
    assert not rule.match("─" * 30 + " trailing text")


def test_a_grok_rule_needs_corners_an_indent_and_a_run():
    """Grok's observed frame allows four spaces of indent and refuses a short or unindented rule."""
    rule = profiles.load_profiles()["grok"].screen.frame.pattern
    assert rule.match("  ╭" + "─" * 40 + "╮")
    assert rule.match("    ╰" + "─" * 30 + " Grok (high) ─╯")
    assert not rule.match("     ╭" + "─" * 40 + "╮")
    assert not rule.match("  ╭── Name ─╮")
    assert not rule.match("  ❯ ╭" + "─" * 40 + "╮")


def test_a_profile_keeps_a_signal_a_footer_and_a_prompt(tmp_path):
    """A prompt profile may name a signal, a footer, and the text a draft cannot fake."""
    raw = {
        "steer": "enter_then_enter", "multi_line": False, "faint_is_suggestion": False,
        "prompt_regex": r"^\s*›", "footer": {"model": "m", "wrap": "w", "status": "s", "shortcuts": "k"},
        "idle": [r"^\s*$"], "unsafe_submit": [], "reflow_tail": "ctrl+c to stop", "signal": "cursor_row",
    }
    profile = _load_one(tmp_path, raw)
    assert profile.names_signal() and profile.signal == "cursor_row"
    assert profile.screen.frame is None and profile.screen.prompt.match(" ›")
    assert set(profile.screen.footer) == {"model", "wrap", "status", "shortcuts"}
    assert profile.screen.reflow_tail == "ctrl+c to stop" and profile.screen.unsafe_submit == ()
    assert not profile.multi_line and not profile.faint_is_suggestion


def test_an_explicit_null_signal_names_nothing(tmp_path):
    """A null signal is the same as leaving the signal out."""
    profile = _load_one(tmp_path, {**BASE, "signal": None, "reflow_tail": None, "unsafe_submit": ["queued"]})
    assert profile.signal is None and not profile.names_signal()
    assert profile.screen.reflow_tail is None and profile.screen.unsafe_submit[0].match("queued")


def test_profile_for_prefers_the_named_override_then_the_kind():
    """The caller's kind wins over the detected kind, and an unknown kind has no profile."""
    assert profiles.profile_for("claude", None).name == "claude"
    assert profiles.profile_for("claude", "pi").name == "pi"
    assert profiles.profile_for(None, "pi").name == "pi"
    assert profiles.profile_for("claude", "").name == "claude"
    assert profiles.profile_for("missing", None) is None


@pytest.mark.parametrize("kind, override", [(None, None), ("", None), (None, ""), ("", "")])
def test_profile_for_without_a_name_returns_none(kind, override):
    """An empty kind and an empty override name no profile."""
    assert profiles.profile_for(kind, override) is None


@pytest.mark.parametrize("kind, override", [(1, None), ("claude", 1), (None, 1)])
def test_profile_for_refuses_a_non_text_name(kind, override):
    """A kind or an override that is not text is a usage error."""
    with pytest.raises(ValueError):
        profiles.profile_for(kind, override)


@pytest.mark.parametrize("body", ["[]", "null", "{}"])
def test_a_profiles_file_that_is_not_a_mapping_of_kinds_is_refused(tmp_path, body):
    """The file holds a non-empty mapping of kind names."""
    path = tmp_path / "profiles.json"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(ValueError, match="mapping of kind names"):
        profiles.load_profiles(path)


def test_profiles_are_read_only_from_a_json_file(tmp_path):
    """A path that is not a json file is refused before it is parsed."""
    text = tmp_path / "profiles.txt"
    text.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="json file"):
        profiles.load_profiles(text)
    with pytest.raises(ValueError, match="json file"):
        profiles.load_profiles(tmp_path / "missing.json")
    with pytest.raises(ValueError, match="json file"):
        profiles.load_profiles("profiles.json")


def test_a_profiles_file_that_is_not_utf8_is_refused(tmp_path):
    """Profile text is UTF-8."""
    path = tmp_path / "profiles.json"
    path.write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        profiles.load_profiles(path)


def test_a_profiles_file_that_is_not_json_is_refused(tmp_path):
    """A json file that does not parse is refused."""
    path = _written(tmp_path, {})
    path.write_text("{", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        profiles.load_profiles(path)


def test_a_profile_without_a_name_or_a_mapping_is_refused(tmp_path):
    """An empty kind name, or a value that is not a mapping, is refused."""
    with pytest.raises(ValueError, match="a profile needs a name"):
        profiles.load_profiles(_written(tmp_path, {"": BASE}))
    with pytest.raises(ValueError, match="a profile needs a name"):
        profiles.load_profiles(_written(tmp_path, {"demo": []}))


@pytest.mark.parametrize("raw", [
    {**BASE, "steer": "bogus"},
    {"steer": "enter", "frame": _frame()},
    {**BASE, "idle": []},
    {**BASE, "idle": "nope"},
    {**BASE, "idle": [1]},
    {**BASE, "idle": ["("]},
    {**BASE, "prompt_regex": "^$"},
    {"steer": "enter", "idle": ["^$"]},
    {**BASE, "frame": "nope"},
    {**BASE, "frame": {"left": "-", "right": "-", "min_run": 1, "indent": 0}},
    {**BASE, "frame": _frame(rule_chars="")},
    {**BASE, "frame": _frame(left="")},
    {**BASE, "frame": _frame(right=1)},
    {**BASE, "frame": _frame(min_run=0)},
    {**BASE, "frame": _frame(min_run=True)},
    {**BASE, "frame": _frame(min_run="1")},
    {**BASE, "frame": _frame(indent=-1)},
    {**BASE, "footer": "nope"},
    {**BASE, "footer": {"model": "m"}},
    {**BASE, "footer": {"model": "m", "wrap": "w", "extra": "e"}},
    {**BASE, "footer": {"model": 1, "wrap": "w"}},
    {**BASE, "footer": {"model": "(", "wrap": "w"}},
    {**BASE, "multi_line": "yes"},
    {**BASE, "faint_is_suggestion": 1},
    {**BASE, "signal": ""},
    {**BASE, "signal": 1},
    {**BASE, "reflow_tail": ""},
    {**BASE, "unsafe_submit": "queued"},
    {**BASE, "unsafe_submit": [1]},
    {**BASE, "unsafe_submit": ["("]},
    {**BASE, "dialog": "waiting"},
    {**BASE, "dialog": [1]},
    {**BASE, "dialog": ["("]},
])
def test_a_broken_profile_is_refused_with_its_name(tmp_path, raw):
    """Each defect names the profile."""
    with pytest.raises(ValueError, match="demo"):
        _load_one(tmp_path, raw)


def test_pi_reads_its_status_line_as_chrome_and_a_typed_box_as_not_empty():
    """Pi's status line, with or without token arrows, matches an idle shape; a typed box row matches none."""
    shapes = profiles.load_profiles()["pi"].screen.idle
    for name in ("pi_idle.txt", "pi_live_idle.txt", "pi_working.txt", "pi_retrying.txt"):
        assert any(shapes[1].match(line) for line in (FIXTURES / name).read_text(encoding="utf-8").splitlines()), name
    assert not any(shape.match(" draft in progress") for shape in shapes)


def _observed_lines(kind):
    """The styling-free lines of every capture of `kind`, except the styled suggestion captures."""
    names = sorted(path for path in FIXTURES.glob(f"{kind}[_-]*") if "suggestion.ansi" not in path.name.replace(
        "typed_after_suggestion", ""))
    assert names
    strip = re.compile(r"\x1b\[[0-9;:]*m")
    return [line for path in names for line in strip.sub("", path.read_text(encoding="utf-8")).splitlines()]


def _shapes(profile):
    """Every frame, prompt, idle, unsafe, and footer shape, and the reflow tail, of `profile`, labelled."""
    screen = profile.screen
    found = [(f"idle {shape.pattern}", shape) for shape in screen.idle]
    found += [(f"unsafe {shape.pattern}", shape) for shape in screen.unsafe_submit]
    found += [(f"dialog {shape.pattern}", shape) for shape in screen.dialog]
    if screen.frame is not None:
        found.append(("frame", screen.frame.pattern))
    if screen.prompt is not None:
        found.append((f"prompt {screen.prompt.pattern}", screen.prompt))
    found += [(f"footer {piece} {shape.pattern}", shape) for piece, shape in screen.footer.items()]
    if screen.reflow_tail is not None:
        found.append((f"reflow_tail {screen.reflow_tail}", re.compile(f".*{re.escape(screen.reflow_tail)}")))
    return found


@pytest.mark.parametrize("kind", sorted(STEER))
def test_every_shape_of_a_profile_matches_a_line_in_its_captures(kind):
    """A shape no capture shows is unobserved, and the profile does not keep it."""
    lines = _observed_lines(kind)
    unseen = [label for label, shape in _shapes(profiles.load_profiles()[kind])
              if not any(shape.match(line) for line in lines)]
    assert not unseen


def _xorc_lines(name):
    return (FIXTURES / name).read_text(encoding="utf-8").splitlines()


def _xorc_box(lines):
    """The rows between the last two frame rules of `lines`, or none when fewer than two rules show."""
    rule = profiles.load_profiles()["xorc"].screen.frame.pattern
    rules = [index for index, line in enumerate(lines) if rule.match(line)]
    return lines[rules[-2] + 1:rules[-1]] if len(rules) >= 2 else []


def _xorc_refused(lines):
    """Whether a shape refuses: unsafe shapes match the whole screen, dialog shapes only the last rows."""
    screen = profiles.load_profiles()["xorc"].screen
    return profiles.unsafe_shown(screen, lines) or profiles.dialog_shown(screen, lines)


def _xorc_reads_empty(lines):
    shapes = profiles.load_profiles()["xorc"].screen.idle
    box = _xorc_box(lines)
    return len(box) == 1 and any(shape.match(box[0]) for shape in shapes)


@pytest.mark.parametrize("name", [
    "xorc_idle.txt", "xorc_welcome.txt", "xorc_narrow_idle.txt", "xorc_working.txt",
    "xorc_after_bang.txt", "xorc_bang_done.txt"])
def test_an_xorc_screen_with_a_bare_prompt_row_reads_empty(name):
    """Ready, welcome, narrow, working, and queued screens show a box of one row that is only the prompt."""
    assert _xorc_reads_empty(_xorc_lines(name))


@pytest.mark.parametrize("name", [
    "xorc_typed.txt", "xorc_narrow_typed.txt", "xorc_multiline.txt", "xorc_dialog_resume.txt", "xorc_dialog.txt",
    "xorc_typed_bang.txt", "xorc_typed_bangbang.txt"])
def test_an_xorc_screen_with_typed_text_or_a_dialog_does_not_read_empty(name):
    """Typed text, every row of a multi-line entry, and a dialog with no input box are never empty."""
    assert not _xorc_reads_empty(_xorc_lines(name))


@pytest.mark.parametrize("name", ["xorc_queued.txt", "xorc_queued_two.txt"])
def test_an_xorc_screen_with_queued_follow_ups_is_unsafe_though_its_box_is_empty(name):
    """Queued adjustments refuse as unsafe_submit on every tier, with the prompt row still empty."""
    lines = _xorc_lines(name)
    screen = profiles.load_profiles()["xorc"].screen
    assert _xorc_reads_empty(lines)
    assert profiles.unsafe_shown(screen, lines) and not profiles.dialog_shown(screen, lines)
    for name_ in ("xorc_idle.txt", "xorc_working.txt", "xorc_typed.txt", "xorc_after_bang.txt", "xorc_bang_done.txt"):
        assert not _xorc_refused(_xorc_lines(name_))


def test_an_xorc_multi_line_entry_fills_the_box_with_prompt_rows():
    """Every row of a multi-line entry starts with the prompt, and the box holds more than one row."""
    box = _xorc_box(_xorc_lines("xorc_multiline.txt"))
    assert len(box) == 2 and all(row.startswith("> ") for row in box)


@pytest.mark.parametrize("row", ["!", "! ls", "!ls", "!! attach", "> !ls", ">!", "> x"])
def test_any_content_after_the_xorc_prompt_makes_the_box_not_empty(row):
    """Shell-mode text starting with `!` is typed text; no capture shows it, so the rule is any content."""
    lines = _xorc_lines("xorc_idle.txt")
    box = _xorc_box(lines)
    assert len(box) == 1
    lines[lines.index(box[0])] = row
    assert not _xorc_reads_empty(lines)


def test_the_xorc_dialog_prompt_row_is_not_the_input_box():
    """The dialog's `> [y]` row sits in a corner-drawn box, so it is no input box and no frame rule."""
    profile = profiles.load_profiles()["xorc"]
    lines = _xorc_lines("xorc_dialog.txt")
    assert any("> [y]" in line for line in lines)
    assert not any(profile.screen.frame.pattern.match(line) for line in lines)
    assert _xorc_box(lines) == []
    assert _xorc_refused(lines)
    assert not any(shape.match(line) for line in lines for shape in profile.screen.idle)


def test_a_dialog_above_the_xorc_input_box_does_not_hide_an_empty_box():
    """The box comes from the last two rules, so a dialog anywhere above them changes nothing."""
    dialog = [line for line in _xorc_lines("xorc_dialog.txt") if line.startswith(("┌", "│", "└"))]
    assert dialog
    assert _xorc_reads_empty(dialog + _xorc_lines("xorc_idle.txt"))
    assert not _xorc_reads_empty(dialog + _xorc_lines("xorc_typed.txt"))


def test_xorc_readiness_does_not_depend_on_the_status_label():
    """A new status label while xorc is ready changes nothing; only the dialog label WAIT is named."""
    lines = [line.replace("[REDY]", "[NEXT]") for line in _xorc_lines("xorc_idle.txt")]
    assert lines != _xorc_lines("xorc_idle.txt") and _xorc_reads_empty(lines)
    shapes = " ".join(label for label, _ in _shapes(profiles.load_profiles()["xorc"]))
    assert not any(word in shapes for word in ("REDY", "WORK", "STRM"))


def test_an_xorc_status_row_ending_in_wait_refuses_the_send():
    """A dialog shows as [WAIT] at the end of the status row in the last rows; the whole-screen shapes stay quiet."""
    lines = _xorc_lines("xorc_dialog.txt")
    screen = profiles.load_profiles()["xorc"].screen
    assert profiles.dialog_shown(screen, lines) and not profiles.unsafe_shown(screen, lines)
    assert any(line.rstrip().endswith("[WAIT]") for line in lines[-4:])


@pytest.mark.parametrize("name", ["xorc_idle.txt", "xorc_after_bang.txt"])
def test_a_stale_xorc_dialog_with_its_wait_row_higher_up_is_not_refused(name):
    """The whole dialog screen, its [WAIT] status row included, above a ready screen does not refuse the send."""
    screen = profiles.load_profiles()["xorc"].screen
    stale = _xorc_lines("xorc_dialog.txt")
    lines = stale + _xorc_lines(name)
    assert any(line.rstrip().endswith("[WAIT]") for line in stale)
    assert not profiles.dialog_shown(screen, lines) and not _xorc_refused(lines)
    # Control: matched over the whole screen, the same lines would refuse, so the last-rows scope is what spares them.
    assert any(shape.match(line) for line in lines for shape in screen.dialog)


def test_the_dialog_scope_is_the_last_three_non_blank_lines():
    """A dialog sign two rows above the end counts, and a sign four non-blank rows above does not."""
    screen = profiles.load_profiles()["xorc"].screen
    sign = next(line for line in _xorc_lines("xorc_dialog.txt") if line.rstrip().endswith("[WAIT]"))
    assert profiles.dialog_shown(screen, [sign, "", "a", "b", ""])
    assert not profiles.dialog_shown(screen, [sign, "", "a", "b", "c"])


def test_a_wait_word_outside_the_status_row_is_not_a_dialog():
    """The label counts only at the end of the status row, not in text or mid-row."""
    shapes = profiles.load_profiles()["xorc"].screen.dialog
    for line in ("say [WAIT] now", "🔷| session: a | persona: default | [WAIT] | ctx: 1%", "[WAIT]"):
        assert not any(shape.match(line) for shape in shapes)
