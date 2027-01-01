"""The shared text matcher (R-WL-008).

Work-log list and export, and decision-log ``--search``, use this matcher: ``-e -F -i -s -S -w -x -v -U``,
with smart case. The scenarios of features/work_log/work_log.feature tagged R-WL-008 run through steps/l19.py.
"""

import argparse

import pytest
from pytest_bdd import scenario

from agent_fleet_lib import text_matcher

FEATURE = "work_log/work_log.feature"
TEXT = "Alpha one\nbeta two\nalphabet three\nGamma\nfour"
pytest_plugins = ["tests.lib.steps.l19"]


@scenario(FEATURE, "List search uses the shared matcher")
def test_list_search_uses_the_shared_matcher():
    """Bind the scenario to its steps."""


@scenario(FEATURE, "Search follows smart case like the other tools")
def test_search_follows_smart_case():
    """Bind the scenario to its steps."""


@scenario(FEATURE, "An invalid search pattern is an error")
def test_an_invalid_search_pattern_is_an_error():
    """Bind the scenario to its steps."""


@scenario(FEATURE, "Export takes the same search filter")
def test_export_takes_the_same_search_filter():
    """Bind the scenario to its steps."""


def test_smart_case_and_fixed_string_flags():
    """Smart case ignores case when no pattern has a capital; -F reads the pattern as plain text."""
    options = text_matcher.Options
    ignores = text_matcher.ignores_case
    assert ignores(options(("alpha",)))
    assert not ignores(options(("Alpha",)))
    assert ignores(options((r"\Walpha",)))
    assert ignores(options((r"\Balpha",)))
    assert not ignores(options((r"\WAlpha",)))
    assert not ignores(options(("alpha", "Beta")))
    assert not ignores(options((r"\Walpha", "X"), fixed=True))
    assert ignores(options(("Alpha",), case="ignore"))
    assert not ignores(options(("alpha",), case="sensitive"))
    matcher = text_matcher.Matcher
    assert [hit.first for hit in matcher(options(("alpha",))).find(TEXT)] == [1, 3]
    assert [hit.first for hit in matcher(options(("Alpha",))).find(TEXT)] == [1]
    assert matcher(options(("a.b",), fixed=True)).find("a.b\naxb") == [text_matcher.Match(1, 1)]
    assert [hit.first for hit in matcher(options(("a.b",))).find("a.b\naxb")] == [1, 2]
    assert matcher(options(("(",), fixed=True)).find("(\n)") == [text_matcher.Match(1, 1)]


def test_word_line_multiline_and_invert():
    """-w matches a whole word, -x a whole line, -U a span of lines, and -v the texts with no match."""
    options = text_matcher.Options
    matcher = text_matcher.Matcher
    match = text_matcher.Match
    assert [hit.first for hit in matcher(options(("alpha",), word=True)).find(TEXT)] == [1]
    assert [hit.first for hit in matcher(options(("beta two",), line=True)).find(TEXT)] == [2]
    assert matcher(options(("beta",), line=True)).find(TEXT) == []
    assert matcher(options((r"one\nbeta",), multiline=True)).find(TEXT) == [match(1, 2)]
    assert matcher(options((r"one\nbeta",))).find(TEXT) == []
    assert matcher(options((r"^gamma$",), multiline=True)).find(TEXT) == [match(4, 4)]
    assert matcher(options(("zzz",), multiline=True)).find(TEXT) == []
    assert [hit.first for hit in matcher(options(("beta", "four"))).find(TEXT)] == [2, 5]
    assert matcher(options(("beta",))).accepts(TEXT)
    assert not matcher(options(("zzz",))).accepts(TEXT)
    assert matcher(options(("zzz",), invert=True)).accepts(TEXT)
    assert not matcher(options(("beta",), invert=True)).accepts(TEXT)
    assert matcher(options(("beta",), invert=True)).lines(TEXT) == []


def test_lines_keep_context_and_stop_at_the_edges():
    """Matched lines keep the asked context, clipped to the text, and a miss yields none."""
    options = text_matcher.Options
    matcher = text_matcher.Matcher
    line = text_matcher.Line
    beta = matcher(options(("beta",))).lines(TEXT, context=1)
    assert [(row.number, row.matched, row.text) for row in beta] == [
        (1, False, "Alpha one"), (2, True, "beta two"), (3, False, "alphabet three")]
    assert [row.number for row in matcher(options(("four",))).lines(TEXT, context=2)] == [3, 4, 5]
    assert [row.number for row in matcher(options(("Alpha",))).lines(TEXT, context=2)] == [1, 2, 3]
    assert matcher(options(("beta",))).lines(TEXT) == [line(2, "beta two", True)]
    spanned = matcher(options((r"one\nbeta",), multiline=True)).lines(TEXT)
    assert spanned == [line(1, "Alpha one", True), line(2, "beta two", True)]
    assert matcher(options(("zzz",))).lines(TEXT) == []


def test_invalid_pattern_is_named():
    """No pattern, an unknown case mode, or a pattern re rejects raises ValueError naming it."""
    options = text_matcher.Options
    matcher = text_matcher.Matcher
    with pytest.raises(ValueError, match="no pattern"):
        matcher(options(()))
    with pytest.raises(ValueError, match=r"invalid pattern '\('"):
        matcher(options(("(",)))
    with pytest.raises(ValueError, match=r"invalid pattern '\['"):
        matcher(options(("ok", "[")))
    with pytest.raises(ValueError, match="unknown case mode 'loud'"):
        matcher(options(("a",), case="loud"))


def test_switches_build_the_matcher_and_the_last_case_flag_wins():
    """The rg switches build one matcher; of -i, -s, and -S, the last wins, and no pattern filters nothing."""
    parser = argparse.ArgumentParser()
    text_matcher.add_arguments(parser)

    def _parsed(*argv):
        return text_matcher.from_args(parser.parse_args(argv))

    built = _parsed("-e", "Beta", "--regexp", "gamma", "-i", "-w", "-x", "-v", "-U", "-F")
    assert built.options == text_matcher.Options(("Beta", "gamma"), True, "ignore", True, True, True, True)
    assert _parsed("--search", "a", "-s").options.case == "sensitive"
    assert _parsed("-e", "a", "-S").options.case == "smart"
    assert _parsed("-e", "a", "-i", "-s").options.case == "sensitive"
    assert _parsed("-e", "a", "-s", "-i").options.case == "ignore"
    assert _parsed("-e", "a", "-i", "-S").options.case == "smart"
    assert _parsed("-e", "A").options.case == "smart"
    assert not text_matcher.ignores_case(_parsed("-e", "A").options)
    assert _parsed("-e", "a").options.patterns == ("a",)
    assert text_matcher.from_args(parser.parse_args(["-e", "a"]), extra=("first",)).options.patterns == ("first", "a")
    assert text_matcher.from_args(parser.parse_args([]), extra=("only",)).options.patterns == ("only",)
    assert text_matcher.from_args(parser.parse_args([])) is None
    with pytest.raises(ValueError, match="invalid pattern"):
        _parsed("-e", "(")
    assert _parsed("-e", "beta two", "-w", "-x").find(TEXT) == [text_matcher.Match(2, 2)]
