"""Host-zone helper for the lib tests; a plain module, not a pytest plugin."""

import os
import time
from contextlib import contextmanager


@contextmanager
def host_zone(name):
    """Use one host zone for a step or a test, then put the previous zone back."""
    saved = os.environ.get("TZ")
    os.environ["TZ"] = name
    time.tzset()
    try:
        yield
    finally:
        if saved is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = saved
        time.tzset()
