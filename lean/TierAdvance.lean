import GilbreathCore

/-!
# Extending a height bound by a common odd witness

The input `a` is a cut at time `s`. Its value at column `i` has right
endpoint `s + i` in the original input. The cell at column `j` after
`q` further differences uses the closed endpoint interval
`[s + j, s + j + q]` of this cut.
-/

namespace Gilbreath

/-- A single strictly intermediate input excludes the maximum at the tip. -/
theorem one_tier_drop {a : Nat → Nat} {h q j k : Nat}
    (bound : ∀ i, i ≤ q → a (j + i) ≤ h + 1)
    (inside : k ≤ q) (positive : 0 < a (j + k)) (small : a (j + k) ≤ h) :
    evolve a q j ≤ h := by
  have upper := evolve_le bound
  apply Classical.byContradiction
  intro excess
  have atMax : evolve a q j = h + 1 := by omega
  have extreme := max_parentage (by omega) bound atMax k inside
  omega

/-- An odd witness at endpoint `x` advances a cap from `oldEnd` to `newEnd`.
The outer cap is one higher. The overlap condition `newEnd ≤ x + q`
places the witness in the ancestry of every newly covered cell. -/
theorem advance_tier {a : Nat → Nat} {s q h oldEnd newEnd x : Nat}
    (inner : ∀ i, s + i ≤ oldEnd → a i ≤ h)
    (outer : ∀ i, s + i ≤ newEnd → a i ≤ h + 1)
    (existsOnCut : s ≤ x) (behind : x ≤ oldEnd) (overlap : newEnd ≤ x + q)
    (oddWitness : a (x - s) % 2 = 1) :
    ∀ j, s + j + q ≤ newEnd → evolve a q j ≤ h := by
  intro j hj
  by_cases kept : s + j + q ≤ oldEnd
  · exact evolve_le (fun i hi => inner (j + i) (by omega))
  · let k := x - (s + j)
    have index : j + k = x - s := by dsimp [k]; omega
    apply one_tier_drop (k := k)
    · exact fun i hi => outer (j + i) (by omega)
    · dsimp [k]; omega
    · rw [index]; omega
    · rw [index]; exact inner (x - s) (by omega)

/-- Taking a cut and continuing computes the original triangle. -/
theorem evolve_add (a : Nat → Nat) (n q j : Nat) :
    evolve (evolve a n) q j = evolve a (n + q) j := by
  induction q generalizing j with
  | zero => rfl
  | succ q ih => simp only [Nat.add_succ, evolve, ih]; rfl

/-- Every certified cap holds simultaneously at each checkpoint `s + n*q`.
`a` is the row at time `s`. All right endpoints are inclusive. Expanding
a tier requires a witness in the overlap and coverage by the next tier at
the preceding checkpoint. The uppermost tier uses the initial global bound. -/
theorem checkpoint_caps {a : Nat → Nat} {s q H E : Nat}
    (endAt : Nat → Nat → Nat)
    (globalCap : ∀ i, s + i ≤ E → a i ≤ H)
    (topEnd : ∀ n, endAt n H ≤ E)
    (initial : ∀ h, 1 ≤ h → h < H → ∀ i, s + i ≤ endAt 0 h → a i ≤ h)
    (schedule : ∀ n h, 1 ≤ h → h < H →
      endAt (n + 1) h ≤ endAt n h ∨
      (endAt (n + 1) h ≤ endAt n (h + 1) ∧
       ∃ x, s + n*q ≤ x ∧ x ≤ endAt n h ∧ endAt (n + 1) h ≤ x + q ∧
         evolve a (n*q) (x - (s + n*q)) % 2 = 1)) :
    ∀ n h, 1 ≤ h → h ≤ H → ∀ j, s + n*q + j ≤ endAt n h →
      evolve a (n*q) j ≤ h := by
  intro n
  induction n with
  | zero =>
    intro h hlo hhi j hj
    simp only [Nat.zero_mul, Nat.add_zero] at hj ⊢
    by_cases eqTop : h = H
    · subst h; exact globalCap j (Nat.le_trans hj (topEnd 0))
    · exact initial h hlo (by omega) j hj
  | succ n ih =>
    intro h hlo hhi j hj
    by_cases eqTop : h = H
    · subst h
      have reaches := Nat.le_trans hj (topEnd (n + 1))
      exact evolve_le (fun i hi => globalCap (j + i) (by omega))
    · have below : h < H := by omega
      rw [Nat.succ_mul, ← evolve_add]
      rw [Nat.succ_mul] at hj
      rcases schedule n h hlo below with unchanged | ⟨outerEnd, x, hx, behind, overlap, odd⟩
      · exact evolve_le (fun i hi => ih h hlo hhi (j + i) (by omega))
      · apply advance_tier (s := s + n*q) (oldEnd := endAt n h)
          (newEnd := endAt (n + 1) h) (x := x) (j := j)
        · exact ih h hlo hhi
        · exact fun i hi => ih (h + 1) (by omega) (by omega) i (Nat.le_trans hi outerEnd)
        · exact hx
        · exact behind
        · exact overlap
        · exact odd
        · omega

/-- A binary prefix at a cut covers every wall row whose endpoint is in the prefix. -/
theorem binary_cut_to_wall {a : Nat → Nat} {s n t B : Nat}
    (binary : ∀ i, s + n + i ≤ B → evolve a n i ≤ 1)
    (afterCut : n ≤ t) (within : s + t ≤ B) : evolve a t 0 ≤ 1 := by
  have time : t = n + (t - n) := by omega
  rw [time, ← evolve_add]
  exact evolve_le (fun i hi => binary (0 + i) (by omega))

/-- Restore the prime 2 and undo the odd-prime normalization `a_j = (p_j - 1)/2`. -/
def restore (a : Nat → Nat) : Nat → Nat
  | 0 => 2
  | j + 1 => 2 * a j + 1

theorem restored_tail (a : Nat → Nat) (n j : Nat) :
    evolve (restore a) (n + 1) (j + 1) = 2 * evolve a (n + 1) j := by
  induction n generalizing j with
  | zero => simp only [evolve, restore, gap]; omega
  | succ n ih =>
    change gap (evolve (restore a) (n + 1) (j + 1))
      (evolve (restore a) (n + 1) ((j + 1) + 1)) =
      2 * gap (evolve a (n + 1) j) (evolve a (n + 1) (j + 1))
    rw [ih j, ih (j + 1)]
    simp only [gap]; omega

/-- Binary normalized wall entries through `T` give ordinary wall entries of 1
through `T+1`, when the first odd prime is 3. Here `n=0` yields ordinary row 1. -/
theorem ordinary_wall {a : Nat → Nat} {T : Nat} (first : a 0 = 1)
    (binary : ∀ n, 1 ≤ n → n ≤ T → evolve a n 0 ≤ 1) :
    ∀ n, n ≤ T → evolve (restore a) (n + 1) 0 = 1 := by
  intro n
  induction n with
  | zero => intro _; simp [evolve, restore, first, gap]
  | succ n ih =>
    intro hn
    have prev := ih (by omega)
    have small := binary (n + 1) (by omega) hn
    change gap (evolve (restore a) (n + 1) 0) (evolve (restore a) (n + 1) 1) = 1
    rw [prev, restored_tail a n 0]
    simp only [gap]; omega

end Gilbreath
