"""Fetch the parts of the Harmony4D test split we use from Hugging Face, by HTTP range reads into the zips:
per subsequence the calibration, the exo camera poses, the 3D joints and the middle frame of every exo camera,
and frames 1-300 of the cameras in harmony4d.VIDEO_PAIRS. Rerun to fill in files that failed (rate limits).
Writes under data/raw/h4d/.
"""
import io
import os
import re
import sys
import time
import urllib.request
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import harmony4d as H  # noqa: E402

URL = "https://huggingface.co/datasets/Jyun-Ting/Harmony4D/resolve/main/test/{}.zip"


class RangeFile(io.RawIOBase):
    """A remote file read with HTTP range requests, retried with backoff."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        self.size = int(urllib.request.urlopen(urllib.request.Request(url, method="HEAD")).headers["Content-Length"])

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.pos = {0: offset, 1: self.pos + offset, 2: self.size + offset}[whence]
        return self.pos

    def tell(self):
        return self.pos

    def readinto(self, b):
        end = min(self.pos + len(b), self.size) - 1
        if end < self.pos:
            return 0
        request = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
        for attempt in range(12):
            try:
                data = urllib.request.urlopen(request, timeout=120).read()
                break
            except Exception:
                if attempt == 11:
                    raise
                time.sleep(min(300, 5 * 2 ** attempt))
        b[:len(data)] = data
        self.pos += len(data)
        return len(data)


def extract(z, member):
    path = f"{H.ROOT}/{member}"
    if os.path.exists(path) and os.path.getsize(path) == z.getinfo(member).file_size:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with z.open(member) as src, open(path + ".part", "wb") as dst:
        while chunk := src.read(1 << 22):
            dst.write(chunk)
    os.replace(path + ".part", path)
    time.sleep(0.5)


for seq in H.VERIFIED:
    z = zipfile.ZipFile(io.BufferedReader(RangeFile(URL.format(seq)), buffer_size=1 << 20))
    names = set(z.namelist())
    for sub in sorted({n.split("/")[1] for n in names if n.count("/") >= 2 and n.split("/")[1]}):
        root = f"{seq}/{sub}"
        poses = sorted(n for n in names if re.fullmatch(rf"{root}/processed_data/poses3d/\d+\.npy", n))
        colmap = f"{root}/colmap/workplace"
        for member in [f"{colmap}/cameras.txt", f"{colmap}/colmap_from_aria_transforms.pkl", *poses]:
            if member in names:
                extract(z, member)
        # images.txt: keep the exo camera poses, drop the Aria poses and the 2D points
        lines = [line.split() for line in z.read(f"{colmap}/images.txt").decode().splitlines()
                 if not line.startswith("#")][::2]
        with open(f"{H.ROOT}/{colmap}/images_exo.txt", "w") as f:
            f.writelines(" ".join(p) + "\n" for p in lines if len(p) >= 10 and re.match(r"cam\d+/", p[9]))
        middle = int(os.path.basename(poses[len(poses) // 2])[:-4])
        cams = sorted({n.split("/")[3] for n in names if re.match(rf"{root}/exo/cam\d+/", n)})
        frames = [f"{root}/exo/{c}/images/{middle:05d}.jpg" for c in cams]
        frames += [os.path.relpath(p, H.ROOT) for s, a, b in H.VIDEO_PAIRS if s == root for c in (a, b)
                   for p in H.frame_paths(s, c)]
        for member in dict.fromkeys(frames):
            if member in names:
                try:
                    extract(z, member)
                except Exception as e:
                    print("failed:", member, e, flush=True)
        print(root, len(poses), "pose frames", len(cams), "cameras", flush=True)
