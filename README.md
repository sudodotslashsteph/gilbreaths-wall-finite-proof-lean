# A Lean-checked certificate that Gilbreath's conjecture holds for all primes below 4 × 10¹⁸

**Steph Prime** (<steph@mishmesh.net>) · [Old Well Labs](#credits) · December 2026 · MIT licence

`<steph>`

Special thanks to Matt Parker, of the YouTube channel "Numberphile", who profiled Gilbreath's conjecture in his video ["Gaps Between Prime Gaps - Numberphile"](https://www.youtube.com/watch?v=Iv293b0fy_o). At around 16 minutes in he presents a visualization of Gilbreath's that reduced the outputs to 0 and >0, producing an elementary automaton. My husband, Brandon, showed me this video and matched that the pattern was Rule 102. Without both of them, I wouldn't have even known Gilbreath's was a thing.

`</steph>`

`<steph>`

## About the author
I have a Comp Sci B.S. - but I am more on the practical side of things vs theoretical. So AI assistance from multiple models (OpenAI Astra 6, Claude Opus 5.5, Gemini Argon and Neon) has been utilized to present these findings in a way that I hope will be parseable by others.

If it's cool to you, I have a website with some posts on CA too: https://mishmesh.net

`</steph>`

`<steph>`

The AI models whose assistance I greatly appreciated and relied upon for formalization especially, in this project, include (in no particular order):

- **Astra 6 and 6.2 from OpenAI**: This model did the heavy lifting of proving out the bits and pieces that made this possible and bringing it together.
- **Opus 5.5 and Sonnet 5.5 from Claude**: Assisted with verifying findings and presenting them.
- **Gemini Argon**: Important in early exploration of CA that enabled this, gave direct feedback on my raw notes and helped connect them to number theory and other areas of math.
- **Gemini Neon**: Idea bouncing partner, found certain optimizations or extensions of ideas Astra and I presented.

`</steph>`

Write the primes in a row. Under each neighbouring pair, write the absolute difference. Repeat. **Gilbreath's conjecture** says that every row after the first starts with 1.

![The first 22 primes and their difference rows. The leftmost cell of every row is 1.](figures/triangle.png)

This repository holds a finite certificate for that statement on every row from 1 through **95,676,260,903,887,606**. That is π(4 × 10¹⁸) − 1, so the conjecture holds for **all primes below 4 × 10¹⁸**. The range includes the gap of 1,476 that follows 1,425,172,824,437,699,411, the largest gap in the exhaustive prime-gap census below 4 × 10¹⁸. The conjecture itself, for all rows, remains open.

| | |
|---|---|
| Last row certified | 95,676,260,903,887,606 = π(4 × 10¹⁸) − 1 |
| Lean theorem | [`Gilbreath.SponaugleGap1476.census_wall`](lean/SponaugleGap1476.lean), Lean 4.14.0, standard axioms only |
| Prime neighborhoods computed | 10,800, each 651,392 consecutive primes |
| Residue bits independently re-sieved | 7,035,033,600 |
| Parity windows checked | 7,484,453, every one non-empty |
| Weakest window | 12 odd cells out of 64 (tier 325, block 8,656) |
| [Certificate](certificate/certificate.json) | SHA-256 `b94304db8e8a4b6280e9dcb050e78bb45e41333914501f478d555c96f9b9d3e4` |

## Try it in three minutes

You need Linux or WSL with `g++`, Python 3.10+ and NumPy. For the formal part, install [Lean 4.14.0](https://github.com/leanprover/lean4/releases/tag/v4.14.0) (or `elan toolchain install leanprover/lean4:v4.14.0`).

```sh
bash replay.sh lean    # Lean checks the deduction, prints the statement and its axioms (seconds)
bash replay.sh quick   # re-sieves the 64 prime neighborhoods behind the weakest window and rebuilds it
```

The quick check uses only files in this repository. It recomputes 41.7 million prime residues, for primes between 1.6 × 10¹⁷ and 3.5 × 10¹⁸, with an independent sieve and recovers the weakest parity word, `0x0104130244420600`.

![The 64 cells of the weakest window. Twelve are odd.](figures/weakest-window.png)

## How the certificate works

The idea fits in three steps. Each one is a theorem in [`lean/`](lean/).

**1. One odd cell lowers a whole strip.** Suppose every cell in some stretch of a row is at most *h* + 1. A cell further down can only equal *h* + 1 if every ancestor in its window is 0 or *h* + 1. This is the parentage lemma of Chase, Hunter and Tao. So a single ancestor that is odd and at most *h* caps every descendant below it at *h*. [GilbreathCore.lean](lean/GilbreathCore.lean) · [TierAdvance.lean](lean/TierAdvance.lean)

**2. Parity can be read from far away.** Mod 2, an absolute difference is an XOR. So the parity of the triangle is the elementary cellular automaton that XORs each cell with its right neighbour. After 2ᵏ rows, all the intermediate binomial coefficients are even, and a cell's parity is the XOR of just two inputs 2ᵏ apart. With a stride of q = 2⁴³, the parity of a cell 77,994,956,827,918,336 rows down is the XOR of 64 prime residues mod 4. No one has to build the triangle. [DyadicParity.lean](lean/DyadicParity.lean) · [RemoteRectangle.lean](lean/RemoteRectangle.lean)

**3. March the caps down tier by tier.** The largest prime gap below 4 × 10¹⁸ is 1,476. After normalising (halving), every height from row 2 on is at most 737. The proof lowers that cap one *tier* at a time, 736 times, across 10,178 *blocks* of length q − 64. Each step needs one odd cell inside a window of 64 consecutive positions. That gives 7,484,453 windows, and each needs at least one set bit in its 64-bit parity word. Once the cap reaches 1, the wall is 1 for good. [SponaugleGap1476.lean](lean/SponaugleGap1476.lean)

## What is proved, and what is computed

The Lean theorem is a statement about an **arbitrary** sequence `a : Nat → Nat`. It says: if `a` satisfies the conditions in the structure `Arithmetic completeCensus a`, then the restored triangle has a 1 at the start of every row from 1 through 95,676,260,903,887,606. Applied to the primes, `a j = (p_j − 1)/2` with p₀ = 3. The conditions are numerical facts about the primes. Lean does not compute them. They come from these sources.

| Condition in Lean | Where it comes from | How it is checked here |
|---|---|---|
| `early`, `oldCut`: rows 1–1,199 start with 1, and row 1,199 is 0/1 through index 6,155,058,500,885,864 | Jeff Sponaugle's direct computation of the triangle for every prime below 2.4 × 10¹⁷, snapshot of 10 Dec 2026 | [`sponaugle_ledger.py`](tools/sponaugle_ledger.py) checks all 24 unit logs against a [pinned SHA-256 manifest](tools/sponaugle-2026-12-10.sha256): 2.4 million contiguous units and 11,400 prime-count checkpoints. We rely on his depth computations and his check of the head of the triangle. |
| `gaps`, `launchGaps`: half-gaps at most 738 overall, and at most 624 below 3 × 10¹⁷ | Oliveira e Silva, Herzog and Pardi's exhaustive gap census to 4 × 10¹⁸ | [`sponaugle_grid.py --tables`](tools/sponaugle_grid.py) checks the published tables against their digests and reads off 1,476 and 1,248 |
| The last index, π(4 × 10¹⁸) = 95,676,260,903,887,607 | Published prime-count table | Same script. Also recounted here with primecount's Gourdon algorithm. |
| `witnesses`: a set bit in all 7,484,453 windows | This project. 10,800 prime neighborhoods were located by rank with primecount 9.1 and primesieve 12.0 on cloud machines. Each rank was then recounted independently with Deléglise–Rivat. | [`sponaugle_resieve.cpp`](tools/sponaugle_resieve.cpp) is a separate segmented sieve. It reproduced every one of the 7,035,033,600 residue bits. [`sponaugle_verify.py`](tools/sponaugle_verify.py) evaluates every window two ways, by a fast subset transform and by direct XOR over submasks (Lucas's theorem), and requires the two to agree. |

The [certificate](certificate/certificate.json) and its four evidence files record the digests of every input, program and result.

## Full replay

The 10,800 prime-neighborhood shards are 887 MB and are not stored in git. Download [`gilbreath-census-shards.zip`](https://github.com/sudodotslashsteph/gilbreaths-wall-finite-proof-lean/releases/tag/census-4e18-v1) from the release (886,506,798 bytes, SHA-256 `796466767e38f2bbdc402d8535cc5fabb670b10a7815eca1524f72cc116b0e7a`). Unzip it in the repository root, which creates `shards/`. [`certificate/SHARDS.SHA256SUMS`](certificate/SHARDS.SHA256SUMS) lists every shard's digest. Then run

How long it takes, on one ordinary core:

| Check | Time | Needs |
|---|---|---|
| `lean` | under 10 seconds | Lean 4.14.0 |
| `quick` | about 3 minutes | `g++`, NumPy |
| `full` | about 1.7 core-hours: about 0.6 s per prime neighborhood for the sieve, then seconds for the windows. Split it across cores with `--first`/`--last`. | 887 MB of shards, about 4 GB RAM |
| `inputs` | minutes, mostly download time | about 340 MB from the original publishers |
| `ranks` | about 1 minute per center with 4 threads near 4 × 10¹⁸, so roughly a week of CPU for all 10,800 | primecount |

```sh
bash replay.sh full shards                # independent sieve of all shards + all 7,484,453 windows
bash replay.sh inputs path/to/inputs      # fetch and audit the published tables and Sponaugle's logs (~340 MB)
bash replay.sh ranks path/to/shards 8     # optional: recount all 10,800 prime ranks (needs primecount; days of CPU)
```

For this release the full replay was rerun from scratch on a separate machine (12 Dec 2026, 4 cores). The independent sieve reproduced all 7,035,033,600 residue bits in all 10,800 shards, in 1.7 core-hours. The witness check then confirmed all 7,484,453 windows in 8 seconds, with the same weakest window and the same digest as the certificate ([log](certificate/spot-checks/full-replay-2026-12-12.txt)). As a spot check, primecount's Gourdon algorithm recounted π(4 × 10¹⁸) and the ranks of 34 centers spread across the range, and all agreed with the stored values ([log](certificate/spot-checks/gourdon-rank-spotcheck.txt)). Deléglise–Rivat was the algorithm used for the production audit.

## Wolfram notebook

[`notebook/Gilbreath-Wall.nb`](notebook/Gilbreath-Wall.nb) walks through the same three steps in Wolfram Language with small, fast examples: the triangle, parity as a cellular automaton, the power-of-two jump, a toy certificate you can run in seconds, and the weakest window. Its Markdown twin is [`notebook/Gilbreath-Wall.md`](notebook/Gilbreath-Wall.md).

## Prior work

This is a certificate, not a direct computation of the triangle. It starts from a direct computation and extends it. These results came first, and this work depends on several of them.

- A. M. Odlyzko, *Iterated absolute values of differences of consecutive primes*, Math. Comp. 61 (1993): the first 3.4 × 10¹¹ primes, that is, all primes below 10¹³.
- Jean-François Colonna: direct verification for primes below 1.5 × 10¹⁵.
- Simon Plouffe, [arXiv:2510.06688](https://arxiv.org/abs/2510.06688): computations to 10¹⁴.
- Lilian Delaveau, [gilbreath-cpu](https://github.com/lilian-miakito/gilbreath-cpu): all primes below 10¹⁶. This work also used parity (Lucas's theorem) as a speed-up.
- Jeff Sponaugle, [Gilbreath verification](https://sponaugle.com/math/gilbreath/): a direct computation that reached every prime below 3.5 × 10¹⁷ on 12 Dec 2026 and is heading for 10¹⁸. **This certificate starts from his published 2.4 × 10¹⁷ cut.**
- Chase, Hunter and Tao, [arXiv:2607.08712](https://arxiv.org/abs/2607.08712): the parentage lemma (Lemma 3.8) behind step 1.
- Vincent Granville, [arXiv:2607.04166](https://arxiv.org/abs/2607.04166): Gilbreath triangles of sieves.
- T. Oliveira e Silva, S. Herzog and S. Pardi: the [prime gap census](https://sweet.ua.pt/tos/gaps.html) and [prime counts](https://sweet.ua.pt/tos/primes.html) to 4 × 10¹⁸.
- Kim Walisch: [primecount](https://github.com/kimwalisch/primecount) and [primesieve](https://github.com/kimwalisch/primesieve).
- Matt Parker, ["Gaps Between Prime Gaps - Numberphile"](https://www.youtube.com/watch?v=Iv293b0fy_o), Numberphile, YouTube, Dec 5 2026: the Rule 102 picture of the triangle (about 16 minutes in).
- OEIS [A393110](https://oeis.org/A393110): the depth G(π(10ⁿ)).

## Repository map

| Path | What it holds |
|---|---|
| [`lean/`](lean/) | The five Lean 4.14 modules and `Axioms.lean`. About 740 lines, no Mathlib. |
| [`tools/`](tools/) | Grid geometry, shard reader and writer, independent sieve, witness checker, ledger audit |
| [`certificate/`](certificate/) | The certificate, its evidence files, the replay result, SHA-256 sums for all 10,800 shards, and rank spot checks |
| [`shards-sample/`](shards-sample/) | The 64 real prime neighborhoods that the weakest window reads (5.4 MB) |
| [`notebook/`](notebook/) | Wolfram notebook and its Markdown source |
| [`figures/`](figures/) | README figures and the script that draws them |
| [`replay.sh`](replay.sh) | One entry point for every check |

## Credits

**Steph Prime** (Old Well Labs, <steph@mishmesh.net>) led this work. Old Well Labs gave permission for its release. The work is Steph's own, and Old Well Labs does not own it.

The computational campaign and the Lean development were carried out with **Astra**, an AI research collaborator (OpenAI Codex). Claude (Anthropic) reviewed the certificate, reran the replay and packaged this repository. Thanks to Jeff Sponaugle for publishing his data in a form that others can audit.

Please cite this work with [`CITATION.cff`](CITATION.cff).

## Licence

MIT. See [LICENSE](LICENSE). The published tables and logs that `replay.sh inputs` downloads belong to their authors and are not redistributed here.
