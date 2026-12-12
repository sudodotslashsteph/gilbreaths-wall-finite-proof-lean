#!/usr/bin/env python3
"""Independently sieve each declared prime interval and compare every packed bit.

Compile sponaugle_resieve.cpp with g++ -O3 -std=c++17. Pass the executable to
--checker. A process shares its base-prime table across every shard in the
requested inclusive range. This audits residues; the rank check uses primecount.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from sponaugle_grid import GAP1476, TARGETS
from sponaugle_shards import read_shard


def check(directory, first, last, checker, grid=GAP1476):
    if not grid.first_center <= first <= last <= grid.last_center:
        raise ValueError('invalid inclusive center range')
    start = time.monotonic()
    last_metadata, _ = read_shard(directory, last, grid)
    center_limit = last_metadata['prime_center']
    total = 0
    prior = 0
    with subprocess.Popen([str(checker), str(center_limit)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        try:
            for a in range(first, last + 1):
                meta, expected = read_shard(directory, a, grid)
                low, high, count = meta['lowest_prime'], meta['prime_center'], meta['count']
                if not prior < low <= high <= center_limit:
                    raise ValueError(f'center {a} has an overlapping or unordered interval')
                prior = high
                proc.stdin.write(f'{low} {high} {count}\n'.encode('ascii'))
                proc.stdin.flush()
                actual = proc.stdout.read(len(expected))
                if actual != expected:
                    raise ValueError(f'center {a}: independently sieved bytes differ or are incomplete')
                total += count
            proc.stdin.close()
            if proc.stdout.read(1) or proc.wait() != 0:
                raise RuntimeError('sieve did not finish cleanly')
        finally:
            if proc.poll() is None:
                proc.kill()
    return dict(first=first, last=last, shards=last - first + 1, verified_residues=total,
                elapsed_seconds=round(time.monotonic() - start, 6))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--target', choices=TARGETS, default='gap1476')
    parser.add_argument('--first', type=int)
    parser.add_argument('--last', type=int)
    parser.add_argument('--checker', type=Path, required=True)
    args = parser.parse_args()
    try:
        grid = TARGETS[args.target]
        first = grid.first_center if args.first is None else args.first
        last = grid.last_center if args.last is None else args.last
        print(json.dumps(check(args.directory, first, last, args.checker.resolve(), grid), indent=2))
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        sys.exit(str(exc))
