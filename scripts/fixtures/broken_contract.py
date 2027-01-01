"""A public function whose postcondition does not hold, for the symbolic contract check."""


def negate(number: int) -> int:
    """Return ``number`` unchanged.

    pre: isinstance(number, int)
    post: __return__ == number
    """
    return -number
