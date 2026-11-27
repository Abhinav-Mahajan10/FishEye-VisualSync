"""Read single members of a large remote zip (e.g. a Harmony4D sequence on Hugging Face)
with HTTP range requests, without downloading the whole archive.

    python remote_zip.py list  <url> [substring]
    python remote_zip.py get   <url> <out_dir> <member> [<member> ...]
    python remote_zip.py getre <url> <out_dir> <regex>      # all members matching regex
Members keep their relative path under out_dir.
"""
import io
import os
import time
import re
import sys
import urllib.request
import zipfile


class RangeFile(io.RawIOBase):
    def __init__(self, url):
        self.url, self.pos = url, 0
        r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"))
        self.size = int(r.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def tell(self):
        return self.pos

    def readinto(self, b):
        if self.pos >= self.size:
            return 0
        end = min(self.pos + len(b), self.size) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
        for attempt in range(12):
            try:
                d = urllib.request.urlopen(req, timeout=120).read()
                break
            except Exception as e:  # back off on rate limits / transient errors
                if attempt == 11:
                    raise
                wait = min(300, 5 * 2 ** attempt)
                ra = getattr(e, "headers", None) and e.headers.get("Retry-After")
                if ra and str(ra).isdigit():
                    wait = max(wait, int(ra))
                time.sleep(wait)
        b[:len(d)] = d
        self.pos += len(d)
        return len(d)


def open_zip(url):
    return zipfile.ZipFile(io.BufferedReader(RangeFile(url), buffer_size=1 << 20))


def extract(z, member, out_dir):
    p = os.path.join(out_dir, member)
    if os.path.exists(p) and os.path.getsize(p) == z.getinfo(member).file_size:
        return p
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with z.open(member) as src, open(p + ".part", "wb") as dst:
        while True:
            chunk = src.read(1 << 22)
            if not chunk:
                break
            dst.write(chunk)
    os.replace(p + ".part", p)
    return p


if __name__ == "__main__":
    cmd, url = sys.argv[1], sys.argv[2]
    z = open_zip(url)
    if cmd == "list":
        sub = sys.argv[3] if len(sys.argv) > 3 else ""
        for i in z.infolist():
            if sub in i.filename:
                print(i.file_size, i.compress_size, i.filename)
    elif cmd in ("get", "getre"):
        out = sys.argv[3]
        members = sys.argv[4:] if cmd == "get" else \
            [n for n in z.namelist() if re.search(sys.argv[4], n) and not n.endswith("/")]
        tot = 0
        for m in members:
            extract(z, m, out); tot += z.getinfo(m).file_size
        print(f"extracted {len(members)} files, {tot / 2**20:.1f} MB")
