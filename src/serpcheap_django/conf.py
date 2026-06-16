from django.conf import settings

DEFAULTS = {
    "API_KEY": None,
    "BASE_URL": "https://api.serp.cheap",
    "TIMEOUT_MS": 15000,
    "MAX_RETRIES": 2,
    "CACHE": {"ENABLED": True, "ALIAS": "default", "TTL": 3600},
}


def get_config():
    user = getattr(settings, "SERPCHEAP", {}) or {}
    conf = {k: user.get(k, v) for k, v in DEFAULTS.items() if k != "CACHE"}
    cache = dict(DEFAULTS["CACHE"])
    cache.update(user.get("CACHE", {}) or {})
    conf["CACHE"] = cache
    return conf
