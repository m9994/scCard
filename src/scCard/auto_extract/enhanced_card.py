"""
Enhanced Article Card with Classification and Matching System

Extends the base ArticleCard with attributes, quality scoring,
and intelligent matching capabilities.
"""

from .article_card import ArticleCard
from .card_matcher import (
    CardAttributes, CardQuality, ApplicationContext,
    auto_select_card, interactive_select_card,
    match_cards, print_match_summary
)
from typing import Dict, List, Optional
import logging


class EnhancedArticleCard(ArticleCard):
    """
    增强版文章卡片
    
    新增功能:
    - 🏷️ 卡片属性和标签系统
    - ⭐ 质量评分和稀有度
    - 🎯 适用场景定义
    - 🔍 智能匹配
    """
    
    def __init__(self, pdf_path: str = None):
        super().__init__(pdf_path)
        
        # 卡片属性（类似游戏卡牌的属性）
        self.attributes = CardAttributes()
        
        # 质量评分（类似游戏卡牌的稀有度）
        self.quality = CardQuality()
        
        # 适用场景（类似游戏卡牌的召唤条件）
        self.application_context = ApplicationContext()
        
        # 额外的元数据
        self.card_metadata = {
            'version': '2.0',  # 增强版
            'created_at': None,
            'updated_at': None,
        }
    
    def set_attributes(self, 
                      tissue: str = None,
                      disease: str = None,
                      stage: str = None,
                      platform: str = None,
                      tags: List[str] = None,
                      **kwargs):
        """
        设置卡片属性
        
        Args:
            tissue: 组织类型（如 'pancreas', 'lung'）
            disease: 疾病类型（如 'pdac', 'nsclc', 'healthy'）
            stage: 发育阶段（如 'adult', 'fetal'）
            platform: 测序平台（如 '10x_3prime', 'smart_seq2'）
            tags: 标签列表（如 ['immunology', 'oncology']）
            **kwargs: 其他属性
        """
        if tissue:
            self.attributes.tissue = tissue
        if disease:
            self.attributes.disease = disease
        if stage:
            self.attributes.stage = stage
        if platform:
            self.attributes.platform = platform
        if tags:
            self.attributes.tags = tags
        
        # 更新其他属性
        for key, value in kwargs.items():
            if hasattr(self.attributes, key):
                setattr(self.attributes, key, value)
        
        # 自动推断类别
        self.attributes.infer_categories()
        
        # 同步到 common 信息
        self.common['tissue_type'] = tissue or self.common.get('tissue_type', '')
        self.common['disease_context'] = disease or self.common.get('disease_context', '')
        self.common['sequencing_platform'] = platform or self.common.get('sequencing_platform', '')
    
    def calculate_quality(self):
        """计算质量评分"""
        # 确保 metadata 有必要的字段
        if not self.metadata.get('cell_count'):
            # 尝试从数据集中推断
            total_cells = sum(
                ds.get('sample_info', {}).get('n_cells', 0)
                for ds in self.datasets.values()
            )
            self.metadata['cell_count'] = total_cells
        
        # 计算质量分数
        self.quality.calculate(self.metadata)
        
        # 更新到 card_stats
        self.card_stats['quality_score'] = self.quality.score
        self.card_stats['rarity'] = self.quality.rarity
    
    def set_application_context(self,
                               required: Dict[str, List[str]] = None,
                               recommended: Dict = None,
                               excluded: Dict[str, List[str]] = None,
                               weights: Dict[str, float] = None):
        """
        设置适用场景
        
        Args:
            required: 必需条件
            recommended: 推荐条件
            excluded: 排除条件
            weights: 相似度权重
        """
        if required:
            self.application_context.required = required
        if recommended:
            self.application_context.recommended = recommended
        if excluded:
            self.application_context.excluded = excluded
        if weights:
            self.application_context.weights = weights
    
    def to_dict(self) -> dict:
        """转换为字典（包含增强信息）"""
        base_dict = super().to_dict()
        
        # 添加增强信息
        base_dict.update({
            'attributes': {
                'tissue': self.attributes.tissue,
                'tissue_system': self.attributes.tissue_system,
                'disease': self.attributes.disease,
                'disease_category': self.attributes.disease_category,
                'stage': self.attributes.stage,
                'platform': self.attributes.platform,
                'platform_family': self.attributes.platform_family,
                'tags': self.attributes.tags,
                'cell_types': self.attributes.cell_types,
                'sample_count': self.attributes.sample_count,
                'cell_count': self.attributes.cell_count,
            },
            'quality': {
                'score': self.quality.score,
                'rarity': self.quality.rarity,
                'journal_score': self.quality.journal_score,
                'citation_score': self.quality.citation_score,
                'data_score': self.quality.data_score,
                'innovation_score': self.quality.innovation_score,
                'quality_score': self.quality.quality_score,
            },
            'application_context': {
                'required': self.application_context.required,
                'recommended': self.application_context.recommended,
                'excluded': self.application_context.excluded,
                'weights': self.application_context.weights,
            },
            'card_metadata': self.card_metadata,
        })
        
        return base_dict
    
    def from_dict(self, data: dict):
        """从字典加载（包含增强信息）"""
        super().from_dict(data)
        
        # 加载增强信息
        if 'attributes' in data:
            attrs = data['attributes']
            self.attributes.tissue = attrs.get('tissue', '')
            self.attributes.tissue_system = attrs.get('tissue_system', '')
            self.attributes.disease = attrs.get('disease', '')
            self.attributes.disease_category = attrs.get('disease_category', '')
            self.attributes.stage = attrs.get('stage', '')
            self.attributes.platform = attrs.get('platform', '')
            self.attributes.platform_family = attrs.get('platform_family', '')
            self.attributes.tags = attrs.get('tags', [])
            self.attributes.cell_types = attrs.get('cell_types', [])
            self.attributes.sample_count = attrs.get('sample_count', 0)
            self.attributes.cell_count = attrs.get('cell_count', 0)
        
        if 'quality' in data:
            qual = data['quality']
            self.quality.score = qual.get('score', 0.0)
            self.quality.rarity = qual.get('rarity', 'common')
            self.quality.journal_score = qual.get('journal_score', 0.0)
            self.quality.citation_score = qual.get('citation_score', 0.0)
            self.quality.data_score = qual.get('data_score', 0.0)
            self.quality.innovation_score = qual.get('innovation_score', 0.0)
            self.quality.quality_score = qual.get('quality_score', 0.0)
        
        if 'application_context' in data:
            ctx = data['application_context']
            self.application_context.required = ctx.get('required', {})
            self.application_context.recommended = ctx.get('recommended', {})
            self.application_context.excluded = ctx.get('excluded', {})
            self.application_context.weights = ctx.get('weights', {})
        
        if 'card_metadata' in data:
            self.card_metadata = data['card_metadata']
    
    def get_display_info(self) -> str:
        """获取显示信息"""
        rarity_emoji = self.quality.get_rarity_emoji()
        
        info = [
            f"{rarity_emoji} {self.metadata.get('title', 'Unknown')}",
            f"   Type: {self.card_type} | Complexity: {self.complexity_level}",
        ]
        
        if self.attributes.tissue or self.attributes.disease or self.attributes.platform:
            info.append(
                f"   🔬 {self.attributes.tissue} • "
                f"{self.attributes.disease} • "
                f"{self.attributes.platform}"
            )
        
        if self.attributes.tags:
            info.append(f"   🏷️  {', '.join(self.attributes.tags[:5])}")
        
        info.append(
            f"   ⭐ Quality: {self.quality.score:.0f}/100 ({self.quality.rarity})"
        )
        
        info.append(
            f"   💾 Token savings: {self.card_stats.get('savings_ratio', 0):.1%}"
        )
        
        return "\n".join(info)


# ============================================================================
# Card Library with Matching
# ============================================================================

class CardLibrary:
    """
    卡片库管理器（支持智能匹配）
    """
    
    def __init__(self, cache_dir: str = '.cache/article_cards'):
        self.cache_dir = cache_dir
        self.cards: List[EnhancedArticleCard] = []
        self._load_cards()
    
    def _load_cards(self):
        """加载所有卡片"""
        import os
        from pathlib import Path
        
        if not os.path.exists(self.cache_dir):
            return
        
        card_files = list(Path(self.cache_dir).glob("article_card_*.json"))
        
        for card_file in card_files:
            try:
                card = EnhancedArticleCard()
                card.load(str(card_file))
                self.cards.append(card)
            except Exception as e:
                logging.warning(f"Failed to load card {card_file}: {e}")
    
    def find_best_card(self, 
                      context: Dict,
                      interactive: bool = False,
                      threshold: float = 0.1) -> Optional[EnhancedArticleCard]:
        """
        为给定上下文找到最佳卡片
        
        Args:
            context: 数据上下文（tissue, disease, platform等）
            interactive: 是否使用交互式选择
            threshold: 交互模式的得分差异阈值
        
        Returns:
            最佳匹配的卡片，如果没有找到则返回 None
        """
        if not self.cards:
            logging.warning("Card library is empty")
            return None
        
        try:
            if interactive:
                return interactive_select_card(context, self.cards, threshold)
            else:
                return auto_select_card(context, self.cards)
        except ValueError as e:
            logging.warning(f"No suitable card found: {e}")
            return None
    
    def filter_cards(self,
                    tissue: str = None,
                    disease: str = None,
                    platform: str = None,
                    min_rarity: str = None,
                    tags: List[str] = None) -> List[EnhancedArticleCard]:
        """
        按条件筛选卡片
        
        Args:
            tissue: 组织类型
            disease: 疾病类型
            platform: 测序平台
            min_rarity: 最低稀有度
            tags: 必需包含的标签
        
        Returns:
            符合条件的卡片列表
        """
        rarity_order = ['common', 'uncommon', 'rare', 'epic', 'legendary']
        min_rarity_idx = rarity_order.index(min_rarity) if min_rarity else 0
        
        filtered = []
        
        for card in self.cards:
            # 检查稀有度
            if rarity_order.index(card.quality.rarity) < min_rarity_idx:
                continue
            
            # 检查组织
            if tissue and card.attributes.tissue.lower() != tissue.lower():
                continue
            
            # 检查疾病
            if disease and card.attributes.disease.lower() != disease.lower():
                continue
            
            # 检查平台
            if platform and card.attributes.platform.lower() != platform.lower():
                continue
            
            # 检查标签
            if tags:
                card_tags = set(t.lower() for t in card.attributes.tags)
                required_tags = set(t.lower() for t in tags)
                if not required_tags.issubset(card_tags):
                    continue
            
            filtered.append(card)
        
        return filtered
    
    def get_cards_by_rarity(self, rarity: str) -> List[EnhancedArticleCard]:
        """获取指定稀有度的卡片"""
        return [c for c in self.cards if c.quality.rarity == rarity]
    
    def get_statistics(self) -> Dict:
        """获取卡片库统计信息"""
        if not self.cards:
            return {}
        
        rarity_count = {}
        tissue_count = {}
        disease_count = {}
        platform_count = {}
        
        for card in self.cards:
            # 稀有度统计
            rarity = card.quality.rarity
            rarity_count[rarity] = rarity_count.get(rarity, 0) + 1
            
            # 组织统计
            tissue = card.attributes.tissue
            if tissue:
                tissue_count[tissue] = tissue_count.get(tissue, 0) + 1
            
            # 疾病统计
            disease = card.attributes.disease
            if disease:
                disease_count[disease] = disease_count.get(disease, 0) + 1
            
            # 平台统计
            platform = card.attributes.platform
            if platform:
                platform_count[platform] = platform_count.get(platform, 0) + 1
        
        return {
            'total_cards': len(self.cards),
            'rarity_distribution': rarity_count,
            'tissue_distribution': tissue_count,
            'disease_distribution': disease_count,
            'platform_distribution': platform_count,
        }
    
    def print_library_info(self):
        """打印卡片库信息"""
        stats = self.get_statistics()
        
        print("\n" + "="*80)
        print("🎴 Card Library Statistics")
        print("="*80 + "\n")
        
        print(f"Total Cards: {stats['total_cards']}\n")
        
        print("📊 Rarity Distribution:")
        for rarity in ['legendary', 'epic', 'rare', 'uncommon', 'common']:
            count = stats['rarity_distribution'].get(rarity, 0)
            if count > 0:
                emoji = {"legendary": "🔴", "epic": "🟣", "rare": "🟡", 
                        "uncommon": "🟢", "common": "🔵"}[rarity]
                print(f"   {emoji} {rarity:12s}: {count:3d}")
        
        print("\n🔬 Top Tissues:")
        for tissue, count in sorted(stats['tissue_distribution'].items(), 
                                   key=lambda x: x[1], reverse=True)[:5]:
            print(f"   {tissue:20s}: {count:3d}")
        
        print("\n🏥 Top Diseases:")
        for disease, count in sorted(stats['disease_distribution'].items(),
                                    key=lambda x: x[1], reverse=True)[:5]:
            print(f"   {disease:20s}: {count:3d}")
        
        print("\n🧬 Top Platforms:")
        for platform, count in sorted(stats['platform_distribution'].items(),
                                     key=lambda x: x[1], reverse=True)[:5]:
            print(f"   {platform:20s}: {count:3d}")
        
        print("\n" + "="*80 + "\n")


# ============================================================================
# Utility Functions
# ============================================================================

def demonstrate_matching():
    """演示卡片匹配功能"""
    # 创建示例上下文
    context = {
        'tissue': 'pancreas',
        'disease': 'pdac',
        'platform': '10x_3prime',
        'stage': 'adult',
        'cell_count': 15000,
        'expected_cell_types': ['t_cell', 'macrophage', 'epithelial'],
    }
    
    # 加载卡片库
    library = CardLibrary()
    
    if not library.cards:
        print("No cards found in library")
        return
    
    # 显示库信息
    library.print_library_info()
    
    # 匹配卡片
    print("🔍 Matching cards for context:")
    print(f"   Tissue: {context['tissue']}")
    print(f"   Disease: {context['disease']}")
    print(f"   Platform: {context['platform']}")
    print()
    
    matched = match_cards(context, library.cards)
    print_match_summary(matched, top_n=5)
    
    # 自动选择最佳卡片
    best_card = library.find_best_card(context)
    if best_card:
        print("\n🎯 Auto-selected best card:")
        print(best_card.get_display_info())


if __name__ == '__main__':
    # 运行演示
    demonstrate_matching()

