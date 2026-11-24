"""One reader for a loan number that a model (or a bank row) wrote."""
from ..text_checks import MAX_ID, as_id


def loan_number(value):
    """The loan number as an int, or None. Accepts an int or a text of plain digits ("103"); never a bool, a float, "²" or a huge number."""
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        return as_id(value.strip())
    return value if isinstance(value, int) and 0 < value <= MAX_ID else None
