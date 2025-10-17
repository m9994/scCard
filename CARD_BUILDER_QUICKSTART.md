# 文献卡片构建器 - 快速开始

## 🎯 用途

在运行完整分析之前，预先构建文献卡片库，可以：
- ✅ 节省 85-98% 的 tokens
- ⚡ 加速后续分析
- 💰 降低 API 成本
- 📚 统一管理文献

## 🚀 快速上手（3 步）

### 步骤 1：初始化配置

```bash
sccard init
```

按提示填写 API 配置信息。

### 步骤 2：构建单个卡片

```bash
sccard build_cards --pdf_paths /path/to/your_paper.pdf
```

输出示例：
```
[1/1] Processing: your_paper.pdf
─────────────────────────────────────
📊 Card Statistics:
   • Complexity: medium
   • Type: multi_dataset
   • Datasets: 3
   • Card size: 573 tokens
   • Original size: 19257 tokens
   • Token savings: 97.0%
   ✅ Card is recommended (saves ~573 tokens per run)
```

### 步骤 3：在分析中使用卡片

```bash
sccard auto_extract \
    --adata_path data.h5ad \
    --pdf_path /path/to/your_paper.pdf \
    --output_dir results
```

会自动使用已构建的卡片，日志中显示：
```
INFO:root:📇 Loading cached article card...
INFO:root:✅ Using article card mode (saves ~18,684 tokens)
```

## 📋 常用命令

### 批量构建多个卡片

```bash
sccard build_cards --pdf_paths \
    paper1.pdf \
    paper2.pdf \
    paper3.pdf
```

或使用通配符：
```bash
sccard build_cards --pdf_paths papers/*.pdf
```

### 查看卡片库

```bash
sccard list_cards
```

输出：
```
════════════════════════════════════════════════════════════
📚 Article Card Library
════════════════════════════════════════════════════════════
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
```

### 强制重建卡片

```bash
sccard build_cards --pdf_paths paper.pdf --force
```

### 删除卡片

通过 PDF 路径：
```bash
sccard remove_card --pdf_path paper.pdf
```

通过卡片 ID：
```bash
sccard remove_card --card_id 6675c27e99e2e8cd
```

## 📦 使用示例脚本

### 交互式批量构建

```bash
cd examples
bash build_cards_example.sh
```

选择构建模式：
```
选择构建模式：
  1) 批量构建所有文献（推荐）
  2) 逐个构建（可查看每个卡片详情）
  3) 强制重建所有卡片
  4) 仅列出现有卡片

请选择 (1-4): 
```

### 高级管理工具

分析卡片库统计：
```bash
python examples/manage_cards.py analyze
```

输出：
```
📊 文献卡片库分析
════════════════════════════════════════════════════════════
位置: .cache/article_cards
总卡片数: 15

📈 复杂度分布:
   simple    :   3 ( 20.0%)
   medium    :   8 ( 53.3%)
   complex   :   4 ( 26.7%)

💰 Token 节省统计:
   每次运行总节省: ~12,500 tokens
   平均每个卡片节省: ~833 tokens
   估计成本节省: ~$0.0250 per run
```

导出卡片库（用于备份或共享）：
```bash
python examples/manage_cards.py export --output cards_backup.tar.gz
```

导入卡片库：
```bash
python examples/manage_cards.py import --input cards_backup.tar.gz
```

清理损坏的卡片：
```bash
python examples/manage_cards.py clean --dry-run
```

## 💡 最佳实践

### 1. 预先构建常用文献

```bash
# 创建常用文献目录
mkdir -p common_papers

# 下载或复制常用文献到该目录
# ...

# 批量构建
sccard build_cards --pdf_paths common_papers/*.pdf
```

### 2. 团队共享卡片库

```bash
# 导出
python examples/manage_cards.py export --output team_cards.tar.gz

# 分享 team_cards.tar.gz 给团队成员

# 团队成员导入
python examples/manage_cards.py import --input team_cards.tar.gz
```

### 3. 定期分析和维护

```bash
# 查看统计
python examples/manage_cards.py analyze

# 清理无效卡片
python examples/manage_cards.py clean
```

### 4. 版本控制

```bash
# 卡片文件很小，可以纳入版本控制
git add .cache/article_cards/*.json
git commit -m "Add article cards for PDAC papers"
```

## 🎯 实际应用场景

### 场景 1：处理多个样本，使用同一篇文献

```bash
# 一次性构建卡片
sccard build_cards --pdf_paths reference_paper.pdf

# 处理多个样本，每次都会重用卡片
for sample in sample1 sample2 sample3; do
    sccard auto_extract \
        --adata_path ${sample}.h5ad \
        --pdf_path reference_paper.pdf \
        --output_dir results_${sample}
done

# 每个样本节省 ~19,000 tokens，总共节省 ~57,000 tokens
```

### 场景 2：批量分析多个数据集

```bash
# 预先构建所有文献的卡片
sccard build_cards --pdf_paths papers/*.pdf

# 批量分析
while IFS=',' read -r data_file pdf_file; do
    sccard auto_extract \
        --adata_path "$data_file" \
        --pdf_path "$pdf_file" \
        --output_dir "results_$(basename $data_file .h5ad)"
done < dataset_mapping.csv
```

### 场景 3：持续集成/自动化流程

```bash
#!/bin/bash
# pipeline.sh

# 1. 检查并构建缺失的卡片
for pdf in papers/*.pdf; do
    sccard build_cards --pdf_paths "$pdf" --quiet
done

# 2. 运行分析流程
for data in data/*.h5ad; do
    sccard auto_extract \
        --adata_path "$data" \
        --pdf_path "papers/$(basename $data .h5ad).pdf" \
        --output_dir "results/$(basename $data .h5ad)"
done
```

## 📊 性能和成本对比

| 场景 | 不使用卡片 | 使用卡片 | 节省 |
|------|-----------|---------|------|
| 单次分析 | ~20,000 tokens | ~1,000 tokens | 95% |
| 10个样本 | ~200,000 tokens ($0.40) | ~10,000 tokens ($0.02) | $0.38 |
| 100次分析 | ~2,000,000 tokens ($4.00) | ~100,000 tokens ($0.20) | $3.80 |

**构建卡片成本**: ~$0.04 per card

**投资回报**: 使用 2 次后即可回本！

## ❓ 常见问题

**Q: 卡片在哪里存储？**
A: 默认在 `.cache/article_cards/` 目录

**Q: 卡片会自动更新吗？**
A: 不会，需要使用 `--force` 手动重建

**Q: 如何确认卡片被使用？**
A: 运行 auto_extract 时，日志会显示 "Using article card mode"

**Q: 卡片可以跨项目使用吗？**
A: 可以，通过导出/导入功能或使用共享的缓存目录

**Q: 如何处理文献更新？**
A: 使用 `--force` 重建对应的卡片

## 📖 详细文档

- [ARTICLE_CARD_BUILDER.md](docs/ARTICLE_CARD_BUILDER.md) - 完整使用指南
- [HIERARCHICAL_CARD_SYSTEM.md](docs/HIERARCHICAL_CARD_SYSTEM.md) - 技术实现细节
- [TOKEN_ACCUMULATION_SOLUTION.md](docs/TOKEN_ACCUMULATION_SOLUTION.md) - Token 优化方案

## 🎉 开始使用

```bash
# 1. 初始化
sccard init

# 2. 构建你的第一个卡片
sccard build_cards --pdf_paths your_paper.pdf

# 3. 查看结果
sccard list_cards

# 4. 在分析中使用
sccard auto_extract \
    --adata_path your_data.h5ad \
    --pdf_path your_paper.pdf \
    --output_dir results
```

祝你使用愉快！ 🚀

