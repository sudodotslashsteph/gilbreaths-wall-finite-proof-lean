"""Geometry of the shifted parity rectangle seeded by Sponaugle's 2.4e17 ledger."""
import argparse
from dataclasses import dataclass, replace
import gzip
import hashlib
from pathlib import Path


@dataclass(frozen=True)
class Grid:
    base: int
    target: int  # Last zero-based odd-prime index, two less than its ordinary rank.
    stride: int
    shift: int
    tiers: int
    width: int = 64

    @property
    def blocks(self):
        step = self.stride - self.width
        return (self.target - self.base + step - 1) // step

    @property
    def first_center(self):
        return self.shift - self.tiers

    @property
    def last_center(self):
        return self.blocks - 1

    def rank(self, a):
        if not self.first_center <= a <= self.last_center:
            raise ValueError(f'center {a} outside rectangle')
        return self.base + a * self.stride + 2

    def min_tier(self, l):
        if not 0 <= l < self.blocks:
            raise ValueError(f'block {l} outside rectangle')
        return max(1, self.shift + 1 - l)

    def time_index(self, k, l):
        if not self.min_tier(l) <= k <= self.tiers:
            raise ValueError(f'no witness required at tier {k}, block {l}')
        return k + l - self.shift

    @property
    def windows(self):
        return sum(self.tiers + 1 - self.min_tier(l) for l in range(self.blocks))


GAP1476 = Grid(base=6_155_058_500_885_864, target=34_952_141_021_660_494,
               stride=2**43, shift=114, tiers=736)


# Ordinary ranks include 2. Each choice uses the same conservative global cap.
TARGETS = {
    'sponaugle': replace(GAP1476, target=24_739_954_287_740_858),
    'gap1476': GAP1476,
    'census': replace(GAP1476, target=95_676_260_903_887_605),
}


def read_table(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'{path}: checksum differs from published input used here')
    return gzip.decompress(data).decode('utf-8').splitlines()


def check_census(gaps_file, counts_file):
    lines = read_table(gaps_file, '7227a85c31cbfc16e4bbd5588d4b3bb1a9c11e360d558745cc55e73b9f5d11b7')
    firsts = {}
    for line in lines:
        cells = line.split()
        if (len(cells) >= 3 and cells[0].rstrip('*').isdigit() and cells[2].isdigit()
                and int(cells[2]) > 0):
            firsts[int(cells[0].rstrip('*'))] = int(cells[1].rstrip('*'))
    small = max(g for g, p in firsts.items() if p < 3 * 10**17)
    if (small, max(firsts), firsts.get(1476)) != (1248, 1476, 1_425_172_824_437_699_411):
        raise ValueError('gap bounds or first occurrence disagree')

    counts = {}
    for line in read_table(counts_file, '60b1a2f0fc6df08fafe2072d4af5242141f4f09ed1620485c83535cf50cfba6e'):
        cells = line.split()
        if len(cells) >= 2 and cells[0].endswith('d15') and cells[0][:-3].isdigit():
            counts[int(cells[0][:-3])] = int(cells[1])
    launch_rank = GAP1476.base + GAP1476.shift * (GAP1476.stride - 64) + 2
    if (launch_rank > counts[300] or counts[1000] != TARGETS['sponaugle'].target + 2
            or counts[4000] != TARGETS['census'].target + 2):
        raise ValueError('published prime counts do not cover the launch or targets')
    print(f'Launch ordinary rank {launch_rank:,} is within pi(3e17) = {counts[300]:,}; '
          f'local and global gap bounds are {small:,} and {max(firsts):,}.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tables', type=Path, nargs=2, metavar=('GAPS_GZ', 'COUNTS_GZ'))
    args = parser.parse_args()
    if args.tables:
        check_census(*args.tables)
    for name, grid in TARGETS.items():
        centers = grid.last_center - grid.first_center + 1
        print(f'{name}: wall row {grid.target+1:,}, blocks {grid.blocks:,}, centers {centers:,}, '
              f'windows {grid.windows:,}, dense bytes {8*grid.blocks*centers:,}')
