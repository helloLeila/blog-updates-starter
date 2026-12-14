import base64
import json
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import feedctl


NOW = datetime.fromisoformat("2026-12-14T12:30:00+08:00")
FEEDS = Path(__file__).resolve().parents[1] / "docs" / "feeds" / "v1"


def example(edition):
    return json.loads((FEEDS / f"{edition}.json").read_text(encoding="utf-8"))


def news_batch():
    batch = example("industry")
    batch.update(demo=False, updatedAt=NOW.isoformat())
    for index, item in enumerate(batch["news"]):
        item["url"] = f"https://github.com/releases/{index}"
    return batch


class BlogUpdatesTests(unittest.TestCase):
    def test_template_has_three_complete_labeled_feeds(self):
        for edition, count in (("distillation", 5), ("industry", 5), ("events", 3)):
            with self.subTest(edition=edition):
                batch = example(edition)
                self.assertTrue(batch["demo"])
                self.assertIsNone(batch["updatedAt"])
                self.assertEqual(len(batch[feedctl.EDITIONS[edition]]), count)
                with self.assertRaisesRegex(ValueError, "real batch"):
                    feedctl.validate(batch, edition, NOW)

    def test_news_requires_five_distinct_items(self):
        batch = news_batch()
        self.assertEqual(len(feedctl.validate(batch, "industry", NOW)["news"]), 5)
        batch["news"][1]["url"] = batch["news"][0]["url"]
        with self.assertRaisesRegex(ValueError, "distinct"):
            feedctl.validate(batch, "industry", NOW)
        batch["news"].pop()
        with self.assertRaisesRegex(ValueError, "5 to 200"):
            feedctl.validate(batch, "industry", NOW)

    def test_empty_event_batch_can_replace_demo(self):
        draft = {"updatedAt": NOW.isoformat(), "events": [], "privateNotes": "local"}
        published = feedctl.validate(draft, "events", NOW)
        self.assertEqual(published, {"schemaVersion": 1, "demo": False, "updatedAt": NOW.isoformat(), "events": []})

    def test_custom_repo_and_branch_replace_first_demo(self):
        batch = feedctl.validate(news_batch(), "industry", NOW)
        previous = {"sha": "prior", "content": base64.b64encode(json.dumps(example("industry")).encode()).decode()}
        with patch.object(feedctl, "run_json", return_value=previous) as read, \
                patch.object(feedctl, "gh", return_value={"commit": {"sha": "new"}}) as write:
            result = feedctl.publish("owner/blog", "updates", "industry", batch)
        path = "repos/owner/blog/contents/docs/feeds/v1/industry.json"
        read.assert_called_once_with(["gh", "api", "--method", "GET", path, "-f", "ref=updates"])
        self.assertEqual(result["commit"], "new")
        self.assertEqual(write.call_args.args[0], path)
        self.assertEqual(write.call_args.args[1]["branch"], "updates")
        self.assertEqual(json.loads(base64.b64decode(write.call_args.args[1]["content"])), batch)

    def test_verify_uses_the_owners_feed(self):
        batch = feedctl.validate(news_batch(), "industry", NOW)
        with patch.object(feedctl, "run_json", return_value=batch) as fetch:
            result = feedctl.verify("https://owner.github.io/blog/", "industry", batch)
        self.assertEqual(result["url"], "https://owner.github.io/blog/feeds/v1/industry.json")
        self.assertTrue(fetch.call_args.args[0][-1].startswith(result["url"] + "?batch="))
