# VTE 静脉血栓栓塞症风险评估：LightGBM + 规则 NER

本项目是一个临床辅助决策系统，通过将结构化实验室指标与非结构化中文电子病历（EMR）文本相结合，预测患者的**静脉血栓栓塞症（VTE）风险等级**（低 / 中 / 高）。核心架构为：规则驱动的 NER 提取文本特征 → LightGBM 多分类器完成风险分层。

---

## 项目结构

```
LightGBM+NER/
├── generate_vte_data.py          # 第一步 – 生成合成患者基础数据
├── generate_lab_data.py          # 第二步 – 生成实验室指标并合并数据集
├── vte_interpretable_lgbm.py     # 第三步 – 完整 ML 流程（主程序）
├── create_vte_presentation.py    # 第四步 – 自动生成 PPT 报告
│
├── vte_synthetic_data_3000.csv   # 10,000 条合成患者记录
├── vte_lab_indicators.csv        # 10,000 名患者的实验室数值
├── vte_merged_dataset.csv        # 最终合并数据集（模型输入）
│
└── vte_outputs/                  # 生成的可视化图表
    ├── confusion_matrix.png
    ├── roc_full_model.png
    ├── ablation_roc.png
    ├── feature_importance.png
    ├── shap_summary_high_risk.png
    ├── shap_summary_medium_risk.png
    └── shap_bar_high_risk.png
```

---

## 流程概览

```
第一步：generate_vte_data.py
  └─> 生成 10,000 条含中文病史文本的合成患者记录

第二步：generate_lab_data.py
  └─> 生成实验室指标（凝血、肝功能、肾功能、代谢）
  └─> 输出合并数据集：vte_merged_dataset.csv

第三步：vte_interpretable_lgbm.py
  ├─> 规则 NER    → 从病史自由文本提取 11 个二元临床特征
  ├─> LightGBM   → 多分类器（低 / 中 / 高风险）
  ├─> 随机搜索   → 25 次迭代超参数优化
  ├─> 消融实验   → 仅实验室指标 vs. 实验室 + NER（AUC 对比）
  └─> SHAP 分析  → 各风险类别的特征贡献可视化

第四步：create_vte_presentation.py
  └─> 自动生成 20 页 PPT 汇报
```

---

## 特征工程

### 实验室指标（18 个特征）

| 组别 | 特征 | 与 VTE 的相关性 |
|------|------|--------------|
| 核心凝血指标 | D-二聚体、PT、INR、APTT、纤维蛋白原 | 强（r > 0.50） |
| 抗凝因子 | AT-III、蛋白 C、蛋白 S | 强 |
| 细胞计数 | 血小板、白细胞 | 强 |
| 肝功能与代谢 | ALT、AST、FBG、HbA1c、肌酐、TC、Hb、TBIL | 弱（噪声基线） |

### 规则 NER（11 个二元特征）

| 特征名 | 匹配关键词 |
|--------|----------|
| `has_vte_history` | VTE 史、深静脉血栓、肺栓塞 |
| `has_cancer` | 14 种癌症类型及肿瘤治疗史 |
| `recent_major_surgery` | 关节置换、胃切除、脊柱融合等 |
| `has_cardiovascular` | 心衰、心肌梗死、心律失常、冠心病 |
| `has_respiratory` | 慢阻肺、哮喘、肺动脉高压、间质性肺病 |
| `has_ibd` | 克罗恩病、溃疡性结肠炎 |
| `has_renal_disease` | 肾功能衰竭、肾病综合征、透析 |
| `is_obese` | BMI ≥ 30、肥胖 |
| `hormone_therapy` | 口服避孕药、激素替代治疗、妊娠、产后 |
| `is_bedridden` | 卧床、制动、瘫痪 |
| `has_smoking` | 吸烟史 |

---

## 模型

- **算法：** LightGBM（`multiclass`，3 类）
- **评估指标：** 宏平均 AUC（超参数选择）、multi-logloss（训练）
- **调参方式：** 随机搜索 × 25 次迭代
- **类别不平衡处理：** `is_unbalance=True`
- **早停：** 50 轮

### 预期性能

| 指标 | 得分 |
|------|------|
| 宏平均 AUC | ~0.82 |
| 宏平均 F1 | ~0.72 |
| NER 消融增益 | 比仅实验室指标提升 +0.02–0.04 AUC |

---

## 安装依赖

```bash
pip install numpy pandas scipy scikit-learn lightgbm shap matplotlib python-pptx
```

推荐 Python 3.8 及以上版本。

---

## 快速开始

按顺序执行以下步骤：

```bash
# 第一步 – 生成合成患者数据
python generate_vte_data.py

# 第二步 – 生成实验室指标并合并
python generate_lab_data.py

# 第三步 – 完整 ML 分析（主入口）
python vte_interpretable_lgbm.py

# 第四步 – 生成 PPT 报告
python create_vte_presentation.py
```

如果已有 `vte_merged_dataset.csv`，可直接从第三步开始运行。

预计总运行时间：15–30 分钟（主要耗时在 25 次超参数搜索）。

---

## 可解释性

使用 SHAP TreeExplainer 生成以下可视化：

- **蜂群图（Beeswarm）** — 高风险和中风险类别的每样本特征贡献分布
- **全局条形图** — 高风险类别的平均 |SHAP| 特征重要性排名

这使得模型适合临床审计和合规审查场景。

---

## 生产落地路径

本项目中的规则 NER 是**原型实现**，其输出接口与微调 Transformer 模型保持一致。在生产环境中替换 NER 模块无需修改下游 LightGBM 流程：

```
生产级 NER（基于 CCKS-2019 微调的 BERT / RoBERTa）
         ↓ 相同的二元特征接口
  LightGBM 分类器（无需改动）
```

---

## 数据说明

所有患者数据均为**完全合成数据**，未使用任何真实患者记录。合成过程参照真实临床 VTE 风险因子的分布进行设计。
