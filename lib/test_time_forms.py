"""Stored instants use one local-offset form (R-LIB-012).

The scenarios of features/lib/file_envelope.feature that carry R-LIB-012 run through the steps of steps/l02.py.
`parse` reads the input forms specified for `parse_timestamp`.
"""

import re
from datetime import datetime, timedelta, timezone

import pytest
from pytest_bdd import scenario

from agent_fleet_lib import time_forms

from .steps.l02 import host_zone

pytest_plugins = ["tests.lib.steps.l02"]
FEATURE = "lib/file_envelope.feature"
STORED = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")
EXAMPLE = datetime(2026, 12, 27, 20, 4, 5, 999999, tzinfo=timezone.utc)


@scenario(FEATURE, "A stored instant has the local offset and whole seconds")
def test_stored_instant_has_local_offset_and_whole_seconds():
    """R-LIB-012: a stored moment is the host offset, to the second."""


@scenario(FEATURE, "Instants with different offsets compare as instants")
def test_instants_with_different_offsets_compare_as_instants():
    """R-LIB-012: two offsets of one instant compare equal."""


@scenario(FEATURE, "A time is read only from a timestamp field")
def test_a_time_is_read_only_from_a_timestamp_field():
    """R-LIB-012: the moment is the timestamp field, not the name or the id."""


@scenario(FEATURE, "A required time is never stored as null")
def test_a_required_time_is_never_stored_as_null():
    """R-LIB-012: a written required time is an instant."""


def test_now_has_local_offset_and_whole_seconds():
    """R-LIB-012: now() is the host offset to the whole second, never Z and never a fraction."""
    with host_zone("EST5"):
        text = time_forms.now()
    assert STORED.fullmatch(text)
    assert text.endswith("-05:00")
    assert "Z" not in text and "." not in text


def test_format_instant_uses_the_local_offset_or_the_one_given():
    """R-LIB-012: the stored form is local to the second, or the offset a caller supplies."""
    with host_zone("EST5"):
        assert time_forms.format_instant(EXAMPLE) == "2026-12-27T15:04:05-05:00"
        assert time_forms.format_instant(EXAMPLE, None) == "2026-12-27T15:04:05-05:00"
    assert time_forms.format_instant(EXAMPLE, timedelta(hours=2)) == "2026-12-27T22:04:05+02:00"
    assert time_forms.format_instant(EXAMPLE, timezone(timedelta(hours=-8))) == "2026-12-27T12:04:05-08:00"
    utc = time_forms.format_instant(EXAMPLE, timezone.utc)
    assert utc == "2026-12-27T20:04:05+00:00"
    assert "Z" not in utc and "." not in utc


def test_a_naive_instant_is_refused():
    """R-LIB-012: an instant with no offset is refused."""
    naive = datetime(2026, 1, 1)
    with pytest.raises(ValueError, match="timezone offset"):
        time_forms.format_instant(naive)
    with pytest.raises(ValueError, match="timezone offset"):
        time_forms.compact_local(naive)


@pytest.mark.parametrize("given, utc", [
    ("2026-03-04T05:06:07Z", "2026-03-04T05:06:07+00:00"),
    ("2026-03-04T05:06:07z", "2026-03-04T05:06:07+00:00"),
    ("2026-03-04 05:06", "2026-03-04T05:06:00+00:00"),
    ("2026-03-04t05:06:07.123456", "2026-03-04T05:06:07+00:00"),
    ("2026-03-04T05:06:07.999999999Z", "2026-03-04T05:06:07+00:00"),
    ("2026-03-04T05:06:07+0100", "2026-03-04T04:06:07+00:00"),
    ("2026-03-04T05:06:07+01", "2026-03-04T04:06:07+00:00"),
    ("2026-03-04T05:06:07-0500", "2026-03-04T10:06:07+00:00"),
    ("2026-03-04T05:06:07-05", "2026-03-04T10:06:07+00:00"),
    ("2026-03-04T05:06:07+00:00:00", "2026-03-04T05:06:07+00:00"),
    ("  2026-03-04T05:06:07Z", "2026-03-04T05:06:07+00:00"),
])
def test_parse_reads_input_forms_as_the_local_instant(given, utc):
    """R-LIB-012: parse_timestamp forms become the host's local offset, to the second, with a defaulted note."""
    with host_zone("UTC"):
        parsed = time_forms.parse(given)
    assert parsed.instant == utc
    assert parsed.note == {"code": "defaulted", "from": given, "to": utc}


def test_a_canonical_instant_has_no_note_and_keeps_its_offset_text_on_that_host():
    """R-LIB-012: the stored form is already canonical, so parse adds no note when the host offset matches."""
    text = "2026-03-04T05:06:07+00:00"
    with host_zone("UTC"):
        parsed = time_forms.parse(f"  {text}  ")
    assert parsed.instant == text
    assert parsed.note is None


def test_parse_converts_a_zulu_instant_to_the_host_offset():
    """R-LIB-012: Z is an input form; the stored form uses the host offset."""
    with host_zone("EST5"):
        parsed = time_forms.parse("2026-12-27T20:04:05Z")
    assert parsed.instant == "2026-12-27T15:04:05-05:00"
    assert parsed.note["code"] == "defaulted"


def test_different_offsets_of_one_instant_parse_equal():
    """R-LIB-012: instants compare as instants."""
    left = time_forms.parse("2026-12-27T15:04:05-05:00")
    right = time_forms.parse("2026-12-27T20:04:05+00:00")
    assert left.instant == right.instant


@pytest.mark.parametrize("text", [
    "2026-03-04", "yesterday", "", "   ", "2026-03-04T", "2026-02-30T00:00:00Z", "2026-03-04T25:00:00Z",
    "not-a-t", "2026 13",
])
def test_a_date_or_an_impossible_value_names_the_accepted_form(text):
    """R-LIB-012: a date alone or an impossible value is a usage error naming the accepted form."""
    with pytest.raises(ValueError, match="YYYY-MM-DDTHH:MM"):
        time_forms.parse(text)


@pytest.mark.parametrize("text", ["0001-01-01T00:30:00+02:00", "9999-12-31T23:30:00-02:00"])
def test_a_utc_year_outside_1_through_9999_is_a_usage_error(text):
    """R-LIB-012: a value whose UTC conversion falls outside years 1 through 9999 is a usage error."""
    with pytest.raises(ValueError, match="years 1 through 9999"):
        time_forms.parse(text)


def test_compact_local_time_and_a_same_second_clash():
    """R-LIB-012: an id or a file name may hold YYYYMMDDTHHMMSS±HHMM, and a clash appends -2, -3."""
    with host_zone("EST5"):
        assert time_forms.compact_local(EXAMPLE) == "20261227T150405-0500"
        assert time_forms.unique_compact(EXAMPLE, set()) == "20261227T150405-0500"
        taken = {"20261227T150405-0500", "20261227T150405-0500-2"}
        assert time_forms.unique_compact(EXAMPLE, taken) == "20261227T150405-0500-3"


def test_a_moment_is_read_from_the_timestamp_field():
    """R-LIB-012: a tool reads the timestamp field and never the name or the id."""
    record = {
        "name": "20261227T120000-0500",
        "id": "20261227T120000-0500",
        "timestamp": "2026-12-27T15:04:05-05:00",
    }
    assert time_forms.read_moment(record) == "2026-12-27T15:04:05-05:00"


@pytest.mark.parametrize("record", [{}, {"timestamp": None}, {"timestamp": 5}])
def test_a_missing_or_null_time_is_refused(record):
    """R-LIB-012: a required time is never null and is never absent."""
    with pytest.raises(ValueError, match="never null"):
        time_forms.read_moment(record)


def test_a_timestamp_field_that_is_not_an_instant_names_the_accepted_form():
    """R-LIB-012: a timestamp field that does not hold an instant is a usage error."""
    with pytest.raises(ValueError, match="YYYY-MM-DDTHH:MM"):
        time_forms.read_moment({"timestamp": "yesterday"})
