# VTE Risk Assessment: LightGBM + Rule-Based NER

A clinical decision support system that predicts **Venous Thromboembolism (VTE) risk level** (Low / Medium / High) by combining structured lab indicators with unstructured Chinese electronic medical record (EMR) text via a rule-based NER pipeline feeding into a LightGBM classifier.

---

## Project Structure

```
LightGBM+NER/
├── generate_vte_data.py          # Step 1 – Generate synthetic patient base data
├── generate_lab_data.py          # Step 2 – Generate lab indicators & merge datasets
├── vte_interpretable_lgbm.py     # Step 3 – Full ML pipeline (main analysis)
├── create_vte_presentation.py    # Step 4 – Auto-generate PowerPoint report
│
├── vte_synthetic_data_3000.csv   # 10,000 synthetic patient records
├── vte_lab_indicators.csv        # Lab values for 10,000 patients
├── vte_merged_dataset.csv        # Final merged dataset (model input)
│
└── vte_outputs/                  # Generated visualizations
    ├── confusion_matrix.png
    ├── roc_full_model.png
    ├── ablation_roc.png
    ├── feature_importance.png
    ├── shap_summary_high_risk.png
    ├── shap_summary_medium_risk.png
    └── shap_bar_high_risk.png
```

---

## Pipeline Overview

```
Step 1: generate_vte_data.py
  └─> 10,000 synthetic patients with Chinese medical history text

Step 2: generate_lab_data.py
  └─> Lab indicators (coagulation, liver, renal, metabolic)
  └─> Merged dataset: vte_merged_dataset.csv

Step 3: vte_interpretable_lgbm.py
  ├─> Rule-based NER  → 11 binary clinical features from free text
  ├─> LightGBM        → multiclass classifier (Low/Medium/High)
  ├─> Random search   → 25-iteration hyperparameter optimization
  ├─> Ablation study  → Lab-only vs. Lab + NER (AUC comparison)
  └─> SHAP analysis   → per-class feature contribution plots

Step 4: create_vte_presentation.py
  └─> Auto-generate 20-slide PowerPoint report
```

---

## Feature Engineering

### Lab Indicators (18 features)

| Group | Features | VTE Correlation |
|-------|----------|----------------|
| Core coagulation | D-Dimer, PT, INR, APTT, Fibrinogen | High (r > 0.50) |
| Anticoagulation factors | AT-III, Protein C, Protein S | High |
| Cell counts | PLT, WBC | High |
| Liver & metabolic | ALT, AST, FBG, HbA1c, Creatinine, TC, Hb, TBIL | Low (noise baseline) |

### Rule-Based NER (11 binary features)

| Feature | Keywords Matched |
|---------|-----------------|
| `has_vte_history` | VTE history, DVT, pulmonary embolism |
| `has_cancer` | 14 cancer types + oncology treatments |
| `recent_major_surgery` | Joint replacement, gastrectomy, spinal fusion, etc. |
| `has_cardiovascular` | CHF, MI, arrhythmia, CAD |
| `has_respiratory` | COPD, asthma, pulmonary hypertension, IPF |
| `has_ibd` | Crohn's disease, ulcerative colitis |
| `has_renal_disease` | Renal failure, nephrotic syndrome, dialysis |
| `is_obese` | BMI ≥ 30, obesity |
| `hormone_therapy` | OCPs, HRT, pregnancy, postpartum |
| `is_bedridden` | Bed rest, immobility, paralysis |
| `has_smoking` | Smoking status |

---

## Model

- **Algorithm:** LightGBM (`multiclass`, 3 classes)
- **Metric:** Macro-AUC (hyperparameter selection), multi-logloss (training)
- **Tuning:** Random search × 25 iterations
- **Class imbalance:** `is_unbalance=True`
- **Early stopping:** 50 rounds

### Expected Performance

| Metric | Score |
|--------|-------|
| Macro-AUC | ~0.82 |
| Macro-F1 | ~0.72 |
| NER ablation gain | +0.02–0.04 AUC over lab-only |

---

## Installation

```bash
pip install numpy pandas scipy scikit-learn lightgbm shap matplotlib python-pptx
```

Python 3.8+ recommended.

---

## Quick Start

Run the steps in order:

```bash
# Step 1 – Synthetic patient data
python generate_vte_data.py

# Step 2 – Lab indicators + merge
python generate_lab_data.py

# Step 3 – Full ML analysis (main entry point)
python vte_interpretable_lgbm.py

# Step 4 – PowerPoint report
python create_vte_presentation.py
```

If you already have `vte_merged_dataset.csv`, jump directly to Step 3.

Total runtime: ~15–30 minutes (dominated by the 25-iteration hyperparameter search).

---

## Explainability

SHAP TreeExplainer is used to produce:
- **Beeswarm plots** — per-sample feature impact for High-risk and Medium-risk classes
- **Global bar chart** — mean |SHAP| ranking for High-risk class

This makes the model suitable for clinical audit and regulatory review.

---

## Production Pathway

The rule-based NER in this project is a **prototype** that simulates the output interface of a fine-tuned transformer model. Replacing it in production requires no changes to the downstream LightGBM pipeline:

```
Production NER (fine-tuned BERT / RoBERTa on CCKS-2019)
         ↓ same binary feature interface
  LightGBM classifier (unchanged)
```

---

## Data

All patient data is **fully synthetic**. No real patient records were used. The synthetic generation process is designed to reproduce realistic clinical distributions for VTE risk factors.
