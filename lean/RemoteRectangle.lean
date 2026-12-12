import TierAdvance
import DyadicParity

/-!
# The finite rectangle of height certificates

The index of the first odd prime is 0. For the prime application, `a j` is
`(p_j - 1)/2`. The numerical data enter through `Inputs`. The terminal
prime at index `endpoint 381` is 2,421,669,468,356,653 in the computation.
-/

namespace Gilbreath.RemoteRectangle

abbrev q : Nat := 68719476736 -- 2^36
abbrev endpoint (l : Nat) := 44231080178271 + l * 68719476672 -- N + l*(q-64)
abbrev time (k l : Nat) := (k + l) * q

/-- The parity on a dyadic lattice is a shorter ordinary XOR triangle. -/
theorem sparse_parity (a : Nat → Nat) (z n c j : Nat) :
    oddBit (evolve a (n * 2^z) (c + j * 2^z)) =
      xorRow (fun i => oddBit (a (c + i * 2^z))) n j := by
  induction n generalizing j with
  | zero => simp [xorRow,evolve]
  | succ n ih =>
    rw [Nat.succ_mul, ← evolve_add, evolve_parity, xorRow_pow_two, xorRow]
    rw [ih j, Nat.add_assoc, ← Nat.succ_mul, ih (j+1)]

structure Inputs (a : Nat → Nat) : Prop where
  /-- The first normalized input represents the prime 3. -/
  first : a 0 = 1
  /-- The inherited computation covers the early wall and the initial binary cut. -/
  early : ∀ t, 1 ≤ t → t ≤ q → evolve a t 0 ≤ 1
  oldCut : ∀ j, q + j ≤ endpoint 0 → evolve a q j ≤ 1
  /-- Positive half-gaps through the last prime are at most 1132/2. -/
  gaps : ∀ j, j + 1 ≤ endpoint 381 → 1 ≤ evolve a 1 j ∧ evolve a 1 j ≤ 566
  /-- One sampled XOR bit equal to 1 in each of the 564 by 381 windows. -/
  witnesses : ∀ k l, 1 ≤ k → k ≤ 564 → l < 381 → ∃ d, d < 64 ∧
    xorRow (fun i => oddBit (a ((endpoint l - d - time k l) + i*q))) (k+l) 0 = true

private theorem persist {a : Nat → Nat} {b u v H j : Nat}
    (cut : ∀ i, u+i ≤ b → evolve a u i ≤ H) (later : u ≤ v)
    (within : v+j ≤ b) : evolve a v j ≤ H := by
  have steps : v = u+(v-u) := by omega
  rw [steps, ← evolve_add]
  exact evolve_le (fun i hi => cut (j+i) (by omega))

private theorem global_cut {a : Nat → Nat} (data : Inputs a) (j : Nat)
    (within : 2+j ≤ endpoint 381) : evolve a 2 j ≤ 565 := by
  have left := data.gaps j (by omega)
  have right := data.gaps (j+1) (by omega)
  change gap (evolve a 1 j) (evolve a 1 (j+1)) ≤ 565
  simp only [gap]; omega

/-- At the tile `(k,l)` the entire prefix through `endpoint l` has cap `565-k`. -/
theorem rectangle {a : Nat → Nat} (data : Inputs a) :
    ∀ k, k ≤ 564 → ∀ l, l ≤ 381 → 0 < k+l → ∀ j, time k l + j ≤ endpoint l →
      evolve a (time k l) j ≤ 565-k := by
  intro k
  induction k with
  | zero =>
    intro _ l hl nonempty j hj
    apply persist (global_cut data)
    · dsimp [time, q]; omega
    · dsimp [endpoint] at *; omega
  | succ k outer =>
    intro hk l
    induction l with
    | zero =>
      intro _ _ j hj
      have got := persist data.oldCut (v := time (k+1) 0) (j := j)
        (by dsimp [time, q]; omega) hj
      omega
    | succ l inner =>
      intro hl _ j hj
      obtain ⟨d, hd, mark⟩ := data.witnesses (k+1) l (by omega) hk (by omega)
      let s := time (k+1) l
      let x := endpoint l - d
      have bits := sparse_parity a 36 (k+1+l) (x-s) 0
      change oddBit (evolve a s (x-s)) = _ at bits
      have odd : evolve a s (x-s) % 2 = 1 := by
        have : oddBit (evolve a s (x-s)) = true := bits.trans mark
        simpa [oddBit] using this
      have adjacent : time k (l+1) = s := by dsimp [s,time,q]; omega
      have step : time (k+1) (l+1) = s+q := by dsimp [s,time,q]; omega
      rw [step, ← evolve_add]
      apply advance_tier (s := s) (oldEnd := endpoint l) (newEnd := endpoint (l+1))
          (x := x) (j := j)
      · exact inner (by omega) (by omega)
      · intro i hi
        rw [← adjacent] at hi ⊢
        have bound := outer (by omega) (l+1) hl (by omega) i hi
        omega
      · dsimp [x,s,time,endpoint,q]; omega
      · dsimp [x]; omega
      · dsimp [x,endpoint,q]; omega
      · exact odd
      · omega

/-- Every row between consecutive binary cuts also has binary normalized wall. -/
theorem normalized_wall {a : Nat → Nat} (data : Inputs a) :
    ∀ l, l ≤ 381 → ∀ t, 1 ≤ t → t ≤ endpoint l → evolve a t 0 ≤ 1 := by
  intro l
  induction l with
  | zero =>
    intro _ t pos ends
    by_cases early : t ≤ q
    · exact data.early t pos early
    · exact persist data.oldCut (by omega) (by omega)
  | succ l ih =>
    intro hl t pos ends
    by_cases old : t ≤ endpoint l
    · exact ih (by omega) t pos old
    · have cut := rectangle data 564 (by decide) (l+1) hl (by omega)
      apply persist cut
      · dsimp [time,endpoint,q] at *; omega
      · omega

/-- Ordinary wall rows 1 through 70,413,200,790,304 inclusive. -/
theorem consecutive_wall {a : Nat → Nat} (data : Inputs a) (n : Nat)
    (hn : n ≤ 70413200790303) : evolve (restore a) (n+1) 0 = 1 :=
  ordinary_wall data.first (normalized_wall data 381 (by decide)) n hn

/-- At row `2^46` there are 44,456,612,640 exact binary entries, each given
by the two endpoint parities. -/
theorem dyadic_values {a : Nat → Nat} (data : Inputs a) (j : Nat)
    (hj : j ≤ 44456612639) :
    evolve a (2^46) j = (oddBit (a j) ^^ oddBit (a (j+2^46))).toNat := by
  have cut := rectangle data 564 (by decide) 381 (by decide) (by decide)
  have small : evolve a (2^46) j ≤ 1 := persist cut (by decide) (by
    change 70368744177664 + j ≤ 70413200790303; omega)
  have parity := evolve_parity a (2^46) j
  rw [xorRow_pow_two] at parity
  rw [← parity]
  have : evolve a (2^46) j = 0 ∨ evolve a (2^46) j = 1 := by omega
  rcases this with hz | ho
  · simp [hz, oddBit]
  · simp [ho, oddBit]

end Gilbreath.RemoteRectangle
