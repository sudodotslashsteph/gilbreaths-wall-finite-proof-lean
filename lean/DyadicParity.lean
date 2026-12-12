import GilbreathCore

/-!
# Parity of the absolute-difference triangle

On parity bits one update is XOR. After a power-of-two number of updates
only the two endpoints contribute.
-/

namespace Gilbreath

/-- Odd heights have parity bit `true`. -/
def oddBit (n : Nat) : Bool := decide (n % 2 = 1)

/-- Adjacent XOR on rows indexed by natural numbers. -/
def xorRow (b : Nat → Bool) : Nat → Nat → Bool
  | 0, j => b j
  | t + 1, j => xorRow b t j ^^ xorRow b t (j + 1)

private theorem oddBit_gap (x y : Nat) :
    oddBit (gap x y) = (oddBit x ^^ oddBit y) := by
  rcases Nat.mod_two_eq_zero_or_one x with hx | hx <;>
    rcases Nat.mod_two_eq_zero_or_one y with hy | hy <;>
    simp [oddBit, hx, hy, gap] <;> omega

/-- Absolute differences and XOR have identical evolution after taking parity. -/
theorem evolve_parity (a : Nat → Nat) (t j : Nat) :
    oddBit (evolve a t j) = xorRow (fun i => oddBit (a i)) t j := by
  induction t generalizing j with
  | zero => rfl
  | succ t ih => simp only [evolve, oddBit_gap, ih, xorRow]

private theorem xorRow_add (b : Nat → Bool) (s t j : Nat) :
    xorRow b (s + t) j = xorRow (xorRow b s) t j := by
  induction t generalizing j with
  | zero => rfl
  | succ t ih =>
    change (xorRow b (s + t) j ^^ xorRow b (s + t) (j + 1)) = _
    rw [ih, ih]
    rfl

private theorem xor_middle (a b c : Bool) :
    ((a ^^ b) ^^ (b ^^ c)) = (a ^^ c) := by
  cases a <;> cases b <;> cases c <;> rfl

/-- At time `2^k` each bit is the XOR of the two ends of its window. -/
theorem xorRow_pow_two (b : Nat → Bool) (k j : Nat) :
    xorRow b (2^k) j = (b j ^^ b (j + 2^k)) := by
  induction k generalizing b j with
  | zero => rfl
  | succ k ih =>
    have h : 2^(k+1) = 2^k + 2^k := by rw [Nat.pow_succ]; omega
    rw [h, xorRow_add, ih, ih, ih, ← Nat.add_assoc]
    exact xor_middle _ _ _

private theorem xorRow_zero {b : Nat → Bool} (hb : ∀ j, b j = false) (t j : Nat) :
    xorRow b t j = false := by
  induction t generalizing j with
  | zero => exact hb j
  | succ t ih => simp [xorRow, ih]

private theorem lt_pow_two (n : Nat) : n < 2^n := by
  induction n with
  | zero => decide
  | succ n ih => rw [Nat.pow_succ]; omega

/-- All bits vanish at some depth exactly when a power of two is a period
of the starting bit row. This holds for any starting row, periodic or otherwise. -/
theorem xor_extinction_iff_dyadic_period (b : Nat → Bool) :
    (∃ t, ∀ j, xorRow b t j = false) ↔ (∃ k, ∀ j, b j = b (j + 2^k)) := by
  constructor
  · rintro ⟨t, ht⟩
    refine ⟨t, fun j => ?_⟩
    have h : xorRow b (2^t) j = false := by
      have hsum := Nat.add_sub_of_le (Nat.le_of_lt (lt_pow_two t))
      rw [← hsum, xorRow_add]
      exact xorRow_zero ht _ _
    rw [xorRow_pow_two] at h
    cases h₁ : b j <;> cases h₂ : b (j + 2^t) <;> simp_all
  · rintro ⟨k, hk⟩
    refine ⟨2^k, fun j => ?_⟩
    rw [xorRow_pow_two, ← hk j, Bool.xor_self]

private def ShiftPeriod (b : Nat → Bool) (p : Nat) : Prop := ∀ j, b j = b (j + p)

private theorem period_mul {b : Nat → Bool} {p : Nat} (hp : ShiftPeriod b p) (n : Nat) :
    ShiftPeriod b (p * n) := by
  induction n with
  | zero => intro j; simp
  | succ n ih =>
    intro j
    rw [Nat.mul_succ, ← Nat.add_assoc]
    exact (ih j).trans (hp _)

/-- A period `d * (2s+1)` lets us halve a power-of-two multiple of `d`
that is also a period, all the way back to `d`. -/
private theorem period_halve_to {b : Nat → Bool} {d s : Nat}
    (hp : ShiftPeriod b (d * (2*s+1))) (k : Nat) :
    ShiftPeriod b (d * 2^k) → ShiftPeriod b d := by
  induction k with
  | zero => simp
  | succ k ih =>
    intro hk
    apply ih
    let h := d * 2^k
    have hdouble : ShiftPeriod b (h * 2) := by
      simpa [h, Nat.pow_succ, Nat.mul_assoc] using hk
    have heven := period_mul hdouble s
    have hodd : ShiftPeriod b (h * (2*s+1)) := by
      simpa [h, Nat.mul_assoc, Nat.mul_comm, Nat.mul_left_comm] using period_mul hp (2^k)
    intro j
    have hsum : j + h * (2*s+1) = (j + h) + (h*2)*s := by
      rw [Nat.mul_add, Nat.mul_one, ← Nat.mul_assoc]
      omega
    exact (hodd j).trans (hsum ▸ (heven (j+h))).symm

/-- For a row of known period `2^e * (2s+1)`, all bits eventually vanish
exactly when shifting by the power-of-two factor already preserves every bit. -/
theorem xor_extinction_iff_period_factor (b : Nat → Bool) (e s : Nat)
    (hp : ∀ j, b j = b (j + 2^e * (2*s+1))) :
    (∃ t, ∀ j, xorRow b t j = false) ↔ (∀ j, b j = b (j + 2^e)) := by
  rw [xor_extinction_iff_dyadic_period]
  constructor
  · rintro ⟨k, hk⟩
    apply period_halve_to hp k
    simpa only [Nat.mul_comm (2^e) (2^k)] using period_mul hk (2^e)
  · exact fun h => ⟨e, h⟩

private theorem period_of_block {b : Nat → Bool} {p h : Nat} (hp : ShiftPeriod b p)
    (hpPos : 0 < p) (start : Nat)
    (hblock : ∀ i, i < p → b (start + i) = b (start + i + h)) : ShiftPeriod b h := by
  intro j
  -- Move j past the start by whole periods, then reduce its offset modulo p.
  let n := j + p * start - start
  have hn : start + n = j + p * start := by
    have := Nat.le_mul_of_pos_left start hpPos
    dsimp [n]
    omega
  have hsplit := Nat.mod_add_div n p
  have hpos : start + n % p + p * (n / p) = j + p * start := by omega
  have hpos' : start + n % p + h + p * (n / p) = j + h + p * start := by omega
  calc
    b j = b (j + p * start) := period_mul hp start j
    _ = b (start + n % p) := hpos ▸ (period_mul hp (n / p) (start + n % p)).symm
    _ = b (start + n % p + h) := hblock _ (Nat.mod_lt _ hpPos)
    _ = b (j + h + p * start) := hpos' ▸ period_mul hp (n / p) (start + n % p + h)
    _ = b (j + h) := (period_mul hp start (j+h)).symm

/-- A new periodic row inherits XOR persistence when it copies enough consecutive
bits of a persistent old row. The old period is `p`, and `2^e` is the largest
power-of-two factor of the new period. The copied block may start anywhere
in either row. -/
theorem xor_persists_of_shared_block (old new : Nat → Bool) (p e s startOld startNew : Nat)
    (hp : 0 < p) (oldPeriod : ∀ j, old j = old (j+p))
    (newPeriod : ∀ j, new j = new (j + 2^e * (2*s+1)))
    (hcopy : ∀ i, i < p + 2^e → old (startOld+i) = new (startNew+i))
    (persists : ¬ ∃ t, ∀ j, xorRow old t j = false) :
    ¬ ∃ t, ∀ j, xorRow new t j = false := by
  intro dies
  have hnew := (xor_extinction_iff_period_factor new e s newPeriod).mp dies
  apply persists
  apply (xor_extinction_iff_dyadic_period old).mpr
  refine ⟨e, period_of_block oldPeriod hp startOld ?_⟩
  intro i hi
  calc
    old (startOld+i) = new (startNew+i) := hcopy i (Nat.lt_of_lt_of_le hi (Nat.le_add_right _ _))
    _ = new (startNew+i + 2^e) := hnew _
    _ = old (startOld+i + 2^e) := by
      simpa only [Nat.add_assoc] using (hcopy (i + 2^e) (by omega)).symm

/-- On arbitrary height rows this criterion characterizes the first appearance
of an all-even row (at an unspecified time). -/
theorem even_row_exists_iff_dyadic_period (a : Nat → Nat) :
    (∃ t, ∀ j, oddBit (evolve a t j) = false) ↔
      (∃ k, ∀ j, oddBit (a j) = oddBit (a (j + 2^k))) := by
  simpa only [evolve_parity] using xor_extinction_iff_dyadic_period (fun j => oddBit (a j))

end Gilbreath
