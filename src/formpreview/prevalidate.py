"""Reject a raw row before Django can coerce it."""

from formpreview.categories import (
    EXTRA_FIELD,
    INVALID_INPUT,
    INVALID_QUANTITY,
    INVALID_SKU,
    MISSING_FIELD,
)
from formpreview.patterns import ALLOWED_KEYS, MAX_QUANTITY, QUANTITY_RE, SKU_RE


def classify_input(raw: object) -> str | None:
    """Return the first failing category, or None when the row may reach the form.

    Precedence is non-dict, unknown key, missing key, bad SKU, then bad quantity.
    Bool, int, float, and None fail the type checks. Strings must match the
    whole pattern, so surrounding whitespace is not trimmed here.
    """
    if not isinstance(raw, dict):
        return INVALID_INPUT
    keys = set(raw)
    if not keys <= ALLOWED_KEYS:
        return EXTRA_FIELD
    if keys != ALLOWED_KEYS:
        return MISSING_FIELD
    sku = raw["sku"]
    quantity = raw["quantity"]
    if type(sku) is not str or SKU_RE.fullmatch(sku) is None:
        return INVALID_SKU
    if type(quantity) is not str or QUANTITY_RE.fullmatch(quantity) is None:
        return INVALID_QUANTITY
    if int(quantity) > MAX_QUANTITY:
        return INVALID_QUANTITY
    return None
