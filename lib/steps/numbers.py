"""Read the number lists the specification and the feature files print, such as `3, 4, 30 to 35, and 124`."""

import re


def expand(text):
    """Return the set of numbers in a list of numbers and `N to M` ranges joined by commas, `and`, or `or`."""
    numbers = set()
    for part in re.split(r",\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+", text):
        low, _, high = part.partition(" to ")
        numbers.update(range(int(low), int(high or low) + 1))
    return numbers
