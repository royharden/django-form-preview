"""Whole-string shapes checked before Django coerces anything."""

import re

ALLOWED_KEYS = frozenset({"sku", "quantity"})
SKU_RE = re.compile(r"\A[A-Za-z0-9-]{1,20}\Z")
QUANTITY_RE = re.compile(r"\A(?:0|[1-9][0-9]{0,3})\Z")
MAX_QUANTITY = 1000
