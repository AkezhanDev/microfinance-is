"""Small checks on text that comes from a user. Plain functions, used by several views."""

MAX_ID = 2_147_483_647  # the largest number the database accepts for an id


def is_digits(text):
    """True for a text of the digits 0-9 only. str.isdigit() alone is also true for characters like "²" or Arabic digits."""
    return isinstance(text, str) and text.isascii() and text.isdigit()


def as_int(text, max_digits=9):
    """A number (0 or more) from a text of plain digits, or None. A very long text is refused, not converted."""
    return int(text) if is_digits(text) and len(text) <= max_digits else None


def as_id(text):
    """A database id from a text of plain digits, or None (not digits, zero, or too big for the database)."""
    value = as_int(text, 10)
    return value if value and value <= MAX_ID else None
