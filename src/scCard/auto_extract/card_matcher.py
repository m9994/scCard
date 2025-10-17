"""
Card Matching and Classification System

Implements a game-card-inspired classification and matching system
for article cards, solving the problem of multiple/conflicting cards.
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import logging
from dataclasses import dataclass, field


# ============================================================================
# Card Attributes and Tags System
# ============================================================================

# 生物学属性层次结构
BIO_ATTRIBUTES = {
    "tissue_system": {
        "cardiovascular": ["heart", "blood_vessel", "endothelium"],
        "nervous": ["brain", "spinal_cord", "peripheral_nerve"],
        "musculoskeletal": ["muscle", "bone", "cartilage"],
        "respiratory": ["lung", "trachea", "bronchus"],
        "digestive": ["stomach", "intestine", "liver", "pancreas", "esophagus"],
        "immune": ["blood", "lymph_node", "spleen", "thymus", "bone_marrow"],
        "reproductive": ["testis", "ovary", "uterus", "prostate"],
        "integumentary": ["skin", "hair", "nail"],
        "endocrine": ["thyroid", "adrenal", "pituitary"],
    },
    
    "disease_category": {
        "cancer": {
            "carcinoma": ["pdac", "nsclc", "crc", "brca", "hcc"],
            "sarcoma": ["osteosarcoma", "liposarcoma"],
            "hematologic": ["leukemia", "lymphoma", "myeloma"],
        },
        "inflammatory": ["ibd", "arthritis", "dermatitis", "colitis"],
        "genetic": ["monogenic", "complex"],
        "infectious": ["viral", "bacterial", "fungal"],
        "metabolic": ["diabetes", "obesity", "nafld"],
        "autoimmune": ["lupus", "ms", "t1d"],
        "healthy": ["normal", "control"],
    },
    
    "platform_family": {
        "droplet": ["10x_3prime", "10x_5prime", "10x_multiome", "drop_seq", "indrops"],
        "plate": ["smart_seq2", "smart_seq3", "cel_seq2"],
        "spatial": ["visium", "slide_seq", "merfish", "seqfish", "cosmx"],
        "multiome": ["10x_multiome", "tea_seq", "share_seq"],
        "probe": ["fish", "merfish", "seqfish"],
    }
}


@dataclass
class CardAttributes:
    """卡片属性（类似游戏卡牌的属性）"""
    
    # 主要生物学属性
    tissue: str = ""
    tissue_system: str = ""  # 自动推断
    
    disease: str = ""
    disease_category: str = ""  # 自动推断
    
    stage: str = ""  # embryonic, fetal, pediatric, adult
    
    platform: str = ""
    platform_family: str = ""  # 自动推断
    
    # 标签
    tags: List[str] = field(default_factory=list)
    
    # 元数据
    cell_types: List[str] = field(default_factory=list)
    sample_count: int = 0
    cell_count: int = 0
    
    def infer_categories(self):
        """自动推断类别"""
        # 推断组织系统
        for system, tissues in BIO_ATTRIBUTES["tissue_system"].items():
            if self.tissue.lower() in tissues:
                self.tissue_system = system
                break
        
        # 推断疾病类别
        for category, diseases in BIO_ATTRIBUTES["disease_category"].items():
            if isinstance(diseases, dict):
                for subcategory, disease_list in diseases.items():
                    if self.disease.lower() in disease_list:
                        self.disease_category = f"{category}.{subcategory}"
                        break
            elif isinstance(diseases, list):
                if self.disease.lower() in diseases:
                    self.disease_category = category
                    break
        
        # 推断平台家族
        for family, platforms in BIO_ATTRIBUTES["platform_family"].items():
            if self.platform.lower() in platforms:
                self.platform_family = family
                break


@dataclass
class CardQuality:
    """卡片质量评分（类似游戏卡牌的稀有度）"""
    
    score: float = 0.0  # 0-100
    rarity: str = "common"  # common, uncommon, rare, epic, legendary
    
    # 评分组成
    journal_score: float = 0.0
    citation_score: float = 0.0
    data_score: float = 0.0
    innovation_score: float = 0.0
    quality_score: float = 0.0
    
    def calculate(self, metadata: dict):
        """计算质量评分"""
        # 期刊影响因子 (0-30分)
        impact_factor = metadata.get('impact_factor', 0)
        self.journal_score = min(30, impact_factor * 2)
        
        # 引用次数 (0-25分)
        citations = metadata.get('citations', 0)
        self.citation_score = min(25, citations / 20)
        
        # 数据规模 (0-20分)
        cell_count = metadata.get('cell_count', 0)
        if cell_count > 100000:
            self.data_score = 20
        elif cell_count > 50000:
            self.data_score = 15
        elif cell_count > 10000:
            self.data_score = 10
        elif cell_count > 5000:
            self.data_score = 5
        
        # 方法创新性 (0-15分)
        self.innovation_score = metadata.get('innovation_score', 0)
        
        # 数据质量 (0-10分)
        if metadata.get('has_validation', False):
            self.quality_score += 5
        if metadata.get('has_replication', False):
            self.quality_score += 5
        
        # 总分
        self.score = (
            self.journal_score + 
            self.citation_score + 
            self.data_score + 
            self.innovation_score + 
            self.quality_score
        )
        
        # 确定稀有度
        if self.score >= 80:
            self.rarity = "legendary"
        elif self.score >= 60:
            self.rarity = "epic"
        elif self.score >= 40:
            self.rarity = "rare"
        elif self.score >= 20:
            self.rarity = "uncommon"
        else:
            self.rarity = "common"
    
    def get_rarity_emoji(self) -> str:
        """获取稀有度表情符号"""
        rarity_emojis = {
            "common": "🔵",
            "uncommon": "🟢",
            "rare": "🟡",
            "epic": "🟣",
            "legendary": "🔴"
        }
        return rarity_emojis.get(self.rarity, "⚪")


@dataclass
class ApplicationContext:
    """适用场景（类似游戏卡牌的召唤条件）"""
    
    # 必需条件
    required: Dict[str, List[str]] = field(default_factory=dict)
    
    # 推荐条件
    recommended: Dict = field(default_factory=dict)
    
    # 排除条件
    excluded: Dict[str, List[str]] = field(default_factory=dict)
    
    # 相似度权重
    weights: Dict[str, float] = field(default_factory=lambda: {
        "tissue": 0.3,
        "disease": 0.25,
        "platform": 0.2,
        "stage": 0.15,
        "cell_types": 0.1,
    })


# ============================================================================
# Similarity Calculation
# ============================================================================

def tissue_similarity(tissue1: str, tissue2: str) -> float:
    """
    计算组织相似度
    
    规则:
    - 完全匹配: 1.0
    - 同一系统: 0.7
    - 肿瘤-正常对: 0.6
    - 其他: 0.3
    """
    if not tissue1 or not tissue2:
        return 0.0
    
    tissue1 = tissue1.lower()
    tissue2 = tissue2.lower()
    
    if tissue1 == tissue2:
        return 1.0
    
    # 检查是否在同一系统
    system1 = get_tissue_system(tissue1)
    system2 = get_tissue_system(tissue2)
    
    if system1 and system1 == system2:
        return 0.7
    
    # 肿瘤-正常对（例如：tumor_pancreas vs pancreas）
    if ('tumor' in tissue1 and tissue2 in tissue1) or \
       ('tumor' in tissue2 and tissue1 in tissue2):
        return 0.6
    
    return 0.3


def get_tissue_system(tissue: str) -> Optional[str]:
    """获取组织所属系统"""
    for system, tissues in BIO_ATTRIBUTES["tissue_system"].items():
        if tissue in tissues:
            return system
    return None


def disease_similarity(disease1: str, disease2: str) -> float:
    """计算疾病相似度"""
    if not disease1 or not disease2:
        return 0.0
    
    disease1 = disease1.lower()
    disease2 = disease2.lower()
    
    if disease1 == disease2:
        return 1.0
    
    # 检查是否在同一类别
    cat1 = get_disease_category(disease1)
    cat2 = get_disease_category(disease2)
    
    if cat1 and cat1 == cat2:
        # 同一亚类
        if '.' in cat1:
            return 0.8
        # 同一大类
        return 0.6
    
    # cancer vs healthy
    if (disease1 == 'healthy' and 'cancer' in cat2) or \
       (disease2 == 'healthy' and 'cancer' in cat1):
        return 0.4
    
    return 0.2


def get_disease_category(disease: str) -> Optional[str]:
    """获取疾病类别"""
    for category, diseases in BIO_ATTRIBUTES["disease_category"].items():
        if isinstance(diseases, dict):
            for subcategory, disease_list in diseases.items():
                if disease in disease_list:
                    return f"{category}.{subcategory}"
        elif isinstance(diseases, list):
            if disease in diseases:
                return category
    return None


def platform_similarity(platform1: str, platform2: str) -> float:
    """计算平台相似度"""
    if not platform1 or not platform2:
        return 0.0
    
    platform1 = platform1.lower()
    platform2 = platform2.lower()
    
    if platform1 == platform2:
        return 1.0
    
    # 检查是否在同一家族
    family1 = get_platform_family(platform1)
    family2 = get_platform_family(platform2)
    
    if family1 and family1 == family2:
        return 0.8
    
    # droplet 之间、plate 之间有一定相似性
    if family1 in ['droplet', 'plate'] and family1 == family2:
        return 0.7
    
    return 0.3


def get_platform_family(platform: str) -> Optional[str]:
    """获取平台家族"""
    for family, platforms in BIO_ATTRIBUTES["platform_family"].items():
        if platform in platforms:
            return family
    return None


def stage_similarity(stage1: str, stage2: str) -> float:
    """计算发育阶段相似度"""
    if not stage1 or not stage2:
        return 0.5  # 缺失时返回中等相似度
    
    stage1 = stage1.lower()
    stage2 = stage2.lower()
    
    if stage1 == stage2:
        return 1.0
    
    # 相邻阶段
    adjacent_stages = [
        ('embryonic', 'fetal'),
        ('fetal', 'pediatric'),
        ('pediatric', 'adult'),
    ]
    
    for s1, s2 in adjacent_stages:
        if (stage1 == s1 and stage2 == s2) or (stage1 == s2 and stage2 == s1):
            return 0.6
    
    return 0.3


def cell_type_overlap(types1: List[str], types2: List[str]) -> float:
    """计算细胞类型重叠度"""
    if not types1 or not types2:
        return 0.5  # 缺失时返回中等值
    
    set1 = set(t.lower() for t in types1)
    set2 = set(t.lower() for t in types2)
    
    if not set1 or not set2:
        return 0.5
    
    intersection = set1 & set2
    union = set1 | set2
    
    # Jaccard 相似度
    return len(intersection) / len(union) if union else 0.0


def calculate_similarity(card_attrs: CardAttributes, 
                        context: Dict,
                        weights: Dict[str, float]) -> float:
    """
    计算卡片与用户数据的综合相似度
    
    Args:
        card_attrs: 卡片属性
        context: 用户数据上下文
        weights: 各维度权重
    
    Returns:
        相似度分数 (0-1)
    """
    scores = {}
    
    # 1. 组织相似度
    scores['tissue'] = tissue_similarity(
        card_attrs.tissue,
        context.get('tissue', '')
    )
    
    # 2. 疾病相似度
    scores['disease'] = disease_similarity(
        card_attrs.disease,
        context.get('disease', '')
    )
    
    # 3. 平台相似度
    scores['platform'] = platform_similarity(
        card_attrs.platform,
        context.get('platform', '')
    )
    
    # 4. 发育阶段相似度
    scores['stage'] = stage_similarity(
        card_attrs.stage,
        context.get('stage', '')
    )
    
    # 5. 细胞类型重叠度
    scores['cell_types'] = cell_type_overlap(
        card_attrs.cell_types,
        context.get('expected_cell_types', [])
    )
    
    # 加权平均
    final_score = sum(
        scores[key] * weights.get(key, 0)
        for key in scores
    )
    
    return final_score


# ============================================================================
# Card Matching
# ============================================================================

@dataclass
class MatchedCard:
    """匹配结果"""
    card: any  # ArticleCard
    score: float
    similarity: float
    quality_score: float
    rarity: str
    details: Dict = field(default_factory=dict)
    
    def __repr__(self):
        return (f"MatchedCard(score={self.score:.2f}, "
                f"similarity={self.similarity:.2f}, "
                f"rarity={self.rarity})")


def check_required(card_attrs: CardAttributes, 
                  context: Dict,
                  required: Dict[str, List[str]]) -> float:
    """
    检查必需条件匹配度
    
    Returns:
        匹配度 (0-1)
    """
    if not required:
        return 1.0
    
    matches = 0
    total = 0
    
    for key, values in required.items():
        total += 1
        card_value = getattr(card_attrs, key, None)
        if card_value and card_value.lower() in [v.lower() for v in values]:
            matches += 1
    
    return matches / total if total > 0 else 1.0


def check_excluded(card_attrs: CardAttributes,
                  context: Dict,
                  excluded: Dict[str, List[str]]) -> bool:
    """
    检查排除条件
    
    Returns:
        True if excluded, False otherwise
    """
    if not excluded:
        return False
    
    for key, values in excluded.items():
        card_value = getattr(card_attrs, key, None)
        if card_value and card_value.lower() in [v.lower() for v in values]:
            return True
    
    return False


def check_recommended(card_attrs: CardAttributes,
                     context: Dict,
                     recommended: Dict) -> float:
    """
    检查推荐条件匹配度
    
    Returns:
        匹配度 (0-1)
    """
    if not recommended:
        return 1.0
    
    scores = []
    
    # 检查细胞数范围
    if 'cell_count_range' in recommended:
        min_cells, max_cells = recommended['cell_count_range']
        card_cells = card_attrs.cell_count
        context_cells = context.get('cell_count', 0)
        
        if card_cells > 0:
            # 卡片的细胞数是否在合理范围内
            if min_cells <= card_cells <= max_cells:
                scores.append(1.0)
            else:
                # 给予一定宽容度
                ratio = min(card_cells / min_cells, max_cells / card_cells)
                scores.append(max(0, ratio))
    
    # 检查其他推荐条件
    for key, value in recommended.items():
        if key == 'cell_count_range':
            continue
        
        card_value = getattr(card_attrs, key, None)
        if card_value == value:
            scores.append(1.0)
        else:
            scores.append(0.5)  # 部分匹配
    
    return np.mean(scores) if scores else 1.0


def match_cards(context: Dict,
               card_library: List[any],
               app_context: Optional[ApplicationContext] = None) -> List[MatchedCard]:
    """
    为用户数据匹配最合适的卡片
    
    Args:
        context: 用户数据特征
        card_library: 卡片库
        app_context: 应用场景配置
    
    Returns:
        排序后的匹配结果列表
    """
    if app_context is None:
        app_context = ApplicationContext()
    
    matched_cards = []
    
    for card in card_library:
        # 获取卡片属性
        card_attrs = getattr(card, 'attributes', None)
        if not card_attrs:
            continue
        
        # 1. 检查排除条件
        if check_excluded(card_attrs, context, app_context.excluded):
            continue
        
        # 2. 检查必需条件
        required_score = check_required(card_attrs, context, app_context.required)
        if required_score < 0.8:  # 必需条件匹配度 < 80%
            continue
        
        # 3. 计算相似度
        similarity = calculate_similarity(
            card_attrs, 
            context, 
            app_context.weights
        )
        
        # 4. 获取质量评分
        quality = getattr(card, 'quality', None)
        if quality:
            quality_score = quality.score
            rarity = quality.rarity
        else:
            quality_score = 50  # 默认中等质量
            rarity = "uncommon"
        
        # 5. 检查推荐条件
        recommendation_score = check_recommended(
            card_attrs, 
            context, 
            app_context.recommended
        )
        
        # 6. 综合评分
        final_score = (
            similarity * 0.5 +              # 相似度最重要
            quality_score / 100 * 0.3 +     # 质量次之
            recommendation_score * 0.2       # 推荐条件
        )
        
        matched_cards.append(MatchedCard(
            card=card,
            score=final_score,
            similarity=similarity,
            quality_score=quality_score,
            rarity=rarity,
            details={
                'required_match': required_score,
                'recommended_match': recommendation_score,
            }
        ))
    
    # 按分数排序
    matched_cards.sort(key=lambda x: x.score, reverse=True)
    
    return matched_cards


# ============================================================================
# Card Selection Strategies
# ============================================================================

def auto_select_card(context: Dict, 
                    card_library: List[any],
                    app_context: Optional[ApplicationContext] = None) -> any:
    """
    自动选择最佳卡片
    
    Args:
        context: 用户数据上下文
        card_library: 卡片库
        app_context: 应用场景
    
    Returns:
        最佳卡片
    
    Raises:
        ValueError: 没有找到合适的卡片
    """
    matched = match_cards(context, card_library, app_context)
    
    if not matched:
        raise ValueError("No suitable card found for the given context")
    
    best_match = matched[0]
    
    # 记录选择理由
    card = best_match.card
    logging.info(f"🎴 Auto-selected card: {card.metadata.get('title', 'Unknown')}")
    logging.info(f"   📊 Match score: {best_match.score:.2f}")
    logging.info(f"   🎯 Similarity: {best_match.similarity:.1%}")
    logging.info(f"   ⭐ Quality: {best_match.rarity}")
    
    return card


def interactive_select_card(context: Dict,
                           card_library: List[any],
                           threshold: float = 0.1) -> any:
    """
    交互式卡片选择
    
    当多个卡片得分接近时，让用户选择
    
    Args:
        context: 用户数据上下文
        card_library: 卡片库
        threshold: 得分差异阈值
    
    Returns:
        用户选择的卡片
    """
    matched = match_cards(context, card_library)
    
    if not matched:
        raise ValueError("No suitable card found")
    
    # 找出得分接近的候选卡片
    top_score = matched[0].score
    candidates = [
        m for m in matched 
        if m.score >= top_score - threshold
    ]
    
    if len(candidates) == 1:
        return candidates[0].card
    
    # 显示候选卡片
    print("\n" + "="*80)
    print("🎴 Found multiple matching cards:")
    print("="*80 + "\n")
    
    for i, match in enumerate(candidates, 1):
        card = match.card
        quality_emoji = "🔴🟣🟡🟢🔵"[min(4, int(match.quality_score / 20))]
        
        print(f"[{i}] {card.metadata.get('title', 'Unknown')}")
        print(f"    📊 Match: {match.similarity:.1%} | "
              f"Quality: {quality_emoji} {match.rarity} | "
              f"Score: {match.score:.2f}")
        
        attrs = getattr(card, 'attributes', None)
        if attrs:
            print(f"    🔬 {attrs.tissue} | "
                  f"{attrs.disease} | "
                  f"{attrs.platform}")
        print()
    
    # 用户选择
    while True:
        try:
            choice_str = input("Select a card (number) or 'auto' for automatic selection: ")
            if choice_str.lower() == 'auto':
                return candidates[0].card
            
            choice = int(choice_str)
            if 1 <= choice <= len(candidates):
                return candidates[choice - 1].card
            else:
                print(f"Please enter a number between 1 and {len(candidates)}")
        except (ValueError, KeyboardInterrupt):
            print("\nInvalid choice. Using automatic selection.")
            return candidates[0].card


# ============================================================================
# Utility Functions
# ============================================================================

def print_match_summary(matched_cards: List[MatchedCard], top_n: int = 5):
    """打印匹配结果摘要"""
    print("\n" + "="*80)
    print(f"🎴 Top {min(top_n, len(matched_cards))} Matching Cards")
    print("="*80 + "\n")
    
    for i, match in enumerate(matched_cards[:top_n], 1):
        card = match.card
        rarity_emoji = {"legendary": "🔴", "epic": "🟣", "rare": "🟡", 
                       "uncommon": "🟢", "common": "🔵"}.get(match.rarity, "⚪")
        
        print(f"{i}. {rarity_emoji} {card.metadata.get('title', 'Unknown')}")
        print(f"   Score: {match.score:.2f} | "
              f"Similarity: {match.similarity:.1%} | "
              f"Quality: {match.quality_score:.0f}/100")
        
        attrs = getattr(card, 'attributes', None)
        if attrs:
            print(f"   {attrs.tissue} • {attrs.disease} • {attrs.platform}")
        print()

