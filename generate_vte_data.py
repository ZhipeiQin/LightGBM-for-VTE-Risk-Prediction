"""
VTE Risk Assessment Synthetic Dataset Generator
Generates 10,000 simulated patient records with structured fields and
unstructured EMR-style Chinese medical history text.

Output: vte_synthetic_data_3000.csv
"""

import pandas as pd
import numpy as np
import random

# ── Reproducibility ──────────────────────────────────────────────────────────
SEED = 42
np.random.seed(SEED)
random.seed(SEED)

N = 10_000

# ============================================================
# TEXT COMPONENT BANKS
# ============================================================

# ── High-risk: VTE History ───────────────────────────────────────────────────
VTE_HISTORY = [
    "既往深静脉血栓形成史",
    "曾患肺栓塞，规律抗凝后停药",
    "三年前下肢DVT病史",
    "有静脉血栓栓塞症既往史",
    "既往肺动脉栓塞诊断明确",
    "深静脉血栓形成复发入院",
    "两年前确诊DVT，抗凝治疗半年",
    "既往双侧下肢深静脉血栓",
    "反复DVT，长期华法林抗凝",
    "肺栓塞病史，目前停药随访",
]

# ── High-risk: Malignancy ────────────────────────────────────────────────────
MALIGNANCY = [
    "确诊肺癌，目前化疗中",
    "胃癌术后三月，化疗期间",
    "结肠癌确诊，拟行手术治疗",
    "乳腺癌，近期靶向治疗",
    "肝癌介入治疗后",
    "宫颈癌放疗期间",
    "胰腺癌晚期，姑息治疗",
    "淋巴瘤化疗中",
    "肾癌手术后一月",
    "食管癌手术后两月",
    "肺腺癌四期，免疫治疗",
    "卵巢癌化疗期间",
    "前列腺癌内分泌治疗中",
    "直肠癌术后辅助化疗",
    "肝转移瘤，原发灶胃癌",
]

# ── High-risk: Major Surgery ─────────────────────────────────────────────────
MAJOR_SURGERY = [
    "三月前行全髋关节置换术",
    "近期行膝关节置换手术，术后卧床",
    "腹部大手术后两周",
    "行脊柱融合手术月余",
    "骨盆骨折切开复位内固定术后",
    "结肠癌根治术后三周",
    "行全胃切除术后一月",
    "近期行剖宫产手术",
    "行腰椎间盘摘除术后卧床",
    "股骨头置换手术后制动中",
    "近期行开腹探查手术",
    "子宫切除手术后两周",
    "骨科大手术后长期卧床",
    "肝叶切除术后恢复期",
]

# ── Medium-risk: Cardiovascular ──────────────────────────────────────────────
CARDIOVASCULAR = [
    "心力衰竭病史，长期服药控制",
    "心肌梗死史，规律服用阿司匹林",
    "双下肢静脉曲张多年",
    "慢性心功能不全，射血分数降低",
    "房颤病史，口服华法林抗凝",
    "高血压心脏病史十余年",
    "陈旧性心肌梗死，心功能Ⅱ级",
    "下肢静脉曲张伴色素沉着",
    "扩张型心肌病，心脏扩大",
    "缺血性心脏病，冠脉支架术后",
]

# ── Medium-risk: Respiratory ─────────────────────────────────────────────────
RESPIRATORY = [
    "COPD病史十年，长期吸氧",
    "慢性阻塞性肺疾病，肺功能差",
    "支气管哮喘合并肺气肿",
    "慢性肺心病，活动耐量明显下降",
    "重度COPD，反复急性加重",
    "间质性肺病，进行性呼吸困难",
]

# ── Medium-risk: IBD ─────────────────────────────────────────────────────────
IBD = [
    "克罗恩病确诊五年，间断发作",
    "溃疡性结肠炎病史，近期加重",
    "炎症性肠病，长期激素治疗",
    "克罗恩病近期活动期",
    "溃疡性结肠炎，多次住院",
]

# ── Medium-risk: Renal ───────────────────────────────────────────────────────
RENAL = [
    "慢性肾功能不全，规律血液透析",
    "肾病综合征，大量蛋白尿",
    "糖尿病肾病，血肌酐升高",
    "慢性肾衰竭，等待肾移植",
    "慢性肾小球肾炎，病史多年",
    "肾病综合征，低蛋白血症明显",
]

# ── Medium-risk: Obesity ─────────────────────────────────────────────────────
OBESITY = [
    "体重指数约32，明显肥胖",
    "BMI约35，伴代谢综合征",
    "重度肥胖，体重逾百公斤",
    "腹型肥胖，腰围偏大",
    "肥胖体型，BMI超过30",
]

# ── Medium-risk: Hormonal ────────────────────────────────────────────────────
HORMONAL = [
    "口服避孕药三年余",
    "绝经后激素替代治疗中",
    "产后六周，哺乳期",
    "妊娠晚期，孕35周",
    "长期口服雌激素治疗",
    "人工流产后一月余",
    "产后卧床休养中",
]

# ── Medium-risk: Immobility ──────────────────────────────────────────────────
BEDREST = [
    "长期卧床月余",
    "骨折后制动三周",
    "卧床年余，活动受限明显",
    "下肢骨折石膏固定中",
    "术后卧床制动",
    "长途飞行超过八小时",
    "久坐工作，少有活动",
    "脑梗死后长期卧床",
]

# ── Supporting: Chronic Common ───────────────────────────────────────────────
CHRONIC_COMMON = [
    "高血压病史十年，规律服药",
    "2型糖尿病，血糖控制尚可",
    "痛风反复发作",
    "脑梗死病史，遗留轻度偏瘫",
    "脑出血后遗症期",
    "左侧肢体偏瘫，活动受限",
    "高血压，最高收缩压达180mmHg",
    "糖尿病史，胰岛素治疗中",
    "高脂血症，他汀类药物治疗",
]

# ── Supporting: Smoking ──────────────────────────────────────────────────────
SMOKING = [
    "吸烟史二十年，每日一包",
    "偶有吸烟，约每日三支",
    "已戒烟五年，既往吸烟史",
    "轻度吸烟，每日不足十支",
    "吸烟约十年",
    "重度吸烟者，每日两包",
    "戒烟两年余",
    "吸烟约三十年",
]

# ── Noise/Low-risk: Healthy Background ──────────────────────────────────────
HEALTHY = [
    "既往体健",
    "既往无特殊病史",
    "否认既往重大病史",
    "既往健康，无慢性病史",
    "体质良好，无基础疾病",
]

# ── Noise/Low-risk: Minor Surgery ────────────────────────────────────────────
MINOR_SURGERY = [
    "五年前曾行阑尾切除术",
    "曾行疝气修补手术",
    "既往行扁桃体切除术",
    "十年前行胆囊切除手术",
    "既往无重大手术史",
    "七年前行腹腔镜检查",
]

# ── Symptoms ─────────────────────────────────────────────────────────────────
SYMPTOMS = [
    "近日感右下肢酸胀",
    "左小腿肿胀疼痛数日",
    "双下肢水肿明显",
    "活动后气促，休息稍缓",
    "长途飞行后双腿沉重",
    "久坐后小腿不适",
    "右小腿压痛，皮温升高",
    "下肢沉重感，行走困难",
    "轻微胸痛，活动后加重",
]

# ── Denial Phrases ───────────────────────────────────────────────────────────
DENIALS = [
    "否认高血压及糖尿病史",
    "否认药物过敏史",
    "否认家族遗传病史",
    "否认近期外伤史",
    "否认慢性病用药史",
    "否认肿瘤家族史",
    "否认手术外伤史",
    "无药物过敏史",
    "否认家族性血栓病史",
    "否认近期制动史",
]


# ============================================================
# TEXT COMPOSITION HELPERS
# ============================================================

def r(lst):
    """Pick a random element from list."""
    return random.choice(lst)


def maybe(lst, prob=0.5):
    """Return random element with given probability, else empty string."""
    return r(lst) if random.random() < prob else ""


def build_text(parts):
    """
    Assemble parts into natural Chinese EMR text.
    Alternates between '，' and '。' separators.
    Ends with '。'.
    """
    valid = [p.strip() for p in parts if p and p.strip()]
    if not valid:
        return "既往体健。"

    if len(valid) == 1:
        return valid[0] + "。"
    elif len(valid) == 2:
        # Pattern: A，B。
        return f"{valid[0]}，{valid[1]}。"
    else:
        # Pattern: A，B。C，D。 or A，B，C。D。
        mid = len(valid) // 2
        first_half = "，".join(valid[:mid])
        second_half = "，".join(valid[mid:])
        return f"{first_half}。{second_half}。"


def trim_to_target(text, target):
    """Trim text to target length, respecting sentence boundaries."""
    if len(text) <= target:
        return text
    # Walk backwards from target to find a good cut point
    for i in range(min(target, len(text) - 1), max(target - 8, 0), -1):
        if text[i] in "。，！？":
            return text[: i + 1]
    return text[:target]


def sample_target_length():
    """Sample target character count from N(30, 14) clipped to [10, 50]."""
    return int(np.clip(np.random.normal(30, 14), 10, 50))


# ============================================================
# RISK-STRATIFIED TEXT GENERATORS
# ============================================================

def gen_high_risk():
    """
    High-risk text. 40 % chance of explicit VTE / malignancy / major-surgery
    mention; remaining 60 % use bedrest + cardiovascular clusters.
    """
    roll = random.random()

    if roll < 0.40:
        # ── Explicit top-3 high-risk features ──
        sub = random.random()
        if sub < 0.33:
            primary = r(VTE_HISTORY)
        elif sub < 0.66:
            primary = r(MALIGNANCY)
        else:
            primary = r(MAJOR_SURGERY)

        parts = [primary]
        parts.append(maybe(SMOKING + CHRONIC_COMMON, 0.55))
        parts.append(maybe(SYMPTOMS, 0.40))
        parts.append(maybe(DENIALS, 0.50))

    elif roll < 0.65:
        # ── Long-term bedrest + cardiac ──
        parts = [r(BEDREST), r(CHRONIC_COMMON + CARDIOVASCULAR)]
        parts.append(maybe(SMOKING, 0.40))
        parts.append(maybe(DENIALS, 0.45))

    elif roll < 0.80:
        # ── Malignancy with symptoms ──
        parts = [r(MALIGNANCY)]
        parts.append(maybe(SYMPTOMS, 0.60))
        parts.append(maybe(BEDREST, 0.30))
        parts.append(maybe(DENIALS, 0.40))

    else:
        # ── Surgery + VTE risk context ──
        parts = [r(MAJOR_SURGERY)]
        parts.append(maybe(CHRONIC_COMMON + CARDIOVASCULAR, 0.50))
        parts.append(maybe(DENIALS, 0.50))

    text = build_text(parts)

    # Optionally prefix with '患者'
    if random.random() < 0.30 and not text.startswith("患者"):
        text = "患者" + text

    return text


def gen_medium_risk():
    """Medium-risk text centered on cardiovascular, respiratory, IBD, renal, obesity, hormonal."""
    roll = random.random()

    if roll < 0.22:
        primary = r(CARDIOVASCULAR)
    elif roll < 0.38:
        primary = r(RESPIRATORY)
    elif roll < 0.50:
        primary = r(IBD)
    elif roll < 0.62:
        primary = r(RENAL)
    elif roll < 0.74:
        primary = r(OBESITY)
    elif roll < 0.86:
        primary = r(HORMONAL)
    else:
        primary = r(BEDREST)

    parts = [primary]
    parts.append(maybe(CHRONIC_COMMON + SMOKING, 0.55))
    parts.append(maybe(SYMPTOMS, 0.30))
    parts.append(maybe(DENIALS, 0.50))

    text = build_text(parts)

    if random.random() < 0.22 and not text.startswith("患者"):
        text = "患者" + text

    return text


def gen_low_risk():
    """Low-risk / noise text: smoking, healthy background, minor surgery."""
    roll = random.random()

    if roll < 0.35:
        parts = [r(SMOKING), maybe(HEALTHY, 0.65)]
    elif roll < 0.62:
        parts = [r(HEALTHY), maybe(MINOR_SURGERY, 0.55)]
    elif roll < 0.80:
        parts = [r(MINOR_SURGERY), maybe(SMOKING, 0.45)]
    else:
        # Healthy + minor noise only
        parts = [r(HEALTHY)]

    parts.append(maybe(DENIALS, 0.60))

    return build_text(parts)


def generate_medical_text(risk_level: str) -> str:
    """
    Entry point: generate one EMR-style medical history text
    for a patient of the given risk level.
    """
    target = sample_target_length()

    if risk_level == "high":
        text = gen_high_risk()
    elif risk_level == "medium":
        text = gen_medium_risk()
    else:
        text = gen_low_risk()

    # ── Length adjustment ────────────────────────────────────────────────────
    # Trim if over-length
    if len(text) > 50:
        text = trim_to_target(text, 50)

    # Pad if under-length (very rare with 2-4 components, but be safe)
    if len(text) < 10:
        text = text.rstrip("。") + "，" + r(DENIALS) + "。"

    # Final hard clip
    if len(text) > 50:
        text = text[:50]
    if not text.endswith("。"):
        text = text.rstrip("，") + "。"

    return text


# ============================================================
# STRUCTURED FIELD GENERATION
# ============================================================

def add_missing(arr, lo=0.05, hi=0.10):
    """Inject NaN into a copy of arr at a random rate in [lo, hi]."""
    rate = np.random.uniform(lo, hi)
    mask = np.random.random(len(arr)) < rate
    result = arr.astype(object)
    result[mask] = np.nan
    return result


# Patient IDs
patient_ids = [f"P{str(i + 1).zfill(5)}" for i in range(N)]

# Gender  51 % male : 49 % female
genders = np.random.choice(["男", "女"], size=N, p=[0.51, 0.49])

# Age  uniform 18-90
ages_raw = np.random.randint(18, 91, size=N).astype(float)
ages = add_missing(ages_raw)

# Race  汉族 ~92 %, others fill remaining
RACE_OPTIONS  = ["汉族", "回族", "满族", "壮族", "苗族", "维吾尔族", "藏族", "蒙古族", "朝鲜族", "土家族"]
RACE_PROBS    = [0.920, 0.020, 0.015, 0.012, 0.010, 0.008, 0.005, 0.004, 0.003, 0.003]
races_raw = np.random.choice(RACE_OPTIONS, size=N, p=RACE_PROBS)
races = add_missing(races_raw)

# Origin  75 % Jiangxi, 25 % other provinces
JIANGXI_CITIES = [
    "南昌", "赣州", "吉安", "上饶", "九江", "宜春",
    "抚州", "萍乡", "新余", "鹰潭", "景德镇",
]
OTHER_PROVINCES = [
    "北京", "上海", "广东", "浙江", "江苏", "湖南", "湖北",
    "四川", "山东", "河南", "福建", "安徽", "河北", "辽宁",
    "陕西", "云南", "贵州", "广西", "重庆", "黑龙江",
]


def sample_origin():
    if random.random() < 0.75:
        return f"江西{r(JIANGXI_CITIES)}"
    return r(OTHER_PROVINCES)


origins_raw = np.array([sample_origin() for _ in range(N)], dtype=object)
origins = add_missing(origins_raw)

# ── Risk labels ──────────────────────────────────────────────────────────────
# high 30 %  /  medium 40 %  /  low 30 %
risk_levels = np.random.choice(
    ["high", "medium", "low"], size=N, p=[0.30, 0.40, 0.30]
)

# ── Generate medical history texts ──────────────────────────────────────────
print(f"Generating {N} medical history texts …")
medical_histories = [generate_medical_text(rl) for rl in risk_levels]
print("Text generation complete.")

# ============================================================
# ASSEMBLE DATAFRAME
# ============================================================

df = pd.DataFrame(
    {
        "Patient_ID":       patient_ids,
        "Gender":           genders,
        "Age":              ages,
        "Race":             races,
        "Origin":           origins,
        "VTE_Risk_Level":   risk_levels,
        "Medical_History":  medical_histories,
    }
)

# ── Quality check ─────────────────────────────────────────────────────────────
text_lengths = df["Medical_History"].str.len()
print("\n── Text length statistics ──────────────────────────────")
print(f"  Min     : {text_lengths.min()} chars")
print(f"  Max     : {text_lengths.max()} chars")
print(f"  Mean    : {text_lengths.mean():.1f} chars")
print(f"  Std     : {text_lengths.std():.1f} chars")
print(f"  10-50   : {(text_lengths.between(10, 50)).mean()*100:.1f} % in range")

print("\n── Structured field missing rates ──────────────────────")
for col in ["Age", "Race", "Origin"]:
    rate = df[col].isna().mean()
    print(f"  {col:<8}: {rate*100:.1f} % missing")

print("\n── Risk level distribution ─────────────────────────────")
print(df["VTE_Risk_Level"].value_counts(normalize=True).mul(100).round(1).to_string())

print("\n── Gender distribution ─────────────────────────────────")
print(df["Gender"].value_counts(normalize=True).mul(100).round(1).to_string())

print("\n── Sample records ──────────────────────────────────────")
for _, row in df.sample(5, random_state=1).iterrows():
    print(f"  [{row['VTE_Risk_Level']:6s}] {row['Medical_History']}")

# ── Save ──────────────────────────────────────────────────────────────────────
OUT_PATH = "vte_synthetic_data_3000.csv"
df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
print(f"\nDataset saved to: {OUT_PATH}  ({len(df)} rows × {len(df.columns)} cols)")
