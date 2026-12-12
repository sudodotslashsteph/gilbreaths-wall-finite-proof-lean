#!/usr/bin/env python3
"""Recount pi(4e18) and every 340th center rank with primecount Gourdon (pip install primecountpy)."""
import json, sys, time, primecountpy as pc
S = sys.argv[1]
t = time.time(); r = pc.prime_pi(4*10**18)
print('pi(4e18)', r, 'expected 95676260903887607', 'OK' if r == 95676260903887607 else 'MISMATCH', f'{time.time()-t:.0f}s', flush=True)
for a in range(-622, 10178, 340):
    meta = json.loads(open(f'{S}/center-{a}.shard','rb').readline())
    t = time.time(); r = pc.prime_pi(meta['prime_center'])
    print(a, meta['prime_center'], meta['rank'], 'OK' if r == meta['rank'] else 'MISMATCH', f'{time.time()-t:.0f}s', flush=True)
