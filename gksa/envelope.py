"""Compact Parallel Responses API envelopes for LLM consumption.

A ``web_research``/Responses API envelope is a large JSON object whose
``output`` array mixes ``web_search_call`` items (the search trail) with one
``message`` item (the answer). Reading the raw envelope into a model's context
wastes tokens: the envelope is typically 3-5x larger than the answer because
search entries repeat queries and metadata. This module is the standard
processing tool for these files: it extracts the answer text, its URL
citations, and a compact search trail (queries run, pages opened), discarding
everything else.

Use as a library (``compact_response``) or as a CLI::

    python -m gksa.envelope response.json [more.json ...]

The CLI writes ``<name>.compact.json`` next to each input file and prints the
paths. Generic JSON tools (jq, gron, jmespath) can slice these envelopes too,
but they do not know the schema; this extractor does, so agents get a stable,
minimal shape regardless of envelope size.
"""

import json
import sys
from pathlib import Path


def _compact_search_call(item: dict) -> dict:
    action = item.get("action")
    if not isinstance(action, dict):
        return {}
    kind = action.get("type")
    if kind == "search":
        queries = action.get("queries")
        if not isinstance(queries, list):
            queries = [action["query"]] if isinstance(action.get("query"), str) else []
        return {"type": "search", "queries": [q for q in queries if isinstance(q, str)]}
    if kind == "open_page":
        return {"type": "open_page", "url": action.get("url")}
    return {"type": kind} if isinstance(kind, str) else {}


def compact_response(data: dict) -> dict:
    """Return the compact form of one Responses API envelope.

    Keys: ``id``, ``answer`` (final message text), ``citations`` (every
    annotation occurrence as ``{title, url, start_index, end_index}`` when
    positional, so the passage each source supports stays identifiable), and
    ``search_trail`` (ordered compact entries for each search/open_page
    action). Envelopes without a list ``output`` are returned unchanged under
    ``answer``-less shape so callers can detect malformed input.
    """
    compact = {"id": data.get("id"), "answer": None, "citations": [], "search_trail": []}
    output = data.get("output")
    if not isinstance(output, list):
        return compact
    for item in output:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "web_search_call":
            entry = _compact_search_call(item)
            if entry:
                compact["search_trail"].append(entry)
        elif item.get("type") == "message":
            blocks = [
                content for content in item.get("content") or []
                if isinstance(content, dict) and isinstance(content.get("text"), str)
            ]
            parts = []
            offset = 0
            for content in blocks:
                parts.append(content["text"])
                for annotation in content.get("annotations") or []:
                    if not isinstance(annotation, dict):
                        continue
                    url = annotation.get("url")
                    if not isinstance(url, str):
                        continue
                    citation = {"title": annotation.get("title"), "url": url}
                    if isinstance(annotation.get("start_index"), int) and isinstance(annotation.get("end_index"), int):
                        citation["start_index"] = annotation["start_index"] + offset
                        citation["end_index"] = annotation["end_index"] + offset
                    compact["citations"].append(citation)
                offset += len(content["text"]) + 2
            if parts:
                compact["answer"] = "\n\n".join(parts)
    return compact


def compact_file(path, data=None) -> Path:
    source = Path(path)
    if data is None:
        data = json.loads(source.read_text(encoding="utf-8"))
    compact = compact_response(data)
    target = source.with_suffix(".compact.json")
    target.write_text(json.dumps(compact, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    loaded = []
    failures = 0
    for name in args:
        try:
            loaded.append((name, json.loads(Path(name).read_text(encoding="utf-8"))))
        except (OSError, ValueError) as exc:
            print(f"{name}: skipped unreadable or malformed input ({exc})", file=sys.stderr)
            failures += 1
    for name, data in loaded:
        print(compact_file(name, data))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
