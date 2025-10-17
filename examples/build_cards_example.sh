#!/bin/bash
# 示例脚本：构建文献卡片库
# 
# 用途：为一组 PDF 文献批量构建文章卡片，以便后续分析时节省 token 和时间
#
# 使用方法：
#   bash build_cards_example.sh

set -e  # 遇到错误时退出

echo "================================"
echo "scCard 文献卡片构建示例"
echo "================================"
echo ""

# 配置参数
CONFIG_FILE="config.ini"
CARD_DIR=".cache/article_cards"
PDF_DIR="papers"  # 修改为你的 PDF 文件目录

# 检查配置文件
if [ ! -f "$CONFIG_FILE" ]; then
    echo "❌ 配置文件不存在: $CONFIG_FILE"
    echo "请先运行: sccard init"
    exit 1
fi

# 检查 PDF 目录
if [ ! -d "$PDF_DIR" ]; then
    echo "⚠️  PDF 目录不存在: $PDF_DIR"
    echo "创建目录..."
    mkdir -p "$PDF_DIR"
    echo "请将 PDF 文件放入 $PDF_DIR 目录"
    exit 0
fi

# 统计 PDF 文件数量
PDF_COUNT=$(find "$PDF_DIR" -name "*.pdf" -type f | wc -l | tr -d ' ')

if [ "$PDF_COUNT" -eq 0 ]; then
    echo "❌ 在 $PDF_DIR 目录中没有找到 PDF 文件"
    exit 1
fi

echo "📚 找到 $PDF_COUNT 个 PDF 文件"
echo "📁 卡片保存目录: $CARD_DIR"
echo ""

# 选项 1: 构建所有卡片（批量）
echo "选择构建模式："
echo "  1) 批量构建所有文献（推荐）"
echo "  2) 逐个构建（可查看每个卡片详情）"
echo "  3) 强制重建所有卡片"
echo "  4) 仅列出现有卡片"
echo ""
read -p "请选择 (1-4): " choice

case $choice in
    1)
        echo ""
        echo "🚀 开始批量构建所有卡片..."
        echo ""
        sccard build_cards \
            --pdf_paths "$PDF_DIR"/*.pdf \
            --config_path "$CONFIG_FILE" \
            --output_dir "$CARD_DIR"
        ;;
    
    2)
        echo ""
        echo "🚀 逐个构建卡片..."
        echo ""
        
        # 逐个处理 PDF
        for pdf in "$PDF_DIR"/*.pdf; do
            if [ -f "$pdf" ]; then
                echo ""
                echo "----------------------------------------"
                echo "处理: $(basename "$pdf")"
                echo "----------------------------------------"
                
                sccard build_cards \
                    --pdf_paths "$pdf" \
                    --config_path "$CONFIG_FILE" \
                    --output_dir "$CARD_DIR"
                
                # 询问是否继续
                read -p "继续下一个？ (y/n): " continue_choice
                if [ "$continue_choice" != "y" ]; then
                    echo "中止处理"
                    break
                fi
            fi
        done
        ;;
    
    3)
        echo ""
        echo "🔄 强制重建所有卡片..."
        echo ""
        
        # 备份现有卡片
        if [ -d "$CARD_DIR" ] && [ "$(ls -A "$CARD_DIR")" ]; then
            BACKUP_FILE="cards_backup_$(date +%Y%m%d_%H%M%S).tar.gz"
            echo "📦 备份现有卡片到: $BACKUP_FILE"
            tar -czf "$BACKUP_FILE" "$CARD_DIR"
        fi
        
        sccard build_cards \
            --pdf_paths "$PDF_DIR"/*.pdf \
            --config_path "$CONFIG_FILE" \
            --output_dir "$CARD_DIR" \
            --force
        ;;
    
    4)
        echo ""
        echo "📋 列出现有卡片..."
        echo ""
        sccard list_cards --cache_dir "$CARD_DIR"
        exit 0
        ;;
    
    *)
        echo "无效选择"
        exit 1
        ;;
esac

echo ""
echo "================================"
echo "✅ 完成！"
echo "================================"
echo ""
echo "📋 查看构建的卡片："
echo "   sccard list_cards --cache_dir $CARD_DIR"
echo ""
echo "🧪 使用卡片运行分析："
echo "   sccard auto_extract \\"
echo "       --adata_path your_data.h5ad \\"
echo "       --pdf_path papers/your_paper.pdf \\"
echo "       --output_dir results"
echo ""
echo "💡 提示：分析时会自动使用对应的卡片，节省 token 和时间"
echo ""

