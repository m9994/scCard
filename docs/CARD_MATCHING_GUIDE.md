# 卡片匹配系统使用指南

## 🎯 核心概念

### 问题场景

当你有多个 PDAC 相关的文献卡片时：

```
卡片库：
1. 🟡 Nature 2021 - PDAC (10X)      - 50,000 cells, IF=50
2. 🟢 Cell 2020 - PDAC (10X)        - 15,000 cells, IF=40  
3. 🔵 JCI 2019 - PDAC (Smart-seq2)  - 5,000 cells, IF=15
4. 🟡 Science 2021 - Pancreas健康组织 - 30,000 cells, IF=45
```

你的数据：
- 组织：pancreas  
- 疾病：pdac
- 平台：10x_3prime
- 细胞数：12,000

**问题**：应该使用哪个卡片？

**解决方案**：智能匹配系统自动选择最合适的卡片（可能是卡片2，因为相似度最高）

## 🚀 快速开始

### 1. 基本使用 - 自动匹配

```python
from scCard.auto_extract.enhanced_card import CardLibrary

# 定义你的数据特征
my_data = {
    'tissue': 'pancreas',
    'disease': 'pdac',
    'platform': '10x_3prime',
    'stage': 'adult',
    'cell_count': 12000,
}

# 加载卡片库并自动匹配
library = CardLibrary('.cache/article_cards')
best_card = library.find_best_card(my_data)

if best_card:
    print(f"✅ Selected: {best_card.metadata['title']}")
    print(f"⭐ Quality: {best_card.quality.rarity}")
    print(f"🎯 Match score: {best_card.similarity:.1%}")
```

输出：
```
✅ Selected: Single-cell analysis of PDAC tumor ecosystem
⭐ Quality: rare
🎯 Match score: 92.3%
```

### 2. 交互模式 - 用户选择

```python
# 当有多个得分接近的卡片时，让用户选择
best_card = library.find_best_card(my_data, interactive=True, threshold=0.1)
```

输出：
```
🎴 Found multiple matching cards:

[1] 🟡 Nature 2021 - PDAC multi-region analysis
    📊 Match: 94.5% | Quality: rare | Score: 0.89
    🔬 pancreas • pdac • 10x_3prime

[2] 🟢 Cell 2020 - PDAC immune landscape  
    📊 Match: 92.3% | Quality: uncommon | Score: 0.87
    🔬 pancreas • pdac • 10x_3prime

Select a card (number) or 'auto' for automatic selection: 
```

### 3. 筛选卡片

```python
# 查找所有 PDAC 相关的高质量卡片
pdac_cards = library.filter_cards(
    disease='pdac',
    min_rarity='rare',  # 只要稀有及以上
)

print(f"Found {len(pdac_cards)} high-quality PDAC cards")
```

### 4. 查看库统计

```python
library.print_library_info()
```

输出：
```
================================================================================
🎴 Card Library Statistics
================================================================================

Total Cards: 15

📊 Rarity Distribution:
   🔴 legendary   :   2
   🟣 epic        :   3
   🟡 rare        :   5
   🟢 uncommon    :   3
   🔵 common      :   2

🔬 Top Tissues:
   pancreas            :   5
   lung                :   4
   liver               :   3
   blood               :   2
   brain               :   1

🏥 Top Diseases:
   pdac                :   5
   nsclc               :   4
   hcc                 :   3
   healthy             :   2
   crc                 :   1

🧬 Top Platforms:
   10x_3prime          :   8
   10x_5prime          :   4
   smart_seq2          :   2
   visium              :   1
```

## 📋 构建增强卡片

### 方式 1: 在构建时设置属性

修改 `build_article_cards.py` 或创建新脚本：

```python
from scCard.auto_extract.enhanced_card import EnhancedArticleCard

# 创建卡片
card = EnhancedArticleCard(pdf_path="paper.pdf")

# 设置基本信息
card.update_metadata(
    title="Single-cell atlas of PDAC",
    journal="Nature",
    impact_factor=50.0,
    citations=250,
)

# 设置属性（关键！）
card.set_attributes(
    tissue='pancreas',
    disease='pdac',
    stage='adult',
    platform='10x_3prime',
    tags=['oncology', 'immunology', 'single_cell'],
)

# 设置数据量
card.metadata['cell_count'] = 50000
card.metadata['sample_count'] = 30

# 计算质量评分
card.calculate_quality()

# 设置适用场景
card.set_application_context(
    required={
        'tissue': ['pancreas'],
        'disease': ['pdac', 'cancer'],
    },
    recommended={
        'platform': ['10x_3prime', '10x_5prime'],
        'cell_count_range': [5000, 100000],
    },
    excluded={
        'tissue': ['blood'],  # 不适用于血液样本
    }
)

# 保存
card.save('.cache/article_cards')
```

### 方式 2: 使用 LLM 自动提取属性

```python
# 未来功能：让 LLM 自动提取这些信息
from scCard.auto_extract.agent import Claude3

agent = Claude3(pdf_path, config_path)
agent.extract_article_text()

# 提取属性
extract_prompt = """
From the article, extract the following information:
- Tissue type (e.g., pancreas, lung)
- Disease context (e.g., pdac, healthy)
- Developmental stage (e.g., adult, fetal)
- Sequencing platform (e.g., 10x_3prime, smart_seq2)
- Key tags (e.g., immunology, oncology)
- Cell count and sample count

Format as JSON.
"""

attributes = agent.chat(extract_prompt)
# 解析并设置到卡片
```

## 🎮 高级用法

### 场景 1: 按标签查找

```python
# 查找所有肿瘤免疫学相关的高质量卡片
cards = library.filter_cards(
    tags=['immunology', 'oncology'],
    min_rarity='rare'
)

print(f"Found {len(cards)} immuno-oncology cards:")
for card in cards:
    print(f"  {card.quality.get_rarity_emoji()} {card.metadata['title']}")
```

### 场景 2: 跨组织查找相似研究

```python
# 我在研究肺癌，但想参考 PDAC 的方法
context = {
    'tissue': 'lung',
    'disease': 'nsclc',  # 非小细胞肺癌
    'platform': '10x_3prime',
}

# 匹配时会找到 PDAC 卡片（都是癌症，相似度较高）
matched = match_cards(context, library.cards)

# 显示前5个
print_match_summary(matched, top_n=5)
```

### 场景 3: 组合多个卡片

```python
from scCard.auto_extract.card_matcher import match_cards

# 找到所有相关的卡片
matched = match_cards(my_data, library.cards)
top_3 = matched[:3]

print("Top 3 cards:")
for i, m in enumerate(top_3, 1):
    print(f"{i}. {m.card.metadata['title']} (score: {m.score:.2f})")

# 如果想综合多个卡片的建议
# 可以手动提取参数范围
def extract_parameter_range(matched_cards, param_name):
    values = []
    for m in matched_cards:
        # 从每个卡片提取参数
        # ...
        pass
    
    return {
        'min': min(values),
        'max': max(values),
        'median': np.median(values),
        'recommended': np.median(values),
    }
```

### 场景 4: 创建主题卡片集

```python
# 定义一个 PDAC 标准分析流程的卡片集
pdac_deck = {
    'main_reference': library.filter_cards(
        tissue='pancreas',
        disease='pdac',
        min_rarity='epic'
    )[0],
    
    'immune_annotation': library.filter_cards(
        tags=['immunology'],
        min_rarity='rare'
    )[0],
    
    'spatial_analysis': library.filter_cards(
        platform='visium',
        tissue='pancreas'
    )[0] if library.filter_cards(platform='visium') else None,
}

print("PDAC Analysis Deck:")
for role, card in pdac_deck.items():
    if card:
        print(f"  {role}: {card.metadata['title']}")
```

## 🔍 相似度计算详解

### 各维度相似度

```python
from scCard.auto_extract.card_matcher import (
    tissue_similarity,
    disease_similarity,
    platform_similarity,
    stage_similarity,
)

# 组织相似度
print(tissue_similarity('pancreas', 'pancreas'))      # 1.0 (完全匹配)
print(tissue_similarity('pancreas', 'liver'))         # 0.7 (同消化系统)
print(tissue_similarity('pancreas', 'brain'))         # 0.3 (不同系统)

# 疾病相似度
print(disease_similarity('pdac', 'pdac'))             # 1.0 (完全匹配)
print(disease_similarity('pdac', 'crc'))              # 0.8 (同为癌症-癌)
print(disease_similarity('pdac', 'leukemia'))         # 0.6 (都是癌症)
print(disease_similarity('pdac', 'healthy'))          # 0.4 (癌症vs健康)

# 平台相似度
print(platform_similarity('10x_3prime', '10x_3prime')) # 1.0
print(platform_similarity('10x_3prime', '10x_5prime')) # 0.8 (同家族)
print(platform_similarity('10x_3prime', 'smart_seq2')) # 0.3 (不同类型)
```

### 综合评分

```
最终得分 = 相似度 * 0.5 + 质量 * 0.3 + 推荐度 * 0.2

相似度 = Σ (维度相似度 * 维度权重)

默认权重：
- 组织: 30%
- 疾病: 25%
- 平台: 20%
- 阶段: 15%
- 细胞类型: 10%
```

## 💡 最佳实践

### 1. 构建卡片时设置完整属性

```python
# ✅ 好的做法
card.set_attributes(
    tissue='pancreas',
    disease='pdac',
    stage='adult',
    platform='10x_3prime',
    tags=['oncology', 'immunology'],
)
card.metadata.update({
    'impact_factor': 50.0,
    'citations': 250,
    'cell_count': 50000,
})
card.calculate_quality()

# ❌ 不好的做法 - 缺少关键属性
card.metadata['title'] = "Some paper"
# 没有设置 tissue, disease 等，无法正确匹配
```

### 2. 定期更新质量评分

```python
# 定期更新引用数
card.metadata['citations'] = get_latest_citations(card.metadata['doi'])
card.calculate_quality()
card.save('.cache/article_cards')
```

### 3. 使用合适的匹配策略

```python
# 场景 1: 批量处理，自动选择
if batch_mode:
    card = library.find_best_card(context, interactive=False)

# 场景 2: 重要分析，用户确认
elif important_analysis:
    card = library.find_best_card(context, interactive=True, threshold=0.1)

# 场景 3: 探索性分析，查看所有选项
else:
    matched = match_cards(context, library.cards)
    print_match_summary(matched, top_n=10)
    # 让用户选择
```

### 4. 处理找不到匹配的情况

```python
try:
    card = library.find_best_card(context)
    if card:
        use_card(card)
    else:
        # 降级到全文模式
        logging.warning("No matching card found, using full-text mode")
        extract_from_pdf(pdf_path)
except Exception as e:
    logging.error(f"Card matching failed: {e}")
    # 降级处理
```

## 🎯 实际案例

### 案例 1: 多中心 PDAC 研究

```python
# 有 3 个中心的 PDAC 数据，都是 10X 平台
centers = ['center_A', 'center_B', 'center_C']

for center in centers:
    context = {
        'tissue': 'pancreas',
        'disease': 'pdac',
        'platform': '10x_3prime',
        'center': center,  # 可以添加额外信息
    }
    
    # 自动为每个中心找最佳卡片
    card = library.find_best_card(context)
    
    # 所有中心可能都匹配到同一个高质量卡片
    print(f"{center}: {card.metadata['title']}")
```

### 案例 2: 跨疾病比较

```python
# 比较不同癌症中的免疫微环境
diseases = ['pdac', 'nsclc', 'crc', 'hcc']

for disease in diseases:
    context = {
        'disease': disease,
        'tags': ['immunology'],
        'platform': '10x_3prime',
    }
    
    card = library.find_best_card(context)
    if card:
        print(f"{disease}: {card.metadata['title']}")
        analyze_with_card(card)
```

### 案例 3: 方法学演进

```python
# 比较不同年份的方法推荐
years = [2018, 2019, 2020, 2021, 2022]

for year in years:
    cards = [c for c in library.cards 
             if c.metadata.get('year') == year
             and c.attributes.disease == 'pdac']
    
    if cards:
        best = max(cards, key=lambda c: c.quality.score)
        print(f"{year}: {best.metadata['title']}")
        print(f"  Quality: {best.quality.rarity}")
        print(f"  Filtering: {best.methodology.get('filtering', 'N/A')}")
```

## 📊 性能考虑

### 匹配速度

```python
import time

# 匹配 100 张卡片通常 < 0.1 秒
start = time.time()
matched = match_cards(context, library.cards)
print(f"Matched {len(library.cards)} cards in {time.time() - start:.3f}s")
```

### 内存使用

```python
# 100 张增强卡片约占用 5-10 MB 内存
import sys

print(f"Library size: {len(library.cards)} cards")
print(f"Memory: {sys.getsizeof(library.cards) / 1024 / 1024:.1f} MB")
```

## 🔄 与现有流程集成

### 在 auto_extract 中使用

```python
# 修改 auto_extract.py
from scCard.auto_extract.enhanced_card import CardLibrary

def auto_extract(adata_path, pdf_path, ...):
    # 尝试智能匹配卡片
    library = CardLibrary()
    
    # 从 adata 推断上下文
    context = infer_context_from_adata(adata)
    
    # 匹配最佳卡片
    card = library.find_best_card(context)
    
    if card:
        logging.info(f"🎴 Using matched card: {card.metadata['title']}")
        logging.info(f"   Match score: {card.similarity:.1%}")
        # 使用卡片进行分析
    else:
        logging.info("📄 No matching card, using full-text mode")
        # 使用全文
```

## 📚 总结

卡片匹配系统提供了：

1. ✅ **智能选择** - 自动找到最合适的卡片
2. ✅ **场景区分** - 精确匹配 tissue-disease-platform 组合
3. ✅ **质量保证** - 基于期刊、引用、数据规模评估
4. ✅ **灵活策略** - 自动/交互/筛选多种模式
5. ✅ **易于集成** - 简单 API，无缝集成现有流程

下一步：查看 [CARD_CLASSIFICATION_SYSTEM.md](CARD_CLASSIFICATION_SYSTEM.md) 了解技术细节。

