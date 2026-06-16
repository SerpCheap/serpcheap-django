import os
import sys

import django
from django.conf import settings

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "src"))

if not settings.configured:
    settings.configure(
        SECRET_KEY="test",
        INSTALLED_APPS=["serpcheap_django"],
        CACHES={
            "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
            "other": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "other"},
        },
        USE_TZ=True,
        DATABASES={},
    )
    django.setup()
