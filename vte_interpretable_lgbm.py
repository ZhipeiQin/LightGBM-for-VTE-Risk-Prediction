"""
vte_interpretable_lgbm.py
==========================
Full VTE risk prediction pipeline:
  Rule-based NER  →  Feature Engineering  →  LightGBM (multiclass)
  →  Evaluation  →  Ablation Study  →  SHAP Explainability

Architecture note on NER
─────────────────────────
The RuleBasedNERPipeline below simulates a transformer-based NER system.
In production it can be replaced by a fine-tuned BERT-CRF / RoBERTa-wwm-ext
model (e.g. trained on CCKS-2019). The downstream LightGBM pipeline remains
unchanged because the interface (transform → binary DataFrame) is identical.
"""

# ── Stdlib / numerical ────────────────────────────────────────────────────────
import re
import random
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")                     # non-interactive, safe for scripts
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# ── ML / XAI ─────────────────────────────────────────────────────────────────
import lightgbm as lgb
import shap
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    f1_score, confusion_matrix, ConfusionMatrixDisplay,
    roc_auc_score, roc_curve, auc, classification_report,
)
from sklearn.preprocessing import label_binarize

warnings.filterwarnings("ignore")
pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 130)

# ── Global constants ──────────────────────────────────────────────────────────
SEED      = 42
N_ITER    = 25                            # random-search iterations
CLASSES   = ["Low", "Medium", "High"]
PALETTE   = ["steelblue", "darkorange", "crimson"]

DATA_PATH = Path("e:/LLM_RAG_Agent/vte_merged_dataset.csv")
OUT_DIR   = Path("e:/LLM_RAG_Agent/vte_outputs")
OUT_DIR.mkdir(parents=True, exist_ok=True)

np.random.seed(SEED)
random.seed(SEED)

SEP = "=" * 68

# ══════════════════════════════════════════════════════════════════════════════
# §1  DATA LOADING
# ══════════════════════════════════════════════════════════════════════════════
print(SEP)
print("  VTE Interpretable LightGBM Pipeline")
print(SEP)

print("\n[§1] Loading data …")
df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
print(f"     {df.shape[0]:,} rows × {df.shape[1]} cols")
print("     Label distribution:")
for lbl, name in zip([0, 1, 2], CLASSES):
    n = (df["VTE_Risk_Label"] == lbl).sum()
    print(f"       {lbl} ({name:<6}): {n:,}  ({n/len(df)*100:.1f}%)")


# ══════════════════════════════════════════════════════════════════════════════
# §2  RULE-BASED NER PIPELINE  —  simulates transformer NER
# ══════════════════════════════════════════════════════════════════════════════

class RuleBasedNERPipeline:
    """
    Keyword-pattern NER for Chinese EMR texts.

    Extracted entities → 11 binary (0/1) features
    ─────────────────────────────────────────────
    High-risk tier   : has_vte_history, has_cancer, recent_major_surgery
    Medium-risk tier : has_cardiovascular, has_respiratory, has_ibd,
                       has_renal_disease, is_obese, hormone_therapy
    Mobility / Noise : is_bedridden, has_smoking
    """

    _PATTERNS: dict = {
        # ── HIGH-RISK ─────────────────────────────────────────────────────────
        "has_vte_history": [
            r"深静脉血栓", r"肺栓塞", r"DVT", r"静脉血栓栓塞", r"肺动脉栓塞",
        ],
        "has_cancer": [
            r"肺癌", r"胃癌", r"结肠癌", r"乳腺癌", r"肝癌", r"宫颈癌",
            r"胰腺癌", r"淋巴瘤", r"肾癌", r"食管癌", r"卵巢癌", r"前列腺癌",
            r"直肠癌", r"肺腺癌", r"肝转移", r"化疗", r"放疗", r"靶向治疗",
            r"姑息治疗",
        ],
        "recent_major_surgery": [
            r"髋关节置换", r"膝关节置换", r"全胃切除", r"结肠癌根治",
            r"脊柱融合", r"骨盆骨折.*术", r"剖宫产", r"腰椎间盘.*术",
            r"股骨头置换", r"开腹.*手术", r"子宫切除", r"肝叶切除",
            r"腹部大手术", r"骨科.*手术",
        ],
        # ── MEDIUM-RISK ───────────────────────────────────────────────────────
        "has_cardiovascular": [
            r"心力衰竭", r"心功能不全", r"心肌梗死", r"陈旧.*心肌梗死",
            r"房颤", r"静脉曲张", r"扩张型心肌病", r"缺血性心脏病", r"冠脉",
        ],
        "has_respiratory": [
            r"COPD", r"慢阻肺", r"慢性阻塞性肺", r"支气管哮喘",
            r"肺心病", r"间质性肺",
        ],
        "has_ibd": [
            r"克罗恩", r"溃疡性结肠炎", r"炎症性肠病",
        ],
        "has_renal_disease": [
            r"肾功能不全", r"肾功能衰竭", r"肾病综合征", r"糖尿病肾病",
            r"肾小球肾炎", r"透析", r"肾移植",
        ],
        "is_obese": [
            r"肥胖", r"BMI.*3[0-9]", r"超重",
        ],
        "hormone_therapy": [
            r"避孕药", r"激素替代", r"口服雌激素",
            r"产后", r"妊娠", r"哺乳期", r"人工流产",
        ],
        # ── MOBILITY / NOISE ──────────────────────────────────────────────────
        "is_bedridden": [
            r"卧床", r"制动", r"长途飞行", r"久坐",
            r"偏瘫", r"肢体.*瘫", r"活动受限",
        ],
        "has_smoking": [
            r"吸烟", r"抽烟", r"戒烟",
        ],
    }

    def __init__(self):
        self._compiled = {
            feat: [re.compile(p) for p in pats]
            for feat, pats in self._PATTERNS.items()
        }

    def extract(self, text: str) -> dict:
        """Extract binary features from a single EMR text string."""
        if not isinstance(text, str) or not text.strip():
            return {f: 0 for f in self._compiled}
        return {
            feat: int(any(pat.search(text) for pat in pats))
            for feat, pats in self._compiled.items()
        }

    def transform(self, texts: pd.Series) -> pd.DataFrame:
        """Batch-transform a Series of texts → binary feature DataFrame."""
        records = [self.extract(t) for t in texts]
        return pd.DataFrame(records, index=texts.index)


print("\n[§2] NER Feature Extraction (rule-based, 11 entities)")
print("     " + "-" * 52)
ner_pipe = RuleBasedNERPipeline()
ner_df   = ner_pipe.transform(df["Medical_History"])
NER_COLS = list(ner_df.columns)

for col in NER_COLS:
    rate = ner_df[col].mean() * 100
    bar  = "█" * int(rate / 3)
    print(f"     {col:<30} {rate:5.1f}%  {bar}")


# ══════════════════════════════════════════════════════════════════════════════
# §3  FEATURE ENGINEERING
# ══════════════════════════════════════════════════════════════════════════════
print("\n[§3] Feature Engineering")

LAB_G1 = [
    "D_Dimer_mgL", "PT_s", "INR", "APTT_s", "FIB_gL",
    "ATIII_pct", "ProteinC_pct", "ProteinS_pct", "PLT_1e9L", "WBC_1e9L",
]
LAB_G2 = [
    "ALT_UL", "AST_UL", "FBG_mmolL", "HbA1c_pct",
    "Creatinine_umolL", "TC_mmolL", "Hb_gL", "TBIL_umolL",
]
LAB_ALL = LAB_G1 + LAB_G2

df["Gender_enc"] = (df["Gender"] == "男").astype(float)
STRUCT_COLS = ["Age", "Gender_enc"] + LAB_ALL

# Two feature matrices for ablation
X_full = pd.concat(
    [df[STRUCT_COLS].reset_index(drop=True),
     ner_df.reset_index(drop=True)],
    axis=1,
)
X_lab  = df[STRUCT_COLS].copy().reset_index(drop=True)
y      = df["VTE_Risk_Label"].values

print(f"     Full  : {X_full.shape[1]} features  ({len(STRUCT_COLS)} structured + {len(NER_COLS)} NER)")
print(f"     Lab   : {X_lab.shape[1]} features")
print(f"     Target: {np.bincount(y)}  [Low / Medium / High]")


# ══════════════════════════════════════════════════════════════════════════════
# §4  STRATIFIED TRAIN / VALIDATION SPLIT  (80 : 20)
# ══════════════════════════════════════════════════════════════════════════════
idx = np.arange(len(y))
idx_tr, idx_val = train_test_split(idx, test_size=0.20,
                                    random_state=SEED, stratify=y)

X_tr_full,  X_val_full  = X_full.iloc[idx_tr],  X_full.iloc[idx_val]
X_tr_lab,   X_val_lab   = X_lab.iloc[idx_tr],   X_lab.iloc[idx_val]
y_tr,       y_val        = y[idx_tr],             y[idx_val]

print(f"\n[§4] Train/Val split → train={len(y_tr):,}  val={len(y_val):,}")


# ══════════════════════════════════════════════════════════════════════════════
# §5  RANDOM SEARCH HYPERPARAMETER OPTIMISATION  (full model)
# ══════════════════════════════════════════════════════════════════════════════
print(f"\n[§5] Random search  ({N_ITER} iterations, optimising macro-AUC) …")

PARAM_GRID = {
    "num_leaves":        [31, 63, 95, 127],
    "learning_rate":     [0.01, 0.03, 0.05, 0.08, 0.10],
    "feature_fraction":  [0.60, 0.70, 0.80, 0.90],
    "bagging_fraction":  [0.70, 0.80, 0.90],
    "bagging_freq":      [3, 5],
    "min_child_samples": [15, 20, 30, 50],
    "lambda_l1":         [0.0, 0.1, 0.5],
    "lambda_l2":         [0.0, 0.1, 0.5, 1.0],
    "n_estimators":      [300, 500, 700],
}

BASE_PARAMS = dict(
    objective="multiclass",
    num_class=3,
    metric="multi_logloss",
    is_unbalance=True,          # handles low VTE incidence
    verbose=-1,
    random_state=SEED,
    n_jobs=-1,
)

best_auc, best_params, best_model = -1.0, {}, None

for i in range(N_ITER):
    trial = {k: random.choice(v) for k, v in PARAM_GRID.items()}
    params = {**BASE_PARAMS, **trial}

    m = lgb.LGBMClassifier(**params)
    m.fit(
        X_tr_full, y_tr,
        eval_set=[(X_val_full, y_val)],
        callbacks=[
            lgb.early_stopping(50, verbose=False),
            lgb.log_evaluation(-1),
        ],
    )
    prob  = m.predict_proba(X_val_full)
    score = roc_auc_score(y_val, prob, multi_class="ovr", average="macro")

    if score > best_auc:
        best_auc, best_params, best_model = score, params, m

    if (i + 1) % 5 == 0:
        print(f"     iter {i+1:3d}/{N_ITER}  best macro-AUC = {best_auc:.4f}")

print(f"\n     Best macro-AUC : {best_auc:.4f}")
print(f"     Best hyper-params (non-base):")
for k, v in best_params.items():
    if k not in BASE_PARAMS:
        print(f"       {k:<22} = {v}")


# ══════════════════════════════════════════════════════════════════════════════
# §6  EVALUATION  —  Full model
# ══════════════════════════════════════════════════════════════════════════════
print("\n[§6] Evaluation — Full model (Lab + NER)")

model       = best_model
y_pred_full = model.predict(X_val_full)
y_prob_full = model.predict_proba(X_val_full)

macro_f1  = f1_score(y_val, y_pred_full, average="macro")
macro_auc = roc_auc_score(y_val, y_prob_full, multi_class="ovr", average="macro")

print(f"\n     Macro-F1   : {macro_f1:.4f}")
print(f"     Macro-AUC  : {macro_auc:.4f}")
print(f"\n     Classification Report:")
print(classification_report(y_val, y_pred_full,
                             target_names=CLASSES, digits=4))

# ── Confusion Matrix ──────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(7, 6))
cm = confusion_matrix(y_val, y_pred_full)
ConfusionMatrixDisplay(cm, display_labels=CLASSES).plot(
    ax=ax, colorbar=True, cmap="Blues"
)
ax.set_title("Confusion Matrix — Full Model (Lab + NER)", fontsize=13, fontweight="bold")
plt.tight_layout()
fig.savefig(OUT_DIR / "confusion_matrix.png", dpi=150)
plt.close()
print("\n     [saved] confusion_matrix.png")

# ── Per-class ROC curves ──────────────────────────────────────────────────────
y_bin = label_binarize(y_val, classes=[0, 1, 2])

fig, ax = plt.subplots(figsize=(8, 6))
for i, (name, color) in enumerate(zip(CLASSES, PALETTE)):
    fpr, tpr, _ = roc_curve(y_bin[:, i], y_prob_full[:, i])
    ax.plot(fpr, tpr, color=color, lw=2,
            label=f"{name}  (AUC = {auc(fpr, tpr):.3f})")
ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
ax.set(xlabel="False Positive Rate", ylabel="True Positive Rate",
       title="ROC Curves — Full Model (one-vs-rest)")
ax.legend(loc="lower right", fontsize=11)
ax.grid(alpha=0.3)
plt.tight_layout()
fig.savefig(OUT_DIR / "roc_full_model.png", dpi=150)
plt.close()
print("     [saved] roc_full_model.png")


# ══════════════════════════════════════════════════════════════════════════════
# §7  ABLATION STUDY  —  Lab-only  vs  Lab + NER
# ══════════════════════════════════════════════════════════════════════════════
print("\n[§7] Ablation Study …")

model_lab   = lgb.LGBMClassifier(**best_params)
model_lab.fit(
    X_tr_lab, y_tr,
    eval_set=[(X_val_lab, y_val)],
    callbacks=[lgb.early_stopping(50, verbose=False),
               lgb.log_evaluation(-1)],
)
y_prob_lab  = model_lab.predict_proba(X_val_lab)
y_pred_lab  = model_lab.predict(X_val_lab)

auc_lab   = roc_auc_score(y_val, y_prob_lab,  multi_class="ovr", average="macro")
auc_full  = roc_auc_score(y_val, y_prob_full, multi_class="ovr", average="macro")
f1_lab    = f1_score(y_val, y_pred_lab,  average="macro")
f1_full   = f1_score(y_val, y_pred_full, average="macro")

print(f"\n     {'Model':<28} {'Macro-AUC':>10} {'Macro-F1':>10}")
print(f"     {'─'*50}")
print(f"     {'Lab indicators only':<28} {auc_lab:>10.4f} {f1_lab:>10.4f}")
print(f"     {'Lab + NER features':<28} {auc_full:>10.4f} {f1_full:>10.4f}")
print(f"     {'Delta (NER contribution)':<28} {auc_full-auc_lab:>+10.4f} {f1_full-f1_lab:>+10.4f}")

# Ablation ROC plot (High and Medium classes)
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

for ax, cls_idx, cls_name in [(axes[0], 2, "High"), (axes[1], 1, "Medium")]:
    for prob, label, color, ls in [
        (y_prob_lab,  "Lab only",  "steelblue", "--"),
        (y_prob_full, "Lab + NER", "crimson",   "-"),
    ]:
        fpr, tpr, _ = roc_curve(y_bin[:, cls_idx], prob[:, cls_idx])
        a = auc(fpr, tpr)
        ax.plot(fpr, tpr, color=color, lw=2.2, ls=ls,
                label=f"{label}  (AUC = {a:.3f})")
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
    ax.set(xlabel="FPR", ylabel="TPR",
           title=f"Ablation — {cls_name} Risk (one-vs-rest)")
    ax.legend(loc="lower right", fontsize=11)
    ax.grid(alpha=0.3)

plt.suptitle("Ablation Study: Lab Indicators  vs  Lab + NER Features",
             fontsize=13, fontweight="bold", y=1.02)
plt.tight_layout()
fig.savefig(OUT_DIR / "ablation_roc.png", dpi=150, bbox_inches="tight")
plt.close()
print("     [saved] ablation_roc.png")


# ══════════════════════════════════════════════════════════════════════════════
# §8  FEATURE IMPORTANCE  (LightGBM built-in split count)
# ══════════════════════════════════════════════════════════════════════════════
print("\n[§8] Feature Importance (LightGBM built-in)")

feat_names = list(X_full.columns)
imp_df = (
    pd.DataFrame({"feature": feat_names,
                  "importance": model.feature_importances_})
    .sort_values("importance", ascending=False)
    .reset_index(drop=True)
)

TOP_N = 25
top_imp = imp_df.head(TOP_N)

fig, ax = plt.subplots(figsize=(9, 8))
bar_colors = [PALETTE[2] if f in NER_COLS else PALETTE[0]
              for f in top_imp["feature"][::-1]]
ax.barh(top_imp["feature"][::-1], top_imp["importance"][::-1],
        color=bar_colors, edgecolor="white", linewidth=0.5)
ax.set(xlabel="Importance (total split count)",
       title=f"Top {TOP_N} Feature Importances — Full Model")
ax.legend(handles=[
    mpatches.Patch(color=PALETTE[0], label="Structured / Lab"),
    mpatches.Patch(color=PALETTE[2], label="NER Extracted"),
], loc="lower right", fontsize=10)
ax.grid(True, axis="x", alpha=0.3)
plt.tight_layout()
fig.savefig(OUT_DIR / "feature_importance.png", dpi=150)
plt.close()
print("     [saved] feature_importance.png")

print("\n     Top 12 features:")
print(f"     {'Rank':<5} {'Tag':<7} {'Feature':<32} {'Importance':>10}")
print(f"     {'─'*58}")
for rank, (_, row) in enumerate(imp_df.head(12).iterrows(), 1):
    tag = "[NER]" if row["feature"] in NER_COLS else "[Lab]"
    print(f"     {rank:<5} {tag:<7} {row['feature']:<32} {row['importance']:>10.0f}")


# ══════════════════════════════════════════════════════════════════════════════
# §9  SHAP EXPLAINABILITY
# ══════════════════════════════════════════════════════════════════════════════
print("\n[§9] SHAP Analysis …")

# Subsample validation set for speed
SHAP_N   = min(800, len(X_val_full))
rng_shap = np.random.default_rng(SEED)
shap_idx = rng_shap.choice(len(X_val_full), SHAP_N, replace=False)
X_shap   = X_val_full.iloc[shap_idx].reset_index(drop=True)

explainer = shap.TreeExplainer(model)
shap_vals = explainer.shap_values(X_shap)

# Handle both list-of-arrays and 3-D array (LightGBM version difference)
if isinstance(shap_vals, list):
    sv_high = shap_vals[2]    # class 2 = High
    sv_med  = shap_vals[1]    # class 1 = Medium
    sv_low  = shap_vals[0]    # class 0 = Low
else:
    sv_high = shap_vals[:, :, 2]
    sv_med  = shap_vals[:, :, 1]
    sv_low  = shap_vals[:, :, 0]

# ── SHAP Beeswarm — High-risk class ──────────────────────────────────────────
shap.summary_plot(
    sv_high, X_shap,
    feature_names=feat_names,
    max_display=20,
    show=False,
    plot_type="dot",
)
plt.title(
    "SHAP Summary Plot — Class: HIGH Risk\n"
    "Red dot = feature high → pushes toward High Risk",
    fontsize=12, fontweight="bold",
)
plt.tight_layout()
plt.savefig(OUT_DIR / "shap_summary_high_risk.png", dpi=150, bbox_inches="tight")
plt.close()
print("     [saved] shap_summary_high_risk.png")

# ── SHAP Beeswarm — Medium-risk class ────────────────────────────────────────
shap.summary_plot(
    sv_med, X_shap,
    feature_names=feat_names,
    max_display=20,
    show=False,
    plot_type="dot",
)
plt.title("SHAP Summary Plot — Class: MEDIUM Risk",
          fontsize=12, fontweight="bold")
plt.tight_layout()
plt.savefig(OUT_DIR / "shap_summary_medium_risk.png", dpi=150, bbox_inches="tight")
plt.close()
print("     [saved] shap_summary_medium_risk.png")

# ── SHAP Global Bar — mean |SHAP| for High Risk ───────────────────────────────
mean_abs = pd.Series(np.abs(sv_high).mean(axis=0), index=feat_names)
top_shap  = mean_abs.nlargest(20)

fig, ax = plt.subplots(figsize=(9, 7))
bar_c = [PALETTE[2] if f in NER_COLS else PALETTE[0]
         for f in top_shap.index[::-1]]
ax.barh(top_shap.index[::-1], top_shap.values[::-1],
        color=bar_c, edgecolor="white")
ax.set(xlabel="Mean |SHAP value|",
       title="Global Feature Impact — HIGH Risk Class\n(mean |SHAP| across validation set)")
ax.legend(handles=[
    mpatches.Patch(color=PALETTE[0], label="Structured / Lab"),
    mpatches.Patch(color=PALETTE[2], label="NER Extracted"),
], loc="lower right", fontsize=10)
ax.grid(True, axis="x", alpha=0.3)
plt.tight_layout()
fig.savefig(OUT_DIR / "shap_bar_high_risk.png", dpi=150)
plt.close()
print("     [saved] shap_bar_high_risk.png")

# ── SHAP mean |value| table ───────────────────────────────────────────────────
print("\n     Top 12 features by mean |SHAP| (High-risk class):")
print(f"     {'Rank':<5} {'Tag':<7} {'Feature':<32} {'Mean|SHAP|':>10}")
print(f"     {'─'*58}")
for rank, (feat, val) in enumerate(top_shap.items(), 1):
    tag = "[NER]" if feat in NER_COLS else "[Lab]"
    print(f"     {rank:<5} {tag:<7} {feat:<32} {val:>10.4f}")
    if rank >= 12:
        break


# ══════════════════════════════════════════════════════════════════════════════
# §10  FINAL SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
print(f"\n{SEP}")
print("  PIPELINE COMPLETE — RESULTS SUMMARY")
print(SEP)
print(f"\n  Full model (Lab + NER features)")
print(f"    Macro-F1  = {macro_f1:.4f}")
print(f"    Macro-AUC = {macro_auc:.4f}")
print(f"\n  Ablation — incremental gain from NER")
print(f"    ΔAUC = {auc_full - auc_lab:+.4f}   ΔF1 = {f1_full - f1_lab:+.4f}")
print(f"\n  Output artefacts  →  {OUT_DIR}")
for f in sorted(OUT_DIR.glob("*.png")):
    print(f"    {f.name}")
print(SEP)
