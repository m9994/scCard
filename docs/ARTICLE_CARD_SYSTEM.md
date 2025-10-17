# Article Card System 文献角色卡片系统

## 📋 概述

Article Card System 是一个智能缓存系统，通过将文献信息提取并存储为结构化的"卡片"，避免在每次 API 调用时重复发送完整的文献文本，从而显著减少 token 使用和成本。

**特别适合场景：**
- 🔄 同一文献的多个样本（患者、时间点、条件）
- 📊 参数优化和调试
- 🔁 重复运行和迭代分析

> 💡 **多样本处理**：如果您需要处理同一文献的多个样本，请参考 [批量处理多样本指南](BATCH_PROCESSING_GUIDE.md)

## 🎯 核心优势

### Token 节省
- **首次运行**：正常提取文献，额外生成卡片（增加约 1,500 tokens）
- **后续运行**：使用缓存的卡片，节省约 **85% 的文献文本 tokens**
  - 完整文献：~20,000 tokens
  - 卡片上下文：~2,500 tokens
  - **节省：~17,500 tokens/run**

### 成本节省
对于 deepseek-chat ($0.002/1k tokens)：
- 单次运行节省：~$0.035
- 批量处理 100 个样本：节省 ~$3.50
- 迭代优化参数（10 次迭代）：节省 ~$0.35

### 速度提升
- 减少传输的数据量
- 更快的 API 响应时间
- 特别适合参数优化和批量处理场景

## 🔧 使用方法

### 1. 启用 Article Card

在 `config.ini` 中设置：

```ini
[OPTIONS]
USE_ARTICLE_CARD = true
```

### 2. 首次运行

```python
from sccard import auto_extract

auto_extract(
    adata_path="data.h5ad",
    pdf_path="paper.pdf",
    marker_genes_excel_path=None,
    output_dir="output",
    config_path="config.ini"
)
```

**日志输出示例：**
```
INFO: Extracting information from literature
INFO: 📇 Creating article card from extracted literature...
INFO: ✅ Article card created and saved: .cache/article_cards/article_card_abc123def456.json
INFO: 💰 Estimated token savings for future runs: ~17500 tokens per run
```

### 3. 后续运行（使用缓存）

使用相同的 PDF 文件再次运行：

```python
auto_extract(
    adata_path="data.h5ad",
    pdf_path="paper.pdf",  # 相同的 PDF
    marker_genes_excel_path=None,
    output_dir="output2",
    config_path="config.ini"
)
```

**日志输出示例：**
```
INFO: ✅ Using cached article card (saves ~18k tokens!)
INFO: 📇 Using cached article card (estimated token savings: ~17500 tokens)
```

## 📦 卡片结构

Article Card 包含以下结构化信息：

```json
{
  "card_id": "abc123def456",
  "metadata": {
    "title": "Article Title",
    "author": "First Author et al.",
    "journal": "Nature"
  },
  "methodology": {
    "filtering": "Cells filtered with >500 genes, <15% mito...",
    "preprocessing": "Normalized, 2000 HVGs, Harmony integration...",
    "clustering": "Leiden algorithm, multiple resolutions...",
    "annotation_strategy": "Marker-based annotation using CellMarker..."
  },
  "cell_types": {
    "main_types": ["T cell", "B cell", "NK cell", ...],
    "markers": {...}
  },
  "key_findings": "Summary of main biological findings..."
}
```

## 🎨 场景化上下文

系统会根据不同的处理阶段提供针对性的上下文：

### Filtering 阶段
- 元数据
- 过滤方法学
- 相关技术参数（min_genes, max_mito 等）

### Preprocessing 阶段
- 预处理方法学
- 归一化、HVG 选择、批次矫正
- PCA 参数

### Clustering 阶段
- 聚类方法学
- 期望的细胞类型
- 分辨率参数

### Annotation 阶段
- 注释策略
- 已知细胞类型
- 作者定义的标记基因
- 关键发现

## 🗂️ 缓存管理

### 缓存位置
默认：`.cache/article_cards/`

### 缓存文件
- 格式：`article_card_{md5_hash}.json`
- 命名基于 PDF 文件路径的 MD5 哈希

### 清理缓存
手动删除缓存文件：
```bash
rm -rf .cache/article_cards/
```

### 强制重新生成
如果需要重新生成卡片（例如文献解析有误）：
```python
# 方法 1：删除对应的卡片文件
import os
os.remove('.cache/article_cards/article_card_abc123def456.json')

# 方法 2：临时禁用卡片系统
# 在 config.ini 中设置：USE_ARTICLE_CARD = false
```

## 📊 性能对比

### 不使用 Article Card
```
步骤1 - 提取文献:     21,089 tokens
步骤2 - 过滤参数:     21,858 tokens  (+769)
步骤3 - 预处理:       22,354 tokens  (+496)
步骤4 - 聚类:         22,942 tokens  (+588)
步骤7 - 注释:         22,492 tokens
总计 prompt tokens:   110,735 tokens
```

### 使用 Article Card (首次)
```
步骤1 - 提取文献:     21,089 tokens
步骤1b - 生成卡片:    21,500 tokens  (+411)
步骤2 - 过滤参数:      2,500 tokens  (使用卡片)
步骤3 - 预处理:        2,600 tokens  (使用卡片)
步骤4 - 聚类:          2,700 tokens  (使用卡片)
步骤7 - 注释:          3,200 tokens  (使用卡片)
总计 prompt tokens:    53,589 tokens  (节省 51%)
```

### 使用 Article Card (缓存)
```
步骤1 - 加载卡片:        500 tokens  (几乎零成本)
步骤2 - 过滤参数:      2,500 tokens  (使用卡片)
步骤3 - 预处理:        2,600 tokens  (使用卡片)
步骤4 - 聚类:          2,700 tokens  (使用卡片)
步骤7 - 注释:          3,200 tokens  (使用卡片)
总计 prompt tokens:    11,500 tokens  (节省 90%)
```

## ⚠️ 注意事项

### 1. 信息完整性
卡片系统会提取和总结关键信息。如果文献中的方法学描述过于简略或模糊，可能影响提取质量。

### 2. 更新文献
如果文献内容有更新或补充信息，需要删除旧卡片重新生成。

### 3. 磁盘空间
每个卡片文件约 5-10 KB，处理 100 篇文献约占用 0.5-1 MB。

### 4. 兼容性
卡片系统与所有现有功能兼容，可以随时启用/禁用。

## 🔬 高级用法

### 自定义卡片内容

```python
from scCard.auto_extract.article_card import ArticleCard

# 手动创建或修改卡片
card = ArticleCard(pdf_path="paper.pdf")
card.update_metadata(title="Custom Title", author="Author et al.")
card.update_methodology('filtering', "Custom filtering description")
card.save('.cache/article_cards/')
```

### 批量处理优化

```python
# 批量预生成卡片
from scCard.auto_extract.article_card import ArticleCardManager

manager = ArticleCardManager()

pdf_files = ["paper1.pdf", "paper2.pdf", "paper3.pdf"]
for pdf in pdf_files:
    # 首次运行会生成卡片
    auto_extract(adata_path=f"{pdf}_data.h5ad", pdf_path=pdf, ...)
    
# 后续运行将自动使用缓存的卡片
```

### 卡片信息查看

```python
from scCard.auto_extract.article_card import ArticleCard

card = ArticleCard.load('.cache/article_cards/article_card_abc123.json')

# 查看卡片内容
print(card.metadata)
print(card.methodology)
print(card.cell_types)

# 查看不同阶段的上下文
print(card.get_context_for_stage('filtering'))
print(card.get_context_for_stage('clustering'))

# 估算 token 数量
print(f"Filtering context: {card.estimate_token_count('filtering')} tokens")
print(f"Full context: {card.estimate_token_count('full')} tokens")
```

## 🤝 最佳实践

1. **始终启用**：建议在 config.ini 中设置 `USE_ARTICLE_CARD = true`
2. **定期清理**：对于不再使用的文献，定期清理缓存目录
3. **版本控制**：如果共享代码，可以包含 `.cache/article_cards/` 让团队成员共享卡片
4. **参数优化**：在优化参数时，卡片系统特别有用，可节省大量成本
5. **结合其他优化**：与 `CLEAN_INTERMEDIATE_MESSAGES` 一起使用，最大化 token 节省

## 📈 监控和统计

查看 token 使用统计：

```bash
# 查看 token 使用日志
cat output/token_usage.json
```

示例输出：
```json
{
  "total_prompt_tokens": 11500,
  "total_completion_tokens": 3500,
  "total_tokens": 15000,
  "estimated_cost": 0.03,
  "api_calls": 8,
  "token_savings_vs_no_cache": 99235
}
```

## 🐛 故障排除

### 问题：卡片生成失败
**解决方案**：
1. 检查文献 PDF 是否完整可读
2. 查看日志中的错误信息
3. 临时禁用卡片系统：`USE_ARTICLE_CARD = false`

### 问题：卡片信息不准确
**解决方案**：
1. 删除对应的卡片文件
2. 重新运行让系统生成新卡片
3. 如果持续不准确，考虑手动编辑卡片 JSON 文件

### 问题：缓存没有被使用
**解决方案**：
1. 确认 PDF 文件路径完全一致
2. 检查 `.cache/article_cards/` 目录是否存在
3. 查看日志确认卡片系统是否启用

## 🎓 总结

Article Card System 是 scCard 的重要优化功能，通过智能缓存和场景化上下文，大幅降低了 token 使用和成本。特别适合：

- 🔄 重复处理同一文献
- 📊 批量处理多个数据集
- ⚙️ 参数优化和调试
- 💰 成本敏感的应用场景

建议所有用户启用此功能以获得最佳性能和成本效益！

