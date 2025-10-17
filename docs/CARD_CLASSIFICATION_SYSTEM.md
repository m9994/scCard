# 文献卡片分类与匹配系统

## 问题背景

### 当前问题

1. **多卡片冲突**: 
   - 不同文献对同一组织/疾病给出不同的处理参数
   - 例如：两篇 PDAC 文献可能推荐不同的过滤阈值

2. **场景差异**:
   - 肿瘤组织中的 T 细胞 vs 外周血中的 T 细胞
   - 成人组织 vs 胚胎组织
   - 10X Genomics vs Smart-seq2

3. **缺少分类体系**:
   - 无法快速找到适合当前场景的卡片
   - 无法处理卡片优先级和质量评估

## 解决方案：卡牌式分类系统

参考游戏王（Yu-Gi-Oh）和万智牌（Magic: The Gathering）的设计思路：

### 核心设计理念

```
游戏卡牌系统                    文献卡片系统
─────────────────────────────────────────────────
卡片类型 (Type)          →      数据类型、文献类型
卡片属性 (Attribute)     →      组织、疾病、平台
卡片等级 (Level/Rarity)  →      质量评分、引用数
卡片效果 (Effect)        →      方法学、参数推荐
召唤条件 (Condition)     →      适用场景、数据特征
卡片标签 (Tags)          →      主题标签、关键词
组合套牌 (Deck)          →      卡片集合、主题库
```

## 卡片分类系统设计

### 1. 卡片类型（Card Type）

#### 主类型
- **🔬 Experimental** - 实验研究型
  - `single_dataset` - 单数据集研究
  - `multi_dataset` - 多数据集整合研究
  - `atlas` - 细胞图谱型研究

- **📚 Review** - 综述型
  - `systematic_review` - 系统综述
  - `methods_review` - 方法综述

- **🛠️ Methods** - 方法型
  - `computational_method` - 计算方法
  - `experimental_protocol` - 实验方案

#### 子类型（基于复杂度）
- `⭐ Simple` - 简单（单一方法，清晰参数）
- `⭐⭐ Medium` - 中等（多个方法，部分参数）
- `⭐⭐⭐ Complex` - 复杂（多数据集，复杂分析）

### 2. 卡片属性（Card Attributes）

#### 生物学属性（类似游戏卡牌的元素属性）

```python
# 主要维度
BioAttributes = {
    # 组织系统 (Tissue System)
    "tissue": {
        "🫀 cardiovascular": ["heart", "blood_vessel", "endothelium"],
        "🧠 nervous": ["brain", "spinal_cord", "peripheral_nerve"],
        "💪 musculoskeletal": ["muscle", "bone", "cartilage"],
        "🫁 respiratory": ["lung", "trachea", "bronchus"],
        "🍔 digestive": ["stomach", "intestine", "liver", "pancreas"],
        "🩸 immune": ["blood", "lymph_node", "spleen", "thymus"],
        "🧬 reproductive": ["testis", "ovary", "uterus"],
        # ... more
    },
    
    # 疾病类型 (Disease Type)
    "disease": {
        "🎗️ cancer": {
            "carcinoma": ["pdac", "nsclc", "crc"],
            "sarcoma": ["osteosarcoma", "liposarcoma"],
            "hematologic": ["leukemia", "lymphoma"],
        },
        "🔥 inflammatory": ["ibd", "arthritis", "dermatitis"],
        "🧬 genetic": ["monogenic", "complex"],
        "🦠 infectious": ["viral", "bacterial", "fungal"],
        "⚡ metabolic": ["diabetes", "obesity"],
        "healthy": ["normal", "control"],
    },
    
    # 发育阶段 (Developmental Stage)
    "stage": {
        "🐣 embryonic": ["early", "mid", "late"],
        "👶 fetal": ["trimester_1", "trimester_2", "trimester_3"],
        "🧒 pediatric": ["infant", "child", "adolescent"],
        "🧑 adult": ["young", "middle", "elderly"],
    },
    
    # 技术平台 (Technology Platform)
    "platform": {
        "droplet": ["10x_3prime", "10x_5prime", "drop_seq"],
        "plate": ["smart_seq2", "smart_seq3"],
        "spatial": ["visium", "slide_seq", "merfish"],
        "multiome": ["10x_multiome", "tea_seq"],
    }
}
```

### 3. 卡片标签（Card Tags）

多层次标签系统：

```python
CardTags = {
    # 主题标签 (Theme Tags)
    "theme": [
        "immunology",
        "oncology", 
        "neuroscience",
        "development",
        "regeneration",
    ],
    
    # 细胞类型标签 (Cell Type Tags)
    "cell_types": [
        "t_cell", "b_cell", "nk_cell",
        "macrophage", "dendritic_cell",
        "epithelial", "fibroblast",
        "endothelial", "neuron",
    ],
    
    # 方法标签 (Method Tags)
    "methods": [
        "trajectory",
        "differential_expression",
        "cell_cell_interaction",
        "spatial_analysis",
        "integration",
    ],
    
    # 特色标签 (Feature Tags)
    "features": [
        "high_resolution",      # 高分辨率
        "large_scale",          # 大规模
        "rare_cell",            # 稀有细胞
        "time_series",          # 时间序列
        "patient_derived",      # 患者来源
    ]
}
```

### 4. 卡片质量评分（Card Quality/Rarity）

类似游戏卡牌的稀有度系统：

```
🔵 Common (普通)
  - 一般期刊
  - 基础数据集
  - 标准方法
  
🟢 Uncommon (常见)
  - 较好期刊
  - 中等规模数据
  - 改进方法
  
🟡 Rare (稀有)
  - 优秀期刊 (IF > 10)
  - 大规模数据
  - 创新方法
  
🟣 Epic (史诗)
  - 顶级期刊 (Nature, Science, Cell)
  - 图谱级数据
  - 突破性方法
  
🔴 Legendary (传奇)
  - CNS 主刊 + 高引用 (>500)
  - 里程碑研究
  - 标准化方案
```

评分标准：

```python
def calculate_quality_score(card) -> tuple[int, str]:
    """
    计算卡片质量评分
    
    Returns:
        (score, rarity_level)
    """
    score = 0
    
    # 期刊影响因子 (0-30分)
    if_score = min(30, card.metadata.get('impact_factor', 0) * 2)
    score += if_score
    
    # 引用次数 (0-25分)
    citations = card.metadata.get('citations', 0)
    citation_score = min(25, citations / 20)  # 500引用 = 25分
    score += citation_score
    
    # 数据规模 (0-20分)
    cell_count = card.metadata.get('cell_count', 0)
    if cell_count > 100000:
        score += 20
    elif cell_count > 50000:
        score += 15
    elif cell_count > 10000:
        score += 10
    
    # 方法创新性 (0-15分) - 需人工标注或AI评估
    score += card.metadata.get('innovation_score', 0)
    
    # 数据质量 (0-10分)
    if card.metadata.get('has_validation', False):
        score += 5
    if card.metadata.get('has_replication', False):
        score += 5
    
    # 确定稀有度
    if score >= 80:
        rarity = "legendary"
    elif score >= 60:
        rarity = "epic"
    elif score >= 40:
        rarity = "rare"
    elif score >= 20:
        rarity = "uncommon"
    else:
        rarity = "common"
    
    return score, rarity
```

### 5. 适用场景（Application Context）

定义卡片的"召唤条件"，即什么情况下适合使用这张卡片：

```python
ApplicationContext = {
    # 必需条件 (Required)
    "required": {
        "tissue": ["pancreas"],           # 必须是胰腺组织
        "disease": ["cancer"],            # 必须是癌症
        "platform": ["10x_3prime"],       # 必须是10X 3'端测序
    },
    
    # 推荐条件 (Recommended)
    "recommended": {
        "cell_count_range": [5000, 50000],  # 推荐细胞数范围
        "has_batch_effect": True,           # 是否有批次效应
        "sample_type": "tumor",             # 样本类型
    },
    
    # 排除条件 (Excluded)
    "excluded": {
        "tissue": ["blood"],              # 不适用于血液
        "platform": ["spatial"],          # 不适用于空间转录组
    },
    
    # 相似度权重 (Similarity Weights)
    "weights": {
        "tissue": 0.3,      # 组织匹配权重
        "disease": 0.25,    # 疾病匹配权重
        "platform": 0.2,    # 平台匹配权重
        "stage": 0.15,      # 发育阶段权重
        "cell_types": 0.1,  # 细胞类型权重
    }
}
```

## 卡片匹配算法

### 智能匹配流程

```python
def match_cards(user_data_context, card_library) -> List[RankedCard]:
    """
    为用户数据匹配最合适的卡片
    
    Args:
        user_data_context: 用户数据的特征信息
        card_library: 卡片库
    
    Returns:
        排序后的卡片列表（带匹配分数）
    """
    ranked_cards = []
    
    for card in card_library:
        # 1. 检查排除条件
        if is_excluded(card, user_data_context):
            continue
        
        # 2. 检查必需条件
        required_score = check_required(card, user_data_context)
        if required_score < 0.8:  # 必需条件匹配度 < 80%，跳过
            continue
        
        # 3. 计算相似度分数
        similarity_score = calculate_similarity(card, user_data_context)
        
        # 4. 计算质量分数
        quality_score, rarity = calculate_quality_score(card)
        
        # 5. 计算推荐条件匹配度
        recommendation_score = check_recommended(card, user_data_context)
        
        # 6. 综合得分
        final_score = (
            similarity_score * 0.5 +      # 相似度最重要
            quality_score / 100 * 0.3 +   # 质量次之
            recommendation_score * 0.2     # 推荐条件
        )
        
        ranked_cards.append({
            'card': card,
            'score': final_score,
            'similarity': similarity_score,
            'quality': quality_score,
            'rarity': rarity,
            'details': {
                'required_match': required_score,
                'recommended_match': recommendation_score,
            }
        })
    
    # 按分数排序
    ranked_cards.sort(key=lambda x: x['score'], reverse=True)
    
    return ranked_cards
```

### 相似度计算

```python
def calculate_similarity(card, context) -> float:
    """
    计算卡片与用户数据的相似度
    
    使用加权多维相似度计算
    """
    weights = card.context.get('weights', DEFAULT_WEIGHTS)
    scores = {}
    
    # 1. 组织相似度
    scores['tissue'] = tissue_similarity(
        card.attributes['tissue'],
        context['tissue']
    )
    
    # 2. 疾病相似度
    scores['disease'] = disease_similarity(
        card.attributes['disease'],
        context['disease']
    )
    
    # 3. 平台相似度
    scores['platform'] = platform_similarity(
        card.attributes['platform'],
        context['platform']
    )
    
    # 4. 发育阶段相似度
    scores['stage'] = stage_similarity(
        card.attributes['stage'],
        context['stage']
    )
    
    # 5. 细胞类型重叠度
    scores['cell_types'] = cell_type_overlap(
        card.cell_types,
        context.get('expected_cell_types', [])
    )
    
    # 加权平均
    final_score = sum(
        scores[key] * weights.get(key, 0)
        for key in scores
    )
    
    return final_score


def tissue_similarity(tissue1, tissue2) -> float:
    """
    组织相似度计算
    
    使用层次化相似度：
    - 完全匹配: 1.0
    - 同一系统: 0.7
    - 不同系统: 0.3
    """
    if tissue1 == tissue2:
        return 1.0
    
    # 检查是否在同一系统
    if same_tissue_system(tissue1, tissue2):
        return 0.7
    
    # 特殊情况：肿瘤组织与正常组织
    if is_tumor_normal_pair(tissue1, tissue2):
        return 0.6
    
    return 0.3
```

## 冲突解决策略

### 策略 1: 智能选择（默认）

自动选择最匹配的卡片：

```python
def auto_select_card(context, cards) -> ArticleCard:
    """自动选择最佳卡片"""
    ranked = match_cards(context, cards)
    
    if not ranked:
        raise NoMatchingCardError("No suitable card found")
    
    best_card = ranked[0]
    
    # 记录选择理由
    logging.info(f"Selected card: {best_card['card'].metadata['title']}")
    logging.info(f"Match score: {best_card['score']:.2f}")
    logging.info(f"Quality: {best_card['rarity']}")
    
    return best_card['card']
```

### 策略 2: 用户选择（交互模式）

当多个卡片得分接近时，让用户选择：

```python
def interactive_select_card(context, cards, threshold=0.1) -> ArticleCard:
    """
    交互式卡片选择
    
    当前N名卡片得分差异 < threshold 时，让用户选择
    """
    ranked = match_cards(context, cards)
    
    # 找出得分接近的卡片
    top_score = ranked[0]['score']
    candidates = [
        r for r in ranked 
        if r['score'] >= top_score - threshold
    ]
    
    if len(candidates) == 1:
        return candidates[0]['card']
    
    # 显示候选卡片
    print("\n🎴 Found multiple matching cards:\n")
    for i, cand in enumerate(candidates, 1):
        card = cand['card']
        print(f"[{i}] {card.metadata['title']}")
        print(f"    📊 Match: {cand['similarity']:.1%} | "
              f"Quality: {cand['rarity']} | "
              f"Score: {cand['score']:.2f}")
        print(f"    🔬 {card.attributes['tissue']} | "
              f"{card.attributes['disease']} | "
              f"{card.attributes['platform']}")
        print()
    
    # 用户选择
    while True:
        try:
            choice = int(input("Select a card (number): "))
            if 1 <= choice <= len(candidates):
                return candidates[choice - 1]['card']
        except (ValueError, IndexError):
            print("Invalid choice, please try again")
```

### 策略 3: 融合策略

合并多个卡片的信息：

```python
def merge_cards(cards, weights=None) -> ArticleCard:
    """
    合并多个卡片的信息
    
    适用场景：
    - 多个高质量卡片得分接近
    - 用户想综合多篇文献的建议
    """
    if weights is None:
        weights = [1.0 / len(cards)] * len(cards)
    
    merged_card = ArticleCard()
    merged_card.metadata['title'] = "Merged Card"
    merged_card.metadata['source_cards'] = [c.card_id for c in cards]
    
    # 合并方法学（使用投票或加权平均）
    merged_card.methodology = merge_methodology(cards, weights)
    
    # 合并细胞类型（取并集）
    all_cell_types = set()
    for card in cards:
        all_cell_types.update(card.get_all_cell_types())
    merged_card.common['cell_types'] = list(all_cell_types)
    
    # 合并标记基因（保留高频标记）
    merged_card.markers = merge_markers(cards, weights)
    
    return merged_card
```

### 策略 4: 参数范围推荐

当卡片冲突时，给出参数范围而非单一值：

```python
def get_parameter_range(cards, param_name) -> dict:
    """
    从多个卡片中提取参数范围
    
    Returns:
        {
            'min': ...,
            'max': ...,
            'median': ...,
            'recommended': ...,
            'distribution': [...]
        }
    """
    values = []
    for card in cards:
        param_value = extract_parameter(card, param_name)
        if param_value is not None:
            values.append(param_value)
    
    if not values:
        return None
    
    return {
        'min': min(values),
        'max': max(values),
        'median': np.median(values),
        'recommended': np.median(values),  # 或使用加权中位数
        'distribution': values,
        'n_sources': len(values),
    }
```

## 卡片集合（Card Deck）

类似游戏卡牌的套牌系统，创建主题卡片集合：

### 预定义卡片集

```python
PREDEFINED_DECKS = {
    "pdac_standard": {
        "name": "PDAC Standard Deck",
        "description": "Standard pipeline for PDAC analysis",
        "cards": [
            "card_pdac_nature2021",     # 主要参考
            "card_pdac_cell2020",       # 备选
            "card_immune_cancer2019",   # 免疫细胞注释
        ],
        "priority": [1, 2, 3],
    },
    
    "tumor_immune": {
        "name": "Tumor Immunology Deck",
        "description": "Focus on tumor-immune interactions",
        "cards": [
            "card_tcell_nature2018",
            "card_myeloid_cell2019",
            "card_nk_immunity2020",
        ],
    },
    
    "development_atlas": {
        "name": "Developmental Atlas Deck",
        "description": "For developmental biology studies",
        "cards": [
            "card_embryo_science2019",
            "card_organogenesis_nature2020",
        ],
    },
}
```

### 自定义卡片集

```python
class CardDeck:
    """卡片集合管理"""
    
    def __init__(self, name: str):
        self.name = name
        self.cards: List[ArticleCard] = []
        self.priority: List[int] = []
        self.context_filter = {}
    
    def add_card(self, card: ArticleCard, priority: int = 1):
        """添加卡片到集合"""
        self.cards.append(card)
        self.priority.append(priority)
    
    def select_best_card(self, context) -> ArticleCard:
        """从集合中选择最佳卡片"""
        # 按优先级和相似度排序
        ranked = []
        for card, priority in zip(self.cards, self.priority):
            similarity = calculate_similarity(card, context)
            score = similarity * 0.7 + (priority / 10) * 0.3
            ranked.append((score, card))
        
        ranked.sort(reverse=True)
        return ranked[0][1]
```

## 实际使用示例

### 示例 1: 自动匹配

```python
# 用户数据上下文
my_data_context = {
    'tissue': 'pancreas',
    'disease': 'pdac',
    'platform': '10x_3prime',
    'stage': 'adult',
    'cell_count': 15000,
    'has_batch_effect': True,
}

# 自动匹配最佳卡片
card_library = load_card_library('.cache/article_cards')
best_card = auto_select_card(my_data_context, card_library)

print(f"Selected: {best_card.metadata['title']}")
print(f"Rarity: {best_card.quality['rarity']}")
```

### 示例 2: 按标签筛选

```python
# 查找所有肿瘤免疫相关的高质量卡片
cards = filter_cards(
    library=card_library,
    tags=['immunology', 'oncology'],
    min_rarity='rare',
    tissue='tumor',
)

print(f"Found {len(cards)} matching cards")
```

### 示例 3: 使用卡片集

```python
# 加载预定义卡片集
pdac_deck = load_deck('pdac_standard')

# 从卡片集中选择最佳卡片
best_card = pdac_deck.select_best_card(my_data_context)
```

### 示例 4: 处理冲突

```python
# 找到多个匹配的卡片
matched_cards = match_cards(my_data_context, card_library)
top_3 = matched_cards[:3]

print("Top 3 matching cards:")
for i, match in enumerate(top_3, 1):
    print(f"{i}. {match['card'].metadata['title']}")
    print(f"   Score: {match['score']:.2f} | Rarity: {match['rarity']}")

# 让用户选择或自动融合
if top_3[0]['score'] - top_3[1]['score'] < 0.1:
    # 得分接近，让用户选择
    selected = interactive_select_card(my_data_context, card_library)
else:
    # 明显最优，自动选择
    selected = top_3[0]['card']
```

## 下一步实施计划

### Phase 1: 基础框架（立即实施）
- ✅ 扩展 ArticleCard 类，添加属性、标签、质量评分
- ✅ 实现基本的匹配算法
- ✅ 创建卡片分类和检索工具

### Phase 2: 智能匹配（短期）
- ⏳ 实现完整的相似度计算
- ⏳ 添加交互式选择模式
- ⏳ 实现参数范围推荐

### Phase 3: 高级功能（中期）
- ⏳ 卡片融合策略
- ⏳ 卡片集合管理
- ⏳ 质量自动评估

### Phase 4: 智能化（长期）
- ⏳ 使用 LLM 自动提取卡片属性
- ⏳ 基于用户反馈的自适应匹配
- ⏳ 卡片推荐系统

## 总结

这个卡片分类和匹配系统：

1. **解决冲突**: 通过智能匹配选择最合适的卡片
2. **场景区分**: 使用多维属性精确描述适用场景
3. **质量保证**: 基于多个维度评估卡片质量
4. **灵活使用**: 支持自动、交互、融合等多种策略
5. **易于扩展**: 模块化设计，便于添加新的分类维度

参考游戏卡牌的设计理念，让文献卡片系统更加结构化、可管理、智能化！

