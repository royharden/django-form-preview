"""Form validators whose messages and params never contain the raw value."""

from formpreview.patterns import MAX_QUANTITY, QUANTITY_RE, SKU_RE

FIXED_MESSAGE = "rejected"


def _error(code: str):
    from django.core.exceptions import ValidationError

    return ValidationError(FIXED_MESSAGE, code=code)


def reject_surrounding_whitespace(value: object) -> None:
    """Reject leading or trailing whitespace instead of stripping it."""
    if type(value) is str and value != value.strip():
        raise _error("whitespace") from None


def reject_bad_sku(value: object) -> None:
    if type(value) is not str or SKU_RE.fullmatch(value) is None:
        raise _error("invalid") from None


def reject_bad_quantity_text(value: object) -> None:
    if type(value) is not str or QUANTITY_RE.fullmatch(value) is None:
        raise _error("invalid") from None
    if int(value) > MAX_QUANTITY:
        raise _error("max_value") from None
