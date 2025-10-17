"""
Build Article Cards Library

This module provides functionality to build article cards from PDF literature
without running the full analysis pipeline. Useful for pre-building a card library.
"""

import os
import logging
import configparser
from pathlib import Path
from typing import List, Union
from pyfiglet import Figlet
import colorama
from termcolor import colored

from .agent import Claude3, Openai
from .article_card import ArticleCard, CardManager

def build_article_cards(
    pdf_paths: Union[str, List[str]],
    config_path: str = 'config.ini',
    output_dir: str = '.cache/article_cards',
    force_rebuild: bool = False,
    verbose: bool = True
) -> None:
    """
    Build article cards from PDF literature without running analysis.
    
    Args:
        pdf_paths: Single PDF path or list of PDF paths
        config_path: Path to config file with API credentials
        output_dir: Directory to save article cards (default: .cache/article_cards)
        force_rebuild: If True, rebuild even if card already exists
        verbose: If True, print detailed information
        
    Returns:
        None. Cards are saved to output_dir
    """
    
    # Setup logging
    if verbose:
        logging.basicConfig(
            level=logging.INFO,
            format='%(levelname)s:%(name)s:%(message)s'
        )
    else:
        logging.basicConfig(level=logging.WARNING)
    
    # Convert single path to list
    if isinstance(pdf_paths, str):
        pdf_paths = [pdf_paths]
    
    # Validate config file
    if not os.path.exists(config_path):
        raise FileNotFoundError(
            f"Config file {config_path} not found. "
            f"Please run 'sccard init' to create a config file."
        )
    
    # Load config
    config = configparser.ConfigParser()
    config.read(config_path)
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Print header
    if verbose:
        colorama.init()
        f = Figlet(font='slant')
        print(colored(f.renderText('scCard'), 'cyan'))
        print(colored('═' * 60, 'cyan'))
        print(colored('📚 Article Card Builder', 'cyan', attrs=['bold']))
        print(colored('═' * 60, 'cyan'))
        print()
        logging.info(f"Using {config['API']['MODEL']} for card creation")
        logging.info(f"Output directory: {output_dir}")
        logging.info(f"Found {len(pdf_paths)} PDF(s) to process")
        print()
    
    # Initialize card manager
    card_manager = CardManager(cache_dir=output_dir)
    
    # Statistics
    total_files = len(pdf_paths)
    successful = 0
    skipped = 0
    failed = 0
    
    # Process each PDF
    for idx, pdf_path in enumerate(pdf_paths, 1):
        if verbose:
            print(colored(f"\n[{idx}/{total_files}] Processing: {os.path.basename(pdf_path)}", 'yellow', attrs=['bold']))
            print(colored('─' * 60, 'yellow'))
        
        try:
            # Validate PDF exists
            if not os.path.exists(pdf_path):
                logging.error(f"PDF file not found: {pdf_path}")
                failed += 1
                continue
            
            # Check if card already exists
            card_id = ArticleCard(pdf_path)._generate_card_id(pdf_path)
            existing_card_path = os.path.join(output_dir, f"article_card_{card_id}.json")
            
            if os.path.exists(existing_card_path) and not force_rebuild:
                logging.info(f"📇 Card already exists: {existing_card_path}")
                logging.info("   Use --force to rebuild")
                skipped += 1
                continue
            
            # Initialize agent based on API type
            if 'openai' in config['API']['TYPE'].lower():
                agent = Openai(pdf_path, config_path)
            else:
                agent = Claude3(pdf_path, config_path)
            
            # Set card manager and enable card mode
            agent.card_manager = card_manager
            agent.use_article_card = True
            
            # Extract text from PDF
            logging.info("📄 Extracting text from PDF...")
            agent.extract_article_text()
            
            if not agent.extracted_text:
                logging.error("Failed to extract text from PDF")
                failed += 1
                continue
            
            logging.info(f"   Extracted {len(agent.extracted_text)} characters")
            
            # Create article card
            logging.info("🔨 Creating article card...")
            agent._create_article_card()
            
            if agent.article_card:
                # Print card statistics
                stats = agent.article_card.card_stats
                print()
                print(colored("📊 Card Statistics:", 'green', attrs=['bold']))
                print(f"   • Complexity: {colored(agent.article_card.complexity_level, 'cyan')}")
                print(f"   • Type: {colored(agent.article_card.card_type, 'cyan')}")
                print(f"   • Datasets: {colored(stats['num_datasets'], 'cyan')}")
                print(f"   • Card size: {colored(f"{stats['estimated_tokens']} tokens", 'cyan')}")
                print(f"   • Original size: {colored(f"{stats['original_tokens']} tokens", 'cyan')}")
                print(f"   • Token savings: {colored(f"{stats['savings_ratio']:.1%}", 'green', attrs=['bold'])}")
                
                if stats['recommended']:
                    print(colored(f"   ✅ Card is recommended (saves ~{stats['estimated_tokens']} tokens per run)", 'green'))
                else:
                    print(colored(f"   ⚠️  Card may not be effective (complex article)", 'yellow'))
                
                print(f"   • Saved to: {colored(existing_card_path, 'cyan')}")
                successful += 1
            else:
                logging.error("Failed to create article card")
                failed += 1
                
        except Exception as e:
            logging.error(f"Error processing {pdf_path}: {str(e)}")
            import traceback
            if verbose:
                traceback.print_exc()
            failed += 1
    
    # Print summary
    if verbose:
        print()
        print(colored('═' * 60, 'cyan'))
        print(colored('📊 Summary', 'cyan', attrs=['bold']))
        print(colored('═' * 60, 'cyan'))
        print(f"   Total files: {total_files}")
        print(colored(f"   ✅ Successfully created: {successful}", 'green'))
        print(colored(f"   ⏭️  Skipped (already exists): {skipped}", 'yellow'))
        if failed > 0:
            print(colored(f"   ❌ Failed: {failed}", 'red'))
        print(colored('═' * 60, 'cyan'))
        print()
        print(colored(f"💾 Cards saved to: {output_dir}", 'green', attrs=['bold']))
        print()


def list_article_cards(cache_dir: str = '.cache/article_cards') -> None:
    """
    List all article cards in the cache directory with details.
    
    Args:
        cache_dir: Directory containing article cards
    """
    colorama.init()
    
    if not os.path.exists(cache_dir):
        print(colored(f"❌ Cache directory not found: {cache_dir}", 'red'))
        return
    
    # Find all card files
    card_files = list(Path(cache_dir).glob("article_card_*.json"))
    
    if not card_files:
        print(colored(f"📭 No article cards found in {cache_dir}", 'yellow'))
        return
    
    print(colored('═' * 80, 'cyan'))
    print(colored('📚 Article Card Library', 'cyan', attrs=['bold']))
    print(colored('═' * 80, 'cyan'))
    print(f"Location: {colored(cache_dir, 'cyan')}")
    print(f"Total cards: {colored(len(card_files), 'green', attrs=['bold'])}")
    print()
    
    # Load and display each card
    for idx, card_path in enumerate(sorted(card_files), 1):
        try:
            card = ArticleCard()
            card.load(str(card_path))
            
            print(colored(f"[{idx}] {card_path.name}", 'yellow', attrs=['bold']))
            print(f"    • Title: {card.metadata.get('title', 'N/A')}")
            print(f"    • Complexity: {card.complexity_level}")
            print(f"    • Type: {card.card_type}")
            print(f"    • Datasets: {card.card_stats.get('num_datasets', 1)}")
            print(f"    • Token savings: {card.card_stats.get('savings_ratio', 0):.1%}")
            print(f"    • Tissue: {card.common.get('tissue_type', 'N/A')}")
            print(f"    • Disease: {card.common.get('disease_context', 'N/A')}")
            print()
            
        except Exception as e:
            print(colored(f"[{idx}] {card_path.name} - Error loading: {str(e)}", 'red'))
            print()
    
    print(colored('═' * 80, 'cyan'))


def remove_article_card(card_id: str = None, pdf_path: str = None, 
                       cache_dir: str = '.cache/article_cards') -> None:
    """
    Remove an article card from the cache.
    
    Args:
        card_id: Card ID to remove (e.g., '6675c27e99e2e8cd')
        pdf_path: PDF path to generate card ID from
        cache_dir: Directory containing article cards
    """
    if not card_id and not pdf_path:
        raise ValueError("Must provide either card_id or pdf_path")
    
    if not card_id and pdf_path:
        card_id = ArticleCard(pdf_path)._generate_card_id(pdf_path)
    
    card_path = os.path.join(cache_dir, f"article_card_{card_id}.json")
    
    if os.path.exists(card_path):
        os.remove(card_path)
        print(colored(f"✅ Removed card: {card_path}", 'green'))
    else:
        print(colored(f"❌ Card not found: {card_path}", 'red'))

