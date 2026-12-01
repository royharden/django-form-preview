"""Django form for one product row. Whitespace is rejected, not stripped."""

from formpreview.django_setup import configure_django

configure_django()

from django import forms

from formpreview.validators import (
    FIXED_MESSAGE,
    reject_bad_quantity_text,
    reject_bad_sku,
    reject_surrounding_whitespace,
)

_MESSAGES = {
    "required": FIXED_MESSAGE,
    "invalid": FIXED_MESSAGE,
    "whitespace": FIXED_MESSAGE,
    "max_value": FIXED_MESSAGE,
    "min_value": FIXED_MESSAGE,
    "max_length": FIXED_MESSAGE,
    "min_length": FIXED_MESSAGE,
}


class SkuField(forms.CharField):
    def __init__(self) -> None:
        super().__init__(required=True, strip=False, error_messages=_MESSAGES)
        # Drop MaxLengthValidator and ProhibitNullCharactersValidator. Their
        # params can carry the submitted text. These two do not.
        self.validators = [reject_surrounding_whitespace, reject_bad_sku]

    def to_python(self, value):
        if value in self.empty_values:
            return ""
        if type(value) is not str:
            raise forms.ValidationError(FIXED_MESSAGE, code="invalid") from None
        return value


class QuantityField(forms.IntegerField):
    def __init__(self) -> None:
        super().__init__(required=True, error_messages=_MESSAGES)
        # Drop MinValueValidator and MaxValueValidator. They store the raw
        # number in ValidationError params.
        self.validators = [reject_surrounding_whitespace, reject_bad_quantity_text]

    def clean(self, value):
        # IntegerField.to_python turns " 12" into 12 and "00" into 0 before
        # validators run. Judge the original text first, then convert.
        reject_surrounding_whitespace(value)
        reject_bad_quantity_text(value)
        return int(value)


class ProductRowForm(forms.Form):
    sku = SkuField()
    quantity = QuantityField()
