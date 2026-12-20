import Mathlib.Analysis.SpecialFunctions.Pow.Asymptotics

/-!
# KZO 原创结果：L[1/2,c] 复杂率 ⇒ 次多项式（渐近胜过 Pollard rho 基准）

This file is an independent, original corollary built on the complexity-rate
predicate `ECSolve.Specification.rate` from `kzoacn/math`
(`lean/ec-dlog-lean/certified/ECSolve/Specification.lean`, copied verbatim
below as `KzoOriginal.rate` because we compile against the `lean/dlog`
Mathlib pin).

The results:
* `KzoOriginal.tendsto_log_div_id`  : `log x / x → 0` at infinity;
* `KzoOriginal.tendsto_loglog_div_log` : `log (log q) / log q → 0` along ℕ;
* `KzoOriginal.rate_subpolynomial` : a rate-`c` machine (any `c > 0`) is
  eventually bounded by `q ^ ε` for every `ε > 0`;
* `KzoOriginal.rate_lt_half` : in particular, `rate t c` (c > 0) gives
  `t q ≤ q ^ (1/2)` eventually, i.e. the L[1/2,c] bound beats the Pollard-rho
  `q^(1/2)` benchmark asymptotically;
* `KzoOriginal.sqrt12_lt_two_sqrt6` : the ECDLP constant √12 is smaller than
  the general-finite-field constant 2√6.
-/

open Filter Real Asymptotics
open scoped Topology

namespace KzoOriginal

/-- The complexity-rate predicate of `ECSolve.Specification.rate`
(ec-dlog-lean/certified/ECSolve/Specification.lean), copied verbatim. -/
def rate (t : ℕ → ℕ) (c : ℝ) : Prop :=
  Tendsto (fun q => Real.log (t q) / Real.sqrt (Real.log q * Real.log (Real.log q))) atTop (nhds c) ∧
  ∀ ε : ℝ, 0 < ε → ∀ᶠ q in atTop,
    (t q : ℝ) ≤ Real.exp ((c + ε) * Real.sqrt (Real.log q * Real.log (Real.log q)))

/-- `log x / x → 0` as `x → ∞`. -/
theorem tendsto_log_div_id : Tendsto (fun x : ℝ => Real.log x / x) atTop (nhds 0) := by
  have h : Real.log =o[atTop] (id : ℝ → ℝ) := Real.isLittleO_log_id_atTop
  have h2 : Tendsto (fun x : ℝ => Real.log x / id x) atTop (nhds 0) :=
    (isLittleO_iff_tendsto (f := Real.log) (g := (id : ℝ → ℝ))
      (fun x hx => by simp only [id_eq] at hx; simp [hx])).mp h
  simpa using h2

/-- `log (log q) / log q → 0` along the naturals. -/
theorem tendsto_loglog_div_log :
    Tendsto (fun q : ℕ => Real.log (Real.log q) / Real.log q) atTop (nhds 0) := by
  have h3 : Tendsto (fun q : ℕ => Real.log q) atTop atTop :=
    Real.tendsto_log_atTop.comp (tendsto_natCast_atTop_atTop (R := ℝ))
  exact tendsto_log_div_id.comp h3

/-- Any eventual `L[1/2]` upper bound with positive leading constant is
eventually below every positive power of `q`. -/
theorem rate_subpolynomial {t : ℕ → ℕ} {c : ℝ} (hc : 0 < c) (h : rate t c) :
    ∀ ε : ℝ, 0 < ε → ∀ᶠ q in atTop, (t q : ℝ) ≤ (q : ℝ) ^ ε := by
  intro ε hε
  obtain ⟨_, hbound⟩ := h
  have hδ : 0 < ε / 2 := by positivity
  have h1 := hbound (ε / 2) hδ
  set K : ℝ := ε / (c + ε / 2) with hKdef
  have hcd : 0 < c + ε / 2 := by positivity
  have hK : 0 < K := by positivity
  have hlogtop : Tendsto (fun q : ℕ => Real.log q) atTop atTop :=
    Real.tendsto_log_atTop.comp (tendsto_natCast_atTop_atTop (R := ℝ))
  have hlog1 : ∀ᶠ q : ℕ in atTop, 1 ≤ Real.log q := hlogtop.eventually (eventually_ge_atTop 1)
  have hratio : ∀ᶠ q : ℕ in atTop, Real.log (Real.log q) / Real.log q < K ^ 2 :=
    (tendsto_order.1 tendsto_loglog_div_log).2 (K ^ 2) (by positivity)
  have hq1 : ∀ᶠ q : ℕ in atTop, 1 ≤ q := eventually_ge_atTop 1
  filter_upwards [h1, hlog1, hratio, hq1] with q hq hlog1q hratioq hq1q
  have hqpos : (0 : ℝ) < q := by exact_mod_cast hq1q
  have hL : 0 < Real.log q := lt_of_lt_of_le zero_lt_one hlog1q
  have hle : Real.log (Real.log q) ≤ K ^ 2 * Real.log q := by
    have h' : Real.log (Real.log q) < K ^ 2 * Real.log q := (div_lt_iff₀ hL).mp hratioq
    exact le_of_lt h'
  have hsq : Real.sqrt (Real.log q * Real.log (Real.log q)) ≤ K * Real.log q := by
    have h1' : Real.log q * Real.log (Real.log q) ≤ (K * Real.log q) ^ 2 := by
      have hmult := mul_le_mul_of_nonneg_left hle (le_of_lt hL)
      nlinarith
    calc Real.sqrt (Real.log q * Real.log (Real.log q))
        ≤ Real.sqrt ((K * Real.log q) ^ 2) := Real.sqrt_le_sqrt h1'
      _ = K * Real.log q := Real.sqrt_sq (by positivity)
  have hexp : (c + ε / 2) * Real.sqrt (Real.log q * Real.log (Real.log q))
      ≤ ε * Real.log q := by
    have hmult := mul_le_mul_of_nonneg_left hsq (le_of_lt hcd)
    have hKc : (c + ε / 2) * K = ε := by
      rw [hKdef]; field_simp
    calc (c + ε / 2) * Real.sqrt (Real.log q * Real.log (Real.log q))
        ≤ (c + ε / 2) * (K * Real.log q) := hmult
      _ = ((c + ε / 2) * K) * Real.log q := by ring
      _ = ε * Real.log q := by rw [hKc]
  calc (t q : ℝ) ≤ Real.exp ((c + ε / 2) * Real.sqrt (Real.log q * Real.log (Real.log q))) := hq
    _ ≤ Real.exp (ε * Real.log q) := Real.exp_le_exp.mpr hexp
    _ = (q : ℝ) ^ ε := by rw [Real.rpow_def_of_pos hqpos, mul_comm]

/-- In particular, a rate-`c` machine (any `c > 0`) is eventually below the
Pollard-rho benchmark `q^(1/2)`. -/
theorem rate_lt_half {t : ℕ → ℕ} {c : ℝ} (hc : 0 < c) (h : rate t c) :
    ∀ᶠ q in atTop, (t q : ℝ) ≤ (q : ℝ) ^ ((1 : ℝ) / 2) := by
  have hε : (0 : ℝ) < 1 / 2 := by norm_num
  exact rate_subpolynomial hc h (1 / 2) hε

/-- The elliptic-curve constant `√12` is strictly smaller than the
general-finite-field constant `2√6`. -/
theorem sqrt12_lt_two_sqrt6 : Real.sqrt 12 < 2 * Real.sqrt 6 := by
  have h6 : Real.sqrt 6 ^ 2 = 6 := Real.sq_sqrt (by norm_num)
  have h12 : Real.sqrt 12 ^ 2 = 12 := Real.sq_sqrt (by norm_num)
  nlinarith [Real.sqrt_nonneg 12, Real.sqrt_nonneg 6, h6, h12]

end KzoOriginal
