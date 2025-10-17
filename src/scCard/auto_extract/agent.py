import anthropic
import time
from openai import AzureOpenAI, OpenAI
from pypdf import PdfReader
from tqdm import tqdm
from abc import ABC, abstractmethod
from typing import List
import numpy as np
import configparser

from ..utils.prompts import Prompts
from .article_card import ArticleCard, ArticleCardManager
from .behavioral_playbook import BehavioralPlaybook

class BaseClient(ABC):
    def __init__(self, pdf_path: str = None, config_path: str = 'config.ini'):
        config = configparser.ConfigParser()
        config.read(config_path)
        self.api_key = config['API']['API_KEY']
        self.api_base_url = config['API']['API_BASE_URL']
        self.model = config['API']['MODEL']
        self.tool_model = config['API']['TOOL_MODEL']
        self.messages = []
        
        # Token usage tracking
        self.token_usage = {
            'total_prompt_tokens': 0,
            'total_completion_tokens': 0,
            'total_tokens': 0,
            'api_calls': [],
            'cost_estimate': 0.0
        }
        
        # PDF-Only Mode (overrides card settings if enabled)
        self.pdf_only_mode = config['OPTIONS'].getboolean('PDF_ONLY_MODE', fallback=False)
        
        # Article card database system
        # If pdf_only_mode is enabled, force disable card system
        if self.pdf_only_mode:
            self.use_article_card = False
            import logging
            logging.warning("⚠️  PDF_ONLY_MODE enabled - card system disabled. Will use more tokens!")
        else:
            self.use_article_card = config['OPTIONS'].getboolean('USE_ARTICLE_CARD', fallback=True)
        
        self.article_card = None
        self.card_manager = ArticleCardManager() if self.use_article_card else None
        
        # Behavioral playbook system
        self.use_playbook = config['OPTIONS'].getboolean('USE_BEHAVIORAL_PLAYBOOK', fallback=False)
        self.playbook = BehavioralPlaybook() if self.use_playbook else None
        
        # Smart card matching (if enabled and not in pdf_only mode)
        if self.pdf_only_mode:
            self.use_smart_matching = False
        else:
            self.use_smart_matching = config['OPTIONS'].getboolean('USE_SMART_CARD_MATCHING', fallback=True)
        self.data_context = {}  # Will be populated from adata
        
        self.pdf_path = pdf_path
        self.extracted_text = ''
        if self.pdf_path:
            if self.pdf_path.endswith('.txt'):
                with open(self.pdf_path, 'r') as f:
                    self.extracted_text = f.read()
            else:
                self.extracted_text = self.extract_text_from_pdf(self.pdf_path)
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        reader = PdfReader(pdf_path)
        text = ''
        for page in tqdm(reader.pages, desc='Extracting text from PDF'):
            text += page.extract_text()
            text += '\n'
        return text
    
    def update_messages(func):
        def wrapper(self, *args, **kwargs):
            resp = func(self, *args, **kwargs)
            self.messages.append({"role": "assistant", "content": resp})
            return resp
        return wrapper
    
    @update_messages
    def initiate_propmt(self, 
                        initial_message: str = Prompts().get_prompt('SYSTEM_PROMPT'),
                        user_message: str = Prompts().get_prompt('USER_ARTICLE_PROMPT'),
                        ):
        
        if self.extracted_text == '':
            raise ValueError('No PDF file provided')
        
        import logging
        
        # New workflow: ALWAYS build/use card first for maximum token savings
        # Only use full-text mode if explicitly disabled (pdf_only mode)
        
        if self.use_article_card and self.pdf_path:
            # Step 1: Check if card exists
            cached_card = self.card_manager.get_or_create_card(self.pdf_path)
            
            if not cached_card:
                # Step 2: Card doesn't exist, BUILD IT NOW (before using full text)
                logging.info("📇 No card found. Building card from PDF to save tokens...")
                
                # Temporarily use full text to build the card
                self.messages.append({"role": "system", "content": initial_message})
                temp_user_message = user_message + self.extracted_text
                self.messages.append({"role": "user", "content": temp_user_message})
                
                resp = self._retrieve(self.messages)
                
                # Create card immediately
                self._create_article_card()
                
                # Clear the full-text messages (they were just for card creation)
                self.messages = []
                
                # Reload the newly created card
                cached_card = self.card_manager.get_or_create_card(self.pdf_path)
                
                logging.info("✅ Card built successfully. Now using card for analysis (saving tokens).")
            
            # Step 3: Use smart matching if enabled
            if self.use_smart_matching and self.data_context and cached_card:
                logging.info("🔍 Smart matching enabled, finding best card...")
                matched_card = self._smart_match_card()
                if matched_card:
                    cached_card = matched_card
            
            # Step 4: Use the card (always, unless card creation failed)
            if cached_card:
                self.article_card = cached_card
                token_saved = len(self.extracted_text)//4 - cached_card.estimate_token_count('full')
                logging.info(f"📇 Using article card from database (saving ~{token_saved} tokens)")
                
                # Use card content instead of full text
                self.messages.append({"role": "system", "content": initial_message})
                self.messages.append({"role": "user", "content": "Article information loaded from card database."})
                self.messages.append({"role": "assistant", "content": "FINISHED"})
                return "Using article card from database. Ready for processing."
        
        # Fallback: pdf_only mode (full-text mode, no card)
        # This only happens if use_article_card=False or card creation failed
        logging.warning("⚠️  Using full-text mode (pdf_only). This will use more tokens.")
        logging.warning("   Consider enabling USE_ARTICLE_CARD for significant token savings.")
        
        self.messages.append({"role": "system", "content": initial_message})
        user_message += self.extracted_text
        self.messages.append({"role": "user", "content": user_message})
        
        resp = self._retrieve(self.messages)
        
        return resp
    
    @update_messages
    def chat(self, new_message: str, max_tokens = 1000, stage: str = None):
        """
        Chat with the model, optionally using article card context.
        Uses temporary context injection to avoid token accumulation.
        
        Args:
            new_message: The message to send
            max_tokens: Maximum tokens for response
            stage: Pipeline stage ('filtering', 'preprocessing', 'clustering', 'annotation')
                   If provided and article_card exists, will use card context instead of full article
        """
        # Store the original message (without card context) in history
        self.messages.append({"role": "user", "content": new_message})
        
        # If using article card, create temporary messages with card context (and behaviors if enabled)
        if self.use_article_card and self.article_card and stage:
            card_context = self.article_card.get_context_for_stage(stage)
            
            # Create temporary message list with card context and behaviors injected
            temp_messages = self._inject_card_context_temporarily(card_context, new_message, stage)
            
            # Use temporary messages for API call (doesn't pollute history)
            resp = self._retrieve(temp_messages, max_tokens=max_tokens)
        else:
            # Normal mode: use all messages (can still use playbook)
            if self.use_playbook and self.playbook and stage:
                # Inject behaviors even in full-text mode
                behaviors_text = self.playbook.format_behaviors_for_prompt(stage)
                if behaviors_text:
                    self.messages[-1]['content'] = f"{behaviors_text}\n\n{self.messages[-1]['content']}"
            
            resp = self._retrieve(self.messages, max_tokens=max_tokens)
        
        return resp
    
    def _inject_card_context_temporarily(self, card_context: str, current_message: str, stage: str = None) -> list:
        """
        Create temporary message list with card context and behaviors, avoiding permanent accumulation.
        
        Strategy: Only keep system message + card context + behaviors + current exchange
        """
        temp_messages = []
        
        # Keep system message if exists
        if len(self.messages) > 0 and self.messages[0].get('role') == 'system':
            temp_messages.append(self.messages[0])
        
        # Add card context as a system-level instruction
        context_content = f"Article Context (Card System):\n{card_context}"
        
        # Add behavioral playbook if enabled
        if self.use_playbook and self.playbook and stage:
            behaviors_text = self.playbook.format_behaviors_for_prompt(stage)
            if behaviors_text:
                context_content += f"\n\n{behaviors_text}"
        
        temp_messages.append({
            "role": "system",
            "content": context_content
        })
        
        # Only keep the last few exchanges to avoid accumulation
        # Keep last 2 Q&A pairs (4 messages) + current message
        recent_history = self.messages[-5:-1] if len(self.messages) > 5 else self.messages[1:-1]
        temp_messages.extend(recent_history)
        
        # Add current message (already in self.messages, so use the last one)
        temp_messages.append(self.messages[-1])
        
        return temp_messages
    
    def _create_article_card(self):
        """Create and save hierarchical article card from extracted literature."""
        import logging
        import re
        
        logging.info("📇 Creating hierarchical article card from extracted literature...")
        
        # Use tool model to create concise card
        card_prompt = Prompts().get_prompt('CREATE_ARTICLE_CARD_PROMPT')
        card_response = self.chat(card_prompt, max_tokens=2500)
        
        # Create card object
        self.article_card = ArticleCard(self.pdf_path)
        
        # Parse response and populate card with hierarchical structure
        try:
            lines = card_response.split('\n')
            parsed_data = {}
            current_key = None
            
            for line in lines:
                line_stripped = line.strip()
                if not line_stripped or line_stripped.startswith('===') or line_stripped.startswith('example'):
                    continue
                
                # Match key: value pairs
                if ':' in line_stripped:
                    key, value = line_stripped.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    parsed_data[key] = value
                    current_key = key
                elif current_key:
                    # Continuation of previous value
                    parsed_data[current_key] += ' ' + line_stripped
            
            # Step 1: Set complexity and basic info
            complexity = parsed_data.get('article_complexity', 'simple')
            self.article_card.set_complexity_level(complexity)
            
            num_datasets = int(parsed_data.get('num_datasets', 1))
            
            # Step 2: Populate common information
            self.article_card.update_common_info(
                general_workflow=parsed_data.get('general_workflow', ''),
                tissue_type=parsed_data.get('tissue_type', ''),
                disease_context=parsed_data.get('disease_context', ''),
                key_findings=parsed_data.get('key_findings', '')
            )
            
            # Step 3: Populate default/primary methodology
            self.article_card.update_methodology('filtering', parsed_data.get('filtering_methodology', ''))
            self.article_card.update_methodology('preprocessing', parsed_data.get('preprocessing_methodology', ''))
            self.article_card.update_methodology('clustering', parsed_data.get('clustering_methodology', ''))
            self.article_card.update_methodology('annotation_strategy', parsed_data.get('annotation_strategy', ''))
            
            # Main cell types
            if 'main_cell_types' in parsed_data:
                cell_types = [ct.strip() for ct in parsed_data['main_cell_types'].split(',')]
                self.article_card.update_cell_types(cell_types=cell_types, dataset='default')
            
            # Step 4: Parse dataset-specific information if multiple datasets
            if num_datasets > 1:
                for i in range(1, num_datasets + 1):
                    dataset_id = parsed_data.get(f'dataset_{i}_id')
                    if dataset_id:
                        self.article_card.add_dataset(
                            dataset_id=dataset_id,
                            description=parsed_data.get(f'dataset_{i}_description', '')
                        )
                        
                        # Parse dataset-specific cell types
                        if f'dataset_{i}_cell_types' in parsed_data:
                            ds_cell_types = [ct.strip() for ct in parsed_data[f'dataset_{i}_cell_types'].split(',')]
                            self.article_card.update_cell_types(cell_types=ds_cell_types, dataset=dataset_id)
                        
                        # Parse methodology differences
                        if f'dataset_{i}_methodology_differences' in parsed_data:
                            method_diff = parsed_data[f'dataset_{i}_methodology_differences']
                            # Store as a note in the dataset
                            self.article_card.datasets[dataset_id]['methodology_notes'] = method_diff
            
            # Assess complexity and calculate token savings
            self.article_card.assess_complexity(original_text_length=len(self.extracted_text))
            
            # Log card statistics
            stats = self.article_card.card_stats
            logging.info(f"📊 Card Statistics:")
            logging.info(f"  - Complexity: {self.article_card.complexity_level}")
            logging.info(f"  - Type: {self.article_card.card_type}")
            logging.info(f"  - Datasets: {stats['num_datasets']}")
            logging.info(f"  - Estimated card size: {stats['estimated_tokens']} tokens")
            logging.info(f"  - Original text size: {stats['original_tokens']} tokens")
            logging.info(f"  - Savings ratio: {stats['savings_ratio']:.1%}")
            
            if stats['recommended']:
                logging.info(f"✅ Card is recommended (saves {stats['estimated_tokens']} tokens per run)")
            else:
                logging.warning(f"⚠️ Card may not be effective (only saves {stats['savings_ratio']:.1%})")
                logging.warning(f"Consider using full text mode for this complex article")
            
            # Save card
            card_path = self.article_card.save(self.card_manager.cache_dir)
            logging.info(f"💾 Article card saved: {card_path}")
            
        except Exception as e:
            import traceback
            logging.warning(f"Failed to create article card: {e}")
            logging.debug(traceback.format_exc())
            logging.info("Will use full text mode.")
            self.article_card = None
            self.use_article_card = False
    
    def set_data_context(self, adata):
        """
        从 AnnData 对象推断数据上下文，用于智能卡片匹配
        
        Args:
            adata: AnnData 对象
        """
        import logging
        
        # 尝试从 uns 或 obs 推断组织、疾病、平台等
        self.data_context = {}
        
        # 推断平台
        if 'platform' in adata.uns:
            self.data_context['platform'] = adata.uns['platform']
        elif 'chemistry_description' in adata.uns:
            # 10X数据
            if '3\'' in adata.uns['chemistry_description']:
                self.data_context['platform'] = '10x_3prime'
            elif '5\'' in adata.uns['chemistry_description']:
                self.data_context['platform'] = '10x_5prime'
        
        # 推断细胞数
        self.data_context['cell_count'] = adata.n_obs
        
        # 推断基因数
        self.data_context['gene_count'] = adata.n_vars
        
        # 检查是否有批次效应
        if 'Batch' in adata.obs.columns or 'batch' in adata.obs.columns:
            self.data_context['has_batch_effect'] = True
        
        logging.debug(f"Inferred data context: {self.data_context}")
    
    def _smart_match_card(self):
        """
        使用智能匹配从卡片库中选择最合适的卡片
        
        Returns:
            最佳匹配的卡片，如果没有找到则返回 None
        """
        try:
            from .enhanced_card import CardLibrary
            import logging
            
            library = CardLibrary(self.card_manager.cache_dir)
            
            if not library.cards:
                logging.warning("Card library is empty, falling back to PDF-based card")
                return self.card_manager.get_or_create_card(self.pdf_path)
            
            # 使用智能匹配
            logging.info("🔍 Using smart card matching...")
            best_card = library.find_best_card(
                self.data_context, 
                interactive=False  # 默认自动选择，可以配置为交互模式
            )
            
            if best_card:
                logging.info(f"✅ Matched card: {best_card.metadata.get('title', 'Unknown')}")
                logging.info(f"   Quality: {best_card.quality.get_rarity_emoji()} {best_card.quality.rarity}")
                if hasattr(best_card, 'similarity'):
                    logging.info(f"   Similarity: {best_card.similarity:.1%}")
                return best_card
            else:
                logging.warning("No matching card found, falling back to PDF-based card")
                return self.card_manager.get_or_create_card(self.pdf_path)
                
        except ImportError:
            import logging
            logging.warning("Enhanced card system not available, using basic cards")
            return self.card_manager.get_or_create_card(self.pdf_path)
        except Exception as e:
            import logging
            logging.error(f"Smart matching failed: {e}, falling back to PDF-based card")
            return self.card_manager.get_or_create_card(self.pdf_path)
    
    def clear_intermediate_messages(self):
        """
        Clear intermediate messages to prevent token accumulation.
        
        When using article card:
        - Only keeps system message and last Q&A pair
        - Card context is injected temporarily, not stored in history
        
        When using full text:
        - Keeps system, article text, and initial response
        """
        if self.use_article_card and self.article_card:
            # Card mode: only keep system message + last exchange
            # Card context will be re-injected as needed
            if len(self.messages) > 1:
                system_msg = self.messages[0] if self.messages[0].get('role') == 'system' else None
                # Keep last 2 messages (last Q&A)
                last_messages = self.messages[-2:] if len(self.messages) >= 2 else self.messages[-1:]
                
                self.messages = []
                if system_msg:
                    self.messages.append(system_msg)
                self.messages.extend(last_messages)
        else:
            # Full text mode: keep first 3 messages (system, article, initial response)
            if len(self.messages) > 3:
                self.messages = self.messages[:3]
    
    @abstractmethod
    def create_client(self):
        pass
    
    @abstractmethod
    def _retrieve(self):
        pass
    
    @abstractmethod
    def _tool_retrieve(self):
        pass
    
    def _update_token_usage(self, usage_info: dict, call_type: str = 'chat'):
        """Update token usage statistics"""
        if usage_info:
            prompt_tokens = usage_info.get('prompt_tokens', 0)
            completion_tokens = usage_info.get('completion_tokens', 0)
            total_tokens = usage_info.get('total_tokens', prompt_tokens + completion_tokens)
            
            self.token_usage['total_prompt_tokens'] += prompt_tokens
            self.token_usage['total_completion_tokens'] += completion_tokens
            self.token_usage['total_tokens'] += total_tokens
            
            # Record individual API call
            self.token_usage['api_calls'].append({
                'type': call_type,
                'prompt_tokens': prompt_tokens,
                'completion_tokens': completion_tokens,
                'total_tokens': total_tokens,
                'timestamp': time.time()
            })
            
            # Estimate cost (rough estimates for common models)
            cost_per_1k_tokens = self._get_cost_per_1k_tokens()
            call_cost = (total_tokens / 1000) * cost_per_1k_tokens
            self.token_usage['cost_estimate'] += call_cost
            
            # Show real-time token usage if enabled
            self._show_realtime_token_usage(call_type, prompt_tokens, completion_tokens, total_tokens, call_cost)
    
    def _get_cost_per_1k_tokens(self):
        """Get estimated cost per 1k tokens for the current model"""
        # Rough cost estimates (as of 2024)
        cost_map = {
            'gpt-4': 0.03,  # $0.03 per 1k tokens
            'gpt-4-turbo': 0.01,
            'gpt-3.5-turbo': 0.002,
            'deepseek-chat': 0.0014,
            'claude-3-opus': 0.015,
            'claude-3-sonnet': 0.003,
            'claude-3-haiku': 0.00025
        }
        
        model_lower = self.model.lower()
        for model_key, cost in cost_map.items():
            if model_key in model_lower:
                return cost
        
        # Default fallback
        return 0.002
    
    def get_token_usage_summary(self):
        """Get detailed token usage summary"""
        return {
            'total_prompt_tokens': self.token_usage['total_prompt_tokens'],
            'total_completion_tokens': self.token_usage['total_completion_tokens'],
            'total_tokens': self.token_usage['total_tokens'],
            'total_api_calls': len(self.token_usage['api_calls']),
            'estimated_cost_usd': round(self.token_usage['cost_estimate'], 4),
            'api_calls_breakdown': self.token_usage['api_calls']
        }
    
    def print_token_usage_table(self):
        """Print a formatted token usage table"""
        from termcolor import colored
        import logging
        
        summary = self.get_token_usage_summary()
        
        logging.info(colored('\n' + '='*60, color='cyan'))
        logging.info(colored('TOKEN USAGE SUMMARY', color='cyan', attrs=['bold']))
        logging.info(colored('='*60, color='cyan'))
        logging.info(colored(f'Total API Calls: {summary["total_api_calls"]}', color='white'))
        logging.info(colored(f'Total Prompt Tokens: {summary["total_prompt_tokens"]:,}', color='yellow'))
        logging.info(colored(f'Total Completion Tokens: {summary["total_completion_tokens"]:,}', color='yellow'))
        logging.info(colored(f'Total Tokens: {summary["total_tokens"]:,}', color='yellow'))
        logging.info(colored(f'Estimated Cost: ${summary["estimated_cost_usd"]:.4f}', color='red', attrs=['bold']))
        
        # Show breakdown by call type
        call_types = {}
        for call in summary['api_calls_breakdown']:
            call_type = call['type']
            if call_type not in call_types:
                call_types[call_type] = {'count': 0, 'tokens': 0}
            call_types[call_type]['count'] += 1
            call_types[call_type]['tokens'] += call['total_tokens']
        
        logging.info(colored('\nBreakdown by Call Type:', color='cyan'))
        for call_type, stats in call_types.items():
            logging.info(colored(f'  {call_type}: {stats["count"]} calls, {stats["tokens"]:,} tokens', color='white'))
        
        logging.info(colored('='*60, color='cyan'))
    
    def _show_realtime_token_usage(self, call_type: str, prompt_tokens: int, completion_tokens: int, total_tokens: int, call_cost: float):
        """Show real-time token usage for each API call"""
        try:
            import configparser
            config = configparser.ConfigParser()
            config.read('config.ini')
            
            if config.getboolean('OPTIONS', 'SHOW_DETAILED_TOKEN_USAGE', fallback=True):
                from termcolor import colored
                import logging
                
                logging.info(colored(f'🔹 {call_type.upper()} API Call: {prompt_tokens:,} prompt + {completion_tokens:,} completion = {total_tokens:,} total tokens (${call_cost:.4f})', color='blue'))
        except:
            pass  # Silently fail if config not available

class Openai(BaseClient):
    def __init__(self, pdf_path: str = None, config_path: str = 'config.ini'):
        super().__init__(pdf_path, config_path)
        self.create_client()

    def create_client(self):
        self.client = OpenAI(api_key=self.api_key, base_url=self.api_base_url)

    # add retrieve method   
    def _retrieve(self,
                 messages: list, 
                 max_tokens: int = 1000,
                 max_retries: int = 3
                 ):

        retry_times = 0
        while retry_times < max_retries:
            try:
                completion = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=max_tokens
                )
                
                # Record token usage
                if hasattr(completion, 'usage') and completion.usage:
                    usage_info = {
                        'prompt_tokens': completion.usage.prompt_tokens,
                        'completion_tokens': completion.usage.completion_tokens,
                        'total_tokens': completion.usage.total_tokens
                    }
                    self._update_token_usage(usage_info, 'chat')
                
                break
                
            except Exception as e:
                retry_times += 1
                time.sleep(5*retry_times)
                print(f"Error: {e}, retrying {retry_times} times")
                if retry_times == max_retries:
                    raise e
                continue
        
        return completion.choices[0].message.content
    
    def _tool_retrieve(self,
                       messages: list,
                       max_tokens: int = 1000,
                       max_retries: int = 3
                       ):
        
        retry_times = 0
        while retry_times < max_retries:
            try:
                completion = self.client.chat.completions.create(
                    model=self.tool_model,
                    messages=messages,
                    max_tokens=max_tokens
                )
                
                # Record token usage
                if hasattr(completion, 'usage') and completion.usage:
                    usage_info = {
                        'prompt_tokens': completion.usage.prompt_tokens,
                        'completion_tokens': completion.usage.completion_tokens,
                        'total_tokens': completion.usage.total_tokens
                    }
                    self._update_token_usage(usage_info, 'tool')
                
                break
                
            except Exception as e:
                time.sleep(5*retry_times)
                retry_times += 1
                print(f"Error: {e}, retrying {retry_times} times")
                if retry_times == max_retries:
                    raise e
                continue
            
        return completion.choices[0].message.content
    
class Claude3(BaseClient):
    def __init__(self, pdf_path: str = None, config_path: str = 'config.ini'):
        super().__init__(pdf_path, config_path)
        self.create_client()
        
    def create_client(self):
        self.client = anthropic.Anthropic(api_key=self.api_key)
    
    # add retrieve method
    def _retrieve(self, 
                 messages: list, 
                 max_tokens: int = 1000,
                 max_retries: int = 3
                 ):
        
        retry_times = 0
        while retry_times < max_retries:
            try:
                completion = self.client.messages.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=max_tokens
                )
                
                # Record token usage
                if hasattr(completion, 'usage') and completion.usage:
                    usage_info = {
                        'prompt_tokens': completion.usage.input_tokens,
                        'completion_tokens': completion.usage.output_tokens,
                        'total_tokens': completion.usage.input_tokens + completion.usage.output_tokens
                    }
                    self._update_token_usage(usage_info, 'chat')
                
                break
                
            except Exception as e:
                time.sleep(5*retry_times)
                retry_times += 1
                print(f"Error: {e}, retrying {retry_times} times")
                if retry_times == max_retries:
                    raise e
                continue
        
        return completion.content[0].text
    
    def _tool_retrieve(self,
                        messages: list,
                        max_tokens: int = 1000,
                        max_retries: int = 3
                        ):
          
        retry_times = 0
        while retry_times < max_retries:
            try:
                completion = self.client.messages.create(
                    model=self.tool_model,
                    messages=messages,
                    max_tokens=max_tokens
                )
                
                # Record token usage
                if hasattr(completion, 'usage') and completion.usage:
                    usage_info = {
                        'prompt_tokens': completion.usage.input_tokens,
                        'completion_tokens': completion.usage.output_tokens,
                        'total_tokens': completion.usage.input_tokens + completion.usage.output_tokens
                    }
                    self._update_token_usage(usage_info, 'tool')
                
                break
                
            except Exception as e:
                retry_times += 1
                time.sleep(5*retry_times)
                print(f"Error: {e}, retrying {retry_times} times")
                if retry_times == max_retries:
                    raise e
                continue
        
        return completion.content[0].text

    def update_messages(func):
        def wrapper(self, *args, **kwargs):
            resp = func(self, *args, **kwargs)
            self.messages.append({"role": "assistant", "content": resp})
            return resp
        return wrapper

    @update_messages
    def initiate_propmt(self, 
                        initial_message: str = Prompts().get_prompt('SYSTEM_PROMPT'),
                        user_message: str = Prompts().get_prompt('USER_ARTICLE_PROMPT'),
                        ):
        
        if self.extracted_text == '':
            raise ValueError('No PDF file provided')

         # claude3 does not have a system message
        initial_message += user_message
        initial_message += self.extracted_text
        self.messages.append({"role": "user", "content": initial_message})
        
        resp = self._retrieve(self.messages)
        
        return resp
    
def get_cell_type_embedding_by_llm(cell_types: List[str],
                                   prefix = '',
                                   config_path: str = 'config.ini'
                                   ) -> List[np.ndarray]:
    """
    Get cell type embeddings by using the OpenAI API.
    """
    
    config = configparser.ConfigParser()
    config.read(config_path)
    
    cell_types = [prefix+x for x in cell_types]
    embedding_api_key = config['API']['EMBEDDING_API_KEY']
    azure_endpoint = config['API']['EMBEDDING_ENDPOINT']
    
    if config['API']['API_STYLES'] == 'same':
        if 'openai' in config['API']['TYPE']:
            agent = OpenAI(api_key=config['API']['API_KEY'], base_url=config['API']['API_BASE_URL'])
        elif 'claude' in config['API']['TYPE']:
            raise ValueError('Claude3 does not support embedding API.')
        
        emb = [agent.embeddings.create(input = [x], model=config['API']['EMBEDDING_MODEL']).data[0].embedding for x in cell_types]
    
    elif config['API']['API_STYLES'] == 'azure':
        client = AzureOpenAI(
        api_key=embedding_api_key, api_version="2024-02-01", azure_endpoint=azure_endpoint
        )
        response = client.embeddings.create(
            model=config['API']['EMBEDDING_MODEL'], input=cell_types
        )
        emb = [x.embedding for x in response.data]
    
    elif config['API']['API_STYLES'] == 'openai':
        client = OpenAI(api_key=embedding_api_key, base_url=azure_endpoint)
        emb = [client.embeddings.create(input = [x], model=config['API']['EMBEDDING_MODEL']).data[0].embedding for x in cell_types]
    
    return emb