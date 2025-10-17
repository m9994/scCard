# 分层卡片系统使用指南

## 🎯 系统概述

分层卡片系统（Hierarchical Card System）专为处理**复杂文献**设计，能够智能处理包含多个数据集或实验条件的研究。

### 核心特性

✅ **自动复杂度评估** - 系统自动检测文献复杂度  
✅ **分层信息存储** - 通用信息 + 数据集特异信息  
✅ **智能上下文生成** - 根据数据集按需加载信息  
✅ **Token 使用优化** - 只加载需要的信息层级  
✅ **向后兼容** - 完全兼容简单场景  

## 📊 系统架构

```
ArticleCard (分层结构)
├── Layer 0: 元信息
│   ├── complexity_level: 'simple' / 'medium' / 'complex'
│   ├── card_type: 'single_dataset' / 'multi_dataset'
│   └── card_stats: {tokens, savings_ratio, recommended}
│
├── Layer 1: 通用信息（所有数据集共享）
│   ├── general_workflow: "QC → Normalization → ..."
│   ├── tissue_type: "Pancreas"
│   ├── disease_context: "PDAC"
│   └── key_findings: "Main biological findings..."
│
├── Layer 2: 默认方法学（主要/通用方法）
│   ├── filtering: "Cells with >500 genes..."
│   ├── preprocessing: "2000 HVGs, Harmony..."
│   ├── clustering: "Leiden at resolution 0.5..."
│   └── annotation_strategy: "Marker-based..."
│
└── Layer 3: 数据集特异信息（可选）
    ├── dataset "mouse_model":
    │   ├── description: "KPC mouse model"
    │   ├── methodology: {filtering: ">200 genes"}
    │   ├── cell_types: [...]
    │   └── markers: {...}
    │
    └── dataset "human_samples":
        ├── description: "Human PDAC patients"
        ├── methodology: {filtering: ">500 genes"}
        ├── cell_types: [...]
        └── markers: {...}
```

## 🔍 复杂度分类

### Simple（简单）
- **特征**：一套方法学，多个相似样本
- **示例**：3个PDAC患者，相同处理流程
- **卡片大小**：~2-3k tokens
- **节省比例**：85-90%

```json
{
  "complexity_level": "simple",
  "card_type": "single_dataset",
  "num_datasets": 1,
  "methodology": {
    "filtering": "Cells with >500 genes, <15% mito",
    "preprocessing": "2000 HVGs, Harmony integration",
    ...
  }
}
```

### Medium（中等）
- **特征**：2-3个数据集，方法学有变体
- **示例**：治疗组 vs 对照组，参数略有差异
- **卡片大小**：~4-6k tokens
- **节省比例**：70-80%

```json
{
  "complexity_level": "medium",
  "card_type": "multi_dataset",
  "num_datasets": 2,
  "datasets": {
    "treatment_group": {
      "methodology": {"filtering": "特殊参数"}
    },
    "control_group": {
      "methodology": {"filtering": "标准参数"}
    }
  }
}
```

### Complex（复杂）
- **特征**：4+个独立数据集，不同方法学
- **示例**：跨物种研究，多个组织类型
- **卡片大小**：~8-12k tokens
- **节省比例**：40-60%

```json
{
  "complexity_level": "complex",
  "card_type": "multi_dataset",
  "num_datasets": 5,
  "datasets": {
    "mouse_liver": {...},
    "mouse_kidney": {...},
    "human_liver": {...},
    ...
  }
}
```

## 💡 使用方式

### 1. 简单场景（自动处理）

```python
from sccard import auto_extract

# 系统自动检测为 simple，使用默认方法学
auto_extract(
    adata_path="sample1.h5ad",
    pdf_path="paper.pdf",
    output_dir="output",
    config_path="config.ini"
)

# 日志输出：
# 📇 Creating hierarchical article card...
# 📊 Card Statistics:
#   - Complexity: simple
#   - Type: single_dataset
#   - Estimated card size: 2,300 tokens
#   - Original text size: 18,500 tokens
#   - Savings ratio: 87.6%
# ✅ Card is recommended
```

### 2. 中等复杂度（多数据集）

```python
# 预生成卡片
from scCard.auto_extract.article_card import ArticleCardManager, ArticleCard

card_path = ArticleCardManager.pregenerate_card(
    pdf_path="multi_dataset_paper.pdf",
    config_path="config.ini"
)

# 查看卡片信息
card = ArticleCard.load(card_path)
print(f"Complexity: {card.complexity_level}")
print(f"Datasets: {list(card.datasets.keys())}")
# Output:
# Complexity: medium
# Datasets: ['default', 'treatment_group', 'control_group']

# 处理特定数据集的样本
auto_extract(
    adata_path="treatment_sample1.h5ad",
    pdf_path="multi_dataset_paper.pdf",
    output_dir="output_treatment",
    dataset_id="treatment_group"  # 新参数：指定使用哪个数据集
)
```

### 3. 复杂场景（评估是否使用卡片）

```python
from scCard.auto_extract.article_card import ArticleCardManager

# 预生成并评估
result = ArticleCardManager.pregenerate_card_with_assessment(
    pdf_path="complex_paper.pdf",
    config_path="config.ini"
)

print(f"Recommended: {result['recommended']}")
print(f"Savings: {result['savings_ratio']:.1%}")
print(f"Card size: {result['estimated_tokens']} tokens")

# 输出示例 1（推荐使用卡片）：
# Recommended: True
# Savings: 68.5%
# Card size: 5,800 tokens
# ✅ Use card system

# 输出示例 2（不推荐使用卡片）：
# Recommended: False
# Savings: 28.3%
# Card size: 13,200 tokens
# ⚠️ Consider using full text mode

if result['recommended']:
    # 使用卡片
    for sample in samples:
        auto_extract(..., pdf_path="complex_paper.pdf")
else:
    # 使用全文模式
    config['OPTIONS']['USE_ARTICLE_CARD'] = 'false'
    for sample in samples:
        auto_extract(..., pdf_path="complex_paper.pdf")
```

## 📖 实际案例

### 案例 1：简单 PDAC 研究

**场景**：3个患者样本，相同方法学

```
文献：PDAC tumor microenvironment analysis
样本：patient1.h5ad, patient2.h5ad, patient3.h5ad
方法学：统一的QC、归一化、聚类参数
```

**卡片结构**：
```json
{
  "complexity_level": "simple",
  "card_type": "single_dataset",
  "common": {
    "tissue_type": "Pancreas (PDAC)",
    "key_findings": "10 cell types identified, CD8 exhaustion..."
  },
  "methodology": {
    "filtering": ">500 genes, <15% mito",
    "clustering": "Leiden, resolution 0.5"
  }
}
```

**Token 使用**：
- Sample 1: 21,000 tokens (生成卡片)
- Sample 2: 2,500 tokens (使用卡片) ⭐ 节省 18,500
- Sample 3: 2,500 tokens (使用卡片) ⭐ 节省 18,500
- **总计节省：37,000 tokens (74%)**

### 案例 2：跨物种比较研究

**场景**：小鼠模型 + 人类样本，不同参数

```
文献：Cross-species pancreatic cancer analysis
数据集 1：mouse_model (5 mice, 8k cells)
  - QC: >200 genes, <20% mito
  - Normalization: SCTransform
  - Resolution: 0.3
  
数据集 2：human_samples (8 patients, 15k cells)
  - QC: >500 genes, <15% mito
  - Normalization: Standard
  - Resolution: 0.8
```

**卡片结构**：
```json
{
  "complexity_level": "medium",
  "card_type": "multi_dataset",
  "common": {
    "general_workflow": "QC → Normalization → Integration → Clustering",
    "key_findings": "Conserved T cell exhaustion, species-specific CAFs..."
  },
  "methodology": {
    "filtering": "Species-specific QC thresholds",
    "preprocessing": "SCTransform for mouse, standard for human"
  },
  "datasets": {
    "mouse_model": {
      "description": "KPC mouse model",
      "methodology": {
        "filtering": ">200 genes, <20% mito"
      }
    },
    "human_samples": {
      "description": "Human PDAC patients",
      "methodology": {
        "filtering": ">500 genes, <15% mito"
      }
    }
  }
}
```

**使用方式**：
```python
# 处理小鼠样本
auto_extract(
    adata_path="mouse1.h5ad",
    pdf_path="paper.pdf",
    dataset_id="mouse_model"  # 使用小鼠特异参数
)

# 处理人类样本
auto_extract(
    adata_path="patient1.h5ad",
    pdf_path="paper.pdf",
    dataset_id="human_samples"  # 使用人类特异参数
)
```

**Token 使用**：
- 卡片生成: 22,000 tokens (一次性)
- 每个样本: ~4,000 tokens (包含特定数据集信息)
- vs 全文: ~20,000 tokens/sample
- **节省：~80% per sample**

### 案例 3：极复杂多组织研究

**场景**：5种组织 × 2个物种 = 10个数据集

```
文献：Pan-cancer immune atlas across species
10个数据集，每个都有不同的方法学细节
```

**系统评估**：
```
📇 Analyzing article complexity...
- Detected 10 distinct datasets
- High methodology detail level
- Estimated card size: 14,500 tokens
- Original size: 19,000 tokens
- Savings ratio: 23.7%
⚠️ Card may not be effective
💡 Recommendation: Use full text mode or create separate cards per tissue
```

**建议处理方式**：

选项 A：使用全文模式
```python
config['OPTIONS']['USE_ARTICLE_CARD'] = 'false'
```

选项 B：为每个组织创建独立卡片
```python
# 为肝脏数据创建专用卡片
# 手动提取肝脏相关的方法学部分
```

## 🔧 配置选项

```ini
[OPTIONS]
# 启用分层卡片系统
USE_ARTICLE_CARD = true

# 卡片使用阈值（节省比例低于此值不推荐使用卡片）
CARD_MIN_SAVINGS_RATIO = 0.5

# 卡片最大大小（超过此值不生成卡片）
CARD_MAX_TOKEN_SIZE = 10000

# 复杂度处理策略
# - auto: 自动评估决定
# - always_card: 总是使用卡片
# - always_fulltext: 总是使用全文
COMPLEX_ARTICLE_STRATEGY = auto
```

## 📊 性能对比

| 复杂度 | 数据集数 | 卡片大小 | 节省比例 | 建议 |
|--------|---------|---------|---------|------|
| Simple | 1 | 2-3k | 85-90% | ✅ 强烈推荐 |
| Medium | 2-3 | 4-6k | 70-80% | ✅ 推荐 |
| Complex | 4-6 | 8-10k | 50-60% | ⚠️ 视情况 |
| Very Complex | 7+ | 12k+ | <40% | ❌ 不推荐 |

## 💡 最佳实践

### 1. 预生成卡片时检查复杂度

```python
card = ArticleCard.load(card_path)

if card.complexity_level == 'complex' and card.card_stats['savings_ratio'] < 0.5:
    print("⚠️ This article may be too complex for card system")
    print(f"Consider: {card.card_stats['num_datasets']} datasets")
    # 决定是否使用卡片
```

### 2. 指定数据集处理样本

```python
# 查看可用数据集
card = ArticleCard.load(card_path)
print("Available datasets:", list(card.datasets.keys()))

# 为每个数据集指定样本
dataset_samples = {
    "treatment_group": ["sample1.h5ad", "sample2.h5ad"],
    "control_group": ["sample3.h5ad", "sample4.h5ad"]
}

for dataset_id, samples in dataset_samples.items():
    for sample in samples:
        auto_extract(..., dataset_id=dataset_id)
```

### 3. 监控卡片效果

```python
# 查看卡片统计
card = ArticleCard.load(card_path)
print(f"Card complexity: {card.complexity_level}")
print(f"Estimated savings: {card.card_stats['savings_ratio']:.1%}")

# 比较实际 token 使用
# 查看 output/token_usage.json
```

## 🎓 总结

分层卡片系统让 scCard 能够智能处理各种复杂度的文献：

✅ **简单文献**：自动使用单层卡片，节省 85%+ tokens  
✅ **中等复杂**：使用分层结构，按需加载数据集信息，节省 70%+ tokens  
⚠️ **复杂文献**：自动评估，建议使用全文或手动简化  

**推荐流程**：
1. 预生成卡片，查看复杂度评估
2. 根据 savings_ratio 决定是否使用卡片
3. 对于多数据集，明确指定 dataset_id
4. 监控实际效果，必要时调整策略

这套系统既保证了简单场景的高效性，又为复杂场景提供了灵活性！

