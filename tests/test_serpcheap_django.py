import io
import json
import unittest

from django.core.cache import caches
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase

from serpcheap_django import get_client, serpcheap
from serpcheap_django.client import reset_client
from serpcheap_django.conf import get_config

from ._harness import Server, json_body

SEARCH_BODY = {
    "search": "best running shoes",
    "page": 1,
    "organic": [
        {"position": 1, "title": "Nike", "link": "https://nike.test"},
        {"position": 2, "title": "Adidas", "link": "https://adidas.test"},
    ],
}
SCRAPE_BODY = {"url": "https://example.test", "title": "Example", "content": "hello"}
RANK_BODY = {
    "url": "nike.test",
    "search": "best running shoes",
    "gl": "us",
    "match_type": "domain",
    "pages_scanned": 1,
    "found": True,
    "rank": 1,
    "matches": [{"rank": 1, "page": 1, "position_on_page": 1, "link": "https://nike.test", "title": "Nike"}],
}


def responder(recorder, raw):
    if recorder.path == "/v1/search":
        return 200, json_body(SEARCH_BODY), None
    if recorder.path == "/v1/scrape":
        return 200, json_body(SCRAPE_BODY), None
    if recorder.path == "/v1/rank":
        return 200, json_body(RANK_BODY), None
    return 404, json_body({"error": {"code": "not_found", "message": "no route"}}), None


class ServerCase(SimpleTestCase):
    def setUp(self):
        self.server = Server(responder)
        self.server.__enter__()
        self.addCleanup(self.server.__exit__)
        caches["default"].clear()
        caches["other"].clear()
        reset_client()
        self.addCleanup(reset_client)

    def cfg(self, **over):
        conf = {"API_KEY": "k", "BASE_URL": self.server.base_url, "MAX_RETRIES": 0}
        conf.update(over)
        return self.settings(SERPCHEAP=conf)


class ConfTests(SimpleTestCase):
    def test_defaults_when_unset(self):
        with self.settings(SERPCHEAP={}):
            conf = get_config()
        self.assertIsNone(conf["API_KEY"])
        self.assertEqual(conf["BASE_URL"], "https://api.serp.cheap")
        self.assertEqual(conf["TIMEOUT_MS"], 15000)
        self.assertEqual(conf["CACHE"], {"ENABLED": True, "ALIAS": "default", "TTL": 3600})

    def test_user_overrides_merge(self):
        with self.settings(SERPCHEAP={"API_KEY": "x", "CACHE": {"TTL": 60}}):
            conf = get_config()
        self.assertEqual(conf["API_KEY"], "x")
        self.assertEqual(conf["CACHE"]["TTL"], 60)
        self.assertTrue(conf["CACHE"]["ENABLED"])

    def test_missing_api_key_raises(self):
        with self.settings(SERPCHEAP={}):
            reset_client()
            with self.assertRaises(ImproperlyConfigured):
                get_client()
            reset_client()


class ClientTests(ServerCase):
    def test_search_returns_parsed_results(self):
        with self.cfg():
            res = get_client().search("best running shoes", gl="us")
        self.assertEqual(res.organic[0].title, "Nike")
        self.assertEqual(self.server.recorder.hits, 1)

    def test_results_are_cached_by_default(self):
        with self.cfg():
            c = get_client()
            c.search("shoes")
            c.search("shoes")
        self.assertEqual(self.server.recorder.hits, 1)

    def test_distinct_queries_hit_separately(self):
        with self.cfg():
            c = get_client()
            c.search("shoes")
            c.search("boots")
        self.assertEqual(self.server.recorder.hits, 2)

    def test_caching_can_be_disabled(self):
        with self.cfg(CACHE={"ENABLED": False}):
            c = get_client()
            c.search("shoes")
            c.search("shoes")
        self.assertEqual(self.server.recorder.hits, 2)

    def test_alternate_cache_alias(self):
        with self.cfg(CACHE={"ALIAS": "other"}):
            get_client().search("shoes")
        self.assertEqual(len(caches["other"]._cache), 1)
        self.assertEqual(len(caches["default"]._cache), 0)

    def test_raw_client_bypasses_cache(self):
        with self.cfg():
            c = get_client()
            c.client.search("shoes")
            c.client.search("shoes")
        self.assertEqual(self.server.recorder.hits, 2)

    def test_scrape_and_rank(self):
        with self.cfg():
            c = get_client()
            self.assertEqual(c.scrape("https://example.test").title, "Example")
            self.assertEqual(c.rank("nike.test", "best running shoes").rank, 1)

    def test_lazy_proxy(self):
        with self.cfg():
            res = serpcheap.search("shoes")
        self.assertEqual(res.organic[0].title, "Nike")

    def test_get_client_memoizes(self):
        with self.cfg():
            self.assertIs(get_client(), get_client())


class CommandTests(ServerCase):
    def test_table_output(self):
        out = io.StringIO()
        with self.cfg():
            call_command("serpcheap_search", "best running shoes", stdout=out)
        text = out.getvalue()
        self.assertIn("1. Nike", text)
        self.assertIn("https://adidas.test", text)

    def test_json_output(self):
        out = io.StringIO()
        with self.cfg():
            call_command("serpcheap_search", "shoes", "--json", "--gl", "br", "--page", "2", stdout=out)
        data = json.loads(out.getvalue())
        self.assertEqual(data[0]["title"], "Nike")

    def test_api_error_becomes_command_error(self):
        with self.cfg(BASE_URL="http://127.0.0.1:1"):
            with self.assertRaises(CommandError):
                call_command("serpcheap_search", "shoes")


if __name__ == "__main__":
    unittest.main()
