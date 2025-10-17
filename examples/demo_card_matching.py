#!/usr/bin/env python3
"""
演示卡片智能匹配系统

展示如何使用增强的卡片分类和匹配功能
"""

import sys
from pathlib import Path

# 添加 scCard 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from scCard.auto_extract.enhanced_card import CardLibrary, EnhancedArticleCard
from scCard.auto_extract.card_matcher import match_cards, print_match_summary


def demo_basic_matching():
    """演示基本的卡片匹配"""
    print("\n" + "="*80)
    print("📚 Demo 1: Basic Card Matching")
    print("="*80 + "\n")
    
    # 定义数据上下文
    context = {
        'tissue': 'pancreas',
        'disease': 'pdac',
        'platform': '10x_3prime',
        'stage': 'adult',
        'cell_count': 12000,
    }
    
    print("Your data context:")
    for key, value in context.items():
        print(f"  {key}: {value}")
    print()
    
    # 加载卡片库
    library = CardLibrary('.cache/article_cards')
    
    if not library.cards:
        print("❌ No cards found in library.")
        print("   Please build some cards first using:")
        print("   sccard build_cards --pdf_paths your_paper.pdf")
        return
    
    print(f"Found {len(library.cards)} cards in library\n")
    
    # 自动匹配
    print("🔍 Finding best matching card...")
    best_card = library.find_best_card(context)
    
    if best_card:
        print("\n✅ Best match:")
        print(best_card.get_display_info())
    else:
        print("❌ No suitable card found")


def demo_filter_cards():
    """演示卡片筛选功能"""
    print("\n" + "="*80)
    print("📚 Demo 2: Filtering Cards")
    print("="*80 + "\n")
    
    library = CardLibrary('.cache/article_cards')
    
    if not library.cards:
        print("❌ No cards found in library")
        return
    
    # 按疾病筛选
    print("🔬 Filtering cards by disease='pdac'...")
    pdac_cards = library.filter_cards(disease='pdac')
    print(f"Found {len(pdac_cards)} PDAC cards\n")
    
    for i, card in enumerate(pdac_cards, 1):
        print(f"[{i}] {card.quality.get_rarity_emoji()} {card.metadata.get('title', 'Unknown')}")
    
    # 按质量筛选
    print("\n⭐ Filtering high-quality cards (rare+)...")
    high_quality = library.filter_cards(min_rarity='rare')
    print(f"Found {len(high_quality)} high-quality cards\n")
    
    for i, card in enumerate(high_quality, 1):
        print(f"[{i}] {card.quality.get_rarity_emoji()} {card.metadata.get('title', 'Unknown')}")


def demo_library_stats():
    """演示卡片库统计"""
    print("\n" + "="*80)
    print("📚 Demo 3: Library Statistics")
    print("="*80 + "\n")
    
    library = CardLibrary('.cache/article_cards')
    
    if not library.cards:
        print("❌ No cards found in library")
        return
    
    library.print_library_info()


def demo_interactive_matching():
    """演示交互式匹配"""
    print("\n" + "="*80)
    print("📚 Demo 4: Interactive Matching")
    print("="*80 + "\n")
    
    context = {
        'tissue': 'pancreas',
        'disease': 'pdac',
        'platform': '10x_3prime',
        'cell_count': 12000,
    }
    
    library = CardLibrary('.cache/article_cards')
    
    if not library.cards:
        print("❌ No cards found in library")
        return
    
    print("Your data context:")
    for key, value in context.items():
        print(f"  {key}: {value}")
    print()
    
    # 交互式选择
    print("🔍 Using interactive matching (threshold=0.1)...")
    print("When multiple cards have similar scores, you can choose manually.\n")
    
    try:
        best_card = library.find_best_card(context, interactive=True, threshold=0.1)
        print("\n✅ Selected card:")
        print(best_card.get_display_info())
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")


def demo_match_details():
    """演示详细的匹配结果"""
    print("\n" + "="*80)
    print("📚 Demo 5: Detailed Match Results")
    print("="*80 + "\n")
    
    context = {
        'tissue': 'pancreas',
        'disease': 'pdac',
        'platform': '10x_3prime',
        'cell_count': 12000,
    }
    
    library = CardLibrary('.cache/article_cards')
    
    if not library.cards:
        print("❌ No cards found in library")
        return
    
    print("Your data context:")
    for key, value in context.items():
        print(f"  {key}: {value}")
    print()
    
    # 获取所有匹配结果
    matched = match_cards(context, library.cards)
    
    if matched:
        print_match_summary(matched, top_n=5)
    else:
        print("❌ No matching cards found")


def main():
    """主函数"""
    print("\n" + "="*80)
    print("🎴 Card Matching System Demo")
    print("="*80)
    
    demos = [
        ("Basic Matching", demo_basic_matching),
        ("Filtering Cards", demo_filter_cards),
        ("Library Statistics", demo_library_stats),
        ("Interactive Matching", demo_interactive_matching),
        ("Detailed Match Results", demo_match_details),
    ]
    
    print("\nAvailable demos:")
    for i, (name, _) in enumerate(demos, 1):
        print(f"  {i}. {name}")
    print("  0. Run all demos")
    print()
    
    try:
        choice = input("Select a demo (0-5): ").strip()
        
        if choice == '0':
            # Run all demos
            for name, func in demos:
                func()
                input("\nPress Enter to continue to next demo...")
        elif choice.isdigit() and 1 <= int(choice) <= len(demos):
            # Run selected demo
            demos[int(choice) - 1][1]()
        else:
            print("Invalid choice")
            return
    
    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()

