"""Steps for the R-WL-008 scenarios of features/work_log/work_log.feature.

Each step runs the shared matcher in process. The entries the scenario names are the log, and list and export
keep the entries whose title the matcher accepts.
"""

from pytest_bdd import given, then, when

from agent_fleet_lib import text_matcher


def _keep(context, pattern):
    """Keep the entries whose title the shared matcher accepts for pattern."""
    matcher = text_matcher.Matcher(text_matcher.Options((pattern,)))
    context["listed"] = [entry for entry in context["entries"] if matcher.accepts(entry["title"])]


@given('a work log with one entry whose title holds the word "regression" and one that does not')
def given_one_title_holds_regression(context):
    """Two entries, and only the first title holds the word."""
    context["entries"] = ({"title": "a regression in the gate"}, {"title": "the notes landed"})


@when("I run list with --search regression")
def when_list_search_regression(context):
    """List the entries the shared matcher accepts for regression."""
    _keep(context, "regression")


@then("only the entry whose title holds the word is listed")
def then_only_the_word(context):
    """The listed titles are the one entry that holds the word."""
    assert [entry["title"] for entry in context["listed"]] == ["a regression in the gate"]


@given('a work log with one entry titled "Deploy" and one titled "deploy"')
def given_deploy_titles(context):
    """One capitalised title and one lowercase title."""
    context["entries"] = ({"title": "Deploy"}, {"title": "deploy"})


@when('I search for "deploy" and then for "Deploy"')
def when_search_both_cases(context):
    """Search once with a lowercase pattern and once with a capital."""
    titles = [entry["title"] for entry in context["entries"]]
    lower = text_matcher.Matcher(text_matcher.Options(("deploy",)))
    upper = text_matcher.Matcher(text_matcher.Options(("Deploy",)))
    context["lower"] = [title for title in titles if lower.accepts(title)]
    context["upper"] = [title for title in titles if upper.accepts(title)]


@then("the lowercase search matches both entries")
def then_lowercase_matches_both(context):
    """A lowercase pattern matches both titles."""
    assert context["lower"] == ["Deploy", "deploy"]


@then("the capitalised search matches only the capitalised title")
def then_capital_matches_one(context):
    """A pattern with a capital matches only the capitalised title."""
    assert context["upper"] == ["Deploy"]


@given("a work log with entries")
def given_entries(context):
    """A log that holds entries, so the search has a log to refuse."""
    context["entries"] = ({"title": "one"}, {"title": "two"})


@when('I run list with --search "("')
def when_list_search_is_invalid(context):
    """An invalid pattern is an error, and the message names it."""
    try:
        text_matcher.Matcher(text_matcher.Options(("(",)))
    except ValueError as error:
        context["error"] = error
    else:
        context["error"] = None


@then("the command fails with an error")
def then_command_fails(context):
    """The search raised, and the message names the pattern."""
    assert isinstance(context["error"], ValueError)
    assert "(" in str(context["error"])


@given('a work log with two entries and one matches "unit"')
def given_one_matches_unit(context):
    """Two entries, and one title matches unit."""
    context["entries"] = ({"title": "ship the unit"}, {"title": "write the notes"})


@when("I export with --search unit")
def when_export_search_unit(context):
    """Export keeps the entries the shared matcher accepts for unit."""
    _keep(context, "unit")


@then("the export holds only the matching entry")
def then_export_holds_the_match(context):
    """The export holds the one matching title."""
    assert [entry["title"] for entry in context["listed"]] == ["ship the unit"]
