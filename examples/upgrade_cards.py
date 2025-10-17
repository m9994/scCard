#!/usr/bin/env python3
"""
升级现有卡片到增强版本

将基础 ArticleCard 升级为 EnhancedArticleCard，添加属性、质量评分等
"""

import sys
import os
import json
from pathlib import Path
import logging

# 添加 scCard 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from scCard.auto_extract.article_card import ArticleCard
from scCard.auto_extract.enhanced_card import EnhancedArticleCard


def upgrade_card(card_path: str, interactive: bool = False) -> bool:
    """
    升级单个卡片
    
    Args:
        card_path: 卡片文件路径
        interactive: 是否交互式设置属性
    
    Returns:
        是否成功升级
    """
    try:
        print(f"\n📄 Processing: {os.path.basename(card_path)}")
        
        # 加载基础卡片
        basic_card = ArticleCard()
        basic_card.load(card_path)
        
        # 创建增强卡片
        enhanced_card = EnhancedArticleCard()
        
        # 复制基础信息
        enhanced_card.card_id = basic_card.card_id
        enhanced_card.metadata = basic_card.metadata.copy()
        enhanced_card.common = basic_card.common.copy()
        enhanced_card.methodology = basic_card.methodology.copy()
        enhanced_card.datasets = basic_card.datasets.copy()
        enhanced_card.card_stats = basic_card.card_stats.copy()
        enhanced_card.complexity_level = basic_card.complexity_level
        enhanced_card.card_type = basic_card.card_type
        
        # 从现有信息推断属性
        tissue = basic_card.common.get('tissue_type', '')
        disease = basic_card.common.get('disease_context', '')
        platform = basic_card.common.get('sequencing_platform', '')
        
        print(f"   📊 Current info:")
        print(f"      Title: {basic_card.metadata.get('title', 'Unknown')}")
        print(f"      Tissue: {tissue}")
        print(f"      Disease: {disease}")
        print(f"      Platform: {platform}")
        
        if interactive:
            # 交互式设置属性
            print("\n   🔧 Setting attributes (press Enter to keep current value):")
            
            new_tissue = input(f"      Tissue [{tissue}]: ").strip()
            tissue = new_tissue if new_tissue else tissue
            
            new_disease = input(f"      Disease [{disease}]: ").strip()
            disease = new_disease if new_disease else disease
            
            new_platform = input(f"      Platform [{platform}]: ").strip()
            platform = new_platform if new_platform else platform
            
            stage = input("      Stage (embryonic/fetal/pediatric/adult): ").strip()
            
            tags = input("      Tags (comma-separated, e.g., immunology,oncology): ").strip()
            tags_list = [t.strip() for t in tags.split(',')] if tags else []
            
            # 质量评分相关
            impact_factor = input("      Impact Factor (e.g., 50.0): ").strip()
            citations = input("      Citations (e.g., 250): ").strip()
            cell_count = input("      Cell Count (e.g., 50000): ").strip()
            
            # 设置属性
            enhanced_card.set_attributes(
                tissue=tissue,
                disease=disease,
                platform=platform,
                stage=stage,
                tags=tags_list,
            )
            
            # 设置元数据
            if impact_factor:
                enhanced_card.metadata['impact_factor'] = float(impact_factor)
            if citations:
                enhanced_card.metadata['citations'] = int(citations)
            if cell_count:
                enhanced_card.metadata['cell_count'] = int(cell_count)
        else:
            # 自动模式：仅使用现有信息
            enhanced_card.set_attributes(
                tissue=tissue,
                disease=disease,
                platform=platform,
                stage='adult',  # 默认
                tags=[],  # 空标签
            )
        
        # 计算质量评分
        enhanced_card.calculate_quality()
        
        print(f"\n   ✅ Upgraded to enhanced card:")
        print(f"      Quality Score: {enhanced_card.quality.score:.0f}/100")
        print(f"      Rarity: {enhanced_card.quality.get_rarity_emoji()} {enhanced_card.quality.rarity}")
        
        # 保存
        enhanced_card.save(os.path.dirname(card_path))
        print(f"   💾 Saved to: {card_path}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Failed to upgrade: {e}")
        import traceback
        traceback.print_exc()
        return False


def upgrade_all_cards(cache_dir: str = '.cache/article_cards', 
                     interactive: bool = False,
                     dry_run: bool = False):
    """
    升级所有卡片
    
    Args:
        cache_dir: 卡片缓存目录
        interactive: 是否交互式设置属性
        dry_run: 是否只是预览，不实际修改
    """
    print("\n" + "="*80)
    print("🔧 Upgrading Cards to Enhanced Version")
    print("="*80 + "\n")
    
    if not os.path.exists(cache_dir):
        print(f"❌ Cache directory not found: {cache_dir}")
        return
    
    # 查找所有卡片
    card_files = list(Path(cache_dir).glob("article_card_*.json"))
    
    if not card_files:
        print(f"❌ No cards found in {cache_dir}")
        return
    
    print(f"Found {len(card_files)} card(s)\n")
    
    if dry_run:
        print("🔍 DRY RUN MODE - No files will be modified\n")
    
    if interactive:
        print("📝 INTERACTIVE MODE - You will be prompted for each card\n")
    else:
        print("🤖 AUTOMATIC MODE - Using existing information only\n")
    
    # 统计
    success_count = 0
    failed_count = 0
    skipped_count = 0
    
    for i, card_path in enumerate(card_files, 1):
        print(f"\n[{i}/{len(card_files)}]", end=" ")
        
        if dry_run:
            print(f"Would upgrade: {os.path.basename(card_path)}")
            continue
        
        # 检查是否已经是增强卡片
        try:
            with open(card_path, 'r') as f:
                data = json.load(f)
                if 'attributes' in data and 'quality' in data:
                    print(f"⏭️  Already enhanced: {os.path.basename(card_path)}")
                    skipped_count += 1
                    continue
        except Exception as e:
            print(f"⚠️  Error reading {card_path}: {e}")
            failed_count += 1
            continue
        
        # 升级卡片
        if upgrade_card(str(card_path), interactive=interactive):
            success_count += 1
        else:
            failed_count += 1
        
        # 在交互模式下，询问是否继续
        if interactive and i < len(card_files):
            response = input("\n   Continue to next card? (y/n/quit): ").strip().lower()
            if response in ['n', 'quit', 'q']:
                print("\n   Stopping...")
                break
    
    # 打印总结
    print("\n" + "="*80)
    print("📊 Summary")
    print("="*80)
    print(f"   Total cards: {len(card_files)}")
    print(f"   ✅ Successfully upgraded: {success_count}")
    print(f"   ⏭️  Already enhanced: {skipped_count}")
    if failed_count > 0:
        print(f"   ❌ Failed: {failed_count}")
    print("="*80 + "\n")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Upgrade basic article cards to enhanced version",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Automatic upgrade (using existing info only)
  python upgrade_cards.py
  
  # Interactive upgrade (prompt for each card)
  python upgrade_cards.py --interactive
  
  # Dry run (preview without modifying)
  python upgrade_cards.py --dry-run
  
  # Specify custom cache directory
  python upgrade_cards.py --cache-dir /path/to/cards
        """
    )
    
    parser.add_argument(
        '--cache-dir',
        default='.cache/article_cards',
        help='Card cache directory (default: .cache/article_cards)'
    )
    
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='Interactive mode: prompt for attributes of each card'
    )
    
    parser.add_argument(
        '--dry-run', '-d',
        action='store_true',
        help='Dry run: preview without modifying files'
    )
    
    args = parser.parse_args()
    
    try:
        upgrade_all_cards(
            cache_dir=args.cache_dir,
            interactive=args.interactive,
            dry_run=args.dry_run
        )
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()

