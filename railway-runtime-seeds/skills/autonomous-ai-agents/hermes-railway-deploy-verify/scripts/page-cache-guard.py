#!/usr/bin/env python3
"""Evict INACTIVE page cache so Railway stops billing file pages as RAM.

Files already live on the volume (/data); what costs money is the kernel's cached
copy in RAM. This walks candidate roots and drops the cache for files that are:
  * not mapped by any live process (mincore/fadvise only evicts unmapped pages anyway),
  * not recently modified (working-set guard, default 15 min),
  * at least --min-mb in size (scanning small files is not worth the I/O).
Nothing is deleted or moved; posix_fadvise(POSIX_FADV_DONTNEED) is read-only on the file.

Shipped in-repo at template_helpers/page_cache_guard.py, launched as an hourly
loop by start.sh (kill switch: PAGE_CACHE_GUARD=0).

Usage:
  page_cache_guard.py --once
  page_cache_guard.py --loop --interval 3600
Reports before/after from /sys/fs/cgroup/memory.stat so the saving is measured, not claimed.
"""
import argparse, os, sys, time, glob

DATA_ROOTS = ["/data/.hermes", "/data/work", "/data/.cache", "/opt/hermes"]
STAT = "/sys/fs/cgroup/memory.stat"


def file_cache_bytes():
    try:
        for line in open(STAT, encoding="utf-8", errors="replace"):
            if line.startswith("file "):
                return int(line.split()[1])
    except OSError:
        pass
    return None


def mapped_inodes():
    """(st_dev, st_ino) of every file mapped by a live process."""
    out = set()
    for maps in glob.glob("/proc/[0-9]*/maps"):
        try:
            with open(maps, "rb") as fh:
                for line in fh:
                    parts = line.split(None, 5)
                    if len(parts) < 6:
                        continue
                    path = parts[5].strip()
                    if not path.startswith(b"/"):
                        continue
                    try:
                        st = os.stat(path)
                        out.add((st.st_dev, st.st_ino))
                    except OSError:
                        pass
        except OSError:
            continue
    return out


def evict(roots, min_bytes, skip_recent, dry_run=False, verbose=False):
    mapped = mapped_inodes()
    now = time.time()
    candidates, skipped_mapped, skipped_recent = [], 0, 0
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root, onerror=lambda e: None):
            # never touch the guard's own runtime dirs
            dirnames[:] = [d for d in dirnames if d not in {"node_modules", "__pycache__"}]
            for name in filenames:
                p = os.path.join(dirpath, name)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                if not os.path.isfile(p) or st.st_size < min_bytes:
                    continue
                if (st.st_dev, st.st_ino) in mapped:
                    skipped_mapped += 1
                    continue
                if now - st.st_mtime < skip_recent:
                    skipped_recent += 1
                    continue
                candidates.append((st.st_size, p))

    candidates.sort(reverse=True)
    freed_target = sum(s for s, _ in candidates)
    done = 0
    for size, path in candidates:
        if dry_run:
            done += size
            continue
        try:
            fd = os.open(path, os.O_RDONLY)
        except OSError:
            continue
        try:
            try:
                os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
            except OSError:
                continue
            done += size
            if verbose:
                print(f"  evicted {size/1048576:8.1f} MB  {path}", flush=True)
        finally:
            os.close(fd)
    return {
        "candidates": len(candidates),
        "candidate_gb": round(freed_target / 1073741824, 2),
        "evicted_gb": round(done / 1073741824, 2),
        "skipped_mapped": skipped_mapped,
        "skipped_recent": skipped_recent,
        "dry_run": dry_run,
    }


def once(args):
    before = file_cache_bytes()
    t0 = time.time()
    stats = evict(args.roots, args.min_mb * 1048576, args.skip_recent_minutes * 60,
                  dry_run=args.dry_run, verbose=args.verbose)
    time.sleep(2)  # let the kernel settle before re-reading the counter
    after = file_cache_bytes()
    stats["elapsed_s"] = round(time.time() - t0, 1)
    if before is not None and after is not None:
        stats["cgroup_file_before_gb"] = round(before / 1073741824, 2)
        stats["cgroup_file_after_gb"] = round(after / 1073741824, 2)
        stats["measured_drop_gb"] = round((before - after) / 1073741824, 2)
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="one pass, print JSON stats")
    ap.add_argument("--loop", action="store_true", help="repeat every --interval seconds")
    ap.add_argument("--interval", type=int, default=3600)
    ap.add_argument("--min-mb", type=int, default=1, help="skip files smaller than this")
    ap.add_argument("--skip-recent-minutes", type=int, default=15,
                    help="working-set guard: leave files modified this recently alone")
    ap.add_argument("--roots", nargs="*", default=DATA_ROOTS)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    if a.loop:
        while True:
            s = once(a)
            print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), s, flush=True)
            time.sleep(a.interval)
    else:
        s = once(a)
        print(s, flush=True)


if __name__ == "__main__":
    main()
