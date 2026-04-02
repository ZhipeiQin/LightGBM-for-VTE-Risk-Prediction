"""
Step 2 — VTE Lab Indicator Table Generator + Dataset Merger
============================================================
Inputs:  vte_synthetic_data_3000.csv   (10 000-row patient base table)
Outputs: vte_lab_indicators.csv        (structured lab table)
         vte_merged_dataset.csv        (merged, LightGBM-ready)

DGP summary
-----------
1.  Patient_ID re-keyed to ID_00001 … ID_10000.
2.  Age resampled from Gamma(shape=3.5, scale=9) + 18 → mean ≈ 50, max = 95.
3.  Latent VTE_Risk_Propensity  p ∈ (0,1)  derived from VTE_Risk_Level.
4.  Group 1 labs generated as  f(p) + ε  → strong correlation with p.
5.  Group 2 labs generated independently → near-zero correlation with p.
6.  MCAR 5-10 % applied to Group 2 columns only.
"""

import numpy as np
import pandas as pd
from scipy.stats import pearsonr
import warnings

warnings.filterwarnings("ignore")

SEED = 42
rng  = np.random.default_rng(SEED)
N    = 10_000

# ============================================================
# 1.  LOAD & REFRESH PATIENT BASE TABLE
# ============================================================

print("Loading base patient table …")
base = pd.read_csv(
    "e:/LLM_RAG_Agent/vte_synthetic_data_3000.csv",
    encoding="utf-8-sig",
)

# Ensure exactly N rows (upsample with replacement if necessary)
if len(base) < N:
    extra = base.sample(N - len(base), replace=True, random_state=SEED)
    base  = pd.concat([base, extra], ignore_index=True)
else:
    base = base.iloc[:N].copy()

base = base.reset_index(drop=True)

# ── Re-key Patient_ID ──────────────────────────────────────────────────────
base["Patient_ID"] = [f"ID_{str(i + 1).zfill(5)}" for i in range(N)]

# ── Age: Gamma(3.5, 9) + 18  →  mean ≈ 49.5, right-skewed, max 95 ─────────
ages_raw = rng.gamma(shape=3.5, scale=9.0, size=N) + 18.0
ages     = np.clip(np.round(ages_raw), 18, 95).astype(float)
miss_age = rng.random(N) < rng.uniform(0.05, 0.10)
ages[miss_age] = np.nan
base["Age"] = ages

print(f"  Age (non-NaN): mean={np.nanmean(ages):.1f}, "
      f"median={np.nanmedian(ages):.0f}, max={np.nanmax(ages):.0f}, "
      f"missing={miss_age.mean()*100:.1f}%")


# ============================================================
# 2.  LATENT VTE RISK PROPENSITY
# ============================================================
#  Maps categorical risk label → continuous p ∈ (0,1)
#  high   → N(0.75, 0.12²)   medium → N(0.45, 0.12²)   low → N(0.15, 0.10²)

LEVEL_PARAMS = {
    "high":   (0.75, 0.12),
    "medium": (0.45, 0.12),
    "low":    (0.15, 0.10),
}

def sample_propensity(level: str) -> float:
    mu, sigma = LEVEL_PARAMS[level]
    return float(np.clip(rng.normal(mu, sigma), 0.02, 0.98))

propensity = np.array([sample_propensity(lv) for lv in base["VTE_Risk_Level"]])
p = propensity   # shorthand


# ============================================================
# 3.  GROUP 1 — CORE VTE LAB INDICATORS  (high correlation with p)
# ============================================================

def cr(arr: np.ndarray, lo: float, hi: float, dec: int = 2) -> np.ndarray:
    """Clip then round."""
    return np.clip(np.round(arr, dec), lo, hi)


# ── D-dimer (mg/L) ────────────────────────────────────────────────────────
# log(D) = –1.20 + 2.80·p + ε,   ε ~ N(0, 0.35²)
# → median(low-risk) ≈ 0.30,  median(high-risk) ≈ 2.0–8.0
log_d   = -1.20 + 2.80 * p + rng.normal(0, 0.35, N)
d_dimer = cr(np.exp(log_d), 0.10, 30.0, 2)

# ── PT (s)  ───────────────────────────────────────────────────────────────
# Slight elevation at high risk; normal ≈ 11–14 s
pt_raw = 12.0 + 3.0 * p + rng.normal(0, 1.2, N)
pt     = cr(pt_raw, 9.0, 28.0, 1)

# ── INR ───────────────────────────────────────────────────────────────────
# Derived from PT; normal ≈ 0.8–1.2
inr = cr(pt / 12.0 + rng.normal(0, 0.05, N), 0.70, 4.0, 2)

# ── APTT (s) ─────────────────────────────────────────────────────────────
# Hypercoagulable state → shorter APTT; normal ≈ 25–35 s
aptt_raw = 35.0 - 12.0 * p + rng.normal(0, 3.0, N)
aptt     = cr(aptt_raw, 14.0, 65.0, 1)

# ── Fibrinogen FIB (g/L) ─────────────────────────────────────────────────
# Normal 2.0–4.0; elevated in prothrombotic states
fib_raw = 2.5 + 2.2 * p + rng.normal(0, 0.50, N)
fib     = cr(fib_raw, 1.0, 9.0, 2)

# ── AT-III (Antithrombin III, %) ──────────────────────────────────────────
# Normal 80–120 %; lower in thrombophilia / consumption
atiii_raw = 105.0 - 45.0 * p + rng.normal(0, 10.0, N)
atiii     = cr(atiii_raw, 25.0, 145.0, 1)

# ── Protein C (%) ────────────────────────────────────────────────────────
pc_raw = 100.0 - 40.0 * p + rng.normal(0, 12.0, N)
pc     = cr(pc_raw, 15.0, 150.0, 1)

# ── Protein S (%) ────────────────────────────────────────────────────────
ps_raw = 98.0 - 38.0 * p + rng.normal(0, 12.0, N)
ps     = cr(ps_raw, 15.0, 150.0, 1)

# ── Platelet count PLT (×10⁹/L) ─────────────────────────────────────────
# Reactive thrombocytosis in malignancy / post-surgery
plt_raw   = 220.0 + 180.0 * p + rng.normal(0, 65.0, N)
plt_count = cr(plt_raw, 50.0, 950.0, 0).astype(int)

# ── WBC (×10⁹/L) ────────────────────────────────────────────────────────
# Elevated with inflammation / malignancy; use log-normal
log_wbc = np.log(5.0) + 1.2 * p + rng.normal(0, 0.25, N)
wbc     = cr(np.exp(log_wbc), 1.5, 35.0, 2)


# ============================================================
# 4.  GROUP 2 — BASELINE / NOISE INDICATORS  (independent of p)
# ============================================================

def mcar(arr: np.ndarray, lo: float = 0.05, hi: float = 0.10) -> np.ndarray:
    """Inject MCAR NaN at a uniform-random rate in [lo, hi]."""
    mask = rng.random(N) < rng.uniform(lo, hi)
    result = arr.astype(float)
    result[mask] = np.nan
    return result


# ALT (U/L)  – log-normal, median ≈ 24
alt   = mcar(cr(np.exp(rng.normal(3.18, 0.65, N)), 5.0, 500.0, 1))

# AST (U/L)  – log-normal, median ≈ 21
ast   = mcar(cr(np.exp(rng.normal(3.05, 0.60, N)), 5.0, 450.0, 1))

# FBG (mmol/L) – slightly right-skewed (add small exponential noise)
fbg   = mcar(cr(rng.normal(5.3, 1.2, N) + rng.exponential(0.25, N),
                3.0, 25.0, 2))

# HbA1c (%)
hba1c = mcar(cr(rng.normal(5.7, 0.95, N), 3.5, 16.0, 1))

# Creatinine (μmol/L) – log-normal, median ≈ 82
cr_val = mcar(cr(np.exp(rng.normal(4.41, 0.40, N)), 30.0, 950.0, 1))

# Total Cholesterol TC (mmol/L)
tc    = mcar(cr(rng.normal(5.0, 1.1, N), 2.0, 10.0, 2))

# Hemoglobin Hb (g/L)
hb    = mcar(cr(rng.normal(130.0, 20.0, N), 45.0, 210.0, 1))

# TBIL (μmol/L) – log-normal, median ≈ 12
tbil  = mcar(cr(np.exp(rng.normal(2.48, 0.55, N)), 2.0, 150.0, 1))


# ============================================================
# 5.  BUILD LAB TABLE
# ============================================================

lab_df = pd.DataFrame({
    "Patient_ID":          base["Patient_ID"],
    "VTE_Risk_Propensity": np.round(propensity, 4),
    # ── Group 1 (core VTE) ──
    "D_Dimer_mgL":         d_dimer,
    "PT_s":                pt,
    "INR":                 inr,
    "APTT_s":              aptt,
    "FIB_gL":              fib,
    "ATIII_pct":           atiii,
    "ProteinC_pct":        pc,
    "ProteinS_pct":        ps,
    "PLT_1e9L":            plt_count,
    "WBC_1e9L":            wbc,
    # ── Group 2 (noise / baseline) ──
    "ALT_UL":              alt,
    "AST_UL":              ast,
    "FBG_mmolL":           fbg,
    "HbA1c_pct":           hba1c,
    "Creatinine_umolL":    cr_val,
    "TC_mmolL":            tc,
    "Hb_gL":               hb,
    "TBIL_umolL":          tbil,
})


# ============================================================
# 6.  MERGE WITH BASE TABLE
# ============================================================

merged = pd.merge(base, lab_df, on="Patient_ID", how="inner")

# Ordinal target label for LightGBM
merged["VTE_Risk_Label"] = merged["VTE_Risk_Level"].map(
    {"low": 0, "medium": 1, "high": 2}
)

lab_df.to_csv("e:/LLM_RAG_Agent/vte_lab_indicators.csv",
              index=False, encoding="utf-8-sig")
merged.to_csv("e:/LLM_RAG_Agent/vte_merged_dataset.csv",
              index=False, encoding="utf-8-sig")

print(f"\nSaved: vte_lab_indicators.csv  ({len(lab_df)} rows × {len(lab_df.columns)} cols)")
print(f"Saved: vte_merged_dataset.csv  ({len(merged)} rows × {len(merged.columns)} cols)")


# ============================================================
# 7.  VALIDATION — CORRELATION MATRIX
# ============================================================

DISPLAY_COLS = [
    "VTE_Risk_Propensity",
    # Group 1
    "D_Dimer_mgL", "APTT_s", "FIB_gL", "ATIII_pct", "PLT_1e9L", "WBC_1e9L",
    # Group 2 (noise probe)
    "ALT_UL", "FBG_mmolL",
]

corr = merged[DISPLAY_COLS].corr().round(3)

SEP = "=" * 72
print(f"\n{SEP}")
print("  PEARSON CORRELATION MATRIX")
print(f"{SEP}")
print(corr.to_string())

# ── Per-indicator summary ─────────────────────────────────────────────────
G1 = ["D_Dimer_mgL", "APTT_s", "FIB_gL", "ATIII_pct", "PLT_1e9L", "WBC_1e9L"]
G2 = ["ALT_UL", "FBG_mmolL"]

print(f"\n{'─'*72}")
print("  GROUP 1 — Core VTE indicators  (target |r| > 0.50)")
print(f"{'─'*72}")
for col in G1:
    r_val = corr.loc["VTE_Risk_Propensity", col]
    flag  = "[HIGH]" if abs(r_val) > 0.50 else "[WEAK]"
    print(f"  {col:<22} r = {r_val:+.3f}   {flag}")

print(f"\n{'─'*72}")
print("  GROUP 2 — Noise / baseline  (target |r| < 0.10)")
print(f"{'─'*72}")
for col in G2:
    r_val = corr.loc["VTE_Risk_Propensity", col]
    flag  = "[INDEPENDENT]" if abs(r_val) < 0.10 else "[CORRELATED]"
    print(f"  {col:<22} r = {r_val:+.3f}   {flag}")

# ── Group 2 missing rate check ────────────────────────────────────────────
print(f"\n{'─'*72}")
print("  GROUP 2 — MCAR missing rates")
print(f"{'─'*72}")
for col in ["ALT_UL", "AST_UL", "FBG_mmolL", "HbA1c_pct",
            "Creatinine_umolL", "TC_mmolL", "Hb_gL", "TBIL_umolL"]:
    rate = merged[col].isna().mean() * 100
    print(f"  {col:<22} {rate:.1f}% missing")

# ── Age distribution check ────────────────────────────────────────────────
ages_valid = merged["Age"].dropna()
print(f"\n{'─'*72}")
print("  AGE DISTRIBUTION (Gamma-resampled)")
print(f"{'─'*72}")
print(f"  n={len(ages_valid)}  mean={ages_valid.mean():.1f}  "
      f"median={ages_valid.median():.0f}  "
      f"std={ages_valid.std():.1f}  "
      f"skew={float(ages_valid.skew()):.2f}  "
      f"range=[{ages_valid.min():.0f}, {ages_valid.max():.0f}]")
print(f"{SEP}\n")
