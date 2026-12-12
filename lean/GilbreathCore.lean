import Std

/-!
# Parentage in an absolute-difference triangle

A cell at a positive maximum of its starting window has ancestors only at
height zero or that maximum. This is the maximum-height case of the
parentage lemma of Chase, Hunter and Tao (Lemma 3.8).
-/

namespace Gilbreath

/-- The unsigned absolute difference of two natural numbers. -/
def gap (x y : Nat) : Nat := (x - y) + (y - x)

/-- Row zero is the input. Each further row takes adjacent absolute differences. -/
def evolve (a : Nat → Nat) : Nat → Nat → Nat
  | 0, j => a j
  | t + 1, j => gap (evolve a t j) (evolve a t (j + 1))

/-- A cell is bounded by any common upper bound on its starting window. -/
theorem evolve_le {a : Nat → Nat} {m t j : Nat}
    (hb : ∀ k, k ≤ t → a (j + k) ≤ m) : evolve a t j ≤ m := by
  induction t generalizing j with
  | zero => simpa [evolve] using hb 0 (by omega)
  | succ t ih =>
    have hl : evolve a t j ≤ m := ih (fun k hk => hb k (by omega))
    have hr : evolve a t (j + 1) ≤ m := by
      apply ih
      intro k hk
      simpa [Nat.add_assoc, Nat.add_comm 1 k] using hb (k + 1) (by omega)
    simp only [evolve, gap]
    omega

/-- Taking one initial difference and then evolving is a one-row time shift. -/
theorem evolve_step (a : Nat → Nat) (t j : Nat) :
    evolve (fun i => gap (a i) (a (i + 1))) t j = evolve a (t + 1) j := by
  induction t generalizing j with
  | zero => rfl
  | succ t ih => simp only [evolve, ih]

/-- A positive maximum at the tip forces every starting value in its window
to be either zero or that same maximum. -/
theorem max_parentage {a : Nat → Nat} {m t j : Nat} (hm : 0 < m)
    (hb : ∀ k, k ≤ t → a (j + k) ≤ m) (ht : evolve a t j = m) :
    ∀ k, k ≤ t → a (j + k) = 0 ∨ a (j + k) = m := by
  induction t generalizing a j with
  | zero =>
    intro k hk
    have : k = 0 := by omega
    simpa [this, evolve] using (Or.inr ht : a j = 0 ∨ evolve a 0 j = m)
  | succ t ih =>
    let b := fun i => gap (a i) (a (i + 1))
    have htip : evolve b t j = m := (evolve_step a t j).trans ht
    have hbounded (k : Nat) (hk : k ≤ t) : b (j + k) ≤ m := by
      have hl := hb k (by omega)
      have hr := hb (k + 1) (by omega)
      simp only [b, gap, Nat.add_assoc]
      omega
    have hrow := ih hbounded htip
    -- Some first difference must attain m. If they were all zero, the tip
    -- would be bounded by zero as well.
    have hseed : ∃ k, k ≤ t ∧ b (j + k) = m := by
      apply Classical.byContradiction
      intro h
      have hall (k : Nat) (hk : k ≤ t) : b (j + k) ≤ 0 := by
        rcases hrow k hk with hz | htop
        · omega
        · exact False.elim (h ⟨k, hk, htop⟩)
      have := evolve_le hall
      omega
    -- Across a zero difference the endpoints agree. Across a difference of
    -- m they are zero and m. Either way, extreme height propagates across
    -- that edge in both directions.
    let extreme := fun k => a (j + k) = 0 ∨ a (j + k) = m
    have hadj (k : Nat) (hk : k ≤ t) : extreme k ↔ extreme (k + 1) := by
      have hl := hb k (by omega)
      have hr := hb (k + 1) (by omega)
      have he := hrow k hk
      simp only [b, gap, Nat.add_assoc] at he
      dsimp [extreme]
      omega
    have hfrom (k : Nat) (hk : k ≤ t + 1) : extreme 0 ↔ extreme k := by
      induction k with
      | zero => rfl
      | succ k ihk => exact (ihk (by omega)).trans (hadj k (by omega))
    obtain ⟨s, hs, hdiff⟩ := hseed
    have hl := hb s (by omega)
    have hr := hb (s + 1) (by omega)
    simp only [b, gap, Nat.add_assoc] at hdiff
    have hex : extreme s := by
      dsimp [extreme]
      omega
    have hzero := (hfrom s (by omega)).mpr hex
    exact fun k hk => (hfrom k hk).mp hzero

end Gilbreath
