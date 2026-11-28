"""Export projected GT joints per camera (used by 18b_detect.py only to label which detected
person is which in Harmony4D, and for error statistics), plus the frame lists.
Output: data/cache/det/gt_<key>.npz
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common import RESULTS, data  # noqa: E402
from fisheye_sync import harmony4d as H  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "cache", "det")
T = 300
RGB = os.path.join(data.ROOT, "raw", "rw_test_rgb")
rows = list(csv.DictReader(open(f"{RESULTS}/h4d_track_pairs.csv")))
for sub, cam in sorted({(r["sub"], c) for r in rows for c in (r["cam_a"], r["cam_b"])}):
    rig = H.load_rig(sub)
    frames, X, C = H.load_joints(sub)
    uv = rig[cam]["cam"].project(H.to_camera(rig[cam]["A"], X[:T]))
    paths = [os.path.join(H.ROOT, sub, "exo", cam, "images", f"{f:05d}.jpg") for f in frames[:T]]
    np.savez(f"{OUT}/gt_h4d__{sub.replace('/', '__')}__{cam}.npz", uv=uv, paths=np.array(paths))
RGB = os.path.join(data.ROOT, "raw", "rw_test_rgb")
import glob  # noqa: E402
RW_SEQS = sorted(os.path.relpath(d, RGB) for d in glob.glob(os.path.join(RGB, "studio", "*", "*", "seq_*"))
                 if len(glob.glob(os.path.join(d, "fisheye_final_image", "camera_right", "final_*.png"))) > 0)
for seq in RW_SEQS:
    name, path = [x for x in data.seq_dirs("rw") if x[0] == seq][0]
    s = data.load_sequence("rw", name, path); idx, _ = data.select_joints(s, "rw", "16")
    for side in ["left", "right"]:
        n = len(s["frame_ids"])
        assert len(glob.glob(os.path.join(RGB, seq, "fisheye_final_image", f"camera_{side}", "final_*.png"))) == n, seq
        paths = [os.path.join(RGB, seq, "fisheye_final_image", f"camera_{side}", f"final_{i}.png") for i in range(n)]
        np.savez(f"{OUT}/gt_rw__{seq.replace('/', '__')}__{side}.npz", uv=s[f"uv_{side[0]}"][:, idx], paths=np.array(paths))
print(len(os.listdir(OUT)), "files")
