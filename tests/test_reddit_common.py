import unittest
import xml.etree.ElementTree as ET

from content_pipeline.providers.reddit.common import normalize_api_post, normalize_rss_entry, parse_comment_listing


class RedditCommonTest(unittest.TestCase):
    def test_normalize_api_post(self):
        item = normalize_api_post(
            {
                "name": "t3_abc",
                "title": "Post title",
                "score": 42,
                "author": "alice",
                "num_comments": 3,
                "permalink": "/r/python/comments/abc/post_title/",
                "url": "https://example.com/post",
                "selftext": "Body text",
                "subreddit": "python",
            },
            "python",
        )
        self.assertEqual(item.title, "Post title")
        self.assertEqual(item.metrics["score"], 42)
        self.assertEqual(item.source_ref.fetch_mode, "api")

    def test_normalize_rss_entry(self):
        xml_text = """
        <entry xmlns=\"http://www.w3.org/2005/Atom\">
          <title>RSS title</title>
          <link href=\"https://www.reddit.com/r/python/comments/xyz/rss_title/\" />
          <author><name>/u/bob</name></author>
          <category term=\"python\" label=\"r/python\" />
          <summary><![CDATA[<p>Hello world</p>]]></summary>
        </entry>
        """
        entry = ET.fromstring(xml_text)
        item = normalize_rss_entry(entry, "python")
        self.assertEqual(item.title, "RSS title")
        self.assertEqual(item.author, "bob")
        self.assertEqual(item.metadata["source"], "rss")

    def test_parse_comment_listing(self):
        payload = [
            {},
            {
                "data": {
                    "children": [
                        {"kind": "t1", "data": {"name": "t1_1", "author": "alice", "score": 5, "body": "hello"}},
                        {"kind": "more", "data": {}},
                        {"kind": "t1", "data": {"name": "t1_2", "author": "bob", "score": 9, "body": "world"}},
                    ]
                }
            },
        ]
        comments = parse_comment_listing(payload, limit=2)
        self.assertEqual([comment.author for comment in comments], ["bob", "alice"])
