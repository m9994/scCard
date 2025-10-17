# 行为库快速开始指南

## 🚀 5 分钟快速上手

### 1. 查看默认行为库

```bash
cat src/scCard/utils/behaviors_scRNAseq.yaml
```

包含 **35 个预定义行为**，覆盖：
- Filtering (6 个行为)
- Preprocessing (6 个行为)
- Dimensionality Reduction (2 个行为)
- Clustering (3 个行为)
- Annotation (4 个行为)
- Complexity Assessment (3 个行为)
- Special Analysis (3 个行为)

### 2. 启用行为手册系统

```ini
# config.ini
[OPTIONS]
USE_BEHAVIORAL_PLAYBOOK = true
USE_ARTICLE_CARD = true  # 推荐同时启用
```

### 3. 正常运行 scCard

```python
from sccard import auto_extract

auto_extract(
    adata_path="sample.h5ad",
    pdf_path="paper.pdf",
    output_dir="output"
)

# 系统会自动应用行为，日志会显示：
# INFO: 📚 Loaded 35 behaviors from behaviors_scRNAseq.yaml
# INFO: Using behavior: extract_gene_threshold
# INFO: Using behavior: identify_normalization_method
```

## 🎨 常见定制场景

### 场景 A：禁用不需要的行为

编辑 `src/scCard/utils/behaviors_scRNAseq.yaml`：

```yaml
filtering:
  - name: extract_doublet_removal
    enabled: false  # ← 改为 false
    instruction: ...
```

### 场景 B：添加自己的行为

在对应的 domain 下添加：

```yaml
filtering:
  # ... 现有行为 ...
  
  # 新增
  - name: extract_my_custom_filter
    enabled: true
    instruction: |
      在这里写提取逻辑...
    examples:
      - input: "示例输入"
        output: "期望输出"
    priority: 8
```

### 场景 C：调整优先级

```yaml
preprocessing:
  - name: identify_normalization_method
    priority: 10  # ← 最高优先级（默认 5）
```

## 📊 查看统计

```python
from scCard.auto_extract.behavioral_playbook import BehavioralPlaybook

playbook = BehavioralPlaybook()

# 查看所有行为
stats = playbook.get_stats()
for domain, stat in stats.items():
    print(f"{domain}: {stat['count']} behaviors, "
          f"success rate: {stat['avg_success_rate']:.2%}")

# 查看特定 domain
behaviors = playbook.retrieve_behaviors('filtering')
for b in behaviors:
    print(f"- {b.name} (priority: {b.priority}, usage: {b.usage_count})")
```

## 🔧 创建领域特定配置

### 1. 复制默认配置

```bash
cp src/scCard/utils/behaviors_scRNAseq.yaml \
   src/scCard/utils/behaviors_tumor.yaml
```

### 2. 修改为肿瘤特定

```yaml
# behaviors_tumor.yaml
annotation:
  - name: extract_malignant_markers
    enabled: true
    instruction: |
      识别恶性肿瘤细胞的标记：
      - CNV analysis
      - 肿瘤特异性突变
      - Malignancy scores
    examples:
      - input: "malignant cells by CNV"
        output: "malignant_detection: CNV"
    priority: 10
```

### 3. 在代码中使用

```python
playbook = BehavioralPlaybook(
    config_file="src/scCard/utils/behaviors_tumor.yaml"
)
```

## 💡 最佳实践

### ✅ DO

- 从默认配置开始，逐步调整
- 为不同项目维护不同的 YAML 文件
- 定期查看统计，优化低效行为
- 为自定义行为提供 2-3 个示例
- 使用明确的指令和输出格式

### ❌ DON'T

- 不要删除 YAML 文件中的 domain 定义
- 不要硬编码行为到代码中
- 不要在 instruction 中使用模糊的描述
- 不要设置所有行为为最高优先级
- 不要在一个行为中混合多个任务

## 🐛 故障排查

### 行为未被使用？

1. 检查 `enabled: true`
2. 检查 `priority` 不是太低
3. 检查 YAML 语法是否正确
4. 查看日志：`INFO: 📚 Loaded X behaviors`

### 提取结果不理想？

1. 查看行为的 `instruction`，是否覆盖你的文献格式
2. 添加更多 `examples`
3. 调整 `priority`，让相关行为优先
4. 考虑添加新的专门行为

### YAML 加载失败？

```python
# 测试 YAML 语法
import yaml
with open('behaviors_scRNAseq.yaml', 'r') as f:
    config = yaml.safe_load(f)
    print(config.keys())  # 应该看到 domain 名称
```

## 📚 下一步

- 阅读 [完整自定义指南](docs/CUSTOMIZING_BEHAVIORS.md)
- 查看 [行为手册系统文档](docs/BEHAVIORAL_PLAYBOOK_GUIDE.md)
- 了解 [Token 累积解决方案](docs/TOKEN_ACCUMULATION_SOLUTION.md)

## 🎯 核心要点

**行为库是完全灵活的，不是定死的！**

| 方面 | 说明 |
|------|------|
| **配置文件** | YAML 格式，易于编辑 |
| **启用/禁用** | `enabled: true/false` |
| **优先级** | `priority: 1-10` |
| **可扩展** | 随时添加新行为 |
| **多配置** | 不同项目用不同 YAML |
| **统计跟踪** | 自动记录使用情况 |

**针对单细胞分析，你可以：**

✅ 为过滤、预处理、聚类、注释等各阶段定义专门的行为  
✅ 为不同研究领域（肿瘤、免疫、发育等）创建专门配置  
✅ 根据文献特点调整提取策略  
✅ 持续优化和进化你的行为库  

开始使用吧！🚀

