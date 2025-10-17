#!/usr/bin/env python3
"""
文献卡片管理工具

提供更高级的卡片管理功能，包括：
- 批量构建
- 智能更新
- 导出/导入
- 统计分析
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Dict

# 添加 scCard 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from scCard.auto_extract.build_article_cards import (
    build_article_cards,
    list_article_cards,
    remove_article_card
)
from scCard.auto_extract.article_card import ArticleCard


def get_card_info(card_path: str) -> Dict:
    """获取卡片详细信息"""
    try:
        card = ArticleCard()
        card.load(card_path)
        
        return {
            'path': card_path,
            'card_id': card.card_id,
            'title': card.metadata.get('title', 'N/A'),
            'complexity': card.complexity_level,
            'type': card.card_type,
            'datasets': card.card_stats.get('num_datasets', 1),
            'tokens_saved': card.card_stats.get('estimated_tokens', 0),
            'savings_ratio': card.card_stats.get('savings_ratio', 0),
            'tissue': card.common.get('tissue_type', 'N/A'),
            'disease': card.common.get('disease_context', 'N/A'),
        }
    except Exception as e:
        return {'path': card_path, 'error': str(e)}


def analyze_cards(cache_dir: str = '.cache/article_cards'):
    """分析卡片库统计信息"""
    card_files = list(Path(cache_dir).glob("article_card_*.json"))
    
    if not card_files:
        print(f"❌ 在 {cache_dir} 中没有找到卡片")
        return
    
    print(f"\n{'='*80}")
    print(f"📊 文献卡片库分析")
    print(f"{'='*80}\n")
    print(f"位置: {cache_dir}")
    print(f"总卡片数: {len(card_files)}\n")
    
    # 收集统计信息
    total_tokens_saved = 0
    complexity_count = {'simple': 0, 'medium': 0, 'complex': 0}
    type_count = {'single_dataset': 0, 'multi_dataset': 0}
    tissue_count = {}
    disease_count = {}
    
    for card_path in card_files:
        info = get_card_info(str(card_path))
        
        if 'error' not in info:
            total_tokens_saved += info['tokens_saved']
            complexity_count[info['complexity']] = complexity_count.get(info['complexity'], 0) + 1
            type_count[info['type']] = type_count.get(info['type'], 0) + 1
            
            tissue = info['tissue']
            tissue_count[tissue] = tissue_count.get(tissue, 0) + 1
            
            disease = info['disease']
            disease_count[disease] = disease_count.get(disease, 0) + 1
    
    # 打印统计
    print("📈 复杂度分布:")
    for complexity, count in complexity_count.items():
        percentage = (count / len(card_files)) * 100
        print(f"   {complexity:10s}: {count:3d} ({percentage:5.1f}%)")
    
    print(f"\n📊 类型分布:")
    for card_type, count in type_count.items():
        percentage = (count / len(card_files)) * 100
        print(f"   {card_type:20s}: {count:3d} ({percentage:5.1f}%)")
    
    print(f"\n🔬 组织类型分布:")
    for tissue, count in sorted(tissue_count.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"   {tissue:20s}: {count:3d}")
    
    print(f"\n🏥 疾病类型分布:")
    for disease, count in sorted(disease_count.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"   {disease:20s}: {count:3d}")
    
    print(f"\n💰 Token 节省统计:")
    print(f"   每次运行总节省: ~{total_tokens_saved:,} tokens")
    print(f"   平均每个卡片节省: ~{total_tokens_saved // len(card_files):,} tokens")
    print(f"   估计成本节省: ~${total_tokens_saved * 0.000002:.4f} per run")
    
    print(f"\n{'='*80}\n")


def export_cards(cache_dir: str, output_file: str):
    """导出卡片库到压缩文件"""
    import tarfile
    
    print(f"📦 导出卡片库...")
    print(f"   源目录: {cache_dir}")
    print(f"   目标文件: {output_file}")
    
    with tarfile.open(output_file, "w:gz") as tar:
        tar.add(cache_dir, arcname=os.path.basename(cache_dir))
    
    file_size = os.path.getsize(output_file)
    print(f"✅ 导出完成! (文件大小: {file_size / 1024:.1f} KB)")


def import_cards(input_file: str, cache_dir: str):
    """从压缩文件导入卡片库"""
    import tarfile
    
    print(f"📥 导入卡片库...")
    print(f"   源文件: {input_file}")
    print(f"   目标目录: {cache_dir}")
    
    # 备份现有卡片
    if os.path.exists(cache_dir) and os.listdir(cache_dir):
        import datetime
        backup_file = f"cards_backup_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.tar.gz"
        export_cards(cache_dir, backup_file)
        print(f"   已备份现有卡片到: {backup_file}")
    
    # 导入新卡片
    with tarfile.open(input_file, "r:gz") as tar:
        tar.extractall(path=os.path.dirname(cache_dir))
    
    print(f"✅ 导入完成!")


def clean_cards(cache_dir: str, dry_run: bool = False):
    """清理无效或损坏的卡片"""
    card_files = list(Path(cache_dir).glob("article_card_*.json"))
    
    print(f"\n🧹 检查卡片完整性...")
    print(f"   目录: {cache_dir}")
    print(f"   总卡片数: {len(card_files)}\n")
    
    invalid_cards = []
    
    for card_path in card_files:
        info = get_card_info(str(card_path))
        if 'error' in info:
            invalid_cards.append((str(card_path), info['error']))
    
    if not invalid_cards:
        print("✅ 所有卡片都正常!")
        return
    
    print(f"⚠️  发现 {len(invalid_cards)} 个无效卡片:\n")
    
    for card_path, error in invalid_cards:
        print(f"   ❌ {os.path.basename(card_path)}")
        print(f"      错误: {error}\n")
    
    if dry_run:
        print("🔍 试运行模式: 未删除任何文件")
        print("   使用 --no-dry-run 执行实际删除")
    else:
        response = input("\n是否删除这些无效卡片? (yes/no): ")
        if response.lower() == 'yes':
            for card_path, _ in invalid_cards:
                os.remove(card_path)
                print(f"   🗑️  已删除: {os.path.basename(card_path)}")
            print(f"\n✅ 已清理 {len(invalid_cards)} 个无效卡片")
        else:
            print("取消清理")


def main():
    parser = argparse.ArgumentParser(
        description="文献卡片管理工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 分析卡片库
  python manage_cards.py analyze
  
  # 导出卡片库
  python manage_cards.py export --output cards_backup.tar.gz
  
  # 导入卡片库
  python manage_cards.py import --input cards_backup.tar.gz
  
  # 清理无效卡片
  python manage_cards.py clean --dry-run
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='子命令')
    
    # analyze 命令
    analyze_parser = subparsers.add_parser('analyze', help='分析卡片库统计信息')
    analyze_parser.add_argument('--cache_dir', default='.cache/article_cards',
                               help='卡片缓存目录')
    
    # export 命令
    export_parser = subparsers.add_parser('export', help='导出卡片库')
    export_parser.add_argument('--cache_dir', default='.cache/article_cards',
                              help='卡片缓存目录')
    export_parser.add_argument('--output', '-o', required=True,
                              help='输出文件路径')
    
    # import 命令
    import_parser = subparsers.add_parser('import', help='导入卡片库')
    import_parser.add_argument('--input', '-i', required=True,
                              help='输入文件路径')
    import_parser.add_argument('--cache_dir', default='.cache/article_cards',
                              help='卡片缓存目录')
    
    # clean 命令
    clean_parser = subparsers.add_parser('clean', help='清理无效卡片')
    clean_parser.add_argument('--cache_dir', default='.cache/article_cards',
                             help='卡片缓存目录')
    clean_parser.add_argument('--dry-run', action='store_true',
                             help='试运行，不实际删除')
    
    args = parser.parse_args()
    
    if args.command == 'analyze':
        analyze_cards(args.cache_dir)
    elif args.command == 'export':
        export_cards(args.cache_dir, args.output)
    elif args.command == 'import':
        import_cards(args.input, args.cache_dir)
    elif args.command == 'clean':
        clean_cards(args.cache_dir, dry_run=args.dry_run)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()

