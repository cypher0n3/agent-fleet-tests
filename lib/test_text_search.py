"""The shared text search (R-WL-008).

Work-log list and export, and decision-log ``--search``, use this matcher: ``-e -F -i -s -S -w -x -v -U``,
with smart case. The scenarios of features/work_log/work_log.feature tagged R-WL-008 run through steps/l19.py.
"""

import argparse

import pytest
from pytest_bdd import scenario

from agent_fleet_lib import records, text_search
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


@scenario(FEATURE, "A broken search pattern is repaired and the repair is noted")
def test_a_broken_search_pattern_is_repaired_and_noted():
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
    """No pattern, an unknown case mode, or a pattern the repair rules cannot fix is a usage error naming it."""
    options = text_search.Options
    matcher = text_search.Matcher
    _usage(lambda: matcher(options(())))
    assert _usage(lambda: matcher(options(("a{2,1}",)))).subject == "a{2,1}"
    assert _usage(lambda: matcher(options(("ok", "(?i")))).subject == "(?i"
    assert _usage(lambda: matcher(options(("a",), case="loud"))).subject == "loud"


REPAIRS = (
    ("foo(", "foo\\(", "escape_open_paren"),
    ("a)b", "a\\)b", "escape_close_paren"),
    ("[abc", "\\[abc", "escape_open_bracket"),
    ("ab\\", "ab\\\\", "escape_backslash"),
    ("x\\\\\\", "x\\\\\\\\", "escape_backslash"),
    ("*foo", "\\*foo", "escape_quantifier"),
    ("a**", "a*\\*", "escape_quantifier"),
)


def _repair_note(old, new, step):
    """Return the note a repair of old into new by the rule step makes."""
    return records.note("repaired", switch="--search", old=old, new=new, step=step)


@pytest.mark.parametrize(("pattern", "repaired", "step"), REPAIRS)
def test_each_repair_rule_escapes_only_the_broken_part(pattern, repaired, step):
    """A pattern that will not compile is read with the broken part as text, and one note says what changed."""
    built = text_search.Matcher(text_search.Options((pattern,)))
    assert built.notes == [_repair_note(pattern, repaired, step)]


def test_repairs_keep_the_rest_of_the_pattern_and_the_search_works():
    """The repaired pattern matches the text the broken part stood for, and keeps the working parts."""
    matcher = text_search.Matcher
    options = text_search.Options
    assert matcher(options(("f(o+",))).find("foo\nf(oo\nf(x") == [text_search.Match(2, 2)]
    assert matcher(options(("[ab",))).find("x[ab\nab") == [text_search.Match(1, 1)]
    assert matcher(options(("a)",))).find("a)\na") == [text_search.Match(1, 1)]


def test_several_repairs_make_one_note_each_and_valid_patterns_make_none():
    """Each repair of a pattern is its own note, in order; a valid or fixed-string pattern has no note."""
    built = text_search.Matcher(text_search.Options(("((a", "b)", "ok")))
    assert built.notes == [
        _repair_note("((a", "(\\(a", "escape_open_paren"),
        _repair_note("(\\(a", "\\(\\(a", "escape_open_paren"),
        _repair_note("b)", "b\\)", "escape_close_paren"),
    ]
    assert not text_search.Matcher(text_search.Options(("a(b)", "c.d"))).notes
    assert not text_search.Matcher(text_search.Options(("(",), fixed=True)).notes


@pytest.mark.parametrize("pattern", ["(?P<N>a", "(?:foo|bar", "(?i:a", "a(?=", "x(?#c", "((?:b"])
def test_an_unclosed_group_with_a_question_mark_is_refused_not_repaired(pattern):
    """Escaping the ( would turn the ? into a quantifier and change the meaning, so the pattern is refused."""
    assert _usage(lambda: text_search.Matcher(text_search.Options((pattern,)))).subject == pattern


def test_the_note_names_the_switch_the_caller_used():
    """The note's switch defaults to --search and is the one the caller passes."""
    options = text_search.Options(("foo(",))
    assert text_search.Matcher(options).notes[0]["switch"] == "--search"
    assert text_search.Matcher(options, switch="-e").notes[0]["switch"] == "-e"
    parser = argparse.ArgumentParser()
    text_search.add_arguments(parser)
    args = parser.parse_args(["-e", "bar("])
    assert text_search.from_args(args).notes[0]["switch"] == "--search"
    assert text_search.from_args(args, switch="--query").notes[0]["switch"] == "--query"
    assert text_search.from_args(args, extra=("foo(",), switch="-e").notes[0]["switch"] == "-e"


def test_a_chain_of_repairs_reads_in_order():
    """Each note's from is the pattern before its step and to is the pattern after it, so each to is the next from."""
    notes = text_search.Matcher(text_search.Options(("((a)b)c)(", ))).notes
    assert len(notes) >= 2
    assert notes[0]["from"] == "((a)b)c)("
    assert all(first["to"] == second["from"] for first, second in zip(notes, notes[1:]))


def test_a_pattern_nested_too_deeply_is_a_usage_error():
    """A pattern that overflows the regular expression parser is refused and named, not a crash."""
    pattern = "(" * 480 + "a" + ")" * 480
    assert _usage(lambda: text_search.Matcher(text_search.Options((pattern,)))).subject == pattern


def test_repair_works_with_word_line_leading_flags_and_smart_case():
    """A repaired pattern still takes -w, -x, a leading inline flag, and smart case."""
    options = text_search.Options
    matcher = text_search.Matcher
    match = text_search.Match
    assert matcher(options(("foo(",), word=True)).find("foo( b\nfoo(x") == [match(1, 1)]
    assert matcher(options(("foo(",), line=True)).find("foo(\nfoo(x\na foo(") == [match(1, 1)]
    assert matcher(options(("(?i)foo(",), line=True, case="sensitive")).find("FOO(\nfoo(x") == [match(1, 1)]
    assert matcher(options(("(?x)foo(",), word=True)).find("foo( a") == [match(1, 1)]
    assert matcher(options(("foo(",))).find("FOO(\nfoo(") == [match(1, 1), match(2, 2)]
    assert matcher(options(("Foo(",))).find("FOO(\nFoo(\nfoo(") == [match(2, 2)]
    assert matcher(options(("(?i)foo(",))).notes[0]["from"] == "(?i)foo("


def test_a_pattern_the_rules_cannot_fix_stays_a_usage_error():
    """A pattern with a defect outside the rules is refused and named, even when another defect is fixable."""
    options = text_search.Options
    assert _usage(lambda: text_search.Matcher(options(("a{2,1}",)))).subject == "a{2,1}"
    assert _usage(lambda: text_search.Matcher(options(("(a{2,1}",)))).subject == "(a{2,1}"
    assert _usage(lambda: text_search.Matcher(options(("(?P<1>a)",)))).subject == "(?P<1>a)"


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
    assert _parsed("-e", "(").options.patterns == ("(",)
    _usage(lambda: _parsed("-e", "a{2,1}"))
    assert _parsed("-e", "beta two", "-w", "-x").find(TEXT) == [text_search.Match(2, 2)]
