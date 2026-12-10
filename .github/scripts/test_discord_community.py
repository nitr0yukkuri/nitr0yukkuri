"""Offline regression checks for the Discord card refresh."""
import importlib.util
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

spec = importlib.util.spec_from_file_location(
    "refresh", Path(__file__).with_name("update-discord-community.py")
)
refresh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(refresh)
verify_spec = importlib.util.spec_from_file_location(
    "verify", Path(__file__).with_name("verify-discord-publication.py")
)
verify = importlib.util.module_from_spec(verify_spec)
verify_spec.loader.exec_module(verify)


def response(count):
    return io.BytesIO(json.dumps({"approximate_member_count": count}).encode())


def http_error(code, headers=None):
    return HTTPError(refresh.URL, code, "test", headers, None)


class RefreshTest(unittest.TestCase):
    def test_retry_network_and_server_error(self):
        with patch.object(refresh, "urlopen", side_effect=[URLError("offline"), http_error(503), response(222)]) as request, patch.object(refresh.time, "sleep") as sleep:
            self.assertEqual(refresh.fetch_count(), 222)
            self.assertEqual(request.call_count, 3)
            self.assertEqual([c.args[0] for c in sleep.call_args_list], [2, 4])

    def test_retry_after(self):
        with patch.object(refresh, "urlopen", side_effect=[http_error(429, {"Retry-After": "3"}), response(222)]), patch.object(refresh.time, "sleep") as sleep:
            self.assertEqual(refresh.fetch_count(), 222)
            sleep.assert_called_once_with(3)

    def test_no_retry_for_permanent_error_or_long_rate_limit(self):
        for error in [http_error(404), http_error(429, {"Retry-After": "120"})]:
            with self.subTest(error=error), patch.object(refresh, "urlopen", side_effect=error) as request, patch.object(refresh.time, "sleep") as sleep:
                with self.assertRaises(HTTPError):
                    refresh.fetch_count()
                self.assertEqual(request.call_count, 1)
                sleep.assert_not_called()

    def test_retry_exhaustion(self):
        with patch.object(refresh, "urlopen", side_effect=URLError("offline")) as request, patch.object(refresh.time, "sleep"):
            with self.assertRaises(RuntimeError):
                refresh.fetch_count()
            self.assertEqual(request.call_count, 3)

    def test_freshness(self):
        now = datetime(2026, 12, 10, tzinfo=timezone.utc)
        def snapshot(age, source="discord"):
            return {"source": source, "count": 221, "updatedAt": (now - age).isoformat()}
        self.assertTrue(refresh.snapshot_fresh(snapshot(timedelta(hours=2)), now))
        self.assertFalse(refresh.snapshot_fresh(snapshot(timedelta(hours=3)), now))
        self.assertFalse(refresh.snapshot_fresh(snapshot(timedelta(minutes=-1)), now))
        self.assertFalse(refresh.snapshot_fresh(snapshot(timedelta(), "operator"), now))
        self.assertFalse(refresh.snapshot_fresh({"source": "discord", "updatedAt": "bad"}, now))
        self.assertIsNone(refresh.snapshot_text(221, now, snapshot(timedelta(minutes=89))))
        self.assertIsNotNone(refresh.snapshot_text(221, now, snapshot(timedelta(minutes=90))))
        self.assertIsNotNone(refresh.snapshot_text(222, now, snapshot(timedelta(minutes=1))))

    def test_failure_preserves_files_and_success_replaces_seed(self):
        with TemporaryDirectory() as tmp:
            svg = Path(tmp) / "card.svg"
            snapshot = Path(tmp) / "card.json"
            svg.write_text("old", encoding="utf-8")
            old = '{"count": 221, "source": "operator"}'
            snapshot.write_text(old, encoding="utf-8")
            with patch.object(refresh, "OUTPUT", svg), patch.object(refresh, "SNAPSHOT", snapshot):
                with patch.object(refresh, "fetch_count", side_effect=RuntimeError("offline")):
                    with self.assertRaises(RuntimeError):
                        refresh.main()
                self.assertEqual(svg.read_text(), "old")
                self.assertEqual(snapshot.read_text(), old)
                with patch.object(refresh, "fetch_count", return_value=222):
                    refresh.main()
                self.assertIn("222", svg.read_text())
                result = json.loads(snapshot.read_text())
                self.assertEqual(result["count"], 222)
                self.assertEqual(result["source"], "discord")


class PublicationTest(unittest.TestCase):
    def pair(self, count):
        return json.dumps({"count": count, "source": "discord"}), refresh.render(count)

    def test_pair_consistency(self):
        self.assertEqual(verify.verify_pair(*self.pair(1234)), 1234)
        snapshot, svg = self.pair(221)
        with self.assertRaises(ValueError):
            verify.verify_pair(snapshot, refresh.render(222))
        with self.assertRaises(ValueError):
            verify.verify_pair(snapshot, svg.replace(">221</text>", ">222</text>"))
        with self.assertRaises(ValueError):
            verify.verify_pair('{"count": 221, "source": "operator"}', svg)

    def test_cache_retry(self):
        old, new = self.pair(221), self.pair(230)
        with patch.object(verify, "read_public", side_effect=[*old, *new]), patch.object(verify.time, "sleep") as sleep:
            self.assertTrue(verify.check_ref("main", new))
            sleep.assert_called_once_with(5)

    def test_cache_timeout(self):
        old, new = self.pair(221), self.pair(230)
        with patch.object(verify, "read_public", side_effect=[*old, *old, *old]), patch.object(verify.time, "sleep"):
            self.assertFalse(verify.check_ref("main", new))


if __name__ == "__main__":
    unittest.main()
