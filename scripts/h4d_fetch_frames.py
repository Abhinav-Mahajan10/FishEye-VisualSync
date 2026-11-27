"""Fetch exo frames 1..MAX_F for the cameras used in results/h4d_track_pairs.csv.

One range reader, a short pause between files (Hugging Face rate-limits with HTTP 429);
a file that still fails after remote_zip's backoff is skipped and counted, rerun to fill it."""
import csv
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from remote_zip import extract, open_zip

BASE = "https://huggingface.co/datasets/Jyun-Ting/Harmony4D/resolve/main/test/"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "h4d")
MAX_F = 300
rows = list(csv.DictReader(open(os.path.join(os.path.dirname(__file__), "..", "results", "h4d_track_pairs.csv"))))
jobs = {}
for r in rows:
    seq, sub = r["sub"].split("/")
    for c in (r["cam_a"], r["cam_b"]):
        for f in range(1, MAX_F + 1):
            jobs.setdefault(seq, set()).add(f"{seq}/{sub}/exo/{c}/images/{f:05d}.jpg")
local = threading.local()


def get(args):
    seq, member = args
    if not hasattr(local, "z"):
        local.z = {}
    if seq not in local.z:
        local.z[seq] = open_zip(BASE + seq + ".zip")
    z = local.z[seq]
    if member not in z.NameToInfo:
        return 0
    p = os.path.join(OUT, member)
    if os.path.exists(p) and os.path.getsize(p) == z.getinfo(member).file_size:
        return 1
    try:
        extract(z, member, OUT)
    except Exception as e:
        print("failed:", member, e, flush=True)
        return 0
    time.sleep(0.5)
    return 1


for seq, members in jobs.items():
    with ThreadPoolExecutor(1) as ex:
        n = sum(ex.map(get, [(seq, m) for m in sorted(members)]))
    print(seq, n, "of", len(members), "frames", flush=True)
