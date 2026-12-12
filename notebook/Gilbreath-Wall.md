# Gilbreath's wall through 4 × 10¹⁸

## Every row of Gilbreath's prime triangle through π(4 × 10¹⁸) − 1 starts with 1. This notebook shows how a Lean proof, a parity trick from cellular automata and 7.5 million 64-bit words certify it, with small calculations you can run in seconds.

*Steph Prime (Old Well Labs) · steph@mishmesh.net · December 2026*

*In this Markdown copy the pictures are not shown. Open Gilbreath-Wall.nb in Wolfram to see them. All 12 input cells were run in Wolfram 15.0.1; each takes under half a second.*

Write the primes in a row. Under each neighbouring pair, write the absolute difference. Repeat. Gilbreath's conjecture says every row after the first starts with 1. It is still open.

The companion repository certifies it for every row through **95,676,260,903,887,606** = π(4 × 10¹⁸) − 1, which covers all primes below 4 × 10¹⁸. Lean checks the deduction. Ordinary programs check the arithmetic. This notebook shows the three ideas behind it, each with a small calculation that runs in seconds.

**Short version:**
- **Parity is a cellular automaton.** Mod 2, the triangle is elementary rule 102.
- **Powers of two let you jump.** Row t of that automaton is an XOR over the binary submasks of t, so far-away rows cost almost nothing.
- **One odd cell lowers a cap.** If a window's heights are at most h + 1 and one ancestor is odd and at most h, every descendant is at most h. Repeat 736 times and the cap reaches 1.

## 1. The triangle and its wall

```wl
gilbreath[n_Integer] := NestList[Abs[Differences[#]] &, Prime[Range[n]], n - 1];
tri = gilbreath[40];
ArrayPlot[PadRight[#, 40, -1] & /@ Rest[tri], ColorRules -> {-1 -> White, 0 -> GrayLevel[0.93], 1 -> RGBColor["#0f766e"], _ -> RGBColor["#ea580c"]}, Mesh -> True, MeshStyle -> GrayLevel[0.85], Frame -> False, ImageSize -> 480, PlotLabel -> Style["Rows 1-39 for the first 40 primes: teal 1, gray 0, orange 2 or more", 11, Black]]
```

The left column is the **wall**. Check it directly for the first 2,000 primes:

```wl
wall = First /@ Rest[gilbreath[2000]];
{Length[wall], Union[wall]}
```

## 2. Parity is a cellular automaton

Halve everything: put a = (p − 1)/2 for the odd primes. The ordinary triangle below row 0 is twice this one, so the wall says the normalized wall stays in {0, 1}. Mod 2, an absolute difference is an XOR. So the parity of the triangle follows the rule "XOR with your right neighbour", which is elementary cellular automaton **rule 102**.

```wl
a = (Prime[Range[2, 401]] - 1)/2;
heights = NestList[Abs[Differences[#]] &, a, 200];
xorRows = NestList[BitXor[Most[#], Rest[#]] &, Mod[a, 2], 200];
Mod[heights, 2] === xorRows
```

```wl
ArrayPlot[CellularAutomaton[102, Mod[a, 2], 150][[All, ;; 250]], ColorRules -> {1 -> RGBColor["#0f766e"], 0 -> White}, ImageSize -> 520, PlotLabel -> Style["Parity of the prime triangle is rule 102", 11, Black]]
```

## 3. Powers of two let you jump

After 2ᵏ steps of rule 102, all the intermediate binomial coefficients are even. Only two inputs survive: cell j on row 2ᵏ is b(j) XOR b(j + 2ᵏ). For any row t, Lucas's theorem says cell j is the XOR of b(j + m) over the binary submasks m of t.

```wl
b = Mod[(Prime[Range[2, 3001]] - 1)/2, 2];
row[t_] := Nest[BitXor[Most[#], Rest[#]] &, b, t];
submasks[t_] := Select[Range[0, t], BitAnd[#, t] == # &];
lucas[t_, j_] := Fold[BitXor, 0, b[[j + 1 + submasks[t]]]];
{row[1024][[;; 12]] === Table[BitXor[b[[j + 1]], b[[j + 1025]]], {j, 0, 11}], AllTrue[{77, 300, 1000, 1999}, Function[t, row[t][[;; 20]] === Table[lucas[t, j], {j, 0, 19}]]]}
```

The certificate uses the stride q = 2⁴³. Its weakest window sits on row 8,867 × 2⁴³ = 77,994,956,827,918,336. Since 8,867 has six binary 1s, each cell there is the XOR of 2⁶ = 64 prime residues.

```wl
{8867*2^43, DigitCount[8867, 2, 1], Length[submasks[8867]]}
```

## 4. One odd cell lowers a cap

Here is a small window whose heights are at most 4. A cell on a later row can equal 4 only if every ancestor in its window is 0 or 4. The bottom cell has the whole window as its ancestors, including the 3. That 3 is odd and below 4, so the bottom cell is at most 3.

```wl
w = {4, 0, 3, 4, 0, 4, 4};
NestList[Abs[Differences[#]] &, w, 6]
```

```wl
And @@ Table[Max[Nest[Abs[Differences[#]] &, v, 6]] < 4 || ! MemberQ[v, 1 | 3], {v, Tuples[{0, 1, 2, 3, 4}, 7]}]
```

That brute-force check runs over all 78,125 windows of length 7 with entries from 0 to 4. A tip of 4 never happens when an odd entry (1 or 3) is present. In the prime triangle we usually cannot read a height, but we can read its parity by the jump of section 3. An odd value under a cap of h + 1 is at most h whenever the cap from the tier before already applies.

The certificate starts from a cap of 737. That is the largest half-gap, 738, minus 1, because the largest prime gap below 4 × 10¹⁸ is 1,476. It lowers the cap 736 times across 10,178 blocks. Each step needs one odd cell in a window of 64 consecutive positions. That makes 7,484,453 windows.

## 5. The weakest window, from the primes

Of the 7,484,453 windows, the one with the fewest odd cells is at tier 325, block 8,656. Its 64-bit word is the XOR of these 64 words, one per prime neighborhood:

```wl
words = {16^^7a45746bb67ea3f9, 16^^8b120cdaacef503a, 16^^740660d8754b46fe, 16^^7294560cd6f4d76d, 16^^1303936f8507faf2, 16^^f746aa9ef7442e96, 16^^be85274cacacff71, 16^^49a90cc85fac44d8, 16^^edfcff7bad9b31e9, 16^^cf562b2f163c9b62, 16^^ec34b07c4c7d184a, 16^^899f4d8a3bcf402f, 16^^034b70e58caa481d, 16^^7270035b484af846, 16^^6177726d3aef0948, 16^^b28cc5b4ff2bd011, 16^^aaa989524ce8960b, 16^^b63c21e2b0dafa90, 16^^32148a6bff2fbb25, 16^^a0d4193a97f0e46c, 16^^d56e483b480fcb12, 16^^12f1794e7b8a39c6, 16^^5214e9ad82b473c8, 16^^51594019c7b14474, 16^^e5332b131320283d, 16^^80428c882dea96b6, 16^^869e00a833142ca1, 16^^170ee7cb5ccba075, 16^^61aab7579f59369a, 16^^f333055cd47b9617, 16^^dcea720a489a8cc5, 16^^cc748ae3a78d4378, 16^^a175224a589cf625, 16^^da9882cb519154c4, 16^^7b56e535c54276f3, 16^^eed0d2454dc32892, 16^^cd6d4cbdba60294d, 16^^8ecec5c7983e48e5, 16^^11a309c4d653951c, 16^^cd1e931f4f61575f, 16^^cc94acb6e0ed1698, 16^^f4e85387941f1b49, 16^^71419ed577981e57, 16^^79ce3ca9188961c5, 16^^4f11399d1566bbfc, 16^^3b10f1059bab346a, 16^^c87407795d50a656, 16^^14a434a145b54f65, 16^^59b599399582eca7, 16^^7c2a7032d4203a7f, 16^^d9cc5a50f4259499, 16^^88e2cd5525ddc760, 16^^c2cbf32f6b1b03d6, 16^^fa9266ccdc5bf12e, 16^^a35c049e761d9530, 16^^40e783d7bce18aae, 16^^edcaaba638b12627, 16^^ee3f5b0876b0de98, 16^^f365eea6fd4da895, 16^^341ea89ed659c4c6, 16^^ef352e4aca7775b2, 16^^5446bab35f5dcaea, 16^^666401aa22fa2c06, 16^^639566d12e5b1fdc};
weakest = BitXor @@ words;
{BaseForm[weakest, 16], DigitCount[weakest, 2, 1]}
```

```wl
ArrayPlot[{Reverse[IntegerDigits[weakest, 2, 64]]}, ColorRules -> {1 -> RGBColor["#0f766e"], 0 -> White}, Mesh -> True, MeshStyle -> GrayLevel[0.8], ImageSize -> 600, AspectRatio -> 1/64*1.2, PlotLabel -> Style["The weakest window: 12 odd cells out of 64. One is enough.", 11, Black]]
```

Each of those words is 64 consecutive prime residues mod 4. The last one comes from 64 consecutive primes just above 3.4 × 10¹⁸. Wolfram can rebuild it from scratch. A bit is 1 when the prime is 3 mod 4.

```wl
ps = NestList[NextPrime, 3427808629974226541, 63];
{Last[ps] == 3427808629974229549, FromDigits[Mod[(ps - 1)/2, 2], 2] == Last[words]}
```

The repository's independent sieve rebuilds all 64 words this way, and all 7,035,033,600 residues behind the whole certificate.

## 6. What the certificate says

```wl
Grid[{{"Last row certified", "95,676,260,903,887,606 = \[Pi](4\[Times]10^18) \[Minus] 1"}, {"Largest prime gap in range", "1,476 (after 1,425,172,824,437,699,411)"}, {"Stride q", "2^43"}, {"Tiers \[Times] blocks", "736 \[Times] 10,178"}, {"Prime neighborhoods", "10,800 \[Times] 651,392 primes"}, {"Windows checked", "7,484,453, all non-empty"}, {"Fewest odd cells", "12 of 64"}, {"Lean theorem", "Gilbreath.SponaugleGap1476.census_wall"}}, Alignment -> Left, Frame -> All, FrameStyle -> GrayLevel[0.8], Background -> {None, {GrayLevel[0.96], None}}, BaseStyle -> {Black, FontFamily -> "Arial", 12}, Spacings -> {1.5, 0.8}]
```

The deduction rests on three published inputs: Jeff Sponaugle's direct computation of the triangle for every prime below 2.4 × 10¹⁷, the Oliveira e Silva–Herzog–Pardi prime gap census, and their prime counts to 4 × 10¹⁸. The repository's README lists exactly what Lean proves and what the programs check.

Code, proofs and data: [github.com/sudodotslashsteph/gilbreaths-wall-finite-proof-lean](https://github.com/sudodotslashsteph/gilbreaths-wall-finite-proof-lean). Questions and corrections are welcome here or at steph@mishmesh.net.
