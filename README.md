# Django Form Preview

Preview one synthetic product row with Django Forms. The CLI reads JSON from
standard input or one file. It emits normalized JSON on success and a fixed
error category on failure. It runs in one process without a web server or
database connection.

- `sku` must contain 1–20 ASCII letters, digits or hyphens.
- `quantity` must be a decimal string from `"0"` through `"1000"`, without
  padding, a leading zero or whitespace. The preview returns it as an integer.
- Extra fields, missing fields and invalid values produce a category without
  echoing the rejected row.

## Run the example

Use Python 3.12 or later and Git. From the repository root, install the test
dependencies and check out the referenced Django development snapshot.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'asgiref==3.13.0' 'sqlparse==0.6.0' 'pytest==9.2.0'
git clone --no-checkout --filter=blob:none https://github.com/django/django.git .deps/django
git -C .deps/django checkout --detach c61620099cfa1874c12771a4637e405f59c287a8
export PYTHONPATH="$PWD/src:$PWD/.deps/django"
python -B -m formpreview tests/fixtures/product_row.json
```

The command prints `{"sku":"A-1","quantity":12}`. A rejected row exits with
status 2 and prints an object such as `{"error":"INVALID_QUANTITY"}`.

## Run the portable suite

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider -q \
  -k 'not os_policy_and_provenance_when_gated'
```

The original acceptance suite also has a Linux network-policy test. The
portable command covers the CLI, form validation and redaction without that
test, which requires a separate process-tree sandbox.

## Upstream source

This standalone study uses the public Forms API from [Django's pinned development snapshot](https://github.com/django/django/commit/c61620099cfa1874c12771a4637e405f59c287a8).
Django's preserved dependency notices are in [LICENSE-DJANGO](LICENSE-DJANGO)
and [LICENSE-DJANGO-PYTHON](LICENSE-DJANGO-PYTHON).
