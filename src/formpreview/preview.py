"""Preview pipeline: prevalidate, then the Django form, then a fixed result."""

import logging

from formpreview.categories import FORM_ERROR
from formpreview.prevalidate import classify_input
from formpreview.product_form import ProductRowForm

log = logging.getLogger("formpreview")


def apply_form(data: dict) -> tuple[dict, int]:
    """Run only the form stage. Failure is FORM_ERROR with no field values."""
    form = ProductRowForm(data=data)
    if not form.is_valid():
        return {"error": FORM_ERROR}, 2
    sku = form.cleaned_data["sku"]
    quantity = form.cleaned_data["quantity"]
    if type(sku) is not str or type(quantity) is not int:
        return {"error": FORM_ERROR}, 2
    return {"sku": sku, "quantity": quantity}, 0


def preview(raw: object) -> tuple[dict, int]:
    """Return ``(payload, exit_code)``. Logs the category only, never the row."""
    category = classify_input(raw)
    if category is not None:
        log.info("rejected category=%s", category)
        return {"error": category}, 2
    try:
        payload, code = apply_form(raw)
    except Exception:
        log.info("rejected category=%s", FORM_ERROR)
        return {"error": FORM_ERROR}, 2
    if code != 0:
        log.info("rejected category=%s", FORM_ERROR)
    else:
        log.info("accepted")
    return payload, code
