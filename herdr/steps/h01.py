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


def _pins(kind, path):
    """A captured fixture pins `kind` when its name starts with that kind and it holds captured text."""
    name = path.name
    return path.stat().st_size > 0 and (name.startswith(f"{kind}_") or name.startswith(f"{kind}-"))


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
    """Every kind in the table has at least one non-empty capture."""
    assert profiles
    missing = [kind for kind in profiles if not any(_pins(kind, path) for path in fixtures)]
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
