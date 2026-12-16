#!/usr/bin/env python3
"""Evict INACTIVE page cache — billed RAM on Railway, pressure valve on flat-rate hosts.

Files already live on the volume (/data); what costs money is the kernel's cached
copy in RAM. This walks candidate roots and drops the cache for files that are:
  * not mapped by any live process (mincore/fadvise only evicts unmapped pages anyway),
  * not recently modified (working-set guard, default 15 min),
  * at least --min-mb in size (scanning small files is not worth the I/O).
Nothing is deleted or moved; posix_fadvise(POSIX_FADV_DONTNEED) is read-only on the file.

Two modes (--mode, default auto):
  * metered  — RAM is billed (Railway), so any idle cache costs money: evict each pass.
  * pressure — RAM is flat-rate but the cgroup limit still bites (self-hosted VPS):
               evict ONLY while cgroup memory.current is at or over --pressure-pct of
               memory.max. Below that, page cache is free working memory — leave it warm
               instead of throwing away a useful cache for no saving.
auto resolves to metered when Railway's runtime-injected markers are in the environment
(RAILWAY_SERVICE_ID / REPLICA_ID / ENVIRONMENT_ID / PROJECT_ID / DEPLOYMENT_ID — never
part of an env file, so a VPS run that copied RAILWAY_GIT_* does not match) and to
pressure otherwise.

Usage:
  page_cache_guard.py --once
  page_cache_guard.py --loop --interval 3600
Reports before/after from /sys/fs/cgroup/memory.stat so the saving is measured, not claimed.
"""
import argparse, os, sys, time, glob

DATA_ROOTS = ["/data/.hermes", "/data/work", "/data/.cache", "/opt/hermes"]
STAT = "/sys/fs/cgroup/memory.stat"
CGROUP_DIR = "/sys/fs/cgroup"
# Injected by the Railway runtime itself; absent from a VPS env file that copied
# RAILWAY_GIT_* / RAILWAY_PUBLIC_DOMAIN.
_METERED_MARKERS = ("RAILWAY_SERVICE_ID", "RAILWAY_REPLICA_ID",
                    "RAILWAY_ENVIRONMENT_ID", "RAILWAY_PROJECT_ID",
                    "RAILWAY_DEPLOYMENT_ID")


def _read_limit(path):
    """int bytes, or None when absent/unreadable/'max'."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read().strip()
    except OSError:
        return None
    if text == "max":
        return None
    try:
        return int(text)
    except ValueError:
        return None


def resolve_mode(requested="auto"):
    if requested in ("metered", "pressure"):
        return requested
    return "metered" if any(os.environ.get(m) for m in _METERED_MARKERS) else "pressure"


def memory_pressure():
    """(current_bytes, limit_bytes); limit None when the cgroup is unbounded."""
    current = _read_limit(CGROUP_DIR + "/memory.current")
    limit = _read_limit(CGROUP_DIR + "/memory.max")
    if limit is None:
        # unbounded cgroup (or v1): fall back to host MemTotal for the gate
        try:
            with open("/proc/meminfo", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("MemTotal:"):
                        limit = int(line.split()[1]) * 1024
                        break
        except (OSError, ValueError, IndexError):
            limit = None
    return current, limit


def over_pressure(current, limit, pct):
    if current is None or not limit:
        return True  # cannot measure -> keep the always-evict behaviour
    return current * 100 >= limit * pct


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
    mode = resolve_mode(args.mode)
    before = file_cache_bytes()
    if mode == "pressure":
        current, limit = memory_pressure()
        if not over_pressure(current, limit, args.pressure_pct):
            return {
                "mode": mode,
                "skipped": "below-pressure",
                "cgroup_used_gb": round(current / 1073741824, 2) if current is not None else None,
                "cgroup_limit_gb": round(limit / 1073741824, 2) if limit else None,
                "pressure_pct": args.pressure_pct,
            }
    t0 = time.time()
    stats = evict(args.roots, args.min_mb * 1048576, args.skip_recent_minutes * 60,
                  dry_run=args.dry_run, verbose=args.verbose)
    stats["mode"] = mode
    time.sleep(2)  # let the kernel settle before re-reading the counter
    after = file_cache_bytes()
    stats["elapsed_s"] = round(time.time() - t0, 1)
    if before is not None and after is not None:
        stats["cgroup_file_before_gb"] = round(before / 1073741824, 2)
        stats["cgroup_file_after_gb"] = round(after / 1073741824, 2)
        stats["measured_drop_gb"] = round((before - after) / 1073741824, 2)
    return stats


def next_sleep(args, stats):
    """Pressure mode polls quickly only while it is skipping.

    A short poll is cheap when the cgroup sits below the threshold (one file read).
    After a pass that actually ran (evicted), or when pressure could not be measured
    and the guard fell back to evicting, wait the full interval: a 15 s scan over the
    whole volume must not repeat every --pressure-poll seconds.
    """
    if stats.get("skipped") == "below-pressure":
        return min(args.interval, args.pressure_poll)
    return args.interval


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="one pass, print JSON stats")
    ap.add_argument("--loop", action="store_true", help="repeat every --interval seconds")
    ap.add_argument("--interval", type=int, default=3600)
    ap.add_argument("--min-mb", type=int, default=1, help="skip files smaller than this")
    ap.add_argument("--skip-recent-minutes", type=int, default=15,
                    help="working-set guard: leave files modified this recently alone")
    ap.add_argument("--mode", choices=("auto", "metered", "pressure"), default="auto",
                    help="metered = RAM billed, evict every pass; pressure = flat-rate "
                         "host, evict only at/over --pressure-pct of the cgroup limit")
    ap.add_argument("--pressure-pct", type=int, default=80,
                    help="pressure mode only: evict when memory.current >= this %% of memory.max")
    ap.add_argument("--pressure-poll", type=int, default=300,
                    help="pressure mode only: max seconds between checks (a skip is one file read)")
    ap.add_argument("--roots", nargs="*", default=DATA_ROOTS)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    if a.loop:
        while True:
            s = once(a)
            print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), s, flush=True)
            time.sleep(next_sleep(a, s))
    else:
        s = once(a)
        print(s, flush=True)


if __name__ == "__main__":
    main()