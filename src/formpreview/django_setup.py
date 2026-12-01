"""In-process Django settings with no database connection and no telemetry."""

_CONFIGURED = False


def configure_django() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    import django
    from django.conf import settings

    if not settings.configured:
        settings.configure(
            SECRET_KEY="synthetic-offline-not-a-credential",
            DEBUG=False,
            ALLOWED_HOSTS=[],
            USE_I18N=False,
            USE_TZ=True,
            DATABASES={
                "default": {
                    "ENGINE": "django.db.backends.sqlite3",
                    "NAME": ":memory:",
                }
            },
            INSTALLED_APPS=[],
            LOGGING_CONFIG=None,
            LOGGING={},
            CACHES={
                "default": {
                    "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                }
            },
        )
    django.setup()
    _CONFIGURED = True
