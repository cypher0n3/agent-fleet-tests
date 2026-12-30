"""Tests of the agent-fleet skill text and the tools' footprint.

Cites R-FLEET-001 (one source of truth per concern, no status mirror), R-FLEET-002 (the skill covers the fleet
lifecycle), and R-FLEET-009 (each failure class maps to one mechanism, and no stale status mirror exists).
"""

import re
from pathlib import Path

from pytest_bdd import scenario

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "agent-fleet"
SPEC = ROOT / "docs" / "specs" / "agent-fleet.md"
RULES = SKILL / "references" / "fleet-rules.md"
SOURCES = ("agent-fleet", "agent-fleet-lib")

# A file a tool must never write: a status mirror, a roster, or a cached pane map (agent-fleet: Layout and Skill).
MIRROR = re.compile(r"""["'][^"'\n]*(?:fleet\.ya?ml|fleet\.py|roster|status\.ya?ml|pane[-_ ]?map)[^"'\n]*["']""",
                    re.IGNORECASE)
# The fleet configuration file is a setup file, not a mirror.
ALLOWED = ("fleet-config.yaml",)

pytest_plugins = ["tests.agent_fleet.steps.a17"]


@scenario("agent_fleet/fleet_mail_setup.feature", "The skill instruction file covers the fleet lifecycle topics")
def test_the_skill_instructions_cover_the_fleet_lifecycle():
    """Bind the scenario to its steps."""


def section(text, heading, level=2):
    """Return the body of the section named `heading`, up to the next heading of the same or a higher level."""
    marks = "#" * level
    match = re.search(rf"^{marks} {re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)", text, re.DOTALL | re.MULTILINE)
    assert match, f"no section named {heading}"
    return match.group(1)


def split_top_level(line, separator="; "):
    """Split a line at the separator wherever it is outside parentheses."""
    parts, depth, start = [], 0, 0
    for index, char in enumerate(line):
        depth += (char == "(") - (char == ")")
        if not depth and line.startswith(separator, index):
            parts.append(line[start:index])
            start = index + len(separator)
    parts.append(line[start:])
    return [part.strip().rstrip(".") for part in parts if part.strip()]


def failure_classes(spec_text):
    """Return the (class, mechanism) pairs of the specification's Failure Modes and Limits section."""
    body = section(spec_text, "Failure Modes and Limits")
    pairs = []
    for line in body.replace("where the mechanism lives: ", "\n").splitlines():
        if line.startswith(("Traces To:", "Known limits:", "Each failure class")) or not line.strip():
            continue
        for entry in split_top_level(line):
            match = re.fullmatch(r"(.+?) \((.+)\)", entry)
            assert match, f"a failure class without a mechanism: {entry}"
            pairs.append((match.group(1), match.group(2)))
    return pairs


def mirror_writes(source):
    """Return the string literals of a source text that name a status mirror, roster, or cached pane map."""
    return [hit for hit in MIRROR.findall(source) if not any(name in hit for name in ALLOWED)]


def shipped_scripts():
    """Return every shipped Python tool of the skills under test."""
    return sorted(path for name in SOURCES for path in (ROOT / name / "scripts").rglob("*.py"))


def test_sources_of_truth_are_listed():
    """SKILL.md names the one source of truth for liveness, work, doctrine, and intended setup."""
    body = section((SKILL / "SKILL.md").read_text(encoding="utf-8"), "Sources of Truth")
    for concern, source in (("Liveness", "herdr agent list"), ("Work", "task board"), ("Doctrine", "AGENTS.md"),
                            ("Intended setup", "fleet-config.yaml")):
        lines = [line for line in body.splitlines() if line.startswith(f"- {concern}:")]
        assert len(lines) == 1, f"{concern} needs exactly one line"
        assert source in lines[0]


def test_skill_forbids_a_roster_or_cached_pane_map():
    """SKILL.md tells agents never to create a roster, a cached pane map, or a copy of state."""
    assert "Never create a roster, a cached pane map, or any other copy of state." in (
        SKILL / "SKILL.md").read_text(encoding="utf-8")


def test_the_detector_reports_a_mirror_and_allows_the_configuration_file():
    """The scan can fail: it flags a roster or status file and passes fleet-config.yaml."""
    assert mirror_writes('open("agents/roster.yaml", "w")') == ['"agents/roster.yaml"']
    assert mirror_writes("path = 'fleet.yaml'") == ["'fleet.yaml'"]
    assert mirror_writes('name = "pane_map.json"') == ['"pane_map.json"']
    assert not mirror_writes('name = "fleet-config.yaml"')


def test_no_tool_writes_a_roster_or_status_mirror():
    """No shipped tool names a roster, status file, or cached pane map."""
    scripts = shipped_scripts()
    assert scripts, "no shipped tools were found to scan"
    found = {str(path.relative_to(ROOT)): hits for path in scripts
             if (hits := mirror_writes(path.read_text(encoding="utf-8")))}
    assert not found, f"tools name a mirror file: {found}"


def test_failure_classes_are_read_from_the_specification():
    """The parser finds every class with its mechanism, so the mapping test cannot pass on an empty list."""
    pairs = failure_classes(SPEC.read_text(encoding="utf-8"))
    assert len(pairs) >= 30
    assert ("a stale status mirror", "none exist") in pairs
    assert ("a send colliding with operator typing",
            "the visible-screen busy check, fail closed, path-aware line handling") in pairs


def test_every_failure_class_maps_to_one_mechanism():
    """Each failure class of the specification has exactly one bullet in the Failure Modes section of fleet-rules.md."""
    body = section(RULES.read_text(encoding="utf-8"), "Failure Modes")
    bullets = [line[2:].strip().casefold() for line in body.splitlines() if line.startswith("- ")]
    for failure, mechanism in failure_classes(SPEC.read_text(encoding="utf-8")):
        prefix = f"{failure.casefold()}:"
        hits = [bullet for bullet in bullets if bullet.startswith(prefix)]
        assert len(hits) == 1, f"fleet-rules.md needs exactly one bullet for: {failure} ({len(hits)} found)"
        assert len(hits[0]) > len(prefix) + 1, f"the bullet for '{failure}' names no mechanism"
        assert mechanism.casefold() in hits[0], f"the bullet for '{failure}' does not name its mechanism: {mechanism}"
