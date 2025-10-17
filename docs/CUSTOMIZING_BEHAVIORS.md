# 自定义行为库指南

## 📚 概述

scCard 的行为手册系统是**完全可配置的**。所有行为定义在 YAML 文件中，你可以：

- ✅ 启用/禁用特定行为
- ✅ 修改行为的指令和示例
- ✅ 调整优先级
- ✅ 添加新的行为
- ✅ 为特定研究领域定制

## 📁 配置文件位置

```
src/scCard/utils/behaviors_scRNAseq.yaml
```

这是默认的单细胞 RNA-seq 行为库，包含 **35 个预定义行为**。

## 🔧 YAML 文件结构

### 基本格式

```yaml
domain_name:  # 如 filtering, preprocessing, clustering 等
  - name: behavior_name          # 行为标识符
    enabled: true                 # 是否启用
    instruction: |                # 提取指令（支持多行）
      详细的提取指令...
    examples:                     # 示例（至少1个）
      - input: "示例输入文本"
        output: "期望的提取结果"
    priority: 10                  # 优先级（1-10，越高越优先）
```

### 完整示例

```yaml
filtering:
  - name: extract_gene_threshold
    enabled: true
    instruction: |
      Look for phrases describing minimum gene thresholds:
      - '>X genes', 'more than X genes', 'at least X genes'
      - 'genes per cell > X', 'expressing X genes'
      Extract the numerical value X for filter_cells_min_genes.
    examples:
      - input: "Cells with >500 detected genes were retained"
        output: "filter_cells_min_genes: 500"
      - input: "cells expressing at least 200 genes"
        output: "filter_cells_min_genes: 200"
    priority: 10
```

## 🎨 自定义场景

### 场景 1：禁用某个行为

如果某个行为在你的研究中不适用：

```yaml
filtering:
  - name: extract_ribosomal_cutoff
    enabled: false  # ← 改为 false
    instruction: ...
```

系统会自动跳过该行为。

### 场景 2：调整优先级

根据你的需求调整行为的重要性：

```yaml
filtering:
  - name: extract_gene_threshold
    enabled: true
    priority: 10  # ← 最高优先级，总是优先使用
    instruction: ...
  
  - name: extract_doublet_removal
    enabled: true
    priority: 5   # ← 中等优先级
    instruction: ...
```

优先级决定了在 `top_k` 限制下哪些行为会被选中。

### 场景 3：修改行为指令

针对你的特定文献格式修改提取逻辑：

```yaml
preprocessing:
  - name: identify_normalization_method
    enabled: true
    instruction: |
      # 原指令：
      # Look for: SCTransform, log normalization, CPM
      
      # 修改后（针对你的文献特点）：
      Identify normalization from these specific phrases:
      - "data normalized using X" → extract X
      - "X normalization applied" → extract X
      - Look especially for: SCTransform, Seurat, DESeq2
      - Ignore mentions in figure legends
    examples:
      - input: "Data normalized using SCTransform v2"
        output: "normalization_method: SCTransform_v2"
    priority: 10
```

### 场景 4：添加新行为

为你的特定需求添加全新的行为：

```yaml
filtering:
  # ... 现有行为 ...
  
  # 新增：提取细胞周期评分阈值
  - name: extract_cell_cycle_cutoff
    enabled: true
    instruction: |
      Look for cell cycle filtering criteria:
      - 'S phase score > X', 'G2M score > X'
      - 'cell cycle genes removed'
      - 'cells with high proliferation excluded'
      Extract thresholds or methods used.
    examples:
      - input: "cells with S phase score >0.2 were removed"
        output: "cell_cycle_filter: S_score > 0.2"
    priority: 7
```

### 场景 5：领域特定行为库

为特定研究领域（如肿瘤、免疫）创建专门的行为：

```yaml
# 肿瘤单细胞分析特定行为
annotation:
  - name: extract_malignant_markers
    enabled: true
    instruction: |
      Identify markers for malignant vs non-malignant cells:
      - CNV analysis markers
      - Tumor-specific mutations
      - Malignancy scores
    examples:
      - input: "malignant cells identified by CNV analysis"
        output: "malignant_detection: CNV"
    priority: 10
  
  - name: identify_immune_infiltration
    enabled: true
    instruction: |
      Extract information about immune cell infiltration:
      - TILs (tumor-infiltrating lymphocytes)
      - Immune cell proportions
      - Spatial distribution
    examples:
      - input: "CD8+ T cell infiltration quantified as 15%"
        output: "CD8_infiltration: 15%"
    priority: 9
```

## 🏗️ 行为设计最佳实践

### 1. 指令编写原则

✅ **具体明确**
```yaml
# ❌ 不好
instruction: "Find the threshold"

# ✅ 好
instruction: |
  Look for minimum gene count thresholds in these formats:
  - '>X genes', 'more than X genes'
  - 'genes per cell > X'
  Extract the number X.
```

✅ **提供多种模式**
```yaml
instruction: |
  Identify normalization method from:
  - Direct mention: "SCTransform", "log normalization"
  - Implicit: "scaled to 10,000 reads" → normalize_total
  - Technical: "TPM", "CPM", "FPKM"
```

✅ **明确输出格式**
```yaml
instruction: |
  Extract clustering resolution.
  Output format: "resolution: 0.5" or "resolution_list: [0.1, 0.5, 1.0]"
```

### 2. 示例选择

至少提供 **2-3 个示例**，覆盖不同表述方式：

```yaml
examples:
  - input: "cells with >500 genes"
    output: "filter_cells_min_genes: 500"
  - input: "at least 200 genes per cell"
    output: "filter_cells_min_genes: 200"
  - input: "expressing a minimum of 300 genes"
    output: "filter_cells_min_genes: 300"
```

### 3. 优先级设置

```
10: 关键参数，总是需要提取（如基本过滤阈值）
8-9: 重要参数，大多数分析都有（如归一化方法）
5-7: 常见参数，部分分析使用（如批次矫正）
1-4: 可选参数，特殊分析使用（如轨迹分析）
```

### 4. 行为粒度

✅ **一个行为一个任务**
```yaml
# ✅ 好：专注单一任务
- name: extract_gene_threshold
  instruction: "Extract minimum gene count"

- name: extract_umi_threshold
  instruction: "Extract minimum UMI count"

# ❌ 不好：混合多个任务
- name: extract_all_filtering
  instruction: "Extract genes, UMIs, mito%, ribo%, ..."
```

## 📊 多个配置文件

你可以为不同项目创建不同的行为库：

```bash
behaviors_scRNAseq.yaml          # 默认：通用单细胞分析
behaviors_tumor.yaml             # 肿瘤单细胞分析
behaviors_immune.yaml            # 免疫单细胞分析
behaviors_development.yaml       # 发育生物学
behaviors_spatial.yaml           # 空间转录组
```

### 使用特定配置文件

```python
from scCard.auto_extract.behavioral_playbook import BehavioralPlaybook

# 使用自定义配置文件
playbook = BehavioralPlaybook(
    config_file="path/to/behaviors_tumor.yaml"
)
```

或在 `agent.py` 初始化时指定：

```python
# 修改 agent.py
self.playbook = BehavioralPlaybook(
    config_file=config['OPTIONS'].get('BEHAVIOR_CONFIG_FILE', None)
)
```

在 `config.ini` 中：

```ini
[OPTIONS]
USE_BEHAVIORAL_PLAYBOOK = true
BEHAVIOR_CONFIG_FILE = /path/to/behaviors_tumor.yaml
```

## 🔬 实际案例

### 案例 1：癌症免疫治疗研究

```yaml
# behaviors_cancer_immunotherapy.yaml

filtering:
  - name: extract_tcr_filtering
    enabled: true
    instruction: |
      Look for TCR filtering criteria in T cell analysis:
      - Productive TCR sequences
      - Clonotype frequencies
      - TCR chain pairing requirements
    examples:
      - input: "T cells with productive TCR pairs"
        output: "tcr_filter: productive_pairs"
    priority: 10

annotation:
  - name: identify_checkpoint_expression
    enabled: true
    instruction: |
      Extract immune checkpoint marker expression:
      - PD1, PDL1, CTLA4, LAG3, TIM3
      - Expression thresholds for positive cells
    examples:
      - input: "PD1+ cells defined as >1 log counts"
        output: "PD1_threshold: 1.0"
    priority: 9
  
  - name: extract_cytotoxicity_score
    enabled: true
    instruction: |
      Identify cytotoxicity scoring methods:
      - Gene signatures: GZMA, GZMB, PRF1, etc.
      - Scoring algorithms used
    examples:
      - input: "cytotoxicity scored by GZMA/GZMB/PRF1 expression"
        output: "cytotoxicity_genes: [GZMA, GZMB, PRF1]"
    priority: 8
```

### 案例 2：发育生物学研究

```yaml
# behaviors_development.yaml

special_analysis:
  - name: identify_trajectory_method
    enabled: true
    instruction: |
      Identify developmental trajectory analysis method:
      - Monocle 2/3, Slingshot, PAGA, URD, Velocyto
      - Pseudotime algorithms
      - Lineage tracing methods
    examples:
      - input: "developmental trajectories inferred using Monocle3"
        output: "trajectory_method: Monocle3"
    priority: 10
  
  - name: extract_developmental_stages
    enabled: true
    instruction: |
      Identify developmental stages/time points:
      - Embryonic days: E7.5, E8.5, etc.
      - Post-natal: P0, P7, P14, etc.
      - Developmental stages: blastocyst, gastrula, etc.
    examples:
      - input: "samples from E7.5, E8.5, and E9.5 embryos"
        output: "timepoints: [E7.5, E8.5, E9.5]"
    priority: 9
```

## 🧪 测试你的行为

创建测试文本验证行为是否正确：

```python
from scCard.auto_extract.behavioral_playbook import BehavioralPlaybook

playbook = BehavioralPlaybook(config_file="your_custom_behaviors.yaml")

# 检查加载的行为
for domain, behaviors in playbook.behaviors.items():
    print(f"\n{domain}:")
    for b in behaviors:
        if b.enabled:
            print(f"  - {b.name} (priority: {b.priority})")

# 测试检索
filtering_behaviors = playbook.retrieve_behaviors('filtering', top_k=5)
for b in filtering_behaviors:
    print(f"\n{b.name}:")
    print(b.instruction)
```

## 📝 维护建议

### 版本控制

在 YAML 文件末尾记录版本信息：

```yaml
metadata:
  version: "1.1"
  last_updated: "2025-01-20"
  author: "Your Name"
  description: "Custom behaviors for tumor single-cell analysis"
  changes:
    - "v1.1: Added malignant cell detection behaviors"
    - "v1.0: Initial version based on default scRNAseq behaviors"
```

### 定期更新

根据使用情况优化：

```python
# 查看统计
stats = playbook.get_stats()
for domain, stat in stats.items():
    print(f"{domain}:")
    print(f"  Behaviors: {stat['count']}")
    print(f"  Avg success: {stat['avg_success_rate']:.2%}")
    print(f"  Total usage: {stat['total_usage']}")

# 识别低效行为（低使用率或低成功率）
# 考虑禁用或改进
```

## 🎯 总结

**行为库是完全灵活的**：

✅ 所有行为定义在 YAML 文件中，代码无需修改  
✅ 可以随时启用/禁用行为  
✅ 可以调整优先级和指令  
✅ 可以为不同领域创建专门的配置  
✅ 支持多个配置文件切换  

**推荐工作流**：

1. 从默认 `behaviors_scRNAseq.yaml` 开始
2. 根据你的文献特点调整
3. 禁用不相关的行为
4. 添加领域特定的行为
5. 测试和迭代
6. 维护多个版本用于不同项目

这让 scCard 能够**适应任何单细胞分析场景**！🎉

