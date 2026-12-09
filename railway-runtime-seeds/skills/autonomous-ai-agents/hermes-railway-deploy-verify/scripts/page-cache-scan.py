#!/usr/bin/env python3
"""Report which files occupy reclaimable page cache, by category.

vmtouch/pcstat/fincore are usually absent in slim containers; this uses
mincore() directly. Dedupes by (st_dev, st_ino) so hardlinked packages
(uv/hardlink farms) are not double-counted. Read-only: mincore checks
residency without faulting pages in.

Usage: page-cache-scan.py [root ...]   (default: /data/.hermes /opt/hermes /data/work)
Compare the total to 'file' in /sys/fs/cgroup/memory.stat (the kernel's own figure).
"""
import os, sys, mmap, ctypes, time

libc = ctypes.CDLL("libc.so.6", use_errno=True)
libc.mincore.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_ubyte)]
libc.mincore.restype = ctypes.c_int
PS = os.sysconf("SC_PAGE_SIZE")
MIN = 4096


def cached_bytes(path, size):
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return 0
    try:
        mm = mmap.mmap(fd, 0, flags=mmap.MAP_PRIVATE, prot=mmap.PROT_READ | mmap.PROT_WRITE)
        try:
            addr = ctypes.addressof(ctypes.c_char.from_buffer(mm))
            n = (size + PS - 1) // PS
            vec = (ctypes.c_ubyte * n)()
            if libc.mincore(addr, size, vec) != 0:
                return 0
            return sum(1 for v in vec if v & 1) * PS
        finally:
            mm.close()
    except Exception:
        return 0
    finally:
        os.close(fd)


def bucket(p):
    if p.endswith("state.db") or "state.db-" in p:
        return "SQLite session DB"
    if "/home/.cache/pip/" in p or "/home/.cache/uv/" in p:
        return "pip/uv download caches"
    if "puccinialin" in p or "/rustup/" in p:
        return "Rust toolchain cache"
    if "/installs/" in p or "/cache/uv/" in p:
        return "data-analysis libs (polars/duckdb/pyarrow)"
    if p.startswith("/opt/"):
        return "image (toolchain/code)"
    return "other .hermes (skills/config/misc)"


def main(roots):
    seen, agg, top = set(), {}, []
    t0 = time.time()
    nf = 0
    for root in roots:
        for dp, _, fn in os.walk(root):
            for f in fn:
                p = os.path.join(dp, f)
                try:
                    st = os.stat(p)
                    if os.path.islink(p) or st.st_size < MIN:
                        continue
                    key = (st.st_dev, st.st_ino)
                    if key in seen:
                        continue
                    seen.add(key)
                except OSError:
                    continue
                nf += 1
                c = cached_bytes(p, st.st_size)
                if c:
                    agg[bucket(p)] = agg.get(bucket(p), 0) + c
                    top.append((c, p))
                if time.time() - t0 > 240:
                    break
            if time.time() - t0 > 240:
                break
        if time.time() - t0 > 240:
            break
    total = sum(agg.values())
    print(f"scanned {nf} unique files; resident cache \u2248 {total/1e9:.2f} GB")
    print("compare to 'file' in /sys/fs/cgroup/memory.stat (kernel's own figure)\n")
    for b, v in sorted(agg.items(), key=lambda x: -x[1]):
        print(f"{v/1e9:6.2f} GB  {b}")
    print("\ntop files:")
    for c, p in sorted(top, reverse=True)[:12]:
        print(f"{c/1e6:7.1f} MB  {p}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["/data/.hermes", "/opt/hermes", "/data/work"])
