#!/usr/bin/env python3
"""Check witnesses from audited prime shards against the shifted Lean rectangle."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from sponaugle_grid import GAP1476, TARGETS, Grid
from sponaugle_shards import read_shard


def submasks(n):
    mask = n
    while True:
        yield mask
        if mask == 0:
            break
        mask = (mask - 1) & n


def check_window(directory, k, l, grid=GAP1476):
    n = grid.time_index(k, l)
    word = 0
    sources = []
    for m in submasks(n):
        a = l - m
        _, packed = read_shard(directory, a, grid)
        part = int.from_bytes(packed[8*l:8*l+8], 'little')
        sources.append(dict(a=a, rank=grid.rank(a), word=f'{part:016x}'))
        word ^= part
    if not word:
        raise ValueError(f'empty witness at tier {k}, block {l}')
    return dict(tier=k, block=l, row=n*grid.stride, endpoint=grid.base+l*(grid.stride-64),
                word=f'{word:016x}', witnesses=word.bit_count(), sources=sources)


def verify_grid(words, grid):
    # words[a-first_center, l] holds the 64 offsets beginning 64*l primes back.
    last_n = grid.time_index(grid.tiers, grid.last_center)
    if words.shape != (grid.last_center - grid.first_center + 1, grid.blocks):
        raise ValueError('incorrect residue matrix shape')
    inputs = np.zeros((last_n + 1, grid.blocks), dtype=np.uint64)
    for m in range(last_n + 1):
        l = np.arange(max(0, m + grid.first_center), grid.blocks)
        inputs[m, l] = words[l - m - grid.first_center, l]

    transformed = inputs.copy()
    stride = 1
    while stride <= last_n:
        for start in range(stride, last_n + 1, 2 * stride):
            width = min(stride, last_n + 1 - start)
            transformed[start:start+width] ^= transformed[start-stride:start-stride+width]
        stride *= 2

    checked = 0
    minimum = 65
    weakest = None
    digest = hashlib.sha256()
    for n in range(1, last_n + 1):
        # k=n-l+shift. Restrict l to the tiers 1..K in this diagonal.
        start = max(0, n + grid.shift - grid.tiers)
        stop = min(grid.blocks, n + grid.shift)
        if start >= stop:
            continue
        values = transformed[n, start:stop]
        # Independent evaluation of every required word by Lucas's submask rule.
        direct = np.bitwise_xor.reduce(inputs[list(submasks(n)), start:stop], axis=0)
        if not np.array_equal(values, direct):
            raise ValueError(f'parity evaluations disagree on diagonal {n}')
        empty = np.flatnonzero(values == 0)
        if empty.size:
            l = start + int(empty[0])
            raise ValueError(f'empty witness at tier {n+grid.shift-l}, block {l}')
        digest.update(values.astype('<u8', copy=False).tobytes())
        for index, word in enumerate(values):
            weight = int(word).bit_count()
            if weight < minimum:
                l = start + index
                minimum = weight
                weakest = dict(k=n+grid.shift-l, l=l, word=f'{int(word):016x}')
        checked += stop - start
    if checked != grid.windows:
        raise ValueError(f'checked {checked} of {grid.windows} required windows')
    return dict(checked_windows=checked, smallest_weight=minimum, first_weakest=weakest,
                diagonal_order_sha256=digest.hexdigest())


def verify_directory(directory, grid=GAP1476):
    words = np.empty((grid.last_center - grid.first_center + 1, grid.blocks), dtype=np.uint64)
    previous = 2
    for index, a in enumerate(range(grid.first_center, grid.last_center + 1)):
        metadata, payload = read_shard(directory, a, grid)
        if metadata['prime_center'] <= previous:
            raise ValueError(f'nonincreasing center prime at {a}')
        previous = metadata['prime_center']
        words[index] = np.frombuffer(payload, dtype='<u8')
    return verify_grid(words, grid)


def check_toy():
    # Small enough to compute the complete XOR triangle one adjacent pair at a time.
    grid = Grid(base=1400, target=2130, stride=128, shift=2, tiers=5)
    last = grid.base + grid.last_center * grid.stride
    bits = np.random.default_rng(1199).integers(0, 2, last + 1, dtype=np.uint8)
    l_offsets = np.arange(64 * grid.blocks)
    words = np.empty((grid.last_center - grid.first_center + 1, grid.blocks), dtype='<u8')
    for a in range(grid.first_center, grid.last_center + 1):
        center = grid.rank(a) - 2
        words[a-grid.first_center] = np.packbits(bits[center-l_offsets], bitorder='little').view('<u8')
    result = verify_grid(words, grid)
    digest = hashlib.sha256()
    count = 0
    top = grid.time_index(grid.tiers, grid.last_center)
    for depth in range(1, top * grid.stride + 1):
        bits = bits[1:] ^ bits[:-1]
        if depth % grid.stride:
            continue
        n = depth // grid.stride
        for l in range(grid.blocks):
            k = n - l + grid.shift
            if grid.min_tier(l) <= k <= grid.tiers:
                start = grid.base + l * (grid.stride - 64) - depth
                window = bits[start-np.arange(64)]
                digest.update(np.packbits(window, bitorder='little').tobytes())
                count += 1
    if digest.hexdigest() != result['diagonal_order_sha256'] or count != result['checked_windows']:
        raise ValueError('shifted rectangle disagrees with literal XOR triangle')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?')
    parser.add_argument('--toy', action='store_true', help='cross-check against a literal XOR triangle')
    parser.add_argument('--target', choices=TARGETS, default='gap1476')
    parser.add_argument('--window', nargs=2, type=int, metavar=('TIER', 'BLOCK'),
                        help='verify only this witness from its required prime shards')
    args = parser.parse_args()
    grid = TARGETS[args.target]
    if args.toy:
        result = check_toy()
    elif args.directory is None:
        parser.error('provide a shard directory or use --toy')
    elif args.window:
        result = check_window(args.directory, *args.window, grid=grid)
    else:
        result = verify_directory(args.directory, grid)
    print(json.dumps(result, indent=2))
