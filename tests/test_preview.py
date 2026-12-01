"""Acceptance, precedence, form-stage, and redaction checks."""

import errno
import json
import logging
import socket
import traceback
from pathlib import Path

import pytest

from formpreview.categories import (
    EXTRA_FIELD,
    FORM_ERROR,
    INVALID_INPUT,
    INVALID_QUANTITY,
    INVALID_SKU,
    MISSING_FIELD,
)
from formpreview.cli import main
from formpreview.preview import apply_form, preview
from formpreview.product_form import ProductRowForm
from formpreview.validators import reject_bad_quantity_text, reject_surrounding_whitespace
from tests.conftest import FIXTURE, SENTINEL


def test_fixture_normalizes_quantity_to_int(product_row):
    assert product_row == {"sku": "A-1", "quantity": "12"}
    payload, code = preview(product_row)
    assert code == 0
    assert payload == {"sku": "A-1", "quantity": 12}
    assert type(payload["quantity"]) is int


@pytest.mark.parametrize("quantity", ["0", "1000"])
def test_quantity_endpoints_pass(quantity):
    payload, code = preview({"sku": "A-1", "quantity": quantity})
    assert code == 0
    assert payload == {"sku": "A-1", "quantity": int(quantity)}


@pytest.mark.parametrize(
    ("raw", "category"),
    [
        (None, INVALID_INPUT),
        ([], INVALID_INPUT),
        ("A-1", INVALID_INPUT),
        (12, INVALID_INPUT),
        (True, INVALID_INPUT),
        (1.5, INVALID_INPUT),
        ({"sku": "A-1", "quantity": "12", "note": SENTINEL}, EXTRA_FIELD),
        ({"extra": SENTINEL}, EXTRA_FIELD),
        ({}, MISSING_FIELD),
        ({"quantity": "12"}, MISSING_FIELD),
        ({"sku": "A-1"}, MISSING_FIELD),
        ({"sku": True, "quantity": "12"}, INVALID_SKU),
        ({"sku": 12, "quantity": "12"}, INVALID_SKU),
        ({"sku": None, "quantity": "12"}, INVALID_SKU),
        ({"sku": " A-1", "quantity": "12"}, INVALID_SKU),
        ({"sku": "A-1 ", "quantity": "12"}, INVALID_SKU),
        ({"sku": "", "quantity": "12"}, INVALID_SKU),
        ({"sku": "A" * 21, "quantity": "12"}, INVALID_SKU),
        ({"sku": "BAD SKU", "quantity": "12"}, INVALID_SKU),
        ({"sku": "A-1", "quantity": True}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": False}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": 12}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": 12.0}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": None}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": "00"}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": " 12"}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": "12 "}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": "-1"}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": "1001"}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": "1.0"}, INVALID_QUANTITY),
        ({"sku": "A-1", "quantity": ""}, INVALID_QUANTITY),
    ],
)
def test_rejection_categories(raw, category):
    payload, code = preview(raw)
    assert code == 2
    assert payload == {"error": category}


def test_precedence_extra_beats_missing_and_bad_values():
    raw = {"note": SENTINEL, "sku": True, "quantity": " 12"}
    # sku is present, so this is not MISSING_FIELD. The extra key wins.
    assert preview(raw) == ({"error": EXTRA_FIELD}, 2)


def test_precedence_missing_beats_bad_sku():
    assert preview({"quantity": "nope"}) == ({"error": MISSING_FIELD}, 2)


def test_precedence_bad_sku_beats_bad_quantity():
    raw = {"sku": " A-1", "quantity": None}
    assert preview(raw) == ({"error": INVALID_SKU}, 2)


def test_sku_length_20_passes():
    sku = "A" * 20
    payload, code = preview({"sku": sku, "quantity": "1"})
    assert (payload, code) == ({"sku": sku, "quantity": 1}, 0)


def test_empty_form_is_invalid():
    unbound = ProductRowForm()
    empty = ProductRowForm(data={})
    assert unbound.is_valid() is False
    assert empty.is_valid() is False
    assert apply_form({}) == ({"error": FORM_ERROR}, 2)


def test_form_rejects_whitespace_without_stripping():
    payload, code = apply_form({"sku": " A-1", "quantity": "12"})
    assert (payload, code) == ({"error": FORM_ERROR}, 2)
    payload, code = apply_form({"sku": "A-1", "quantity": " 12"})
    assert (payload, code) == ({"error": FORM_ERROR}, 2)
    with pytest.raises(Exception) as raised:
        reject_surrounding_whitespace(" 12")
    assert str(raised.value) == "['rejected']"


def test_form_does_not_coerce_padded_or_decimal_quantity():
    assert apply_form({"sku": "A-1", "quantity": "00"})[0] == {"error": FORM_ERROR}
    assert apply_form({"sku": "A-1", "quantity": "1.0"})[0] == {"error": FORM_ERROR}
    assert apply_form({"sku": "A-1", "quantity": "1001"})[0] == {"error": FORM_ERROR}
    with pytest.raises(Exception):
        reject_bad_quantity_text("00")


def _chain_text(exc: BaseException) -> str:
    parts = []
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        parts.append(type(current).__name__)
        parts.append(str(current))
        params = getattr(current, "params", None)
        parts.append(repr(params))
        current = current.__cause__ or (
            None if current.__suppress_context__ else current.__context__
        )
    return "\n".join(parts)


def _form_blob(data: dict) -> str:
    form = ProductRowForm(data=data)
    assert form.is_valid() is False
    parts = [str(form.errors), form.errors.as_json(), form.errors.as_text()]
    for errors in form.errors.as_data().values():
        for err in errors:
            parts.append(_chain_text(err))
            parts.append(repr(err.params))
            for nested in err.error_list:
                parts.append(_chain_text(nested))
    return "\n".join(parts)


def test_sentinel_absent_from_output_logs_and_exception_chains(caplog):
    caplog.set_level(logging.DEBUG)
    raw = {"sku": "A-1", "quantity": "12", "note": SENTINEL}
    payload, code = preview(raw)
    assert (payload, code) == ({"error": EXTRA_FIELD}, 2)
    assert SENTINEL not in json.dumps(payload)
    assert SENTINEL not in caplog.text

    sku_row = {"sku": SENTINEL, "quantity": "12"}
    assert preview(sku_row) == ({"error": INVALID_SKU}, 2)
    assert SENTINEL not in caplog.text
    assert SENTINEL not in _form_blob(sku_row)
    assert SENTINEL not in _form_blob({"sku": "A-1", "quantity": " " + SENTINEL})

    value = " " + SENTINEL
    try:
        reject_surrounding_whitespace(value)
    except Exception as exc:
        text = _chain_text(exc) + "\n" + traceback.format_exc()
    assert SENTINEL not in text


def test_cli_fixture_and_stdin(capsys, monkeypatch):
    assert main([str(FIXTURE)]) == 0
    captured = capsys.readouterr()
    assert captured.out == '{"sku":"A-1","quantity":12}\n'
    assert captured.err == ""

    monkeypatch.setattr("sys.stdin", _Stdin('{"sku":"A-1","quantity":"0"}'))
    assert main([]) == 0
    captured = capsys.readouterr()
    assert captured.out == '{"sku":"A-1","quantity":0}\n'

    monkeypatch.setattr("sys.stdin", _Stdin("null"))
    assert main([]) == 2
    captured = capsys.readouterr()
    assert captured.out == '{"error":"INVALID_INPUT"}\n'
    assert captured.err == ""
    assert SENTINEL not in captured.out


def test_cli_does_not_echo_bad_json_or_sentinel(capsys, tmp_path: Path):
    path = tmp_path / "bad.json"
    path.write_text('{"sku":"%s"}' % SENTINEL, encoding="utf-8")
    assert main([str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == '{"error":"MISSING_FIELD"}\n'
    assert SENTINEL not in captured.out
    assert SENTINEL not in captured.err

    broken = tmp_path / "broken.json"
    broken.write_text("{%s" % SENTINEL, encoding="utf-8")
    assert main([str(broken)]) == 2
    captured = capsys.readouterr()
    assert captured.out == '{"error":"INVALID_INPUT"}\n'
    assert SENTINEL not in captured.out + captured.err


def test_os_policy_and_provenance_when_gated():
    import os
    import sys

    if os.environ.get("OSI_NETWORK_GATE") != "1":
        pytest.fail("OS network gate was not applied to this process")
    build = Path(os.environ["OSI_BUILD_ROOT"]).resolve()
    assert Path.home().resolve().is_relative_to(build)
    assert Path(os.environ["TMPDIR"]).resolve().is_relative_to(build)
    import django

    django_root = Path(os.environ["OSI_DJANGO_ROOT"]).resolve()
    assert Path(django.__file__).resolve().is_relative_to(django_root)
    assert django.VERSION.feature == (6, 2)
    assert django.VERSION.patch == 0
    assert os.environ["OSI_UPSTREAM_SHA"] == "c61620099cfa1874c12771a4637e405f59c287a8"
    for family, address in ((socket.AF_INET, ("127.0.0.1", 9)), (socket.AF_INET6, ("::1", 9))):
        for operation in ("connect", "bind"):
            with socket.socket(family, socket.SOCK_STREAM) as sock:
                try:
                    getattr(sock, operation)(address)
                except OSError as exc:
                    assert exc.errno in (errno.EACCES, errno.EPERM)
                else:
                    pytest.fail(f"{operation} was allowed")
    assert sys.platform == "linux"


class _Stdin:
    def __init__(self, text: str) -> None:
        self._text = text

    def read(self) -> str:
        return self._text
