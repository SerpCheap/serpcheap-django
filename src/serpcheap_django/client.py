import hashlib
import json
import threading

from django.core.cache import caches
from django.core.exceptions import ImproperlyConfigured
from serpcheap import SerpCheap

from .conf import get_config

_lock = threading.Lock()
_instance = None


class CachedSerpCheap:
    """Wraps the SDK client, caching search/scrape/rank results via Django's cache."""

    def __init__(self, client, store, ttl):
        self._client = client
        self._store = store
        self._ttl = ttl

    @property
    def client(self):
        return self._client

    def search(self, q, **opts):
        return self._remember("search", (q, opts), lambda: self._client.search(q, **opts))

    def scrape(self, url, **opts):
        return self._remember("scrape", (url, opts), lambda: self._client.scrape(url, **opts))

    def rank(self, url, q, **opts):
        return self._remember("rank", (url, q, opts), lambda: self._client.rank(url, q, **opts))

    def _remember(self, kind, parts, factory):
        if self._store is None:
            return factory()
        raw = json.dumps(parts, sort_keys=True, default=repr)
        key = "serpcheap:%s:%s" % (kind, hashlib.md5(raw.encode("utf-8")).hexdigest())
        hit = self._store.get(key)
        if hit is not None:
            return hit
        value = factory()
        self._store.set(key, value, self._ttl)
        return value


def build_client():
    conf = get_config()
    if not conf["API_KEY"]:
        raise ImproperlyConfigured(
            "SERPCHEAP['API_KEY'] is not set. Get a key at https://app.serp.cheap."
        )
    client = SerpCheap(
        conf["API_KEY"],
        base_url=conf["BASE_URL"],
        timeout_ms=conf["TIMEOUT_MS"],
        max_retries=conf["MAX_RETRIES"],
    )
    cache = conf["CACHE"]
    store = caches[cache["ALIAS"]] if cache["ENABLED"] else None
    return CachedSerpCheap(client, store, cache["TTL"])


def get_client():
    global _instance
    if _instance is None:
        with _lock:
            if _instance is None:
                _instance = build_client()
    return _instance


def reset_client(**kwargs):
    global _instance
    with _lock:
        _instance = None
