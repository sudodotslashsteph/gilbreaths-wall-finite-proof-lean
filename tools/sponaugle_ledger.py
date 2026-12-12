#!/usr/bin/env python3
"""Audit the archived unit logs for Jeff Sponaugle's 10 Dec 2026 Gilbreath cut.

Run with CACHE_DIR containing units-{00..23}e16.log.gz and pi_1e13.txt.
Add --download to fetch missing files (about 174 MB). The saved checksums fix
the snapshot even if the publisher subsequently extends the computation.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from urllib.request import urlopen


SOURCE = "https://sponaugle.com/math/gilbreath/"
MANIFEST = Path(__file__).with_name("sponaugle-2026-12-10.sha256")
MANIFEST_SHA256 = "4b96dc31c7a42653c4d73f118b333aa01ed4f4b6c806648d296a355c14e4ccdb"
UNIT = 10**11
PART = 10**16
LIMIT = 24 * PART


def check_digest(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"checksum mismatch for {path}")


def get_file(directory, name, checksums, download):
    path = directory / name
    key = f"data/{name}"
    if not path.exists() and download:
        directory.mkdir(exist_ok=True, parents=True)
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as temp:
            pending = Path(temp.name)
        try:
            with urlopen(SOURCE + key, timeout=60) as src, pending.open("wb") as dest:
                shutil.copyfileobj(src, dest)
            check_digest(pending, checksums[key])
            os.replace(pending, path)
            return path
        finally:
            pending.unlink(missing_ok=True)
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing; pass --download to populate the cache")
    check_digest(path, checksums[key])
    return path


def read_checkpoints(path):
    points = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            endpoint, count = map(int, line.split())
            points[endpoint] = count
    expected = set(range(10**13, 10**17 + 1, 10**13))
    expected.update(range(10**17 + 10**14, LIMIT + 1, 10**14))
    if points.keys() != expected:
        raise ValueError("published prime-count checkpoint coverage differs from the snapshot")
    return points


def audit(directory, download):
    check_digest(MANIFEST, MANIFEST_SHA256)
    checksums = {name: checksum for checksum, name in
                 (line.split() for line in MANIFEST.read_text().splitlines())}
    points = read_checkpoints(get_file(directory, "pi_1e13.txt", checksums, download))
    endpoint = total = last_bad = maxgap = maxgap_start = 0
    for j in range(LIMIT // PART):
        path = get_file(directory, f"units-{j:02d}e16.log.gz", checksums, download)
        with gzip.open(path, "rb") as lines:
            for line in lines:
                if line.startswith(b"#"):
                    continue
                record, *fields = line.split()
                data = dict(field.split(b"=", 1) for field in fields)
                lo, hi = int(data[b"lo"]), int(data[b"hi"])
                if record != b"U" or lo != endpoint or hi != lo + UNIT:
                    raise ValueError(f"unit coverage error at {endpoint}")
                if not lo <= int(data[b"first"]) <= int(data[b"last"]) < hi:
                    raise ValueError(f"prime extrema outside unit at {lo}")
                if data[b"ok"] != b"1" or int(data[b"kmax"]) < 1199:
                    raise ValueError(f"depth certificate missing at {lo}")
                total += int(data[b"primes"])
                endpoint = hi
                if hi in points and points[hi] != total:
                    raise ValueError(f"cumulative prime count differs at {hi}")
                last_bad = max(last_bad, int(data[b"lastbad"]))
                gap = int(data[b"maxgap"])
                if gap > maxgap:
                    maxgap, maxgap_start = gap, int(data[b"maxgap_p"])
        if endpoint != (j + 1) * PART:
            raise ValueError(f"incomplete coverage through part {j}")
    return dict(snapshot_utc="2026-12-10T01:58:00Z", source=SOURCE + "verification.html",
                manifest_sha256=MANIFEST_SHA256, unit_logs=LIMIT // PART,
                contiguous_units=endpoint // UNIT, input_bound=endpoint,
                prime_count=total, prime_count_checkpoints=len(points),
                largest_reported_gap=maxgap, lower_prime_of_largest_gap=maxgap_start,
                last_reported_row_above_two=last_bad, ordinary_binary_interior_row=last_bad + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache_dir", type=Path)
    parser.add_argument("--download", action="store_true", help="download missing archived inputs")
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.cache_dir, args.download), indent=2))
    except (OSError, ValueError, KeyError, EOFError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
