"""Steps for the R-WL-008 scenarios of features/work_log/work_log.feature.

Each step runs the shared text search in process over a set of texts the scenario names.
"""

from pytest_bdd import given, parsers, then, when

from agent_fleet_lib import records, text_search
from agent_fleet_lib.errors import FleetError


def _found(context, *patterns):
    """Return the texts the shared search accepts for patterns."""
    matcher = text_search.Matcher(text_search.Options(tuple(patterns)))
    return [text for text in context["texts"] if matcher.accepts(text)]


@given('two texts, one holding the word "regression" and one that does not')
def given_one_text_holds_regression(context):
    """Two texts, and only the first holds the word."""
    context["texts"] = ("a regression in the gate", "the notes landed")


@given(parsers.parse('two texts, "{first}" and "{second}"'))
def given_two_texts(context, first, second):
    """The two texts the scenario names."""
    context["texts"] = (first, second)


@when(parsers.parse('I search the texts for "{pattern}"'))
def when_search_for(context, pattern):
    """Search the texts, keeping a refusal for the scenario to inspect."""
    context["error"] = None
    try:
        context["found"] = _found(context, pattern)
    except FleetError as error:
        context["error"] = error


@when('I run one search for "deploy" and another for "Deploy"')
def when_search_both_cases(context):
    """Search once with a lowercase pattern and once with a capital."""
    context["lower"] = _found(context, "deploy")
    context["upper"] = _found(context, "Deploy")


@when('I search the texts for "unit" and "notes" together')
def when_search_two_patterns(context):
    """Search with two patterns at once."""
    context["found"] = _found(context, "unit", "notes")


@then("only the text that holds the word is found")
def then_only_the_word(context):
    """The one text that holds the word is found."""
    assert context["found"] == ["a regression in the gate"]


@then("the lowercase search finds both texts")
def then_lowercase_finds_both(context):
    """A lowercase pattern finds both texts."""
    assert context["lower"] == ["Deploy", "deploy"]


@then("the capitalised search finds only the capitalised text")
def then_capital_finds_one(context):
    """A pattern with a capital finds only the capitalised text."""
    assert context["upper"] == ["Deploy"]


@then("the search fails with a usage error naming the pattern")
def then_search_fails(context):
    """The search raised a usage error, and the error names the pattern."""
    assert isinstance(context["error"], FleetError)
    assert context["error"].code == "usage"
    assert context["error"].subject == "a{2,1}"


@then("both texts are found")
def then_both_found(context):
    """Each text matches one of the patterns."""
    assert context["found"] == list(context["texts"])


@when('I search the texts for the broken pattern "foo("')
def when_search_broken(context):
    """Search with a pattern that holds an unmatched parenthesis."""
    matcher = text_search.Matcher(text_search.Options(("foo(",)))
    context["found"] = [text for text in context["texts"] if matcher.accepts(text)]
    context["notes"] = matcher.notes


@then("the text that holds the pattern as written is found")
def then_broken_found(context):
    """The unmatched parenthesis was read as text."""
    assert context["found"] == ["call foo(x)"]


@then("the results note how the pattern was read")
def then_note_read(context):
    """One note names the pattern, its repaired form, and the rule."""
    assert context["notes"] == [records.note("repaired", switch="--search", old="foo(", new="foo\\(",
                                              step="escape_open_paren")]
