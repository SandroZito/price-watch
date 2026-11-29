import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import watch


class CompactRecordTest(unittest.TestCase):
    def test_old_bucket_without_sum_can_be_updated(self):
        now = datetime.now(timezone.utc)
        old = (now - timedelta(days=10)).date().isoformat()
        record = {
            "points": [
                {"t": (now - timedelta(days=10)).isoformat(), "price": 10.0},
                {"t": now.isoformat(), "price": 12.0},
            ],
            "daily": [{"d": old, "min": 10.0, "max": 10.0, "n": 2, "avg": 10.0}],
        }
        watch.compact_record(record, now)
        bucket = next(d for d in record["daily"] if d["d"] == old)
        self.assertEqual(bucket["n"], 3)
        self.assertEqual(bucket["avg"], 10.0)


    def test_bucket_with_sum_but_no_avg_is_safe(self):
        now = datetime.now(timezone.utc)
        old = (now - timedelta(days=10)).date().isoformat()
        record = {
            "points": [
                {"t": (now - timedelta(days=10)).isoformat(), "price": 10.0},
                {"t": now.isoformat(), "price": 12.0},
            ],
            "daily": [{"d": old, "min": 10.0, "max": 10.0, "n": 1, "sum": 10.0}],
        }
        watch.compact_record(record, now)
        bucket = next(d for d in record["daily"] if d["d"] == old)
        self.assertEqual(bucket["n"], 2)
        self.assertEqual(bucket["avg"], 10.0)


class ErrorNoiseTest(unittest.TestCase):
    def test_failed_product_does_not_send_individual_error(self):
        cfg = {
            "products": [{"id": "x", "name": "Produit X", "url": "https://x.be/p"}],
            "settings": {"digest_hour_utc": 99, "report_mode": "changes"},
        }
        history = {"products": {}, "last_digest": "2099-01-01"}
        with (
            patch.object(watch, "load_credentials"),
            patch.object(watch, "load_config", return_value=cfg),
            patch.object(watch, "load_history", return_value=history),
            patch.object(watch, "save_history"),
            patch.object(watch, "fetch_page", side_effect=RuntimeError("403 Forbidden")),
            patch.object(watch, "telegram") as tg,
            patch.dict("os.environ", {}, clear=True),
        ):
            watch.check_once()
        texts = [call.args[0] for call in tg.call_args_list]
        self.assertFalse(any("❌" in t for t in texts), texts)


if __name__ == "__main__":
    unittest.main()
