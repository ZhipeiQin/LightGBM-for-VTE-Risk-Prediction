"""
create_vte_presentation.py
==========================
Generates a 20-slide English PowerPoint for the VTE Multimodal Risk
Assessment project.  Requires:  pip install python-pptx
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pathlib import Path
import os

# ── Colour palette ────────────────────────────────────────────────────────────
NAVY   = RGBColor(0x1B, 0x3A, 0x6B)
TEAL   = RGBColor(0x00, 0xA8, 0x96)
BLUE   = RGBColor(0x2E, 0x86, 0xAB)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
DGREY  = RGBColor(0x22, 0x22, 0x22)
MGREY  = RGBColor(0x66, 0x66, 0x66)
LGREY  = RGBColor(0xF0, 0xF4, 0xF8)
LLGREY = RGBColor(0xFA, 0xFB, 0xFC)
RED    = RGBColor(0xC0, 0x39, 0x2B)
AMBER  = RGBColor(0xE6, 0x7E, 0x22)
GREEN  = RGBColor(0x27, 0xAE, 0x60)
LBLUE  = RGBColor(0xD6, 0xEA, 0xF8)
LTEAL  = RGBColor(0xD1, 0xF2, 0xEB)

IMG_DIR  = Path("e:/LLM_RAG_Agent/vte_outputs")
OUT_PPTX = Path("e:/LLM_RAG_Agent/VTE_Risk_Assessment_Presentation.pptx")
TOTAL    = 20

# ── Presentation ──────────────────────────────────────────────────────────────
prs = Presentation()
prs.slide_width  = Inches(13.33)
prs.slide_height = Inches(7.50)
BLANK = prs.slide_layouts[6]


# ══════════════════════════════════════════════════════════════════════════════
# PRIMITIVE HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def new_slide():
    return prs.slides.add_slide(BLANK)

def R(slide, x, y, w, h, fill=None, line=None, lw=1.0, radius=0):
    """Add rectangle."""
    from pptx.util import Pt as _Pt
    s = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = line; s.line.width = _Pt(lw)
    else:
        s.line.fill.background()
    return s

def T(slide, text, x, y, w, h, size=15, bold=False, italic=False,
      color=DGREY, align=PP_ALIGN.LEFT, font="Calibri", wrap=True):
    """Add text box."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf  = box.text_frame; tf.word_wrap = wrap
    p   = tf.paragraphs[0]; p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size); run.font.bold = bold
    run.font.italic = italic; run.font.color.rgb = color; run.font.name = font
    return box

def BL(slide, items, x, y, w, h, size=14, color=DGREY, font="Calibri",
       bullet="▸", sub_color=None):
    """Bulleted list.  Items starting with '  ' become sub-bullets."""
    sc  = sub_color or MGREY
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf  = box.text_frame; tf.word_wrap = True
    first = True
    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        is_sub = item.startswith("  ")
        run = p.add_run()
        if is_sub:
            run.text = f"    ·  {item.strip()}"
            run.font.size = Pt(size - 1.5)
            run.font.color.rgb = sc
        else:
            run.text = f"{bullet}  {item}"
            run.font.size = Pt(size)
            run.font.color.rgb = color
        run.font.name = font

def IMG(slide, fname, x, y, w, h=None):
    p = IMG_DIR / fname
    if p.exists():
        kw = {"width": Inches(w)}
        if h: kw["height"] = Inches(h)
        slide.shapes.add_picture(str(p), Inches(x), Inches(y), **kw)

def PNUM(slide, n):
    T(slide, f"{n} / {TOTAL}", 12.3, 7.22, 0.95, 0.25,
      size=9, color=MGREY, align=PP_ALIGN.RIGHT)

# ── Compound layout helpers ───────────────────────────────────────────────────

def HDR(slide, title, tag=None):
    """Standard navy header + teal left stripe."""
    R(slide, 0, 0, 13.33, 1.20, fill=NAVY)
    R(slide, 0, 1.20, 13.33, 0.04, fill=TEAL)
    R(slide, 0, 1.24, 0.07, 6.26, fill=TEAL)
    T(slide, title, 0.28, 0.07, 11.5, 0.9, size=27, bold=True,
      color=WHITE, font="Calibri Light")
    if tag:
        T(slide, tag, 10.8, 0.0, 2.5, 0.45, size=10,
          color=RGBColor(0x88, 0xBB, 0xDD), align=PP_ALIGN.RIGHT,
          font="Calibri Light")

def DIV(slide, sec_n, title, sub=""):
    """Full-bleed navy section divider."""
    R(slide, 0, 0, 13.33, 7.5, fill=NAVY)
    R(slide, 0, 0, 0.45, 7.5, fill=TEAL)
    T(slide, f"SECTION  {sec_n}", 0.75, 2.1, 10.0, 0.55,
      size=13, color=TEAL, font="Calibri Light")
    T(slide, title, 0.75, 2.7, 11.4, 1.1, size=34, bold=True,
      color=WHITE, font="Calibri Light")
    if sub:
        T(slide, sub, 0.75, 3.95, 11.0, 0.8, size=17, italic=True,
          color=RGBColor(0xB0, 0xC8, 0xE8), font="Calibri Light")

def KPI(slide, value, label, x, y, c=NAVY):
    """Metric highlight tile (2.5 × 1.35 inches)."""
    R(slide, x, y, 2.5, 1.35, fill=LGREY, line=c, lw=1.2)
    R(slide, x, y, 2.5, 0.05, fill=c)
    T(slide, value, x, y+0.1, 2.5, 0.75, size=30, bold=True,
      color=c, align=PP_ALIGN.CENTER, font="Calibri Light")
    T(slide, label, x, y+0.88, 2.5, 0.42, size=11,
      color=MGREY, align=PP_ALIGN.CENTER)

def TAG(slide, label, x, y, c=TEAL):
    """Small coloured tag chip."""
    w = max(len(label) * 0.092 + 0.28, 1.0)
    R(slide, x, y, w, 0.28, fill=c)
    T(slide, label, x+0.05, y+0.02, w-0.1, 0.24,
      size=9, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

def CALLOUT(slide, text, x, y, w, h, bg=TEAL, size=14):
    """Highlighted insight box."""
    R(slide, x, y, w, h, fill=bg)
    T(slide, text, x+0.18, y+0.12, w-0.36, h-0.24,
      size=size, color=WHITE, wrap=True)

def PIPE_BOX(slide, label, sublabel, x, y, w=1.85, h=0.9,
             fill=NAVY, fc=WHITE):
    """Pipeline step box."""
    R(slide, x, y, w, h, fill=fill, line=TEAL, lw=1.2)
    T(slide, label, x, y+0.05, w, 0.48, size=12, bold=True,
      color=fc, align=PP_ALIGN.CENTER)
    if sublabel:
        T(slide, sublabel, x, y+0.5, w, 0.38, size=9,
          color=RGBColor(0xB0, 0xC8, 0xE8) if fill==NAVY else MGREY,
          align=PP_ALIGN.CENTER, italic=True)

def ARROW(slide, x, y, w=0.55, h=0.04):
    """Thin horizontal arrow."""
    R(slide, x, y, w, h, fill=TEAL)
    T(slide, "▶", x+w-0.22, y-0.12, 0.28, 0.30,
      size=11, color=TEAL, align=PP_ALIGN.CENTER)

def TABLE(slide, headers, rows, x, y, w, h,
          hdr_fill=NAVY, hdr_color=WHITE,
          alt_fill=LGREY, border=BLUE):
    """Simple table with styled header row."""
    from pptx.util import Pt as _Pt
    cols = len(headers)
    tbl  = slide.shapes.add_table(
        len(rows)+1, cols,
        Inches(x), Inches(y), Inches(w), Inches(h)).table
    col_w = Inches(w / cols)
    for c in tbl.columns: c.width = col_w

    def _cell(r, c, text, sz=11, bold=False,
               bg=None, fg=DGREY, al=PP_ALIGN.CENTER):
        cell = tbl.cell(r, c)
        if bg:
            cell.fill.solid(); cell.fill.fore_color.rgb = bg
        tf = cell.text_frame
        tf.word_wrap = True
        p  = tf.paragraphs[0]; p.alignment = al
        run = p.add_run()
        run.text = text
        run.font.size = _Pt(sz); run.font.bold = bold
        run.font.color.rgb = fg; run.font.name = "Calibri"

    for c, hdr in enumerate(headers):
        _cell(0, c, hdr, sz=12, bold=True, bg=hdr_fill, fg=hdr_color)
    for r, row in enumerate(rows):
        bg = alt_fill if r % 2 == 0 else WHITE
        for c, val in enumerate(row):
            _cell(r+1, c, str(val), bg=bg, fg=DGREY)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — Title
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
R(s, 0, 0, 5.2, 7.5, fill=NAVY)
R(s, 5.2, 0, 0.07, 7.5, fill=TEAL)
R(s, 5.27, 0, 8.06, 7.5, fill=LLGREY)

# Left panel content
T(s, "MULTIMODAL VTE\nRISK ASSESSMENT", 0.35, 1.2, 4.65, 2.4,
  size=28, bold=True, color=WHITE, font="Calibri Light")
T(s, "Integrating Clinical NLP with Structured\nLaboratory Indicators for Three-Level\nVenous Thromboembolism Risk Prediction",
  0.35, 3.55, 4.65, 1.8, size=13, color=RGBColor(0xB0, 0xC8, 0xE8),
  font="Calibri Light", italic=True)
R(s, 0.35, 5.55, 3.5, 0.04, fill=TEAL)
T(s, "Yihualu (Beijing) × Nanchang University\nFirst Affiliated Hospital",
  0.35, 5.7, 4.5, 0.7, size=11, color=RGBColor(0xCC, 0xDD, 0xEE),
  font="Calibri Light")
T(s, "2026", 0.35, 6.5, 1.5, 0.4, size=12, color=TEAL, bold=True)

# Right panel
TAG(s, "Clinical AI", 5.9, 0.6, c=TEAL)
TAG(s, "NLP × LightGBM", 5.9, 1.0, c=BLUE)
TAG(s, "SHAP Explainability", 5.9, 1.4, c=NAVY)

T(s, "Key Highlights", 5.7, 2.0, 7.3, 0.45, size=15, bold=True, color=NAVY)

items_r = [
    "10,000 synthetic patient records (EMR + Lab)",
    "Rule-based NER → 11 binary clinical features",
    "LightGBM multiclass  |  Macro-AUC = 0.9949",
    "Ablation: NER adds +6.3 pp AUC, +14.8 pp F1",
    "SHAP explainability — clinician-readable output",
]
BL(s, items_r, 5.7, 2.5, 7.2, 4.0, size=13, color=DGREY)
PNUM(s, 1)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — Clinical Background
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Clinical Background", "Section 1 · Problem & Motivation")

# Two-column layout: definition left, stats right
T(s, "What is VTE?", 0.3, 1.4, 6.0, 0.45, size=17, bold=True, color=NAVY)
BL(s, [
    "Venous Thromboembolism (VTE) encompasses two life-threatening conditions:",
    "  Deep Vein Thrombosis (DVT) — clot in deep veins, commonly lower limbs",
    "  Pulmonary Embolism (PE)  — clot migrates to pulmonary arteries",
    "3rd leading cause of cardiovascular death worldwide",
    "~900,000 cases per year in the US alone; in-hospital incidence 0.5–3%",
    "Preventable with timely risk stratification and prophylaxis",
], 0.3, 1.9, 6.2, 4.7, size=13, color=DGREY)

# Right: KPI tiles
T(s, "Global Burden", 7.0, 1.4, 6.0, 0.45, size=17, bold=True, color=NAVY)
KPI(s, "~900K",  "Annual VTE cases (US)",         7.0, 1.95, c=NAVY)
KPI(s, "30%",    "30-day mortality (untreated PE)",7.0, 3.45, c=RED)
KPI(s, "60%",    "Cases are preventable",          7.0, 4.95, c=GREEN)
KPI(s, "3rd",    "CV cause of death worldwide",   9.65, 1.95, c=BLUE)
KPI(s, "0.5–3%","In-hospital VTE incidence",     9.65, 3.45, c=AMBER)
KPI(s, "50%+",   "VTE risk under-recognised",     9.65, 4.95, c=NAVY)

CALLOUT(s, "Early, accurate risk stratification is the key to prevention — yet existing "
          "tools miss critical signals buried in unstructured clinical text.",
        0.3, 6.55, 12.7, 0.72, bg=NAVY, size=13)
PNUM(s, 2)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — Research Gap & Objective
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Research Gap & Objective", "Section 1 · Problem & Motivation")

# Left column: gap
R(s, 0.3, 1.35, 6.0, 5.65, fill=LGREY, line=RGBColor(0xCC, 0xCC, 0xCC), lw=0.5)
T(s, "❌  Limitations of Current Tools", 0.5, 1.5, 5.6, 0.5,
  size=15, bold=True, color=RED)
BL(s, [
    "Padua & Caprini scores rely on manual, subjective checklist entry",
    "Ignore the rich clinical context in free-text medical history notes",
    "No mechanism to leverage lab dynamics (trending coagulation markers)",
    "Black-box scoring — clinicians cannot trace why a patient is flagged",
    "Static models not adapted to Chinese hospital EMR data structures",
], 0.5, 2.05, 5.7, 4.5, size=13, color=DGREY)

# Right column: our approach
R(s, 6.9, 1.35, 6.1, 5.65, fill=LTEAL, line=TEAL, lw=0.8)
T(s, "✅  Our Multimodal Approach", 7.1, 1.5, 5.7, 0.5,
  size=15, bold=True, color=GREEN)
BL(s, [
    "Automatically extract clinical entities from free-text EMR notes",
    "Fuse NER-derived binary features with structured lab indicators",
    "Train interpretable LightGBM model for 3-level risk classification",
    "Apply SHAP to provide per-patient, feature-level explanations",
    "Validate with ablation to quantify the NLP contribution",
], 7.1, 2.05, 5.8, 4.5, size=13, color=DGREY)

PNUM(s, 3)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — Dataset Overview
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Dataset Overview", "Section 2 · Data")

# Left: dataset facts
T(s, "Synthetic Cohort — 10,000 Patients", 0.3, 1.4, 7.0, 0.45,
  size=16, bold=True, color=NAVY)
BL(s, [
    "Source: Collaborative project — Yihualu (Beijing) × Nanchang University 1st Hospital",
    "Patient IDs: ID_00001 → ID_10000  (unique, no overlap)",
    "Risk label distribution  (three-class balanced design):",
    "  Low Risk (0)    —  3,020 patients  (30.2%)",
    "  Medium Risk (1) —  4,013 patients  (40.1%)",
    "  High Risk (2)   —  2,967 patients  (29.7%)",
], 0.3, 1.95, 6.5, 3.5, size=13, color=DGREY)

TABLE(s,
    ["Field", "Description", "Distribution / Notes"],
    [
        ["Gender",  "Biological sex",              "Male 51.9% · Female 48.1%"],
        ["Age",     "Patient age (years)",          "Gamma dist., mean ≈ 50, skew +0.79, max 95"],
        ["Race",    "Ethnicity",                    "Han 92% · Other 8%  |  7.6% MCAR missing"],
        ["Origin",  "Province of origin",           "Jiangxi 75% · Other provinces 25%"],
        ["Text",    "Free-text medical history",    "10–50 Chinese chars, N(30,14) length dist."],
        ["Lab",     "18 structured lab indicators", "Group 1 (VTE-relevant) + Group 2 (baseline)"],
    ],
    0.3, 5.0, 8.5, 2.2)

# Right: Age distribution description box
R(s, 9.2, 1.35, 3.9, 5.65, fill=LGREY)
T(s, "Age Distribution", 9.4, 1.5, 3.6, 0.4, size=14, bold=True, color=NAVY)
T(s, "Gamma(shape=3.5, scale=9) + 18\n\n"
     "Mean   ≈  49.5 yrs\n"
     "Median =  47 yrs\n"
     "Std     =  16.3 yrs\n"
     "Skew   = +0.79  (right-tailed)\n"
     "Range  : 18 – 95 yrs\n\n"
     "5-10% MCAR missing values\n"
     "injected for realism",
  9.4, 1.98, 3.6, 4.6, size=12, color=DGREY)
PNUM(s, 4)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — Feature Overview  (FIXED — two types, no pre-labelling)
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Feature Overview: Two Complementary Modalities", "Section 2 · Data")

# Left panel: Text features
R(s, 0.25, 1.38, 6.3, 5.8, fill=LGREY, line=BLUE, lw=0.8)
R(s, 0.25, 1.38, 6.3, 0.42, fill=BLUE)
T(s, "① Text Features  (from Medical History)", 0.42, 1.43, 6.0, 0.35,
  size=13, bold=True, color=WHITE)
T(s, "Extracted via NLP / Named Entity Recognition pipeline",
  0.42, 1.9, 6.0, 0.35, size=11, color=MGREY, italic=True)
BL(s, [
    "Prior VTE history  (DVT / pulmonary embolism)",
    "Malignancy  (lung, gastric, colorectal, lymphoma, etc.)",
    "Recent major surgery  (orthopaedic, abdominal, gynaecological)",
    "Cardiovascular disease  (CHF, myocardial infarction, atrial fibrillation,",
    "  varicose veins)",
    "Respiratory disease  (COPD, pulmonary heart disease)",
    "Inflammatory bowel disease  (Crohn's / UC)",
    "Renal disease  (CKD, nephrotic syndrome, haemodialysis)",
    "Obesity  (BMI ≥ 30)",
    "Hormone-related  (OCP, HRT, post-partum, pregnancy)",
    "Immobility / bed rest",
    "Smoking history",
], 0.42, 2.3, 5.95, 4.6, size=12, color=DGREY)

# Right panel: Lab features
R(s, 6.85, 1.38, 6.2, 5.8, fill=LGREY, line=NAVY, lw=0.8)
R(s, 6.85, 1.38, 6.2, 0.42, fill=NAVY)
T(s, "② Laboratory Indicators  (structured)", 7.02, 1.43, 6.0, 0.35,
  size=13, bold=True, color=WHITE)
T(s, "18 quantitative markers from routine blood workup",
  7.02, 1.9, 6.0, 0.35, size=11, color=MGREY, italic=True)
BL(s, [
    "D-dimer  (mg/L)  —  primary VTE exclusion marker",
    "Prothrombin Time  PT (s)  &  INR",
    "Activated Partial Thromboplastin Time  APTT (s)",
    "Fibrinogen  FIB (g/L)",
    "Antithrombin III  AT-III  (%)",
    "Protein C  (PC)  &  Protein S  (PS)  activity (%)",
    "Platelet count  PLT (×10⁹/L)",
    "White Blood Cell count  WBC (×10⁹/L)",
    "Liver function:  ALT, AST, TBIL",
    "Renal function:  Creatinine (μmol/L)",
    "Metabolic:  FBG, HbA1c, Total Cholesterol",
    "Haemoglobin  Hb (g/L)",
], 7.02, 2.3, 6.0, 4.6, size=12, color=DGREY)
PNUM(s, 5)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — EMR Text Samples
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Unstructured EMR Text — Sample Records", "Section 2 · Data")

T(s, "Medical history texts are generated in realistic Chinese EMR style "
     "(10–50 characters, N(30,14) distribution).  "
     "Keyword patterns across 11 clinical entity categories enable automated NER extraction.",
  0.3, 1.35, 12.7, 0.55, size=12, color=MGREY, italic=True)

cases = [
    ("HIGH RISK", RED,
     "患者三月前行全髋关节置换术，术后长期卧床制动。确诊肺癌，目前化疗中，否认高血压及糖尿病史。",
     ["recent_major_surgery", "is_bedridden", "has_cancer"]),
    ("MEDIUM RISK", AMBER,
     "房颤病史，口服华法林抗凝。偶有吸烟，约每日三支，否认慢性病用药史。",
     ["has_cardiovascular", "has_smoking"]),
    ("LOW RISK", GREEN,
     "既往体健，五年前曾行阑尾切除术。否认家族遗传病史及慢性病用药史。",
     ["(no high-risk entities detected)"]),
]

for i, (label, col, text, entities) in enumerate(cases):
    y_base = 2.05 + i * 1.6
    R(s, 0.25, y_base, 12.8, 1.45, fill=WHITE, line=col, lw=1.5)
    R(s, 0.25, y_base, 1.6, 1.45, fill=col)
    T(s, label, 0.3, y_base + 0.47, 1.5, 0.5,
      size=10, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    T(s, f'"{text}"', 2.0, y_base + 0.08, 10.8, 0.65,
      size=12, color=DGREY, italic=True)
    T(s, "NER detected: " + "  |  ".join(entities),
      2.0, y_base + 0.75, 10.8, 0.4, size=10,
      color=col, bold=True)

CALLOUT(s,
  "Text length distribution approximates N(30, 14), clipped to [10, 50] chars. "
  "Three risk tiers (High/Medium/Low) are balanced using a clinical-weight template engine.",
  0.25, 6.85, 12.8, 0.55, bg=NAVY, size=12)
PNUM(s, 6)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — System Architecture Pipeline
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "System Architecture — End-to-End Pipeline", "Section 3 · Methodology")

# Input boxes (top row)
PIPE_BOX(s, "EMR Free Text", "Medical history notes",  0.3,  2.0, fill=BLUE)
PIPE_BOX(s, "Lab Indicators","18 quantitative markers", 0.3,  3.3, fill=TEAL)
PIPE_BOX(s, "Demographics",  "Age, Gender, Origin",    0.3,  4.6, fill=MGREY, fc=WHITE)

# Arrows from inputs → fusion
for y in [2.4, 3.7, 5.0]:
    ARROW(s, 2.2, y+0.07)

# NER box
PIPE_BOX(s, "NER Pipeline",   "Rule-based → 11 binary\nclinical entity features",
         2.9, 2.65, w=2.3, h=1.2, fill=NAVY)
ARROW(s, 5.3, 3.2)

# Feature fusion
PIPE_BOX(s, "Feature Fusion", "Structured (20) +\nNER binary (11) = 31 features",
         6.0, 2.65, w=2.5, h=1.2, fill=NAVY)
ARROW(s, 8.65, 3.2)

# LightGBM
PIPE_BOX(s, "LightGBM", "Multiclass · is_unbalance\nRandom search · Early stop",
         9.4, 2.65, w=2.4, h=1.2, fill=BLUE)
ARROW(s, 11.95, 3.2)

# Outputs
R(s, 12.65, 2.55, 0.45, 1.35, fill=TEAL)   # right accent bar

PIPE_BOX(s, "Risk Level", "Low / Medium / High",   10.0, 4.35, w=2.5, fill=GREEN, fc=WHITE)
PIPE_BOX(s, "SHAP Report","Per-feature contribution",10.0, 5.4, w=2.5, fill=RED, fc=WHITE)

# Vertical arrows from LightGBM to outputs
T(s, "▼", 11.18, 4.12, 0.35, 0.28, size=14, color=GREEN, align=PP_ALIGN.CENTER)
T(s, "▼", 11.18, 5.18, 0.35, 0.28, size=14, color=RED,   align=PP_ALIGN.CENTER)

# Labels below main pipeline
labels = [
    (0.3,  "① Input\nSources"),
    (2.9,  "② NLP\nExtraction"),
    (6.0,  "③ Feature\nMatrix"),
    (9.4,  "④ Gradient\nBoosting"),
    (10.0, "⑤ Clinical\nOutput"),
]
for x, lbl in labels:
    T(s, lbl, x, 6.2, 2.5, 0.7, size=11, color=MGREY,
      align=PP_ALIGN.CENTER, italic=True)

CALLOUT(s, "The NER module is the key innovation — converting unstructured free-text into "
          "interpretable binary features that LightGBM can leverage and SHAP can explain.",
        0.25, 7.0, 12.8, 0.42, bg=NAVY, size=12)
PNUM(s, 7)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — NER Pipeline Design
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "NER Pipeline — Design & Entity Extraction Rates", "Section 3 · Methodology")

T(s, "Current Implementation: Rule-based Regex Patterns (Production Roadmap: BERT-CRF)",
  0.3, 1.32, 12.7, 0.35, size=12, color=MGREY, italic=True)

TABLE(s,
    ["Entity (Binary Feature)", "Risk Tier", "Key Keywords / Patterns", "Extraction Rate"],
    [
        ["has_vte_history",        "High",   "深静脉血栓 · 肺栓塞 · DVT · 肺动脉栓塞", "3.8%"],
        ["has_cancer",             "High",   "肺癌 · 胃癌 · 化疗 · 放疗 · 靶向治疗 · …",  "8.9%"],
        ["recent_major_surgery",   "High",   "髋/膝关节置换 · 全胃切除 · 剖宫产 · …",  "10.2%"],
        ["has_cardiovascular",     "Medium", "心力衰竭 · 心肌梗死 · 房颤 · 静脉曲张",   "13.4%"],
        ["has_respiratory",        "Medium", "COPD · 慢阻肺 · 支气管哮喘 · 肺心病",    "6.5%"],
        ["has_ibd",                "Medium", "克罗恩病 · 溃疡性结肠炎 · 炎症性肠病",   "4.9%"],
        ["has_renal_disease",      "Medium", "肾功能不全 · 肾病综合征 · 透析 · …",     "4.6%"],
        ["is_obese",               "Medium", "肥胖 · BMI≥30 · 超重",                 "4.8%"],
        ["hormone_therapy",        "Medium", "避孕药 · 激素替代 · 妊娠 · 产后",        "4.9%"],
        ["is_bedridden",           "Noise",  "卧床 · 制动 · 偏瘫 · 活动受限",         "27.8%"],
        ["has_smoking",            "Noise",  "吸烟 · 抽烟 · 戒烟",                   "30.1%"],
    ],
    0.25, 1.75, 12.8, 4.95,
    hdr_fill=NAVY, alt_fill=LGREY)

CALLOUT(s,
  "Architecture is modular: replace regex with fine-tuned RoBERTa-wwm-ext "
  "(CCKS-2019 corpus) without changing the downstream LightGBM interface.",
  0.25, 6.9, 12.8, 0.52, bg=BLUE, size=12)
PNUM(s, 8)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — Feature Engineering
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Feature Engineering — Constructing the Multimodal Matrix", "Section 3 · Methodology")

# Left: feature matrix composition
T(s, "Feature Matrix Composition", 0.3, 1.38, 6.5, 0.42, size=16, bold=True, color=NAVY)
TABLE(s,
    ["Category", "Features", "Count", "Handling"],
    [
        ["Demographics",  "Age, Gender (encoded)",          "2",  "Age: 5–10% MCAR"],
        ["Lab — Group A", "D-dimer, PT, INR, APTT, FIB,\n"
                          "AT-III, PC, PS, PLT, WBC",       "10", "LightGBM native NaN"],
        ["Lab — Group B", "ALT, AST, FBG, HbA1c, Cr,\nTC, Hb, TBIL",
                                                            "8",  "5–10% MCAR injected"],
        ["NER Binary",    "11 clinical entity flags",       "11", "0 / 1 (no missing)"],
        ["TOTAL",         "Full feature set",               "31", "—"],
    ],
    0.3, 1.88, 6.5, 3.5, hdr_fill=NAVY, alt_fill=LGREY)

# Right: feature counts visual + notes
T(s, "Design Rationale", 7.1, 1.38, 5.9, 0.42, size=16, bold=True, color=NAVY)
BL(s, [
    "Lab Group A: generated with DGP conditioned on latent risk propensity",
    "  → high Pearson |r| ≥ 0.58 with VTE_Risk_Propensity",
    "Lab Group B: generated independently",
    "  → |r| < 0.03 (noise; mirrors clinical reality)",
    "NER features: fully binary — clinician-interpretable by design",
    "Gender encoded as binary flag (male = 1)",
    "All features passed to LightGBM without manual scaling",
    "  (tree models are scale-invariant)",
    "Missing values handled natively — no imputation needed",
], 7.1, 1.88, 5.9, 5.2, size=12.5, color=DGREY)

CALLOUT(s,
  "The two-group lab design is a post-hoc insight from the model — "
  "we discover which markers are truly VTE-relevant through SHAP, not a priori assumptions.",
  0.3, 5.6, 12.7, 0.65, bg=TEAL, size=13)
PNUM(s, 9)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 10 — LightGBM Configuration
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "LightGBM Model Configuration & Hyperparameter Search", "Section 3 · Methodology")

# Left: config table
T(s, "Model Configuration", 0.3, 1.38, 6.5, 0.42, size=16, bold=True, color=NAVY)
TABLE(s,
    ["Parameter", "Value / Strategy"],
    [
        ["objective",       "multiclass (3 classes)"],
        ["metric",          "multi_logloss"],
        ["is_unbalance",    "True  — handles low VTE incidence"],
        ["Train / Val split","80% / 20%  (stratified by label)"],
        ["Early stopping",  "50 rounds patience"],
        ["Optimisation",    "25-iteration random search"],
        ["Scoring metric",  "Macro-AUC (one-vs-rest)"],
        ["Random seed",     "42 (reproducible)"],
    ],
    0.3, 1.88, 6.2, 4.0, hdr_fill=NAVY, alt_fill=LGREY)

# Right: best hyperparams
T(s, "Best Hyperparameters (Random Search)", 7.0, 1.38, 6.0, 0.42,
  size=16, bold=True, color=NAVY)
TABLE(s,
    ["Hyperparameter", "Search Range", "Best Value"],
    [
        ["num_leaves",        "31 / 63 / 95 / 127",    "31"],
        ["learning_rate",     "0.01 – 0.10",           "0.01"],
        ["feature_fraction",  "0.60 – 0.90",           "0.70"],
        ["bagging_fraction",  "0.70 – 0.90",           "0.70"],
        ["bagging_freq",      "3 / 5",                 "3"],
        ["min_child_samples", "15 / 20 / 30 / 50",     "30"],
        ["lambda_l1",         "0.0 / 0.1 / 0.5",       "0.0"],
        ["lambda_l2",         "0.0 / 0.1 / 0.5 / 1.0","0.1"],
        ["n_estimators",      "300 / 500 / 700",        "500"],
    ],
    7.0, 1.88, 6.0, 4.0, hdr_fill=NAVY, alt_fill=LGREY)

CALLOUT(s,
  "is_unbalance=True automatically adjusts sample weights per class — critical for "
  "medical datasets where the outcome of interest (High Risk) is a minority class.",
  0.3, 6.1, 12.7, 0.62, bg=NAVY, size=13)
PNUM(s, 10)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 11 — Classification Performance
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Classification Performance — Full Model", "Section 4 · Results")

# KPIs
KPI(s, "0.9528", "Macro-F1 Score",    0.3,  1.45, c=GREEN)
KPI(s, "0.9949", "Macro-AUC (OvR)",   0.3,  2.95, c=NAVY)
KPI(s, "95.2%",  "Overall Accuracy",  0.3,  4.45, c=BLUE)
KPI(s, "2,000",  "Validation samples",0.3,  5.95, c=MGREY)

# Per-class table
T(s, "Per-class Metrics (Validation Set  n = 2,000)", 3.1, 1.45, 6.0, 0.4,
  size=15, bold=True, color=NAVY)
TABLE(s,
    ["Class", "Precision", "Recall", "F1-Score", "Support"],
    [
        ["Low    (0)", "0.9651", "0.9619", "0.9635", "604"],
        ["Medium (1)", "0.9348", "0.9465", "0.9406", "803"],
        ["High   (2)", "0.9607", "0.9477", "0.9542", "593"],
        ["Macro avg",  "0.9535", "0.9520", "0.9528", "2000"],
    ],
    3.1, 1.95, 5.9, 2.5, hdr_fill=NAVY, alt_fill=LGREY)

# Confusion matrix image
IMG(s, "confusion_matrix.png", 3.0, 4.4, 5.5, 2.95)
T(s, "Confusion Matrix", 3.0, 7.08, 5.5, 0.3,
  size=10, color=MGREY, align=PP_ALIGN.CENTER, italic=True)

# Right: insight note
R(s, 9.0, 1.45, 4.0, 5.8, fill=LGREY)
T(s, "Key Observations", 9.2, 1.6, 3.7, 0.4, size=14, bold=True, color=NAVY)
BL(s, [
    "High-class recall 94.8% — critical for clinical safety",
    "Medium most challenging — boundary cases reflect real-world ambiguity",
    "Low-class precision 96.5% — minimal false alarms",
    "Strong performance with is_unbalance=True weighting",
    "No single class dominates; macro avg meaningful",
], 9.2, 2.1, 3.7, 4.5, size=12, color=DGREY)
PNUM(s, 11)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 12 — ROC Curves
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "ROC Curves — One-vs-Rest (Full Model)", "Section 4 · Results")

IMG(s, "roc_full_model.png", 0.3, 1.35, 8.2, 5.85)

# Right panel
T(s, "AUC Summary", 8.8, 1.45, 4.2, 0.4, size=15, bold=True, color=NAVY)
TABLE(s,
    ["Class", "AUC"],
    [
        ["Low    (0)", "0.998"],
        ["Medium (1)", "0.991"],
        ["High   (2)", "0.997"],
        ["Macro",      "0.995"],
    ],
    8.8, 1.95, 4.2, 2.2, hdr_fill=NAVY, alt_fill=LGREY)

T(s, "Interpretation", 8.8, 4.35, 4.2, 0.4, size=14, bold=True, color=NAVY)
BL(s, [
    "AUC > 0.99 across all classes reflects strong discriminative power",
    "High-risk class AUC 0.997 — the most safety-critical distinction",
    "Macro-AUC = 0.9949 chosen as optimisation target in random search",
    "One-vs-rest strategy appropriate for imbalanced multiclass settings",
], 8.8, 4.85, 4.2, 2.35, size=12, color=DGREY)
PNUM(s, 12)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 13 — Ablation Study
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Ablation Study — Quantifying the NLP Contribution", "Section 4 · Results")

IMG(s, "ablation_roc.png", 0.25, 1.35, 9.0, 5.4)

# Right: delta table + insight
T(s, "Performance Delta", 9.5, 1.45, 3.6, 0.4, size=14, bold=True, color=NAVY)
TABLE(s,
    ["Metric", "Lab Only", "Lab + NER", "Δ Gain"],
    [
        ["Macro-AUC", "0.9317", "0.9949", "+0.0632"],
        ["Macro-F1",  "0.8044", "0.9528", "+0.1483"],
    ],
    9.5, 1.95, 3.6, 1.6, hdr_fill=NAVY, alt_fill=LGREY)

CALLOUT(s,
  "NER features add\n+6.3 pp AUC\n+14.8 pp F1",
  9.5, 3.75, 3.6, 1.6, bg=RED, size=16)

BL(s, [
    "Lab-only model performs at 0.93 AUC — decent but insufficient",
    "NLP features bridge the gap between clinical notes and risk score",
    "The large ΔF1 (+14.8pp) shows NER resolves class boundary ambiguity",
    "Confirms: structured data alone cannot capture full clinical picture",
], 9.5, 5.5, 3.7, 1.75, size=11, color=DGREY)
PNUM(s, 13)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 14 — Feature Importance
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Feature Importance — LightGBM Split Count", "Section 4 · Results")

IMG(s, "feature_importance.png", 0.25, 1.32, 8.0, 5.95)

T(s, "Top 12 Features", 8.5, 1.42, 4.6, 0.4, size=14, bold=True, color=NAVY)
TABLE(s,
    ["Rank", "Type", "Feature", "Importance"],
    [
        ["1",  "Lab",  "D_Dimer_mgL",          "3,532"],
        ["2",  "Lab",  "WBC_1e9L",              "2,882"],
        ["3",  "Lab",  "FIB_gL",                "2,721"],
        ["4",  "Lab",  "ATIII_pct",             "2,651"],
        ["5",  "Lab",  "APTT_s",                "2,651"],
        ["9",  "NER",  "is_bedridden",          "1,696"],
        ["13", "NER",  "recent_major_surgery",  "~1,200"],
        ["14", "NER",  "has_cancer",            "~1,150"],
    ],
    8.5, 1.95, 4.6, 3.8, hdr_fill=NAVY, alt_fill=LGREY)

CALLOUT(s,
  "D-dimer dominates (#1) as the primary VTE exclusion biomarker.  "
  "NER features (crimson bars) appear within the top 15, confirming their additive clinical value.",
  8.5, 6.0, 4.6, 1.15, bg=NAVY, size=11)
PNUM(s, 14)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 15 — SHAP Summary Plot
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "SHAP Explainability — High-Risk Class", "Section 5 · Clinical Explainability (XAI)")

IMG(s, "shap_summary_high_risk.png", 0.25, 1.32, 8.3, 5.95)

T(s, "How to Read the Plot", 8.75, 1.45, 4.3, 0.42, size=14, bold=True, color=NAVY)
BL(s, [
    "Each dot = one patient in the validation set",
    "X-axis = SHAP value (impact on High-Risk prediction)",
    "Colour = feature value (red = high, blue = low)",
    "Right of centre → pushes toward HIGH RISK",
    "Left of centre → pushes toward LOW RISK",
    "",
    "Key insights:",
    "  High D-dimer (red dot, right) → strong High-Risk signal",
    "  Low APTT (blue dot, right) → hypercoagulable state",
    "  recent_major_surgery = 1 → significant positive SHAP",
    "  has_cancer = 1 → notable positive SHAP contribution",
    "  Low AT-III (blue, right) → thrombophilia indicator",
], 8.75, 1.95, 4.35, 5.25, size=12, color=DGREY)
PNUM(s, 15)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 16 — Clinical Interpretation (SHAP Bar)
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Clinical Interpretation — Global Feature Impact", "Section 5 · Clinical Explainability (XAI)")

IMG(s, "shap_bar_high_risk.png", 0.25, 1.32, 7.5, 5.6)

T(s, "Mean |SHAP| Ranking — High Risk", 8.0, 1.45, 5.1, 0.42,
  size=14, bold=True, color=NAVY)
TABLE(s,
    ["Rank", "Type", "Feature", "|SHAP|"],
    [
        ["1",  "Lab", "D_Dimer_mgL",         "0.779"],
        ["2",  "NER", "recent_major_surgery", "0.513"],
        ["3",  "NER", "has_cancer",           "0.458"],
        ["4",  "Lab", "WBC_1e9L",             "0.227"],
        ["5",  "Lab", "APTT_s",               "0.222"],
        ["6",  "Lab", "ATIII_pct",            "0.220"],
        ["8",  "NER", "is_bedridden",         "0.201"],
        ["9",  "NER", "has_vte_history",      "0.186"],
    ],
    8.0, 1.95, 5.1, 3.6, hdr_fill=NAVY, alt_fill=LGREY)

CALLOUT(s,
  "4 of the top 9 most impactful features globally are NER-extracted — "
  "validating that clinical text carries irreplaceable prognostic value beyond lab numbers alone.",
  8.0, 5.75, 5.15, 1.5, bg=TEAL, size=12)
PNUM(s, 16)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 17 — Conclusions
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Conclusions", "Section 6 · Summary")

T(s, "Key Findings", 0.3, 1.45, 12.7, 0.45, size=18, bold=True, color=NAVY)

findings = [
    ("① Multimodal superiority",
     "Combining NLP-extracted features with lab indicators outperforms lab-only models "
     "by +6.3 pp AUC and +14.8 pp F1 — a clinically meaningful margin."),
    ("② High discriminative power",
     "Full model achieves Macro-AUC = 0.9949 and Macro-F1 = 0.9528 across three risk classes, "
     "with High-Risk recall of 94.8%."),
    ("③ Interpretability by design",
     "SHAP reveals that D-dimer, recent major surgery, and cancer history are the top three drivers "
     "of High-Risk prediction — fully consistent with clinical guidelines."),
    ("④ NER as the critical bridge",
     "Rule-based NER transforms unstructured Chinese EMR text into 11 binary features, "
     "providing transparency unavailable in embedding-based approaches."),
]

for i, (title, detail) in enumerate(findings):
    y = 2.05 + i * 1.22
    R(s, 0.3, y, 12.7, 1.08, fill=LGREY, line=TEAL, lw=0.8)
    R(s, 0.3, y, 0.08, 1.08, fill=TEAL)
    T(s, title, 0.55, y + 0.06, 3.5, 0.38, size=13, bold=True, color=NAVY)
    T(s, detail, 0.55, y + 0.48, 12.2, 0.55, size=12, color=DGREY)
PNUM(s, 17)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 18 — Model Deployment: System Integration
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Model Deployment — System Integration into Hospital EMR",
    "Section 7 · Impact & Deployment")

T(s, "From Research Prototype to Clinical Production", 0.3, 1.35, 12.7, 0.38,
  size=13, color=MGREY, italic=True)

# Integration architecture boxes
boxes = [
    (0.3,  "Hospital EMR\nSystem",       "Patient admission\ntriggers data pull",       NAVY),
    (2.95, "Auto Risk\nScanner",         "Model inference\nwithin 5 seconds",            BLUE),
    (5.6,  "Risk\nDashboard",            "Risk level +\nSHAP explanation card",          TEAL),
    (8.25, "Clinical\nAlert",            "Push to ward nurse\n& physician",              AMBER),
    (10.9, "Prevention\nProtocol",       "Physical / pharmacological\nprophylaxis",      GREEN),
]

for x, title, sub, col in boxes:
    PIPE_BOX(s, title, sub, x, 2.1, w=2.4, h=1.35, fill=col, fc=WHITE)

for i in range(len(boxes) - 1):
    ARROW(s, boxes[i][0] + 2.4, 2.1 + 0.63)

# Below: integration details in two columns
T(s, "Integration Architecture", 0.3, 3.75, 6.5, 0.4, size=15, bold=True, color=NAVY)
BL(s, [
    "RESTful API endpoint — model served via FastAPI container",
    "  Docker image deployed on hospital intranet (no data leaves premises)",
    "Patient admission event triggers automatic feature extraction",
    "  Lab data pulled from LIS; free-text pulled from HIS",
    "NER pipeline runs in real-time → binary feature vector assembled",
    "LightGBM prediction + SHAP values returned in < 5 seconds",
    "Results surfaced in the physician's EMR dashboard view",
], 0.3, 4.2, 6.5, 3.0, size=12.5, color=DGREY)

T(s, "Digital Transformation Value", 7.0, 3.75, 5.8, 0.4, size=15, bold=True, color=NAVY)
BL(s, [
    "From manual checklist entry → automated real-time scoring",
    "From experience-driven judgment → data-driven, auditable decisions",
    "Structured scientific asset accumulation for future research",
    "  Every patient becomes a labelled training record",
    "Standardised risk communication across departments",
    "Reduces physician cognitive load during busy admissions",
    "Audit trail: SHAP output stored per patient per visit",
], 7.0, 4.2, 5.9, 3.0, size=12.5, color=DGREY)
PNUM(s, 18)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 19 — Clinical Loop & Digital Value
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Clinical Closed-Loop & Paradigm Shift",
    "Section 7 · Impact & Deployment")

# Circular clinical loop diagram (5 steps arranged in a wide arc)
steps = [
    (1.0,  3.2, "① System\nAlert",         "Risk score +\nSHAP card generated",  RED),
    (3.35, 2.1, "② Physician\nConfirmation","Reviews explanation,\nconfirms risk level", AMBER),
    (6.0,  1.7, "③ Prevention\nInitiated", "Anticoagulation /\ncompression device", GREEN),
    (8.65, 2.1, "④ Follow-up\n& Outcome",  "DVT/PE event logged\nor ruled out", BLUE),
    (10.9, 3.2, "⑤ Model\nRetraining",     "Outcome fed back\nto improve model", TEAL),
]

for x, y, title, sub, col in steps:
    PIPE_BOX(s, title, sub, x, y, w=2.2, h=1.2, fill=col, fc=WHITE)

# Connecting arrows
arrow_coords = [
    (3.2, 3.55), (5.75, 2.85), (8.4, 2.85), (11.1, 3.55),
]
for x, y in arrow_coords:
    T(s, "→", x, y, 0.4, 0.4, size=20, color=MGREY, align=PP_ALIGN.CENTER)
T(s, "↻  continuous improvement loop", 5.3, 5.0, 3.0, 0.4,
  size=11, color=MGREY, italic=True, align=PP_ALIGN.CENTER)

# Bottom: paradigm shift table
T(s, "Paradigm Shift — Key Transitions", 0.3, 5.3, 12.7, 0.4,
  size=15, bold=True, color=NAVY)
TABLE(s,
    ["Dimension", "Before", "After"],
    [
        ["Data capture",   "Manual checklist by ward nurse (10–15 min)",
                           "Automatic trigger on patient admission (< 5 s)"],
        ["Decision basis", "Clinician experience + Padua/Caprini score",
                           "Data-driven LightGBM + SHAP transparency"],
        ["Explainability", "Black-box score — 'patient is high risk'",
                           "Feature-level: 'D-dimer 3.2 mg/L + surgery history → High'"],
        ["Research asset", "Paper records, difficult to query",
                           "Structured, labelled, auditable scientific database"],
    ],
    0.3, 5.78, 12.7, 1.6, hdr_fill=NAVY, alt_fill=LGREY)
PNUM(s, 19)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 20 — Future Work & Limitations
# ══════════════════════════════════════════════════════════════════════════════
s = new_slide()
HDR(s, "Future Work & Limitations", "Section 8 · Outlook")

# Left: roadmap
T(s, "Development Roadmap", 0.3, 1.38, 6.3, 0.45, size=16, bold=True, color=NAVY)
roadmap = [
    ("NER Upgrade",       "Replace rule-based regex with fine-tuned\nRoBERTa-wwm-ext (CCKS-2019 corpus)"),
    ("Prospective Trial", "Validate on real-world EMR data from\nNanchang University 1st Hospital"),
    ("Temporal Features", "Incorporate lab trend (Δ D-dimer over 48h)\nfor dynamic risk re-assessment"),
    ("Multi-site Study",  "Extend cohort to 3+ hospitals for\ngeneralisability across populations"),
    ("Regulatory Path",   "Prepare for NMPA (Class II) medical\nsoftware certification process"),
]
for i, (stage, detail) in enumerate(roadmap):
    y = 1.95 + i * 0.98
    R(s, 0.3, y, 6.3, 0.85, fill=LGREY, line=BLUE, lw=0.7)
    R(s, 0.3, y, 1.5, 0.85, fill=BLUE)
    T(s, stage, 0.35, y+0.18, 1.4, 0.48, size=11, bold=True,
      color=WHITE, align=PP_ALIGN.CENTER)
    T(s, detail, 1.95, y+0.08, 4.5, 0.7, size=11, color=DGREY)

# Right: limitations
T(s, "Current Limitations", 7.0, 1.38, 5.9, 0.45, size=16, bold=True, color=NAVY)
BL(s, [
    "Synthetic data — real-world performance yet to be validated",
    "  DGP faithfully encodes clinical logic but cannot capture all EMR noise",
    "Rule-based NER misses complex negation & context",
    "  e.g., 'no prior DVT' could be misclassified without dependency parsing",
    "Static risk score — does not update with patient condition",
    "  Re-assessment intervals not yet defined clinically",
    "Single-centre design — may not generalise across dialect regions",
    "Class imbalance partially addressed; extreme imbalance in real data TBD",
    "Regulatory and ethical review not yet initiated",
], 7.0, 1.92, 5.9, 4.6, size=12.5, color=DGREY)

CALLOUT(s,
  "Despite limitations, this work establishes a reproducible, interpretable multimodal framework "
  "that brings VTE risk prediction meaningfully closer to real clinical deployment.",
  0.3, 6.88, 12.7, 0.55, bg=NAVY, size=13)
PNUM(s, 20)


# ══════════════════════════════════════════════════════════════════════════════
# SAVE
# ══════════════════════════════════════════════════════════════════════════════
prs.save(str(OUT_PPTX))
print(f"Saved: {OUT_PPTX}  ({TOTAL} slides)")
