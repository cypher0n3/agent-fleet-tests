"""The shared text search (R-WL-008).

Work-log list and export, and decision-log ``--search``, use this matcher: ``-e -F -i -s -S -w -x -v -U``,
with smart case. The scenarios of features/work_log/work_log.feature tagged R-WL-008 run through steps/l19.py.
"""

import argparse

import pytest
from pytest_bdd import scenario

from agent_fleet_lib import text_search
from agent_fleet_lib.errors import FleetError

FEATURE = "work_log/work_log.feature"
TEXT = "Alpha one\nbeta two\nalphabet three\nGamma\nfour"
pytest_plugins = ["tests.lib.steps.l19"]


@scenario(FEATURE, "A search finds the texts that hold the pattern")
def test_a_search_finds_the_texts_that_hold_the_pattern():
    """Bind the scenario to its steps."""


@scenario(FEATURE, "A search follows smart case")
def test_a_search_follows_smart_case():
    """Bind the scenario to its steps."""


@scenario(FEATURE, "An invalid search pattern is a usage error")
def test_an_invalid_search_pattern_is_a_usage_error():
    """Bind the scenario to its steps."""


@scenario(FEATURE, "Several patterns find a text when any one of them matches")
def test_several_patterns_find_a_text_when_any_one_matches():
    """Bind the scenario to its steps."""


def test_smart_case_and_fixed_string_flags():
    """Smart case ignores case when no pattern has a capital; -F reads the pattern as plain text."""
    options = text_search.Options
    ignores = text_search.ignores_case
    assert ignores(options(("alpha",)))
    assert not ignores(options(("Alpha",)))
    assert ignores(options((r"\Walpha",)))
    assert ignores(options((r"\Balpha",)))
    assert ignores(options((r"\d\S\w+",)))
    assert not ignores(options((r"\WAlpha",)))
    assert ignores(options((r"\\a",)))
    assert not ignores(options((r"\\A",)))
    assert not ignores(options((r"\N{LATIN SMALL LETTER A}",)))
    assert not ignores(options(("(?P<Name>x)",)))
    assert ignores(options(("(?:name)",)))
    assert not ignores(options(("alpha", "Beta")))
    assert not ignores(options((r"\Walpha", "X"), fixed=True))
    assert ignores(options(("Alpha",), case="ignore"))
    assert not ignores(options(("alpha",), case="sensitive"))
    matcher = text_search.Matcher
    assert [hit.first for hit in matcher(options(("alpha",))).find(TEXT)] == [1, 3]
    assert [hit.first for hit in matcher(options(("Alpha",))).find(TEXT)] == [1]
    assert matcher(options(("a.b",), fixed=True)).find("a.b\naxb") == [text_search.Match(1, 1)]
    assert [hit.first for hit in matcher(options(("a.b",))).find("a.b\naxb")] == [1, 2]
    assert matcher(options(("(",), fixed=True)).find("(\n)") == [text_search.Match(1, 1)]


def test_word_line_multiline_and_invert():
    """-w matches a whole word, -x a whole line, -U a span of lines, and -v the texts with no match."""
    options = text_search.Options
    matcher = text_search.Matcher
    match = text_search.Match
    assert [hit.first for hit in matcher(options(("alpha",), word=True)).find(TEXT)] == [1]
    assert [hit.first for hit in matcher(options(("beta two",), line=True)).find(TEXT)] == [2]
    assert not matcher(options(("beta",), line=True)).find(TEXT)
    assert matcher(options((r"one\nbeta",), multiline=True)).find(TEXT) == [match(1, 2)]
    assert not matcher(options((r"one\nbeta",))).find(TEXT)
    assert matcher(options((r"^gamma$",), multiline=True)).find(TEXT) == [match(4, 4)]
    assert not matcher(options(("zzz",), multiline=True)).find(TEXT)
    assert [hit.first for hit in matcher(options(("beta", "four"))).find(TEXT)] == [2, 5]
    assert [hit.first for hit in matcher(options(("a", "alpha"))).find("alpha\nb")] == [1]
    assert matcher(options(("one\\nbeta", "Gamma"), multiline=True)).find(TEXT) == [match(1, 2), match(4, 4)]
    assert matcher(options(("beta",))).accepts(TEXT)
    assert not matcher(options(("zzz",))).accepts(TEXT)
    assert matcher(options(("zzz",), invert=True)).accepts(TEXT)
    assert not matcher(options(("beta",), invert=True)).accepts(TEXT)
    assert matcher(options(("beta",), invert=True)).lines(TEXT) == []


def test_lines_keep_context_and_stop_at_the_edges():
    """Matched lines keep the asked context, clipped to the text, and a miss yields none."""
    options = text_search.Options
    matcher = text_search.Matcher
    line = text_search.Line
    beta = matcher(options(("beta",))).lines(TEXT, context=1)
    assert [(row.number, row.matched, row.text) for row in beta] == [
        (1, False, "Alpha one"), (2, True, "beta two"), (3, False, "alphabet three")]
    assert [row.number for row in matcher(options(("four",))).lines(TEXT, context=2)] == [3, 4, 5]
    assert [row.number for row in matcher(options(("Alpha",))).lines(TEXT, context=2)] == [1, 2, 3]
    assert matcher(options(("beta",))).lines(TEXT) == [line(2, "beta two", True)]
    spanned = matcher(options((r"one\nbeta",), multiline=True)).lines(TEXT)
    assert spanned == [line(1, "Alpha one", True), line(2, "beta two", True)]
    assert matcher(options(("zzz",))).lines(TEXT) == []


def _usage(build):
    """Return the FleetError a call raises, after checking it is a usage error."""
    with pytest.raises(FleetError) as caught:
        build()
    assert caught.value.code == "usage"
    assert caught.value.exit_code == 2
    return caught.value


def test_invalid_pattern_is_named():
    """No pattern, an unknown case mode, or a pattern re rejects is a usage error, and it names the pattern."""
    options = text_search.Options
    matcher = text_search.Matcher
    _usage(lambda: matcher(options(())))
    assert _usage(lambda: matcher(options(("(",)))).subject == "("
    assert _usage(lambda: matcher(options(("ok", "[")))).subject == "["
    assert _usage(lambda: matcher(options(("a",), case="loud"))).subject == "loud"


def test_patterns_are_bounded():
    """At most 64 patterns of at most 1,000 characters each; above that is a usage error."""
    options = text_search.Options
    matcher = text_search.Matcher
    assert matcher(options(tuple("a" for _ in range(64)))).accepts("a")
    assert matcher(options(("a" * 1000,))).accepts("a" * 1000)
    _usage(lambda: matcher(options(tuple("a" for _ in range(65)))))
    assert _usage(lambda: matcher(options(("a" * 1001,), fixed=True))).subject == "a" * 1001


def test_leading_inline_flags_work_under_word_and_line():
    """A pattern that starts with inline global flags keeps them under -w and -x."""
    options = text_search.Options
    matcher = text_search.Matcher
    match = text_search.Match
    assert matcher(options(("(?i)FOO",), word=True)).find("a FOO b\nfoo\nfoobar") == [match(1, 1), match(2, 2)]
    assert matcher(options(("(?i)foo",), line=True, case="sensitive")).find("FOO\nfoo bar") == [match(1, 1)]
    assert matcher(options(("(?x)foo # c",), line=True)).find("foo\nfoo c") == [match(1, 1)]
    assert matcher(options(("(?i)(?x)f o o # c",), word=True, case="sensitive")).find("FOO\nfoob") == [match(1, 1)]


def test_each_pattern_is_searched_on_its_own():
    """A flag group in one pattern does not reach another, and a line matches when any pattern matches."""
    options = text_search.Options
    matcher = text_search.Matcher
    assert matcher(options(("(?i)a", "b"), case="sensitive")).find("A\nB\nb") == [
        text_search.Match(1, 1), text_search.Match(3, 3)]


def test_switches_build_the_matcher_and_the_last_case_flag_wins():
    """The rg switches build one matcher; of -i, -s, and -S, the last wins, and no pattern filters nothing."""
    parser = argparse.ArgumentParser()
    text_search.add_arguments(parser)

    def _parsed(*argv):
        return text_search.from_args(parser.parse_args(argv))

    built = _parsed("-e", "Beta", "--regexp", "gamma", "-i", "-w", "-x", "-v", "-U", "-F")
    assert built.options == text_search.Options(("Beta", "gamma"), True, "ignore", True, True, True, True)
    assert _parsed("--regexp=-x").options.patterns == ("-x",)
    assert _parsed("--search=-x", "-F").options.fixed
    assert _parsed("--search", "a", "-s").options.case == "sensitive"
    assert _parsed("-e", "a", "-S").options.case == "smart"
    assert _parsed("-e", "a", "-i", "-s").options.case == "sensitive"
    assert _parsed("-e", "a", "-s", "-i").options.case == "ignore"
    assert _parsed("-e", "a", "-i", "-S").options.case == "smart"
    assert _parsed("-e", "A").options.case == "smart"
    assert not text_search.ignores_case(_parsed("-e", "A").options)
    assert _parsed("-e", "a").options.patterns == ("a",)
    assert text_search.from_args(parser.parse_args(["-e", "a"]), extra=("first",)).options.patterns == ("first", "a")
    assert text_search.from_args(parser.parse_args([]), extra=("only",)).options.patterns == ("only",)
    assert text_search.from_args(parser.parse_args([])) is None
    _usage(lambda: _parsed("-e", "("))
    assert _parsed("-e", "beta two", "-w", "-x").find(TEXT) == [text_search.Match(2, 2)]
