# Article Card Builder 使用指南

## 概述

Article Card Builder 是 scCard 的独立功能，用于预先构建文献卡片库，无需运行完整的数据分析流程。这对于以下场景特别有用：

- 🗂️ **预先构建卡片库**：为常用文献批量构建卡片
- 💰 **节省 token 成本**：后续分析直接使用卡片，无需重复提取
- ⚡ **加速分析流程**：跳过文献提取步骤，直接开始分析
- 📚 **管理文献库**：统一管理和查看所有文献卡片

## 功能特性

### 1. 构建文献卡片 (`build_cards`)

从 PDF 文献中提取关键信息并构建结构化卡片。

### 2. 查看卡片库 (`list_cards`)

列出缓存中所有的文献卡片及其详细信息。

### 3. 删除卡片 (`remove_card`)

从缓存中删除指定的文献卡片。

## 安装和配置

### 前置条件

1. 已安装 scCard
2. 已运行 `sccard init` 配置 API

```bash
# 初始化配置文件（如果还没有）
sccard init
```

## 使用方法

### 1. 构建单个文献卡片

```bash
sccard build_cards --pdf_paths /path/to/article.pdf
```

**参数说明：**
- `--pdf_paths, -p`：PDF 文件路径（必需）
- `--config_path, -f`：配置文件路径（默认：`config.ini`）
- `--output_dir, -o`：卡片保存目录（默认：`.cache/article_cards`）
- `--force`：强制重建已存在的卡片
- `--quiet, -q`：静默模式，减少输出

**输出示例：**
```
scCard
═══════════════════════════════════════════════════════════
📚 Article Card Builder
═══════════════════════════════════════════════════════════

INFO:root:Using deepseek-ai/DeepSeek-V3.1-Terminus for card creation
INFO:root:Output directory: .cache/article_cards
INFO:root:Found 1 PDF(s) to process

[1/1] Processing: PDAC_article.pdf
───────────────────────────────────────────────────────────
INFO:root:📄 Extracting text from PDF...
INFO:root:   Extracted 45321 characters
INFO:root:🔨 Creating article card...

📊 Card Statistics:
   • Complexity: medium
   • Type: multi_dataset
   • Datasets: 3
   • Card size: 573 tokens
   • Original size: 19257 tokens
   • Token savings: 97.0%
   ✅ Card is recommended (saves ~573 tokens per run)
   • Saved to: .cache/article_cards/article_card_6675c27e99e2e8cd.json

═══════════════════════════════════════════════════════════
📊 Summary
═══════════════════════════════════════════════════════════
   Total files: 1
   ✅ Successfully created: 1
   ⏭️  Skipped (already exists): 0

💾 Cards saved to: .cache/article_cards
```

### 2. 批量构建多个文献卡片

```bash
sccard build_cards --pdf_paths \
    /path/to/article1.pdf \
    /path/to/article2.pdf \
    /path/to/article3.pdf
```

或者使用通配符（在 bash 中）：

```bash
sccard build_cards --pdf_paths /path/to/articles/*.pdf
```

### 3. 强制重建已存在的卡片

```bash
sccard build_cards --pdf_paths /path/to/article.pdf --force
```

### 4. 静默模式（减少输出）

```bash
sccard build_cards --pdf_paths /path/to/article.pdf --quiet
```

### 5. 查看卡片库

列出所有已构建的文献卡片：

```bash
sccard list_cards
```

**输出示例：**
```
════════════════════════════════════════════════════════════════════════════════
📚 Article Card Library
════════════════════════════════════════════════════════════════════════════════
Location: .cache/article_cards
Total cards: 3

[1] article_card_6675c27e99e2e8cd.json
    • Title: Single-cell analysis of PDAC
    • Complexity: medium
    • Type: multi_dataset
    • Datasets: 3
    • Token savings: 97.0%
    • Tissue: Pancreas
    • Disease: Cancer

[2] article_card_abc123def456.json
    • Title: T cell exhaustion in TME
    • Complexity: simple
    • Type: single_dataset
    • Datasets: 1
    • Token savings: 95.2%
    • Tissue: Tumor
    • Disease: Cancer

[3] article_card_xyz789uvw.json
    • Title: Immune cell atlas
    • Complexity: complex
    • Type: multi_dataset
    • Datasets: 5
    • Token savings: 92.3%
    • Tissue: Multiple
    • Disease: N/A

════════════════════════════════════════════════════════════════════════════════
```

指定自定义缓存目录：

```bash
sccard list_cards --cache_dir /path/to/custom/cache
```

### 6. 删除文献卡片

通过卡片 ID 删除：

```bash
sccard remove_card --card_id 6675c27e99e2e8cd
```

通过 PDF 路径删除：

```bash
sccard remove_card --pdf_path /path/to/article.pdf
```

指定自定义缓存目录：

```bash
sccard remove_card --card_id 6675c27e99e2e8cd --cache_dir /path/to/custom/cache
```

## 高级用法

### 批处理脚本示例

创建一个脚本来批量处理多个文献：

```bash
#!/bin/bash
# build_cards_batch.sh

PDF_DIR="/path/to/pdf/directory"
CARD_DIR=".cache/article_cards"

echo "开始批量构建文献卡片..."

sccard build_cards \
    --pdf_paths ${PDF_DIR}/*.pdf \
    --output_dir ${CARD_DIR} \
    --config_path config.ini

echo "完成！查看结果："
sccard list_cards --cache_dir ${CARD_DIR}
```

### Python API 示例

也可以在 Python 中直接调用：

```python
from scCard.auto_extract.build_article_cards import (
    build_article_cards,
    list_article_cards,
    remove_article_card
)

# 构建单个卡片
build_article_cards(
    pdf_paths="/path/to/article.pdf",
    config_path="config.ini",
    output_dir=".cache/article_cards",
    force_rebuild=False,
    verbose=True
)

# 批量构建
pdf_list = [
    "/path/to/article1.pdf",
    "/path/to/article2.pdf",
    "/path/to/article3.pdf"
]
build_article_cards(
    pdf_paths=pdf_list,
    config_path="config.ini"
)

# 列出所有卡片
list_article_cards(cache_dir=".cache/article_cards")

# 删除卡片
remove_article_card(
    pdf_path="/path/to/article.pdf",
    cache_dir=".cache/article_cards"
)
```

## 与 auto_extract 的集成

构建好卡片后，运行 `auto_extract` 时会自动使用缓存的卡片：

```bash
# 1. 先构建卡片
sccard build_cards --pdf_paths /path/to/article.pdf

# 2. 运行分析（会自动使用卡片）
sccard auto_extract \
    --adata_path data.h5ad \
    --pdf_path /path/to/article.pdf \
    --output_dir results
```

在日志中会看到：

```
INFO:root:📇 Loading cached article card...
INFO:root:✅ Using article card mode (saves ~18,684 tokens)
```

## 卡片存储格式

卡片以 JSON 格式存储，文件名基于 PDF 路径的 MD5 哈希：

```
.cache/article_cards/
├── article_card_6675c27e99e2e8cd.json
├── article_card_abc123def456.json
└── article_card_xyz789uvw.json
```

**卡片内容结构：**

```json
{
  "card_id": "6675c27e99e2e8cd",
  "complexity_level": "medium",
  "card_type": "multi_dataset",
  "metadata": {
    "title": "Article Title",
    "author": "First Author et al.",
    "journal": "Nature",
    "doi": "10.1038/..."
  },
  "common": {
    "general_workflow": "...",
    "tissue_type": "Pancreas",
    "disease_context": "Cancer",
    "key_findings": "..."
  },
  "methodology": {
    "filtering": "...",
    "preprocessing": "...",
    "clustering": "...",
    "annotation_strategy": "..."
  },
  "datasets": {
    "default": {
      "description": "...",
      "cell_types": [...],
      "markers": {...}
    }
  },
  "card_stats": {
    "estimated_tokens": 573,
    "original_tokens": 19257,
    "savings_ratio": 0.970,
    "num_datasets": 3,
    "recommended": true
  }
}
```

## 最佳实践

### 1. 定期构建常用文献卡片

为常用的参考文献预先构建卡片：

```bash
# 创建一个 common_papers 目录
mkdir -p common_papers
cd common_papers

# 下载常用文献
wget ...

# 批量构建卡片
sccard build_cards --pdf_paths *.pdf
```

### 2. 版本控制卡片库

可以将卡片库纳入版本控制（文件很小）：

```bash
git add .cache/article_cards/*.json
git commit -m "Add article cards for common references"
```

### 3. 团队共享卡片库

团队成员可以共享同一个卡片库：

```bash
# 导出卡片库
tar -czf article_cards.tar.gz .cache/article_cards/

# 在其他机器上导入
tar -xzf article_cards.tar.gz
```

### 4. 定期更新

如果文献有更新（如补充材料），使用 `--force` 重建：

```bash
sccard build_cards --pdf_paths /path/to/article.pdf --force
```

## 性能和成本

### Token 节省

根据文献复杂度，卡片可以节省 **85-98%** 的 tokens：

| 文献类型 | 原始大小 | 卡片大小 | 节省比例 | 每次运行节省 |
|---------|----------|----------|----------|-------------|
| 简单文献 | ~5,000 tokens | ~250 tokens | 95% | ~$0.01 |
| 中等文献 | ~15,000 tokens | ~500 tokens | 97% | ~$0.03 |
| 复杂文献 | ~30,000 tokens | ~1,500 tokens | 95% | ~$0.06 |

### 构建时间

- 单个卡片：约 10-30 秒
- 批量构建（10篇）：约 2-5 分钟

### 存储空间

- 每个卡片：约 5-20 KB
- 100 个卡片：约 1-2 MB

## 故障排除

### 问题 1：卡片创建失败

```
ERROR: Failed to create article card
```

**解决方案：**
1. 检查 PDF 文件是否可读
2. 确认 API 配置正确
3. 查看详细日志（不使用 `--quiet`）

### 问题 2：卡片未被使用

```
WARNING: No cached card found, will create new card after extraction
```

**原因：**
- PDF 路径不匹配（卡片 ID 基于路径生成）

**解决方案：**
```bash
# 确保使用相同的路径
sccard build_cards --pdf_paths /absolute/path/to/article.pdf
sccard auto_extract --pdf_path /absolute/path/to/article.pdf ...
```

### 问题 3：卡片质量不佳

```
WARNING: Card may not be effective (complex article)
```

**解决方案：**
- 对于极其复杂的文献，可能仍需使用完整文本模式
- 检查卡片内容是否完整（使用 `list_cards`）
- 必要时使用 `--force` 重建

## 常见问题

**Q: 卡片会自动更新吗？**
A: 不会。需要手动使用 `--force` 重建。

**Q: 可以编辑卡片吗？**
A: 可以直接编辑 JSON 文件，但建议使用 `--force` 重建。

**Q: 卡片能跨机器使用吗？**
A: 可以，但需要注意 PDF 路径必须一致，或者使用相对路径。

**Q: 多个项目能共享卡片库吗？**
A: 可以通过 `--output_dir` 指定共享的卡片目录。

**Q: 卡片占用多少 API 调用？**
A: 每个卡片约 1-2 次 API 调用（约 $0.04-0.08）。

## 相关文档

- [HIERARCHICAL_CARD_SYSTEM.md](HIERARCHICAL_CARD_SYSTEM.md) - 卡片系统技术细节
- [TOKEN_ACCUMULATION_SOLUTION.md](TOKEN_ACCUMULATION_SOLUTION.md) - Token 优化方案
- [BEHAVIORAL_PLAYBOOK_GUIDE.md](BEHAVIORAL_PLAYBOOK_GUIDE.md) - 行为手册系统

## 示例脚本

### 示例 1：构建特定主题的卡片库

```bash
#!/bin/bash
# build_pdac_cards.sh

# PDAC 相关文献
PDAC_PAPERS=(
    "papers/pdac_1.pdf"
    "papers/pdac_2.pdf"
    "papers/pdac_3.pdf"
)

echo "构建 PDAC 文献卡片库..."
sccard build_cards --pdf_paths "${PDAC_PAPERS[@]}"

echo "完成！总共 ${#PDAC_PAPERS[@]} 个卡片"
sccard list_cards
```

### 示例 2：清理和重建所有卡片

```bash
#!/bin/bash
# rebuild_all_cards.sh

CARD_DIR=".cache/article_cards"
PDF_DIR="papers"

echo "备份现有卡片..."
tar -czf cards_backup_$(date +%Y%m%d).tar.gz ${CARD_DIR}

echo "清空卡片目录..."
rm -rf ${CARD_DIR}/*

echo "重建所有卡片..."
sccard build_cards --pdf_paths ${PDF_DIR}/*.pdf

echo "完成！"
sccard list_cards
```

## 总结

Article Card Builder 提供了一个高效的方式来管理和重用文献信息，大幅降低 API 成本和分析时间。建议在开始大规模分析前，先为常用文献构建卡片库。

