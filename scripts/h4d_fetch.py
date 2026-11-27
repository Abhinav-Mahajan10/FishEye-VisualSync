"""Fetch Harmony4D annotations only (no video) for the test split, via HTTP range reads.

Per subsequence keeps: colmap/workplace/cameras.txt, the exo-camera lines of images.txt
(the Aria and point lines are dropped), colmap_from_aria_transforms.pkl and
processed_data/poses3d/*.npy. Also one exo frame per camera at the middle frame for a
visual check. Writes under data/raw/h4d/<seq>/<subseq>/.
"""
import os
import re
import sys

from remote_zip import extract, open_zip

BASE = "https://huggingface.co/datasets/Jyun-Ting/Harmony4D/resolve/main/"
ZIPS = ["test/01_hugging.zip", "test/03_grappling2.zip", "test/05_sword2.zip", "test/06_sword3.zip",
        "test/08_ballroom2.zip", "test/15_mma4.zip", "test/16_mma5.zip"]
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "h4d")
zips = sys.argv[1:] or ZIPS

for zp in zips:
    z = open_zip(BASE + zp)
    names = z.namelist()
    subs = sorted({n.split("/")[1] for n in names if n.count("/") >= 2 and n.split("/")[1]})
    print(zp, "subsequences:", subs, flush=True)
    for sub in subs:
        pre = [n for n in names if n.split("/")[1] == sub]
        root = pre[0].split("/")[0] + "/" + sub + "/"
        want = [root + "colmap/workplace/cameras.txt", root + "colmap/workplace/colmap_from_aria_transforms.pkl"]
        want += [n for n in pre if re.search(r"processed_data/poses3d/\d+\.npy$", n)]
        for m in want:
            if m in z.NameToInfo:
                extract(z, m, OUT)
        # images.txt: keep only exo camera lines (pose line + following points line)
        im = root + "colmap/workplace/images.txt"
        dst = os.path.join(OUT, root, "colmap/workplace/images_exo.txt")
        if im in z.NameToInfo and not os.path.exists(dst):
            keep, lines = [], z.read(im).decode().splitlines()
            body = [l for l in lines if not l.startswith("#")]
            for i in range(0, len(body), 2):
                p = body[i].split()
                if len(p) >= 10 and re.match(r"cam\d+/", p[9]):
                    keep.append(body[i])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "w").write("\n".join(keep) + "\n")
        n3 = len([m for m in want if "poses3d" in m])
        cams = sorted({n.split("/")[3] for n in pre if "/exo/cam" in n and n.count("/") >= 4})
        mid = None
        if n3:
            frames = sorted(int(os.path.basename(m)[:-4]) for m in want if "poses3d" in m)
            mid = frames[len(frames) // 2]
        for c in cams:
            m = f"{root}exo/{c}/images/{mid:05d}.jpg" if mid is not None else None
            if m and m in z.NameToInfo:
                extract(z, m, OUT)
        print(f"  {sub}: {n3} pose frames, {len(cams)} exo cams", flush=True)
