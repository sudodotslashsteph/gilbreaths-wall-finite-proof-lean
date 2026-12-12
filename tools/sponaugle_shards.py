#!/usr/bin/env python3
"""Extract or validate an inclusive range of independently indexed prime neighborhoods.

Each center-{a}.shard is one line of JSON followed by little-endian packed
residues (bit 0 of the first byte describes the center). Each rank counts 2 as
prime number one. Disjoint ranges can be computed on different Linux/WSL hosts.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

from sponaugle_grid import GAP1476, TARGETS


STREAMER = Path(__file__).resolve().with_name('stream_residues')
AUDIT = 'deleglise-rivat'


def expected(grid, a):
    if not grid.first_center <= a <= grid.last_center:
        raise ValueError(f'center {a} outside [{grid.first_center}, {grid.last_center}]')
    return dict(format='gilbreath-prime-residues-v1', a=a, rank=grid.rank(a),
                target=grid.target, base=grid.base, stride=grid.stride, shift=grid.shift, tiers=grid.tiers,
                blocks=grid.blocks, count=64 * grid.blocks, rank_audit=AUDIT)


def validate(metadata, data, grid, a):
    for key, value in expected(grid, a).items():
        # The first gap1476 pilot shards predate the target field; all their
        # remaining geometry, including the unique block count, is still checked.
        if key == 'target' and key not in metadata and grid == GAP1476:
            continue
        if metadata.get(key) != value:
            raise ValueError(f'center {a}: unexpected {key}')
    p, first = metadata['prime_center'], metadata['lowest_prime']
    if not (3 <= first <= p < 2**64 and first % 2 == p % 2 == 1):
        raise ValueError(f'center {a}: invalid prime bounds')
    if metadata['audited_rank'] != grid.rank(a):
        raise ValueError(f'center {a}: independent rank check disagrees')
    if len(data) != 8 * grid.blocks or hashlib.sha256(data).hexdigest() != metadata['sha256']:
        raise ValueError(f'center {a}: damaged or incomplete residue data')
    if (data[0] & 1) != (p % 4 == 3) or (data[-1] >> 7) != (first % 4 == 3):
        raise ValueError(f'center {a}: endpoint residues disagree')
    if int.from_bytes(data, 'little').bit_count() != metadata['ones']:
        raise ValueError(f'center {a}: incorrect number of set bits')


def read_shard(directory, a, grid=GAP1476):
    """Read, validate and return (metadata, little-endian bytes) for one center."""
    path = Path(directory) / f'center-{a}.shard'
    with path.open('rb') as f:
        header = f.readline(16_384)
        if not header.endswith(b'\n'):
            raise ValueError(f'center {a}: missing metadata header')
        meta = json.loads(header)
        packed = f.read(8 * grid.blocks + 1)
    validate(meta, packed, grid, a)
    return meta, packed


def invoke(command, timeout):
    result = subprocess.run(command, capture_output=True, timeout=timeout,
                            env={**os.environ, 'OMP_NUM_THREADS': '1'})
    if result.returncode:
        error = result.stderr.decode(errors='replace').strip()
        raise RuntimeError(f'{Path(command[0]).name} failed ({result.returncode}): {error}')
    return result


def publish(path, content):
    """Atomically install bytes without replacing a file from another writer."""
    tmp_file = NamedTemporaryFile(dir=path.parent, prefix=f'.{path.name}.', delete=False)
    tmp = Path(tmp_file.name)
    try:
        with tmp_file as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def check_directory(directory, grid, verify_only):
    # Disjoint ranges on the same filesystem must still belong to one target.
    marker = directory / 'target.txt'
    if not marker.exists():
        old_shard = next(directory.glob('center-*.shard'), None)
        if old_shard is not None:
            read_shard(directory, int(old_shard.stem.removeprefix('center-')), grid)
        if not verify_only:
            try:
                publish(marker, f'{grid.target}\n'.encode())
            except FileExistsError:
                pass
    if marker.exists() and marker.read_text().strip() != str(grid.target):
        raise ValueError(f'{directory} is assigned to a different certificate target')


def audit_rank(primecount, prime, expected_rank, timeout):
    rank = int(invoke([primecount, str(prime), '--' + AUDIT, '--threads=1'], timeout).stdout)
    if rank != expected_rank:
        raise ValueError(f'pi({prime}) = {rank}, expected {expected_rank}')
    return rank


def run_center(directory, a, primecount, streamer, timeout, version, verify_only=False, grid=GAP1476):
    path = directory / f'center-{a}.shard'
    if verify_only or path.exists():
        read_shard(directory, a, grid)
        return 'validated'
    meta = expected(grid, a)
    rank = grid.rank(a)
    prime = int(invoke([primecount, str(rank), '--nth-prime', '--threads=1'], timeout).stdout)
    audited_rank = audit_rank(primecount, prime, rank, timeout)
    sieve = invoke([streamer, str(prime), str(meta['count'])], timeout)
    info = json.loads(sieve.stderr)
    if info['count'] != meta['count']:
        raise ValueError(f'center {a}: streamer returned an incorrect count')
    meta.update(prime_center=prime, audited_rank=audited_rank, primecount_version=version,
                primesieve_version=info['primesieve_version'], lowest_prime=info['lowest_prime'],
                ones=info['ones'], sha256=hashlib.sha256(sieve.stdout).hexdigest())
    validate(meta, sieve.stdout, grid, a)
    header = json.dumps(meta, separators=(',', ':'), sort_keys=True).encode() + b'\n'
    try:
        publish(path, header + sieve.stdout)
    except FileExistsError:
        existing, data = read_shard(directory, a, grid)
        if data != sieve.stdout or (existing['prime_center'], existing['lowest_prime']) != (prime, info['lowest_prime']):
            raise ValueError(f'center {a}: two workers disagree') from None
        return 'validated'
    return 'created'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='local shard directory; all hosts must use the same grid')
    parser.add_argument('--target', choices=TARGETS, default='gap1476', help='certificate endpoint (default gap1476)')
    parser.add_argument('--first', type=int, required=True, help='first signed center index, inclusive')
    parser.add_argument('--last', type=int, required=True, help='last signed center index, inclusive')
    parser.add_argument('--jobs', type=int, default=1, help='independent one-thread workers')
    parser.add_argument('--primecount', default='primecount')
    parser.add_argument('--streamer', default=str(STREAMER))
    parser.add_argument('--timeout-seconds', type=int, default=900, help='time limit per child stage')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--recount', action='store_true', help='rerun the independent rank check on saved shards')
    mode.add_argument('--verify-only', action='store_true', help='validate every shard in the range without extracting')
    args = parser.parse_args()
    grid = TARGETS[args.target]
    if not grid.first_center <= args.first <= args.last <= grid.last_center:
        parser.error(f'expected {grid.first_center} <= first <= last <= {grid.last_center}')
    if min(args.jobs, args.timeout_seconds) < 1:
        parser.error('jobs and timeout must be positive')
    read_only = args.verify_only or args.recount
    if read_only:
        version = None
    else:
        args.directory.mkdir(parents=True, exist_ok=True)
        version = invoke([args.primecount, '--version'], args.timeout_seconds).stdout.decode().splitlines()[0]

    check_directory(args.directory, grid, read_only)

    def work(a):
        try:
            if args.recount:
                meta, _ = read_shard(args.directory, a, grid)
                audit_rank(args.primecount, meta['prime_center'], grid.rank(a), args.timeout_seconds)
                status = 'rank recounted'
            else:
                status = run_center(args.directory, a, args.primecount, args.streamer, args.timeout_seconds,
                                    version, args.verify_only, grid)
            print(f'center {a} {status}', flush=True)
        except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
            raise RuntimeError(f'failed at center {a}: {exc}') from exc

    pool = ThreadPoolExecutor(max_workers=args.jobs)
    try:
        for _ in pool.map(work, range(args.first, args.last + 1)):
            pass
    finally:
        pool.shutdown(cancel_futures=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
