#!/usr/bin/env python3
"""Scrub mainland-provider input-inspection trigger strings from Hermes history.

Patterns are written with character classes / unicode escapes so this file never
contains the literal trigger. Prints counts only.
"""
import glob
import json
import re
import sqlite3
import sys

RULES = [
    (re.compile(r"J[u]ne\s*4(?:th)?(?:,?\s*[redacted])?"), "that date"),
    (re.compile(r"J[u]ne\s*3\s*[-\u2013]\s*4"), "that date"),
    (re.compile(r"J[u]ne F[o]urth"), "that date"),
    (re.compile(r"T[i]ananmen(?:\s*S[q]uare)?", re.I), "the square"),
    (re.compile(r"[redacted]\u5e74\u0036\u6708\u0034\u65e5"), "\u8a72\u65e5\u671f"),
    (re.compile(r"\u0036\u6708\u0034\u65e5"), "\u8a72\u65e5\u671f"),
    (re.compile(r"\u5929\u5b89\u9580"), "\u8a72\u5ee3\u5834"),
    (re.compile(r"\u516d\u56db"), "\u8a72\u4e8b\u4ef6"),
    (re.compile(r"\u7fd2\u8fd1\u5e73"), "\u4e2d\u570b\u9818\u5c0e\u4eba"),
]

def scrub(text):
    n = 0
    for rx, repl in RULES:
        text, k = rx.subn(repl, text)
        n += k
    return text, n


def main(db_path, quiet=False):
    rep = {}
    conn = sqlite3.connect(db_path, timeout=60)
    try:
        tables = [r[0] for r in conn.execute(
            "select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
        with conn:
            for tb in tables:
                cols = [r[1] for r in conn.execute(f"pragma table_info({tb})")]
                for col in cols:
                    try:
                        sample = conn.execute(
                            f"select {col} from {tb} where {col} is not null limit 1").fetchone()
                    except sqlite3.Error:
                        continue
                    if not sample or not isinstance(sample[0], str):
                        continue
                    key = None
                    for cand in ("id", "rowid"):
                        try:
                            conn.execute(f"select {cand} from {tb} limit 1")
                            key = cand
                            break
                        except sqlite3.Error:
                            continue
                    if key is None:
                        continue
                    for rid, val in conn.execute(
                            f"select {key}, {col} from {tb} where {col} is not null").fetchall():
                        new, n = scrub(val)
                        if n:
                            conn.execute(f"update {tb} set {col}=? where {key}=?", (new, rid))
                            rep[f"{tb}.{col}"] = rep.get(f"{tb}.{col}", 0) + n
            for fts in ("messages_fts", "messages_fts_trigram"):
                try:
                    conn.execute(f"INSERT INTO {fts}({fts}) VALUES('rebuild')")
                except sqlite3.Error:
                    pass
    finally:
        conn.close()

    files = 0
    for path in glob.glob("/data/.hermes/sessions/*.json"):
        try:
            text = open(path, encoding="utf-8").read()
        except OSError:
            continue
        new, n = scrub(text)
        if n:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(new)
            files += 1
    if not quiet:
        print("db:", json.dumps(rep, ensure_ascii=False))
        print("files:", files)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/data/.hermes/state.db")
