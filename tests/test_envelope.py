import json
import tempfile
import unittest
from pathlib import Path

from gksa.envelope import compact_file, compact_response, main


def envelope():
    return {
        "id": "resp_1",
        "output": [
            {"type": "web_search_call", "status": "completed",
             "action": {"type": "search", "queries": ["daniel authorship", "danielbuch verfasser"],
                        "query": "daniel authorship", "sources": None},
             "extra_noise": {"large": "x" * 1000}},
            {"type": "web_search_call", "status": "completed",
             "action": {"type": "open_page", "url": "https://example.org/a"}},
            {"type": "message", "content": [
                {"text": "The answer.",
                 "annotations": [
                     {"type": "url_citation", "title": "A", "url": "https://example.org/a",
                      "start_index": 0, "end_index": 5},
                     {"type": "url_citation", "title": "A", "url": "https://example.org/a",
                      "start_index": 6, "end_index": 9},
                     {"type": "url_citation", "title": "B", "url": "https://example.org/b"},
                 ]},
            ]},
        ],
    }


class EnvelopeTest(unittest.TestCase):
    def test_compact_response_extracts_answer_citations_and_trail(self):
        compact = compact_response(envelope())
        self.assertEqual(compact["id"], "resp_1")
        self.assertEqual(compact["answer"], "The answer.")
        self.assertEqual(compact["citations"], [
            {"title": "A", "url": "https://example.org/a", "start_index": 0, "end_index": 5},
            {"title": "A", "url": "https://example.org/a", "start_index": 6, "end_index": 9},
            {"title": "B", "url": "https://example.org/b"},
        ])
        self.assertEqual(compact["search_trail"], [
            {"type": "search", "queries": ["daniel authorship", "danielbuch verfasser"]},
            {"type": "open_page", "url": "https://example.org/a"},
        ])
        self.assertNotIn("extra_noise", json.dumps(compact))

    def test_multi_block_citation_offsets_shift_into_combined_answer(self):
        data = {"id": "resp_m", "output": [
            {"type": "message", "content": [
                {"text": "First block.", "annotations": [
                    {"title": "A", "url": "https://example.org/a", "start_index": 0, "end_index": 5}]},
                {"text": "Second block.", "annotations": [
                    {"title": "B", "url": "https://example.org/b", "start_index": 0, "end_index": 6}]},
            ]},
        ]}
        compact = compact_response(data)
        self.assertEqual(compact["answer"], "First block.\n\nSecond block.")
        first, second = compact["citations"]
        self.assertEqual((first["start_index"], first["end_index"]), (0, 5))
        self.assertEqual((second["start_index"], second["end_index"]), (14, 20))
        self.assertEqual(compact["answer"][second["start_index"]:second["end_index"]], "Second")

    def test_compact_response_tolerates_missing_output(self):
        compact = compact_response({"id": "resp_x"})
        self.assertIsNone(compact["answer"])
        self.assertEqual(compact["citations"], [])
        self.assertEqual(compact["search_trail"], [])

    def test_cli_writes_compact_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "response.json"
            source.write_text(json.dumps(envelope()), encoding="utf-8")
            self.assertEqual(main([str(source)]), 0)
            compact = json.loads((Path(tmp) / "response.compact.json").read_text(encoding="utf-8"))
            self.assertEqual(compact["answer"], "The answer.")

    def test_cli_requires_arguments(self):
        self.assertEqual(main([]), 2)


if __name__ == "__main__":
    unittest.main()
