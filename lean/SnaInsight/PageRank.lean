import Mathlib.Basic.Real.Basic
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

/-!
The PageRank update `F r = α M r + (1 - α) x` is a contraction in the ℓ¹ norm with factor `α`
when `M` is non-negative with columns summing to one (requirement M6, task A5).
-/

open Finset

namespace SnaInsight

variable {V : Type*} [Fintype V]

/-- The ℓ¹ norm of a vector. -/
def l1 (z : V → ℝ) : ℝ := ∑ v, |z v|

/-- Entries are non-negative and every column sums to one. -/
structure ColumnStochastic (M : V → V → ℝ) : Prop where
  nonneg : ∀ v u, 0 ≤ M v u
  col_sum : ∀ u, ∑ v, M v u = 1

/-- One PageRank update. -/
def step (M : V → V → ℝ) (α : ℝ) (x r : V → ℝ) : V → ℝ :=
  fun v => α * ∑ u, M v u * r u + (1 - α) * x v

/-- A column-stochastic matrix does not increase the ℓ¹ norm. -/
theorem l1_mulVec_le {M : V → V → ℝ} (hM : ColumnStochastic M) (z : V → ℝ) :
    l1 (fun v => ∑ u, M v u * z u) ≤ l1 z := by
  unfold l1
  calc ∑ v, |∑ u, M v u * z u|
      ≤ ∑ v, ∑ u, M v u * |z u| := by
        refine sum_le_sum fun v _ => ?_
        refine (abs_sum_le_sum_abs _ _).trans (sum_le_sum fun u _ => ?_)
        rw [abs_mul, abs_of_nonneg (hM.nonneg v u)]
    _ = ∑ u, (∑ v, M v u) * |z u| := by
        rw [sum_comm]
        exact sum_congr rfl fun u _ => (sum_mul _ _ _).symm
    _ = ∑ u, |z u| := by simp [hM.col_sum]

/-- The PageRank update is a contraction with factor `α`. -/
theorem step_contraction {M : V → V → ℝ} (hM : ColumnStochastic M) {α : ℝ} (hα : 0 ≤ α)
    (x a b : V → ℝ) :
    l1 (step M α x a - step M α x b) ≤ α * l1 (a - b) := by
  have h : step M α x a - step M α x b = fun v => α * ∑ u, M v u * (a - b) u := by
    funext v
    simp only [step, Pi.sub_apply, mul_sub, sum_sub_distrib]
    ring
  rw [h]
  have hscale : l1 (fun v => α * ∑ u, M v u * (a - b) u)
      = α * l1 (fun v => ∑ u, M v u * (a - b) u) := by
    unfold l1
    rw [mul_sum]
    exact sum_congr rfl fun v _ => by rw [abs_mul, abs_of_nonneg hα]
  rw [hscale]
  exact mul_le_mul_of_nonneg_left (l1_mulVec_le hM _) hα

/-- Consequently there is at most one PageRank vector when `α < 1`. -/
theorem fixedPoint_unique {M : V → V → ℝ} (hM : ColumnStochastic M) {α : ℝ} (hα : 0 ≤ α)
    (hα1 : α < 1) {x a b : V → ℝ} (ha : step M α x a = a) (hb : step M α x b = b) :
    a = b := by
  have h := step_contraction hM hα x a b
  rw [ha, hb] at h
  have hnonneg : 0 ≤ l1 (a - b) := sum_nonneg fun _ _ => abs_nonneg _
  have hzero : l1 (a - b) = 0 := by nlinarith
  funext v
  have := (sum_eq_zero_iff_of_nonneg fun w _ => abs_nonneg ((a - b) w)).mp hzero v (mem_univ v)
  exact sub_eq_zero.mp (abs_eq_zero.mp this)

end SnaInsight
