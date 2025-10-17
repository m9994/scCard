# scCard 命令手册

完整的 scCard 命令行工具使用指南。

## 目录

- [全局选项](#全局选项)
- [核心命令](#核心命令)
  - [init - 初始化配置](#init---初始化配置)
  - [auto_extract - 自动注释](#auto_extract---自动注释)
  - [integrate - 数据整合](#integrate---数据整合)
  - [benchmark - 评估注释](#benchmark---评估注释)
- [文献卡片管理](#文献卡片管理)
  - [build_cards - 构建卡片](#build_cards---构建卡片)
  - [list_cards - 列出卡片](#list_cards---列出卡片)
  - [remove_card - 删除卡片](#remove_card---删除卡片)
- [外部注释方法](#外部注释方法)
  - [add_singler_annotation](#add_singler_annotation)
  - [add_sctype_annotation](#add_sctype_annotation)
  - [add_celltypist_annotation](#add_celltypist_annotation)
- [高级功能](#高级功能)
  - [get_metadata - 提取元数据](#get_metadata---提取元数据)
  - [extract_celltype_embedding - 提取嵌入](#extract_celltype_embedding---提取嵌入)

---

## 全局选项

```bash
scCard --version          # 显示版本信息
scCard -h, --help         # 显示帮助信息
scCard <command> -h       # 显示特定命令的帮助信息
```

---

## 核心命令

### init - 初始化配置

创建配置文件，设置 API 密钥和其他参数。

**语法**：
```bash
scCard init [选项]
```

**选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--config_path` | `-f` | string | `config.ini` | 配置文件保存路径 |
| `--overwrite` | `-o` | flag | False | 覆盖已存在的配置文件 |

**示例**：

```bash
# 创建默认配置文件
scCard init

# 创建自定义路径的配置文件
scCard init -f my_config.ini

# 覆盖已存在的配置
scCard init --overwrite
```

**生成的配置文件**：
```ini
[API]
API_KEY = your_api_key_here
API_BASE_URL = https://api.deepseek.com/v1
TYPE = openai
MODEL = deepseek-chat
TOOL_MODEL = deepseek-chat
CONVERT_EMBEDDING = false

[CARD_SYSTEM]
USE_ARTICLE_CARD = true
USE_SMART_CARD_MATCHING = true
CARD_CACHE_DIR = .cache/article_cards

[BEHAVIOR_SYSTEM]
BEHAVIORS_FILE = src/scCard/utils/behaviors_scRNAseq.yaml
```

---

### auto_extract - 自动注释

从文献中自动提取细胞类型信息并注释单细胞数据。

**语法**：
```bash
scCard auto_extract [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--adata_path` | `-i` | string | 输入的 AnnData 文件路径（.h5ad 格式） |
| `--pdf_path` | `-p` | string | 文献 PDF 或 TXT 文件路径 |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--config_path` | `-f` | string | `config.ini` | 系统配置文件路径 |
| `--output_dir` | `-d` | string | `Processed` | 输出目录 |
| `--output_name` | `-o` | string | `processed.h5ad` | 输出文件名 |
| `--output_config_pkl` | `-c` | string | `config.pkl` | 配置和嵌入信息输出文件 |
| `--output_log` | `-l` | string | `auto_extract.log` | 日志文件名 |
| `--marker_genes_excel_path` | `-m` | string | None | Marker 基因 Excel 文件路径 |
| `--benchmark_no_context_key` | `-b` | string | None | 无上下文注释的基准测试键名 |

**示例**：

```bash
# 基本用法
scCard auto_extract -i data.h5ad -p paper.pdf

# 完整参数
scCard auto_extract \
    --adata_path data.h5ad \
    --pdf_path paper.pdf \
    --output_dir results \
    --output_name annotated.h5ad \
    --config_path config.ini

# 使用 marker 基因文件
scCard auto_extract \
    -i data.h5ad \
    -p paper.pdf \
    -m marker_genes.xlsx \
    -d output

# 基准测试模式（对比有无文献上下文）
scCard auto_extract \
    -i data.h5ad \
    -p paper.pdf \
    -b no_context_annotation
```

**输出**：
- `{output_dir}/{output_name}` - 注释后的 AnnData 对象
  - `obs['cell_type']` - 细胞类型注释
  - `obs['Tissue']` - 组织信息
  - `obs['Certainty']` - 注释置信度
- `{output_dir}/{output_config_pkl}` - 配置和嵌入信息
- `{output_dir}/{output_log}` - 详细日志

---

### integrate - 数据整合

整合多个已注释的数据集，使用先验知识引导。

**语法**：
```bash
scCard integrate [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--file_list` | `-i` | list | 输入文件列表（.h5ad 格式） |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--method` | `-m` | string | `cellhint_prior` | 整合方法 |
| `--config_path` | `-f` | string | `config.ini` | 配置文件路径 |
| `--output_path` | `-o` | string | None | 输出文件路径 |
| `--alignment_path` | `-a` | string | None | 对齐矩阵输出路径 |
| `--embedding_dict_path` | `-e` | string | None | 细胞类型嵌入字典路径 |
| `--downsample` | `-d` | flag | False | 是否下采样 |
| `--downsample_cells_per_label` | `-c` | int | 1000 | 每个标签下采样的细胞数 |
| `--search_factor` | `-s` | int | 5 | 搜索空间扩展倍数 |
| `--approx` | `-x` | flag | False | 使用近似优化 |
| `--use_gpu` | `-g` | flag | False | 使用 GPU 加速（需要 cupy） |
| `--batch_size` | `-b` | int | 5000 | 批处理大小 |
| `--use_pct` | `-p` | flag | False | 使用百分比（cellhint） |
| `--dimred` | `-r` | int | 100 | 整合嵌入维度 |

**整合方法**：
- `scCard` - 完整的 scCard 管道
- `cellhint_prior` - 带先验的 CellHint（推荐用于本地）
- `scanorama_prior` - 带先验的 Scanorama
- `cellhint` - 标准 CellHint
- `scanorama` - 标准 Scanorama

**示例**：

```bash
# 基本整合
scCard integrate -i data1.h5ad data2.h5ad data3.h5ad -o integrated.h5ad

# 使用 scCard 方法（需要互联网）
scCard integrate \
    -i *.h5ad \
    -m scCard \
    -e embedding_dict.pkl \
    -o integrated.h5ad

# 两步整合（适用于 HPC 无网络环境）
# 步骤 1: 本地整合（无需网络）
scCard integrate \
    -i *.h5ad \
    -m cellhint_prior \
    -e embedding_dict.pkl \
    -o integrated_tmp.h5ad

# 步骤 2: 提取嵌入（需要网络）
scCard extract_celltype_embedding \
    -i integrated_tmp.h5ad \
    -o harmonized_embedding.pkl \
    -l cell_type

# 步骤 3: 最终整合（无需网络）
scCard integrate \
    -i integrated_tmp.h5ad \
    -m scanorama_prior \
    -e harmonized_embedding.pkl \
    -o integrated_final.h5ad

# GPU 加速整合
scCard integrate \
    -i *.h5ad \
    -m scanorama_prior \
    -e embedding_dict.pkl \
    --use_gpu \
    --approx \
    -o integrated.h5ad

# 大数据集下采样整合
scCard integrate \
    -i *.h5ad \
    --downsample \
    -c 500 \
    -o integrated.h5ad
```

---

### benchmark - 评估注释

使用真实标签评估注释结果的准确度。

**语法**：
```bash
scCard benchmark [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--adata_path` | `-i` | string | 输入的 AnnData 文件 |
| `--true_group_key` | `-t` | string | 真实标签的列名 |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--predict_group_key` | `-p` | string | None | 预测标签列名（逗号分隔） |
| `--similarity_key` | `-s` | string | `similarity` | 相似度结果列名（逗号分隔） |
| `--output_path` | `-o` | string | None | 输出文件路径 |
| `--result_metrics_path` | `-r` | string | None | 指标结果输出路径 |
| `--method` | `-m` | string | `ols_api` | 评估方法（ols_api/embedding） |
| `--ontology` | `-l` | string | `cl` | 本体库（仅 ols_api 方法） |
| `--config_path` | `-f` | string | `config.ini` | 配置文件路径 |
| `--output_config_pkl` | `-c` | string | `config.pkl` | 配置输出文件 |

**评估方法**：
- `ols_api` - 使用在线本体库 API（需要网络）
- `embedding` - 基于嵌入的相似度（离线）

**示例**：

```bash
# 基本评估
scCard benchmark \
    -i annotated.h5ad \
    -t author_celltype \
    -p scCard

# 评估多个注释方法
scCard benchmark \
    -i annotated.h5ad \
    -t author_celltype \
    -p scCard,singler,sctype \
    -s scCard_sim,singler_sim,sctype_sim \
    -r metrics.csv

# 使用嵌入方法（离线）
scCard benchmark \
    -i annotated.h5ad \
    -t author_celltype \
    -p scCard \
    -m embedding \
    -r metrics.csv

# 完整参数
scCard benchmark \
    -i annotated.h5ad \
    -o benchmark_result.h5ad \
    -t cell_type \
    -p scCard,singler \
    -s scCard_similarity,singler_similarity \
    -r metrics.csv \
    -m ols_api \
    -l cl
```

**输出指标**：
- Accuracy - 准确率
- F1 Score - F1 分数
- Precision - 精确率
- Recall - 召回率
- Similarity - 平均相似度

---

## 文献卡片管理

### build_cards - 构建卡片

从 PDF 文献构建文献卡片，用于后续分析节省 token。

**语法**：
```bash
scCard build_cards [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--pdf_paths` | `-p` | list | PDF 文件路径列表 |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--config_path` | `-f` | string | `config.ini` | 配置文件路径 |
| `--output_dir` | `-o` | string | `.cache/article_cards` | 卡片保存目录 |
| `--force` | - | flag | False | 强制重建已存在的卡片 |
| `--quiet` | `-q` | flag | False | 静默模式，减少输出 |

**示例**：

```bash
# 构建单个卡片
scCard build_cards -p paper.pdf

# 批量构建
scCard build_cards -p paper1.pdf paper2.pdf paper3.pdf

# 使用通配符
scCard build_cards -p papers/*.pdf

# 强制重建
scCard build_cards -p paper.pdf --force

# 静默模式
scCard build_cards -p *.pdf --quiet

# 自定义输出目录
scCard build_cards -p paper.pdf -o my_cards
```

**输出信息**：
```
📊 Card Statistics:
   • Complexity: medium
   • Type: multi_dataset
   • Datasets: 3
   • Card size: 573 tokens
   • Original size: 19257 tokens
   • Token savings: 97.0%
   ✅ Card is recommended
```

---

### list_cards - 列出卡片

显示卡片库中所有已构建的文献卡片。

**语法**：
```bash
scCard list_cards [选项]
```

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--cache_dir` | `-c` | string | `.cache/article_cards` | 卡片目录 |

**示例**：

```bash
# 列出默认目录的卡片
scCard list_cards

# 列出自定义目录的卡片
scCard list_cards -c my_cards
```

**输出示例**：
```
═══════════════════════════════════════════════════════════
📚 Article Cards Library
═══════════════════════════════════════════════════════════
Found 3 card(s) in .cache/article_cards

[1] Card ID: 6675c27e99e2e8cd
    ├─ PDF: paper1.pdf
    ├─ Type: multi_dataset
    ├─ Complexity: medium
    ├─ Datasets: 3
    ├─ Size: 573 tokens (97.0% savings)
    ├─ Quality: ⭐⭐⭐ (rare)
    └─ Created: 2025-01-15 10:30:45

[2] Card ID: abc123def456
    ├─ PDF: paper2.pdf
    ├─ Type: single_dataset
    ...
```

---

### remove_card - 删除卡片

从卡片库中删除指定的文献卡片。

**语法**：
```bash
scCard remove_card [选项]
```

**选项**（至少提供一个）：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--card_id` | `-i` | string | 要删除的卡片 ID |
| `--pdf_path` | `-p` | string | PDF 文件路径（自动生成 ID） |
| `--cache_dir` | `-c` | string | `.cache/article_cards` | 卡片目录 |

**示例**：

```bash
# 通过卡片 ID 删除
scCard remove_card -i 6675c27e99e2e8cd

# 通过 PDF 路径删除
scCard remove_card -p paper.pdf

# 删除自定义目录中的卡片
scCard remove_card -i abc123 -c my_cards
```

---

## 外部注释方法

### add_singler_annotation

使用 SingleR 方法添加细胞类型注释。

**语法**：
```bash
scCard add_singler_annotation [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--adata_path` | `-i` | string | 输入的 AnnData 文件 |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--output_path` | `-o` | string | None | 输出文件路径（默认覆盖输入） |
| `--ref_data` | `-d` | string | `hpca` | 参考数据集名称 |
| `--database_version` | `-v` | string | `2024-02-26` | 数据库版本 |
| `--cache_dir` | `-c` | string | `_cache` | 缓存目录 |
| `--key_added` | `-k` | string | `singler_annotation` | 注释结果列名 |

**参考数据集**：
- `hpca` - Human Primary Cell Atlas
- `blueprint_encode` - Blueprint + ENCODE
- `immgen` - ImmGen (小鼠)
- `mouse_rnaseq` - Mouse RNA-seq
- 更多请参考 [celldex](https://bioconductor.org/packages/celldex/)

**示例**：

```bash
# 基本用法
scCard add_singler_annotation -i data.h5ad

# 使用不同参考数据集
scCard add_singler_annotation \
    -i data.h5ad \
    -d blueprint_encode \
    -k singler_blueprint

# 完整参数
scCard add_singler_annotation \
    -i data.h5ad \
    -o annotated_singler.h5ad \
    -d hpca \
    -v 2024-02-26 \
    -k singler_annotation
```

---

### add_sctype_annotation

使用 scType 方法添加细胞类型注释。

**语法**：
```bash
scCard add_sctype_annotation [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--adata_path` | `-i` | string | 输入的 AnnData 文件 |
| `--pdf_path` | `-p` | string | 文献 PDF 文件路径 |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--output_path` | `-o` | string | None | 输出文件路径 |
| `--config_path` | `-f` | string | `config.ini` | 配置文件路径 |
| `--key_added` | `-k` | string | `sctype_annotation` | 注释结果列名 |

**示例**：

```bash
# 基本用法
scCard add_sctype_annotation -i data.h5ad -p paper.pdf

# 完整参数
scCard add_sctype_annotation \
    -i data.h5ad \
    -p paper.pdf \
    -o annotated_sctype.h5ad \
    -k sctype_annotation \
    -f config.ini
```

---

### add_celltypist_annotation

使用 CellTypist 方法添加细胞类型注释。

**语法**：
```bash
scCard add_celltypist_annotation [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--adata_path` | `-i` | string | 输入的 AnnData 文件 |
| `--pdf_path` | `-p` | string | 文献 PDF 文件路径 |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--output_path` | `-o` | string | None | 输出文件路径 |
| `--config_path` | `-f` | string | `config.ini` | 配置文件路径 |
| `--key_added` | `-k` | string | `celltypist_annotation` | 注释结果列名 |

**示例**：

```bash
# 基本用法
scCard add_celltypist_annotation -i data.h5ad -p paper.pdf

# 完整参数
scCard add_celltypist_annotation \
    -i data.h5ad \
    -p paper.pdf \
    -o annotated_celltypist.h5ad \
    -k celltypist_annotation
```

---

## 高级功能

### get_metadata - 提取元数据

从 PDF 文献中提取元数据信息。

**语法**：
```bash
scCard get_metadata [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--pdf_list` | `-i` | list | PDF 文件路径列表 |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--config_path` | `-f` | string | `config.ini` | 配置文件路径 |
| `--output_dir` | `-d` | string | `.` | 输出目录 |
| `--output_name` | `-o` | string | `metadata.csv` | 输出文件名 |
| `--initiation_samples` | `-s` | flag | False | 是否初始化项目 |

**示例**：

```bash
# 提取单个文献的元数据
scCard get_metadata -i paper.pdf

# 批量提取元数据
scCard get_metadata -i paper1.pdf paper2.pdf paper3.pdf -o metadata.csv

# 使用通配符
scCard get_metadata -i papers/*.pdf -d output

# 初始化项目
scCard get_metadata -i *.pdf --initiation_samples
```

**输出格式**（CSV）：
```csv
pdf_path,title,authors,journal,year,tissue,species,platform,cell_count
paper1.pdf,Single cell analysis...,John Doe et al.,Nature,2023,PBMC,Human,10X,50000
paper2.pdf,Cancer cell atlas...,Jane Smith et al.,Cell,2023,Tumor,Human,Smart-seq2,10000
```

---

### extract_celltype_embedding - 提取嵌入

从已注释的数据集中提取细胞类型嵌入向量。

**语法**：
```bash
scCard extract_celltype_embedding [选项]
```

**必需选项**：

| 选项 | 短选项 | 类型 | 说明 |
|------|--------|------|------|
| `--file_list` | `-i` | list | 输入文件列表 |
| `--output_embedding_pkl` | `-o` | string | 嵌入字典输出路径 |

**可选选项**：

| 选项 | 短选项 | 类型 | 默认值 | 说明 |
|------|--------|------|--------|------|
| `--config_path` | `-f` | string | `config.ini` | 配置文件路径 |
| `--cell_type_column` | `-l` | string | None | 细胞类型列名 |
| `--output_individual_config_pkls` | `-c` | string | None | 个体配置文件输出路径 |

**示例**：

```bash
# 基本用法
scCard extract_celltype_embedding \
    -i data1.h5ad data2.h5ad \
    -o embeddings.pkl

# 指定细胞类型列
scCard extract_celltype_embedding \
    -i *.h5ad \
    -o embeddings.pkl \
    -l cell_type

# 完整参数
scCard extract_celltype_embedding \
    -i data1.h5ad data2.h5ad data3.h5ad \
    -o embeddings.pkl \
    -l scCard \
    -c config_pkls \
    -f config.ini
```

**用途**：
- 为整合管道提供细胞类型嵌入
- 在无网络环境下使用预计算的嵌入
- 批量处理大规模数据集

---

## 常见工作流程

### 工作流 1：单数据集分析

```bash
# 1. 初始化
scCard init

# 2. 构建文献卡片（可选，但推荐）
scCard build_cards -p paper.pdf

# 3. 自动注释
scCard auto_extract -i data.h5ad -p paper.pdf -d results

# 4. 评估（如果有真实标签）
scCard benchmark \
    -i results/processed.h5ad \
    -t author_celltype \
    -p scCard \
    -r metrics.csv
```

### 工作流 2：多数据集整合

```bash
# 1. 批量构建卡片
scCard build_cards -p papers/*.pdf

# 2. 批量注释
for data in data/*.h5ad; do
    scCard auto_extract -i $data -d annotated/
done

# 3. 提取嵌入（需要网络）
scCard extract_celltype_embedding \
    -i annotated/*.h5ad \
    -o embeddings.pkl \
    -l scCard

# 4. 整合数据集
scCard integrate \
    -i annotated/*.h5ad \
    -m scCard \
    -e embeddings.pkl \
    -o integrated_atlas.h5ad
```

### 工作流 3：方法比较

```bash
# 1. scCard 注释
scCard auto_extract -i data.h5ad -p paper.pdf -d results

# 2. SingleR 注释
scCard add_singler_annotation \
    -i results/processed.h5ad \
    -d hpca

# 3. scType 注释
scCard add_sctype_annotation \
    -i results/processed.h5ad \
    -p paper.pdf

# 4. 比较评估
scCard benchmark \
    -i results/processed.h5ad \
    -t author_celltype \
    -p scCard,singler_annotation,sctype_annotation \
    -s scCard_sim,singler_sim,sctype_sim \
    -r comparison_metrics.csv
```

### 工作流 4：HPC 无网络环境

```bash
# 在有网络的机器上：
# 1. 构建卡片
scCard build_cards -p papers/*.pdf

# 2. 注释数据
scCard auto_extract -i data.h5ad -p paper.pdf

# 在 HPC 上（无网络）：
# 3. 使用预构建的卡片和配置
scCard auto_extract -i new_data.h5ad -d results

# 4. 本地整合
scCard integrate \
    -i *.h5ad \
    -m cellhint_prior \
    -e embeddings.pkl \
    -o integrated.h5ad

# 回到有网络的机器：
# 5. 提取统一嵌入
scCard extract_celltype_embedding \
    -i integrated.h5ad \
    -o harmonized_embeddings.pkl

# 回到 HPC：
# 6. 最终整合
scCard integrate \
    -i integrated.h5ad \
    -m scanorama_prior \
    -e harmonized_embeddings.pkl \
    -o final_integrated.h5ad
```

---

## 环境变量

scCard 支持以下环境变量：

```bash
# API 配置（优先级高于 config.ini）
export SCCARD_API_KEY="your_api_key"
export SCCARD_API_BASE="https://api.deepseek.com/v1"
export SCCARD_MODEL="deepseek-chat"

# 缓存目录
export SCCARD_CACHE_DIR=".cache"

# 日志级别
export SCCARD_LOG_LEVEL="INFO"  # DEBUG, INFO, WARNING, ERROR
```

---

## 故障排除

### 常见问题

**1. ModuleNotFoundError: No module named 'scCard'**
```bash
# 解决方案：重新安装
pip uninstall scCard
cd scCard
pip install -e .
```

**2. API 密钥错误**
```bash
# 检查配置
cat config.ini
# 重新初始化
scCard init --overwrite
```

**3. 内存不足**
```bash
# 使用下采样
scCard integrate -i *.h5ad --downsample -c 500

# 减少批处理大小
scCard integrate -i *.h5ad -b 1000
```

**4. GPU 不可用**
```bash
# 检查 CUDA
nvidia-smi

# 安装 cupy
pip install cupy-cuda12x
```

---

## 获取帮助

```bash
# 查看全局帮助
scCard -h

# 查看特定命令帮助
scCard auto_extract -h
scCard integrate -h
scCard build_cards -h

# 查看版本
scCard --version
```

---

## 相关文档

- [README.md](README.md) - 项目概述
- [CARD_BUILDER_QUICKSTART.md](CARD_BUILDER_QUICKSTART.md) - 卡片系统快速开始
- [docs/ARTICLE_CARD_SYSTEM.md](docs/ARTICLE_CARD_SYSTEM.md) - 卡片系统详解
- [docs/BATCH_PROCESSING_GUIDE.md](docs/BATCH_PROCESSING_GUIDE.md) - 批量处理指南
- [docs/CUSTOMIZING_BEHAVIORS.md](docs/CUSTOMIZING_BEHAVIORS.md) - 自定义行为手册

---

**最后更新**：2025-01-17

