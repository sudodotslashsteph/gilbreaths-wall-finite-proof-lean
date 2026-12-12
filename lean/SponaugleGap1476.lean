import RemoteRectangle

/-!
# Conditional wall certificates from the reported row-1199 binary prefix

The initial normalized row is `(p_j - 1)/2`, with the first odd prime at
index zero. Moving the large-height tiers forward by 114 checkpoint times
uses only the intermediate range where all positive half-gaps are at most
624. The three instances use the same conservative global height bound.
Each instance requests witnesses only through its own last block and
bounds on gaps only through its own last odd-prime index.
-/

namespace Gilbreath.SponaugleGap1476

abbrev oldEnd : Nat := 6155058500885864
abbrev q : Nat := 8796093022208 -- 2^43
abbrev rawEnd (l : Nat) := oldEnd + l * 8796093022144 -- advance by q - 64
abbrev ticks (k l : Nat) := k + l - 114
abbrev time (k l : Nat) := ticks k l * q

/-- The last strip is clipped to the last odd-prime index. The maximum
supported number of blocks keeps the witness on the cut and adjacent
binary cuts overlapping throughout the census. -/
structure Cutoff where
  lastIndex : Nat
  blocks : Nat
  beforeFinal : rawEnd (blocks - 1) ≤ lastIndex
  covered : lastIndex ≤ rawEnd blocks
  blockLimit : blocks ≤ 10178

def Cutoff.endpoint (stop : Cutoff) (l : Nat) := min (rawEnd l) stop.lastIndex

private theorem before_last (stop : Cutoff) {l : Nat} (hl : l < stop.blocks) :
    stop.endpoint l = rawEnd l := by
  apply Nat.min_eq_left
  have bound := stop.beforeFinal
  dsimp [rawEnd] at *
  omega

theorem final_endpoint (stop : Cutoff) : stop.endpoint stop.blocks = stop.lastIndex :=
  Nat.min_eq_right stop.covered

def tenTo18 : Cutoff := ⟨24739954287740858, 2113, by decide, by decide, by decide⟩
def firstGap1476 : Cutoff := ⟨34952141021660494, 3274, by decide, by decide, by decide⟩
def completeCensus : Cutoff := ⟨95676260903887605, 10178, by decide, by decide, by decide⟩

structure Arithmetic (stop : Cutoff) (a : Nat → Nat) : Prop where
  first : a 0 = 1
  /-- Sponaugle initial data in normalized coordinates. Closure carries the row-1199
  cut forward to the first rectangle checkpoint. -/
  early : ∀ t, 1 ≤ t → t ≤ 1199 → evolve a t 0 ≤ 1
  oldCut : ∀ j, 1199 + j ≤ oldEnd → evolve a 1199 j ≤ 1
  /-- Half of every odd-prime gap through the target lies between 1 and 738. -/
  gaps : ∀ j, j + 1 ≤ stop.lastIndex → 1 ≤ evolve a 1 j ∧ evolve a 1 j ≤ 738
  /-- The census gives a smaller maximum gap through the launch diagonal. -/
  launchGaps : ∀ j, j + 1 ≤ rawEnd 114 → 1 ≤ evolve a 1 j ∧ evolve a 1 j ≤ 624
  /-- One nonzero word on every update diagonal with at least one dyadic tick. -/
  witnesses : ∀ k l, 1 ≤ k → k ≤ 736 → l < stop.blocks → 114 < k+l → ∃ d, d < 64 ∧
    xorRow (fun i => oddBit (a ((stop.endpoint l - d - time k l) + i*q))) (ticks k l) 0 = true

private theorem persist {a : Nat → Nat} {b u v h j : Nat}
    (cut : ∀ i, u+i ≤ b → evolve a u i ≤ h) (later : u ≤ v)
    (within : v+j ≤ b) : evolve a v j ≤ h := by
  have steps : v = u+(v-u) := by omega
  rw [steps, ← evolve_add]
  exact evolve_le (fun i hi => cut (j+i) (by omega))

private theorem second_cut {a : Nat → Nat} {endAt cap : Nat}
    (gaps : ∀ i, i + 1 ≤ endAt → 1 ≤ evolve a 1 i ∧ evolve a 1 i ≤ cap)
    (j : Nat) (within : 2+j ≤ endAt) : evolve a 2 j ≤ cap-1 := by
  have left := gaps j (by omega)
  have right := gaps (j+1) (by omega)
  change gap (evolve a 1 j) (evolve a 1 (j+1)) ≤ cap-1
  simp only [gap]
  omega

/-- At checkpoint `(k,l)` the entire prefix through its endpoint has cap `737-k`. -/
theorem rectangle {stop : Cutoff} {a : Nat → Nat} (data : Arithmetic stop a) :
    ∀ k, k ≤ 736 → ∀ l, l ≤ stop.blocks → 114 < k+l →
      ∀ j, time k l + j ≤ stop.endpoint l → evolve a (time k l) j ≤ 737-k := by
  intro k
  induction k with
  | zero =>
    intro _ l _ nonempty j hj
    apply persist (second_cut data.gaps)
    · dsimp [time, ticks, q]
      omega
    · exact Nat.le_trans hj (Nat.min_le_right _ _)
  | succ k outer =>
    intro hk l
    induction l with
    | zero =>
      intro _ nonempty j hj
      have bound := persist data.oldCut (v := time (k+1) 0) (j := j)
        (by dsimp [time, ticks, q]; omega) (Nat.le_trans hj (Nat.min_le_left _ _))
      omega
    | succ l inner =>
      intro hl nonempty j hj
      by_cases seed : k+1+(l+1) = 115
      · have clock : time (k+1) (l+1) = q := by
          have one : ticks (k+1) (l+1) = 1 := by dsimp [ticks]; omega
          simp [time, one]
        rw [clock] at hj ⊢
        have endBound := Nat.le_trans hj (Nat.min_le_left _ _)
        have within : q+j ≤ rawEnd 114 := by dsimp [rawEnd] at *; omega
        have cap := persist (second_cut data.launchGaps) (by decide : 2 ≤ q) within
        omega
      obtain ⟨d, hd, mark⟩ := data.witnesses (k+1) l (by omega) hk (by omega) (by omega)
      let s := time (k+1) l
      let x := stop.endpoint l - d
      have bits := RemoteRectangle.sparse_parity a 43 (ticks (k+1) l) (x-s) 0
      change oddBit (evolve a s (x-s)) = _ at bits
      have odd : evolve a s (x-s) % 2 = 1 := by
        simpa [oddBit] using bits.trans mark
      have adjacent : time k (l+1) = s := by dsimp [s, time, ticks, q]; omega
      have step : time (k+1) (l+1) = s+q := by dsimp [s, time, ticks, q]; omega
      have old := before_last stop (l := l) (by omega)
      have next : stop.endpoint (l+1) ≤ rawEnd (l+1) := Nat.min_le_left _ _
      rw [step, ← evolve_add]
      apply advance_tier (s := s) (oldEnd := stop.endpoint l) (newEnd := stop.endpoint (l+1))
          (x := x) (j := j)
      · exact inner (by omega) (by omega)
      · intro i hi
        rw [← adjacent] at hi ⊢
        have bound := outer (by omega) (l+1) hl (by omega) i hi
        omega
      · dsimp [x, s, time, ticks, q]
        rw [old]
        have limit := stop.blockLimit
        dsimp [rawEnd, oldEnd] at *
        omega
      · exact Nat.sub_le _ _
      · dsimp [x]
        rw [old]
        dsimp [rawEnd, oldEnd, q] at *
        omega
      · exact odd
      · omega

theorem normalized_wall {stop : Cutoff} {a : Nat → Nat} (data : Arithmetic stop a) :
    ∀ l, l ≤ stop.blocks → ∀ t, 1 ≤ t → t ≤ stop.endpoint l → evolve a t 0 ≤ 1 := by
  intro l
  induction l with
  | zero =>
    intro _ t pos ends
    by_cases early : t ≤ 1199
    · exact data.early t pos early
    · exact persist data.oldCut (by omega) (Nat.le_trans ends (Nat.min_le_left _ _))
  | succ l ih =>
    intro hl t pos ends
    by_cases old : t ≤ stop.endpoint l
    · exact ih (by omega) t pos old
    · have cut := rectangle data 736 (by decide) (l+1) hl (by omega)
      apply persist cut
      · rw [before_last stop (l := l) (by omega)] at old
        have limit := stop.blockLimit
        dsimp [time, ticks, q, rawEnd, oldEnd] at *
        omega
      · exact ends

/-- The supplied cutoff and arithmetic evidence cover the entire ordinary wall. -/
theorem wall_through {stop : Cutoff} {a : Nat → Nat} (data : Arithmetic stop a) (row : Nat)
    (positive : 1 ≤ row) (within : row ≤ stop.lastIndex + 1) :
    evolve (restore a) row 0 = 1 := by
  obtain ⟨n, rfl⟩ := Nat.exists_eq_succ_of_ne_zero (by omega : row ≠ 0)
  apply ordinary_wall data.first (normalized_wall data stop.blocks (by omega))
  rw [final_endpoint]
  omega

/-- Wall target corresponding to the primes through 10^18. -/
theorem sponaugle_wall {a : Nat → Nat} (data : Arithmetic tenTo18 a) (row : Nat)
    (positive : 1 ≤ row) (within : row ≤ 24739954287740859) :
    evolve (restore a) row 0 = 1 := wall_through data row positive within

abbrev Inputs (a : Nat → Nat) := Arithmetic firstGap1476 a

/-- Wall target ending at the upper prime of the first gap of length 1,476. -/
theorem consecutive_wall {a : Nat → Nat} (data : Inputs a) (row : Nat)
    (positive : 1 ≤ row) (within : row ≤ 34952141021660495) :
    evolve (restore a) row 0 = 1 := wall_through data row positive within

/-- Wall target corresponding to the entire prime-gap census through 4 × 10^18. -/
theorem census_wall {a : Nat → Nat} (data : Arithmetic completeCensus a) (row : Nat)
    (positive : 1 ≤ row) (within : row ≤ 95676260903887606) :
    evolve (restore a) row 0 = 1 := wall_through data row positive within

end Gilbreath.SponaugleGap1476
