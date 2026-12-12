#!/usr/bin/env bash
# Check the Gilbreath wall certificate through the primes below 4 x 10^18.
#
#   bash replay.sh lean          Lean 4.14.0 checks the deduction (seconds)
#   bash replay.sh quick         toy cross-check + the weakest window from shards-sample/ (~3 min)
#   bash replay.sh inputs DIR    download the published gap/count tables and Sponaugle's
#                                dated unit logs into DIR and audit them (~340 MB)
#   bash replay.sh full SHARDS   independent sieve of all 10,800 shards + all 7,484,453 windows
#   bash replay.sh ranks SHARDS [jobs]   fresh prime-count audit of every center (needs primecount)
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
tools="$here/tools"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
compile_sieve() { g++ -O3 -std=c++17 "$tools/sponaugle_resieve.cpp" -o "$build/sieve"; }
mode=${1:-quick}
case "$mode" in
    lean)
        cd "$here/lean"
        lean --version | grep -F 'version 4.14.0'
        export LEAN_PATH="$build"
        for module in GilbreathCore TierAdvance DyadicParity RemoteRectangle SponaugleGap1476; do
            lean -o "$build/$module.olean" "$module.lean"
        done
        lean Axioms.lean
        echo 'Lean 4.14.0 checked Gilbreath.SponaugleGap1476.census_wall.'
        ;;
    quick)
        compile_sieve
        echo '1. Shifted rectangle vs a literal XOR triangle (toy size):'
        python3 "$tools/sponaugle_verify.py" --toy | grep -E 'checked_windows|smallest_weight'
        echo '2. Geometry of the three targets:'
        python3 "$tools/sponaugle_grid.py"
        echo '3. Independently re-sieving the 64 prime neighborhoods behind the weakest window:'
        n=0
        for f in "$here"/shards-sample/center-*.shard; do
            a=${f##*/center-}; a=${a%.shard}
            [ "$a" = "-622" ] && continue
            python3 "$tools/sponaugle_resieve.py" "$here/shards-sample" --target census \
                --first "$a" --last "$a" --checker "$build/sieve" > /dev/null
            n=$((n+1))
        done
        echo "   $n neighborhoods reproduced bit for bit."
        echo '4. The weakest window, tier 325 block 8656:'
        python3 "$tools/sponaugle_verify.py" "$here/shards-sample" --target census --window 325 8656 \
            | python3 -c 'import json,sys; d=json.load(sys.stdin); print("   word", d["word"], "odd cells", d["witnesses"], "from", len(d["sources"]), "shards")'
        ;;
    inputs)
        dir=${2:?usage: bash replay.sh inputs DIR}
        mkdir -p "$dir/ledger"
        curl -fsSL https://sweet.ua.pt/tos/gaps/t0.txt.gz -o "$dir/t0.txt.gz"
        curl -fsSL https://sweet.ua.pt/tos/primes/1d15.txt.gz -o "$dir/1d15.txt.gz"
        python3 "$tools/sponaugle_grid.py" --tables "$dir/t0.txt.gz" "$dir/1d15.txt.gz"
        python3 "$tools/sponaugle_ledger.py" "$dir/ledger" --download > "$build/ledger.json"
        python3 - "$build/ledger.json" "$tools/sponaugle-ledger-result.json" <<'CHECK'
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:])
if a != b:
    raise SystemExit("Sponaugle unit-log audit differs from the recorded result")
print("Sponaugle's dated unit logs agree with the recorded audit:", a["contiguous_units"], "units,",
      a["prime_count_checkpoints"], "prime-count checkpoints, input bound", a["input_bound"])
CHECK
        ;;
    full)
        shards=${2:?usage: bash replay.sh full SHARDS_DIR}
        compile_sieve
        python3 "$tools/sponaugle_resieve.py" "$shards" --target census --checker "$build/sieve" | tee "$build/resieve.json"
        python3 "$tools/sponaugle_verify.py" "$shards" --target census | tee "$build/witnesses.json"
        python3 - "$build" "$here/certificate/CENSUS-RESULT.json" <<'CHECK'
import json, sys
from pathlib import Path
temp, ref = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes())
sieve = json.loads((temp / "resieve.json").read_bytes())
if (sieve["first"], sieve["last"], sieve["shards"], sieve["verified_residues"]) != (
        -622, 10177, ref["centers"], ref["verified_residues"]):
    raise SystemExit("Independent sieve coverage differs from the certificate")
if json.loads((temp / "witnesses.json").read_bytes()) != ref["witnesses"]:
    raise SystemExit("Witness result differs from the certificate")
print("All residues and all witness windows agree with the certificate.")
print("Last ordinary wall row under the stated inputs:", ref["ordinary_wall_last_row"])
CHECK
        ;;
    ranks)
        shards=${2:?usage: bash replay.sh ranks SHARDS_DIR [jobs]}
        python3 "$tools/sponaugle_shards.py" "$shards" --target census --recount \
            --first -622 --last 10177 --jobs "${3:-1}"
        ;;
    *)
        sed -n '2,10p' "$0" >&2
        exit 2
        ;;
esac
