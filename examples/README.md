# scCard 示例脚本

本目录包含各种示例脚本，帮助你更好地使用 scCard 的文献卡片构建功能。

## 📁 文件列表

### 1. `build_cards_example.sh`

**交互式批量构建脚本**

这是一个用户友好的 bash 脚本，提供交互式界面来构建文献卡片。

**功能：**
- ✅ 批量构建所有文献
- ✅ 逐个构建（查看每个卡片详情）
- ✅ 强制重建所有卡片
- ✅ 列出现有卡片

**使用方法：**
```bash
cd examples
bash build_cards_example.sh
```

**交互界面：**
```
选择构建模式：
  1) 批量构建所有文献（推荐）
  2) 逐个构建（可查看每个卡片详情）
  3) 强制重建所有卡片
  4) 仅列出现有卡片

请选择 (1-4): 
```

### 2. `manage_cards.py`

**高级卡片管理工具**

这是一个 Python 工具，提供高级卡片库管理功能。

**功能：**
- 📊 分析卡片库统计信息
- 📦 导出卡片库（用于备份或共享）
- 📥 导入卡片库
- 🧹 清理损坏的卡片

**使用方法：**

分析卡片库：
```bash
python manage_cards.py analyze
```

导出卡片库：
```bash
python manage_cards.py export --output cards_backup.tar.gz
```

导入卡片库：
```bash
python manage_cards.py import --input cards_backup.tar.gz
```

清理无效卡片：
```bash
python manage_cards.py clean --dry-run
```

查看帮助：
```bash
python manage_cards.py --help
```

## 🚀 快速开始

### 第一次使用

1. **初始化配置**
   ```bash
   sccard init
   ```

2. **准备 PDF 文件**
   ```bash
   mkdir -p papers
   # 将你的 PDF 文件放入 papers 目录
   ```

3. **运行交互式脚本**
   ```bash
   cd examples
   bash build_cards_example.sh
   ```

4. **查看结果**
   ```bash
   python manage_cards.py analyze
   ```

### 典型工作流程

#### 工作流 1：预先构建卡片库

```bash
# 步骤 1: 批量构建卡片
bash examples/build_cards_example.sh
# 选择选项 1 (批量构建)

# 步骤 2: 查看统计
python examples/manage_cards.py analyze

# 步骤 3: 使用卡片进行分析
sccard auto_extract \
    --adata_path data/sample.h5ad \
    --pdf_path papers/article.pdf \
    --output_dir results
```

#### 工作流 2：团队协作

团队负责人：
```bash
# 构建卡片库
bash examples/build_cards_example.sh

# 导出卡片库
python examples/manage_cards.py export --output team_cards.tar.gz

# 分享 team_cards.tar.gz 给团队成员
```

团队成员：
```bash
# 导入卡片库
python examples/manage_cards.py import --input team_cards.tar.gz

# 直接使用卡片进行分析
sccard auto_extract \
    --adata_path my_data.h5ad \
    --pdf_path papers/shared_reference.pdf \
    --output_dir my_results
```

#### 工作流 3：持续维护

```bash
# 每周维护任务

# 1. 检查卡片健康状况
python examples/manage_cards.py analyze

# 2. 清理损坏的卡片
python examples/manage_cards.py clean --dry-run
python examples/manage_cards.py clean  # 确认后执行

# 3. 添加新文献
sccard build_cards --pdf_paths new_papers/*.pdf

# 4. 备份卡片库
python examples/manage_cards.py export \
    --output backup_$(date +%Y%m%d).tar.gz
```

## 📊 实际应用示例

### 示例 1：处理多个相关样本

假设你有 10 个 PDAC 样本，都使用同一篇参考文献：

```bash
# 一次性构建卡片
sccard build_cards --pdf_paths papers/pdac_reference.pdf

# 循环处理所有样本（每个都重用卡片）
for i in {1..10}; do
    sccard auto_extract \
        --adata_path data/pdac_sample${i}.h5ad \
        --pdf_path papers/pdac_reference.pdf \
        --output_dir results/sample${i}
done

# 节省: ~19,000 tokens × 9 次重复使用 = ~171,000 tokens (~$0.34)
```

### 示例 2：批量分析多个研究

假设你有一个包含数据集和对应文献的列表：

```bash
# dataset_mapping.csv 内容:
# data_file,pdf_file
# data/study1.h5ad,papers/study1.pdf
# data/study2.h5ad,papers/study2.pdf
# data/study3.h5ad,papers/study3.pdf

# 步骤 1: 批量构建所有卡片
sccard build_cards --pdf_paths papers/*.pdf

# 步骤 2: 批量分析
while IFS=',' read -r data_file pdf_file; do
    [ "$data_file" = "data_file" ] && continue  # 跳过表头
    
    output_name=$(basename "$data_file" .h5ad)
    
    sccard auto_extract \
        --adata_path "$data_file" \
        --pdf_path "$pdf_file" \
        --output_dir "results/$output_name"
done < dataset_mapping.csv
```

### 示例 3：构建特定主题的卡片库

```bash
#!/bin/bash
# build_theme_library.sh

THEME="immunotherapy"
THEME_DIR="papers/${THEME}"
CARD_DIR=".cache/article_cards/${THEME}"

# 创建主题特定的卡片目录
mkdir -p "$CARD_DIR"

# 批量构建该主题的所有文献
sccard build_cards \
    --pdf_paths "${THEME_DIR}"/*.pdf \
    --output_dir "$CARD_DIR"

# 生成统计报告
python examples/manage_cards.py analyze --cache_dir "$CARD_DIR" \
    > "reports/${THEME}_card_stats.txt"

echo "Completed building ${THEME} card library"
echo "Statistics saved to reports/${THEME}_card_stats.txt"
```

## 🔧 自定义和扩展

### 创建自定义构建脚本

你可以基于提供的示例创建自己的脚本：

```bash
#!/bin/bash
# my_custom_build.sh

# 你的自定义逻辑
PDF_DIR="/path/to/my/pdfs"
CARD_DIR="/path/to/my/cards"

# 遍历 PDF 并构建卡片
for pdf in "$PDF_DIR"/*.pdf; do
    echo "Processing: $(basename $pdf)"
    
    sccard build_cards \
        --pdf_paths "$pdf" \
        --output_dir "$CARD_DIR" \
        --quiet
    
    # 你的自定义后处理
    # ...
done
```

### 集成到自动化流程

```python
# automation_pipeline.py

from pathlib import Path
from scCard.auto_extract.build_article_cards import build_article_cards
from scCard.auto_extract.auto_extract import auto_extract

def automated_analysis_pipeline(data_dir, pdf_dir, output_dir):
    """自动化分析流程"""
    
    # 步骤 1: 构建所有卡片
    print("Building article cards...")
    pdf_files = list(Path(pdf_dir).glob("*.pdf"))
    build_article_cards(
        pdf_paths=[str(p) for p in pdf_files],
        output_dir=".cache/article_cards",
        force_rebuild=False,
        verbose=False
    )
    
    # 步骤 2: 批量分析
    print("Running analyses...")
    data_files = list(Path(data_dir).glob("*.h5ad"))
    
    for data_file in data_files:
        # 找到对应的 PDF
        pdf_file = Path(pdf_dir) / f"{data_file.stem}.pdf"
        
        if not pdf_file.exists():
            print(f"Warning: No PDF found for {data_file.name}")
            continue
        
        # 运行分析
        auto_extract(
            adata_path=str(data_file),
            pdf_path=str(pdf_file),
            output_dir=str(Path(output_dir) / data_file.stem),
            # ... 其他参数
        )
    
    print("Pipeline completed!")

if __name__ == '__main__':
    automated_analysis_pipeline(
        data_dir="data",
        pdf_dir="papers",
        output_dir="results"
    )
```

## 💡 最佳实践

1. **定期备份卡片库**
   ```bash
   # 每周备份
   python examples/manage_cards.py export \
       --output backup_weekly.tar.gz
   ```

2. **版本控制卡片文件**
   ```bash
   git add .cache/article_cards/*.json
   git commit -m "Update article cards"
   ```

3. **使用主题特定的卡片目录**
   ```bash
   # 为不同项目使用不同的卡片目录
   sccard build_cards --pdf_paths project1/*.pdf \
       --output_dir .cache/cards_project1
   
   sccard build_cards --pdf_paths project2/*.pdf \
       --output_dir .cache/cards_project2
   ```

4. **监控卡片质量**
   ```bash
   # 定期检查卡片统计
   python examples/manage_cards.py analyze
   ```

## 📚 相关文档

- [CARD_BUILDER_QUICKSTART.md](../CARD_BUILDER_QUICKSTART.md) - 快速开始指南
- [ARTICLE_CARD_BUILDER.md](../docs/ARTICLE_CARD_BUILDER.md) - 完整使用文档
- [HIERARCHICAL_CARD_SYSTEM.md](../docs/HIERARCHICAL_CARD_SYSTEM.md) - 技术实现细节

## ❓ 常见问题

**Q: 脚本需要什么权限？**
A: 需要读取 PDF 文件和写入卡片目录的权限。确保运行 `chmod +x *.sh`。

**Q: 可以修改脚本中的默认路径吗？**
A: 可以！直接编辑脚本文件，修改 `PDF_DIR` 和 `CARD_DIR` 变量。

**Q: 如何处理大量 PDF？**
A: 使用批量模式（选项 1），会自动处理所有文件并显示进度。

**Q: 脚本失败怎么办？**
A: 检查日志输出，确保：
- config.ini 正确配置
- PDF 文件可访问
- 有足够的磁盘空间
- API 配额充足

## 🤝 贡献

欢迎贡献新的示例脚本！请确保：
1. 添加清晰的注释
2. 包含使用说明
3. 测试脚本功能
4. 更新此 README

## 📧 支持

如有问题，请：
1. 查看文档：[CARD_BUILDER_QUICKSTART.md](../CARD_BUILDER_QUICKSTART.md)
2. 查看测试：[test_build_article_cards.py](../tests/test_build_article_cards.py)
3. 提交 Issue

