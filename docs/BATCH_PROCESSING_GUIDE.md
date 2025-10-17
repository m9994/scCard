# 批量处理多样本指南

## 📖 场景说明

在单细胞研究中，一篇文献通常包含多个样本（例如不同的患者、时间点或实验条件）。scCard 的 Article Card 系统针对这种场景进行了优化，确保**文献信息只提取一次**，大幅节省 token 和成本。

## 🎯 典型工作流程

### 方式一：自动缓存（推荐）

系统会自动处理缓存，第一个样本提取文献并生成卡片，后续样本自动使用缓存。

```python
from sccard import auto_extract

# 处理第一个样本 - 会提取文献并生成卡片
auto_extract(
    adata_path="sample1.h5ad",
    pdf_path="paper.pdf",  # 文献路径
    marker_genes_excel_path=None,
    output_dir="output_sample1",
    config_path="config.ini"
)

# 处理第二个样本 - 自动使用缓存的卡片
auto_extract(
    adata_path="sample2.h5ad",
    pdf_path="paper.pdf",  # 相同的文献路径
    marker_genes_excel_path=None,
    output_dir="output_sample2",
    config_path="config.ini"
)

# 处理第三个样本 - 自动使用缓存的卡片
auto_extract(
    adata_path="sample3.h5ad",
    pdf_path="paper.pdf",  # 相同的文献路径
    marker_genes_excel_path=None,
    output_dir="output_sample3",
    config_path="config.ini"
)
```

**日志输出示例：**

```
# Sample 1
INFO: Extracting information from literature
INFO: 📇 Creating article card from extracted literature...
INFO: ✅ Article card created and saved: .cache/article_cards/article_card_abc123.json
INFO: 💰 Estimated token savings for future runs: ~17500 tokens per run

# Sample 2
INFO: ✅ Using cached article card (saves ~18k tokens!)
INFO: 📇 Using cached article card (estimated token savings: ~17500 tokens)

# Sample 3
INFO: ✅ Using cached article card (saves ~18k tokens!)
INFO: 📇 Using cached article card (estimated token savings: ~17500 tokens)
```

### 方式二：预生成卡片（最优）

在处理任何样本之前，先预生成文献卡片。这种方式最明确，适合大规模批量处理。

```python
from scCard.auto_extract.article_card import ArticleCardManager
from sccard import auto_extract

# 步骤 1: 预生成文献卡片（只需一次）
card_path = ArticleCardManager.pregenerate_card(
    pdf_path="paper.pdf",
    config_path="config.ini"
)
print(f"✅ 文献卡片已生成: {card_path}")

# 步骤 2: 批量处理所有样本（都会使用缓存的卡片）
samples = ["sample1.h5ad", "sample2.h5ad", "sample3.h5ad", "sample4.h5ad"]

for sample in samples:
    output_dir = f"output_{sample.replace('.h5ad', '')}"
    
    auto_extract(
        adata_path=sample,
        pdf_path="paper.pdf",  # 相同的文献
        marker_genes_excel_path=None,
        output_dir=output_dir,
        config_path="config.ini"
    )
    
    print(f"✅ {sample} 处理完成")
```

## 📊 Token 节省对比

### 场景：处理同一文献的 5 个样本

| 方式 | Token 使用 | 成本 (deepseek) | 说明 |
|------|-----------|----------------|------|
| **不使用卡片** | 553,675 tokens | $1.11 | 每个样本都发送完整文献 |
| **自动缓存** | 74,089 tokens | $0.15 | Sample 1 生成卡片，Sample 2-5 使用缓存 |
| **预生成卡片** | 73,500 tokens | $0.15 | 先生成卡片，所有样本都使用缓存 |

**节省：$0.96 (86.5%)**

### 场景：处理 3 篇文献，每篇 4 个样本（共 12 个样本）

| 方式 | Token 使用 | 成本 | 节省 |
|------|-----------|------|------|
| 不使用卡片 | 1,328,820 | $2.66 | - |
| 使用卡片系统 | 222,180 | $0.44 | **$2.22 (83%)** |

## 🔄 整合流程

处理完多个样本后，通常需要整合：

```python
from scCard.integration import integrate_processed_datasets

# 整合所有处理后的样本
file_list = [
    "output_sample1/sample1_processed.h5ad",
    "output_sample2/sample2_processed.h5ad",
    "output_sample3/sample3_processed.h5ad",
]

integrate_processed_datasets(
    file_list=file_list,
    method='scCard',
    output_path="integrated_data.h5ad",
    config_path="config.ini"
)
```

## 📝 完整批量处理脚本

```python
#!/usr/bin/env python3
"""
批量处理多个样本的示例脚本
"""
import os
from scCard.auto_extract.article_card import ArticleCardManager
from sccard import auto_extract
from scCard.integration import integrate_processed_datasets

# ==================== 配置 ====================
PDF_PATH = "paper.pdf"
CONFIG_PATH = "config.ini"
MARKER_GENES_PATH = None  # 或者指定 Excel 文件

SAMPLES = [
    {"adata": "data/sample1.h5ad", "name": "patient1"},
    {"adata": "data/sample2.h5ad", "name": "patient2"},
    {"adata": "data/sample3.h5ad", "name": "patient3"},
    {"adata": "data/sample4.h5ad", "name": "control1"},
]

# ==================== 步骤 1: 预生成文献卡片 ====================
print("=" * 60)
print("步骤 1: 预生成文献卡片")
print("=" * 60)

card_path = ArticleCardManager.pregenerate_card(
    pdf_path=PDF_PATH,
    config_path=CONFIG_PATH
)
print(f"✅ 卡片生成完成: {card_path}\n")

# ==================== 步骤 2: 批量处理所有样本 ====================
print("=" * 60)
print("步骤 2: 批量处理样本")
print("=" * 60)

processed_files = []

for i, sample in enumerate(SAMPLES, 1):
    print(f"\n[{i}/{len(SAMPLES)}] 处理 {sample['name']}...")
    
    output_dir = f"output_{sample['name']}"
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        auto_extract(
            adata_path=sample['adata'],
            pdf_path=PDF_PATH,
            marker_genes_excel_path=MARKER_GENES_PATH,
            output_dir=output_dir,
            config_path=CONFIG_PATH,
            output_name=f"{sample['name']}_processed.h5ad"
        )
        
        processed_file = os.path.join(output_dir, f"{sample['name']}_processed.h5ad")
        processed_files.append(processed_file)
        print(f"✅ {sample['name']} 处理完成\n")
        
    except Exception as e:
        print(f"❌ {sample['name']} 处理失败: {e}\n")
        continue

# ==================== 步骤 3: 整合所有样本 ====================
if len(processed_files) > 1:
    print("=" * 60)
    print("步骤 3: 整合所有样本")
    print("=" * 60)
    
    try:
        integrate_processed_datasets(
            file_list=processed_files,
            method='scCard',
            output_path="integrated_all_samples.h5ad",
            config_path=CONFIG_PATH
        )
        print("✅ 整合完成: integrated_all_samples.h5ad\n")
        
    except Exception as e:
        print(f"❌ 整合失败: {e}\n")
else:
    print("⚠️ 处理成功的样本少于 2 个，跳过整合步骤\n")

# ==================== 步骤 4: 查看 Token 使用统计 ====================
print("=" * 60)
print("Token 使用统计")
print("=" * 60)

total_cost = 0.0
for sample in SAMPLES:
    token_file = f"output_{sample['name']}/token_usage.json"
    if os.path.exists(token_file):
        import json
        with open(token_file, 'r') as f:
            usage = json.load(f)
            print(f"{sample['name']:15s}: {usage['total_tokens']:8,d} tokens  ${usage['estimated_cost']:.4f}")
            total_cost += usage['estimated_cost']

print(f"{'TOTAL':15s}: {'':8s}           ${total_cost:.4f}")
print("\n✅ 所有任务完成!")
```

## 🎯 最佳实践

### 1. 使用相同的 PDF 路径

确保所有样本使用**完全相同**的 PDF 文件路径：

```python
# ✅ 正确 - 使用绝对路径
PDF_PATH = "/path/to/paper.pdf"

for sample in samples:
    auto_extract(..., pdf_path=PDF_PATH)

# ❌ 错误 - 使用不同的路径
auto_extract(..., pdf_path="./paper.pdf")      # 相对路径
auto_extract(..., pdf_path="../paper.pdf")     # 不同的相对路径
auto_extract(..., pdf_path="/path/to/paper.pdf")  # 路径不一致
```

### 2. 检查缓存状态

处理前检查是否已有缓存：

```python
from scCard.auto_extract.article_card import ArticleCardManager

manager = ArticleCardManager()

# 列出所有缓存的卡片
cached_cards = manager.list_cached_cards()
for card in cached_cards:
    print(f"- {card['title']} ({card['card_id']})")

# 检查特定文献是否有缓存
from scCard.auto_extract.article_card import ArticleCard
card = ArticleCard.check_cache("paper.pdf")
if card:
    print("✅ 已有缓存")
else:
    print("📝 需要生成新卡片")
```

### 3. 清理不需要的缓存

如果文献有更新或修正：

```python
from scCard.auto_extract.article_card import ArticleCardManager

manager = ArticleCardManager()

# 清理特定文献的缓存
manager.clear_cache(pdf_path="paper.pdf")

# 或清理所有缓存
manager.clear_cache()
```

### 4. 使用命令行参数

对于命令行工具，可以添加预生成卡片的选项：

```bash
# 预生成卡片
python -m scCard.auto_extract.article_card --pregenerate \
    --pdf paper.pdf \
    --config config.ini

# 批量处理样本
for sample in sample1.h5ad sample2.h5ad sample3.h5ad; do
    sccard extract \
        --adata $sample \
        --pdf paper.pdf \
        --output output_${sample%.h5ad}
done
```

## 🔍 监控和调试

### 查看卡片内容

```python
from scCard.auto_extract.article_card import ArticleCard

card = ArticleCard.load('.cache/article_cards/article_card_abc123.json')

print("=== 元数据 ===")
print(card.metadata)

print("\n=== 方法学 ===")
print(card.methodology)

print("\n=== 细胞类型 ===")
print(card.cell_types)

print("\n=== 不同阶段的上下文 ===")
print("Filtering:", card.estimate_token_count('filtering'), "tokens")
print("Clustering:", card.estimate_token_count('clustering'), "tokens")
print("Annotation:", card.estimate_token_count('annotation'), "tokens")
```

### Token 使用对比

```python
import json
import glob

# 收集所有样本的 token 使用
token_files = glob.glob("output_*/token_usage.json")

total_tokens = 0
for token_file in token_files:
    with open(token_file) as f:
        usage = json.load(f)
        sample_name = token_file.split('/')[0]
        print(f"{sample_name}: {usage['total_tokens']} tokens (${usage['estimated_cost']:.4f})")
        total_tokens += usage['total_tokens']

print(f"\nTotal: {total_tokens:,} tokens")
print(f"Average per sample: {total_tokens // len(token_files):,} tokens")

# 估算不使用卡片的成本
estimated_without_cache = total_tokens + (len(token_files) - 1) * 17500
print(f"\nEstimated without cache: {estimated_without_cache:,} tokens")
print(f"Savings: {estimated_without_cache - total_tokens:,} tokens ({(estimated_without_cache - total_tokens) / estimated_without_cache * 100:.1f}%)")
```

## ⚙️ Snakemake 工作流示例

对于更复杂的批量处理，可以使用 Snakemake：

```python
# Snakefile
SAMPLES = ["sample1", "sample2", "sample3", "sample4"]
PDF = "paper.pdf"

rule all:
    input:
        "integrated_all_samples.h5ad"

rule pregenerate_card:
    input:
        pdf=PDF
    output:
        card=".cache/article_cards/article_card_{hash}.json"
    run:
        from scCard.auto_extract.article_card import ArticleCardManager
        ArticleCardManager.pregenerate_card(
            pdf_path=input.pdf,
            config_path="config.ini"
        )

rule process_sample:
    input:
        adata="data/{sample}.h5ad",
        pdf=PDF,
        card=".cache/article_cards/article_card_{hash}.json"
    output:
        processed="output_{sample}/{sample}_processed.h5ad"
    run:
        from sccard import auto_extract
        auto_extract(
            adata_path=input.adata,
            pdf_path=input.pdf,
            output_dir=f"output_{wildcards.sample}",
            config_path="config.ini"
        )

rule integrate:
    input:
        expand("output_{sample}/{sample}_processed.h5ad", sample=SAMPLES)
    output:
        "integrated_all_samples.h5ad"
    run:
        from scCard.integration import integrate_processed_datasets
        integrate_processed_datasets(
            file_list=list(input),
            method='scCard',
            output_path=output[0],
            config_path="config.ini"
        )
```

## 💡 总结

Article Card 系统完美支持多样本批量处理：

✅ **自动缓存**：第一个样本生成卡片，后续样本自动使用  
✅ **预生成选项**：可以提前生成卡片，更加明确和可控  
✅ **显著节省**：多样本处理可节省 80-90% 的 token  
✅ **透明日志**：清晰显示缓存使用情况  
✅ **灵活管理**：支持查看、清理缓存  

建议：
- 小规模处理（<5 个样本）：使用自动缓存即可
- 大规模处理（≥5 个样本）：使用预生成卡片
- 生产环境：结合 Snakemake 等工作流工具

