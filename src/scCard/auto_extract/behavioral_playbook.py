"""
Behavioral Playbook System for scCard

Implements meta-cognitive strategy for extracting and reusing reasoning behaviors
to improve parameter extraction accuracy and reduce token usage.

Based on the concept of:
1. Solution Prompt → Generate detailed reasoning
2. Reflection Prompt → Identify reusable behaviors
3. Behavior Prompt → Formalize behaviors
4. Retrieval → Find relevant behaviors
5. Behavior-conditioned Reasoning → Apply behaviors to new problems
"""

import json
import os
from typing import List, Dict, Optional
import logging
from pathlib import Path
import yaml


class Behavior:
    """
    A single reusable reasoning behavior.
    
    Attributes:
        name: Short identifier for the behavior
        instruction: Detailed instruction on how to apply this behavior
        domain: Which stage this behavior applies to (filtering, preprocessing, etc.)
        examples: Example applications of this behavior
        success_rate: Track how often this behavior leads to correct extraction
        enabled: Whether this behavior is active
        priority: Priority for retrieval (higher = more important)
    """
    
    def __init__(self, name: str, instruction: str, domain: str, examples: List[Dict] = None,
                 enabled: bool = True, priority: int = 5):
        self.name = name
        self.instruction = instruction
        self.domain = domain
        self.examples = examples or []
        self.success_rate = 1.0
        self.usage_count = 0
        self.enabled = enabled
        self.priority = priority
    
    def to_dict(self) -> Dict:
        return {
            'name': self.name,
            'instruction': self.instruction,
            'domain': self.domain,
            'examples': self.examples,
            'success_rate': self.success_rate,
            'usage_count': self.usage_count,
            'enabled': self.enabled,
            'priority': self.priority,
        }
    
    @classmethod
    def from_dict(cls, data: Dict, domain: str = None) -> 'Behavior':
        behavior = cls(
            name=data['name'],
            instruction=data['instruction'],
            domain=domain or data.get('domain', 'unknown'),
            examples=data.get('examples', []),
            enabled=data.get('enabled', True),
            priority=data.get('priority', 5)
        )
        behavior.success_rate = data.get('success_rate', 1.0)
        behavior.usage_count = data.get('usage_count', 0)
        return behavior
    
    def format_for_prompt(self) -> str:
        """Format behavior for inclusion in prompt."""
        formatted = f"Behavior: {self.name}\n"
        formatted += f"Instruction: {self.instruction}\n"
        if self.examples:
            formatted += f"Example: {self.examples[0]['input']} → {self.examples[0]['output']}\n"
        return formatted


class BehavioralPlaybook:
    """
    Manages a collection of reusable reasoning behaviors for parameter extraction.
    Loads behaviors from YAML configuration file for easy customization.
    """
    
    def __init__(self, playbook_dir: str = '.cache/behavioral_playbook', 
                 config_file: str = None):
        """
        Initialize the behavioral playbook.
        
        Args:
            playbook_dir: Directory to store behavior statistics and cache
            config_file: Path to YAML behavior configuration file. If None, uses default.
        """
        self.playbook_dir = playbook_dir
        os.makedirs(playbook_dir, exist_ok=True)
        
        self.behaviors: Dict[str, List[Behavior]] = {
            'filtering': [],
            'preprocessing': [],
            'clustering': [],
            'annotation': [],
            'complexity_assessment': [],
            'dimensionality_reduction': [],
            'special_analysis': [],
        }
        
        # Determine config file path
        if config_file is None:
            # Default to behaviors_scRNAseq.yaml in utils directory
            current_dir = Path(__file__).parent.parent
            config_file = current_dir / 'utils' / 'behaviors_scRNAseq.yaml'
        
        self.config_file = config_file
        
        # Load behaviors from YAML config
        self._load_behaviors_from_yaml()
        
        # Load cached statistics (usage counts, success rates)
        self._load_statistics()
    
    def _load_behaviors_from_yaml(self):
        """Load behaviors from YAML configuration file."""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # Load behaviors for each domain
            for domain in self.behaviors.keys():
                if domain in config and isinstance(config[domain], list):
                    for behavior_data in config[domain]:
                        behavior = Behavior.from_dict(behavior_data, domain=domain)
                        self.behaviors[domain].append(behavior)
            
            total_behaviors = sum(len(b) for b in self.behaviors.values())
            logging.info(f"📚 Loaded {total_behaviors} behaviors from {self.config_file}")
            
        except FileNotFoundError:
            logging.warning(f"Behavior config file not found: {self.config_file}")
            logging.warning("Using fallback: initializing default behaviors in code")
            self._initialize_default_behaviors()
        except Exception as e:
            logging.error(f"Error loading behaviors from YAML: {e}")
            logging.warning("Using fallback: initializing default behaviors in code")
            self._initialize_default_behaviors()
    
    def _initialize_default_behaviors(self):
        """Initialize with hand-crafted default behaviors based on common patterns."""
        
        # Filtering behaviors
        self.add_behavior(Behavior(
            name="extract_gene_threshold",
            instruction="Look for phrases like '>X genes', 'more than X genes', 'at least X genes' to identify minimum gene thresholds. Extract the number X.",
            domain="filtering",
            examples=[
                {"input": "Cells with >500 detected genes", "output": "filter_cells_min_genes: 500"},
                {"input": "at least 200 genes per cell", "output": "filter_cells_min_genes: 200"}
            ]
        ))
        
        self.add_behavior(Behavior(
            name="extract_mitochondrial_cutoff",
            instruction="Look for mitochondrial (mito, mt, MT) percentages with cutoffs like '<X%', 'less than X%'. Extract X as the maximum threshold.",
            domain="filtering",
            examples=[
                {"input": "<15% mitochondrial genes", "output": "filter_mito_percentage_max: 15"},
                {"input": "mitochondrial content below 20%", "output": "filter_mito_percentage_max: 20"}
            ]
        ))
        
        # Preprocessing behaviors
        self.add_behavior(Behavior(
            name="identify_normalization_method",
            instruction="Look for normalization keywords: 'SCTransform', 'scale factor of X', 'normalized to X reads'. Map to appropriate method.",
            domain="preprocessing",
            examples=[
                {"input": "normalized to 10,000 reads per cell", "output": "normalize_total_target_sum: 10000"},
                {"input": "SCTransform normalization", "output": "normalization_method: SCTransform"}
            ]
        ))
        
        self.add_behavior(Behavior(
            name="extract_hvg_count",
            instruction="Look for 'X most variable genes', 'top X genes', 'X HVGs'. Extract the number of highly variable genes.",
            domain="preprocessing",
            examples=[
                {"input": "2000 most variable genes", "output": "highly_variable_genes_num: 2000"},
                {"input": "selected top 3000 HVGs", "output": "highly_variable_genes_num: 3000"}
            ]
        ))
        
        # Clustering behaviors
        self.add_behavior(Behavior(
            name="identify_clustering_algorithm",
            instruction="Look for clustering algorithm names: 'Leiden', 'Louvain', 'k-means'. Extract the exact algorithm name.",
            domain="clustering",
            examples=[
                {"input": "cells were clustered using Leiden algorithm", "output": "unsupervised_cluster_method: leiden"},
                {"input": "Louvain clustering was performed", "output": "unsupervised_cluster_method: louvain"}
            ]
        ))
        
        self.add_behavior(Behavior(
            name="extract_resolution_parameter",
            instruction="Look for resolution values: 'resolution X', 'resolution of X', 'resolutions ranging from X to Y'. Extract numerical values.",
            domain="clustering",
            examples=[
                {"input": "Leiden clustering at resolution 0.5", "output": "resolution: 0.5"},
                {"input": "multiple resolutions (0.1-10)", "output": "resolution_list: [0.1, 10]"}
            ]
        ))
        
        # Complexity assessment behaviors
        self.add_behavior(Behavior(
            name="detect_multiple_datasets",
            instruction="Look for indicators of multiple datasets: numbered cohorts, species comparisons, tissue types, experimental conditions. Count distinct datasets.",
            domain="complexity_assessment",
            examples=[
                {"input": "mouse model and human patient samples", "output": "num_datasets: 2"},
                {"input": "cohort 1 (n=5), cohort 2 (n=8), cohort 3 (n=6)", "output": "num_datasets: 3"}
            ]
        ))
        
        self.add_behavior(Behavior(
            name="identify_methodology_variations",
            instruction="Look for statements indicating different methods for different datasets: 'for mouse...', 'in human samples...', 'respectively'. This suggests complexity.",
            domain="complexity_assessment",
            examples=[
                {"input": ">200 genes for mouse, >500 for human", "output": "methodology_variations: true"},
                {"input": "same parameters across all samples", "output": "methodology_variations: false"}
            ]
        ))
        
        logging.info(f"Initialized playbook with {sum(len(b) for b in self.behaviors.values())} default behaviors")
        self._save_playbook()
    
    def add_behavior(self, behavior: Behavior):
        """Add a new behavior to the playbook."""
        if behavior.domain in self.behaviors:
            # Check if behavior with same name exists
            existing = [b for b in self.behaviors[behavior.domain] if b.name == behavior.name]
            if existing:
                logging.warning(f"Behavior '{behavior.name}' already exists in {behavior.domain}, skipping")
                return
            
            self.behaviors[behavior.domain].append(behavior)
            logging.info(f"Added behavior '{behavior.name}' to {behavior.domain}")
        else:
            logging.warning(f"Unknown domain: {behavior.domain}")
    
    def retrieve_behaviors(self, domain: str, top_k: int = 5) -> List[Behavior]:
        """
        Retrieve relevant behaviors for a specific domain.
        Only returns enabled behaviors, sorted by priority and success rate.
        
        Args:
            domain: The processing stage (filtering, preprocessing, etc.)
            top_k: Maximum number of behaviors to retrieve
            
        Returns:
            List of most relevant behaviors
        """
        if domain not in self.behaviors:
            return []
        
        # Filter to only enabled behaviors
        enabled_behaviors = [b for b in self.behaviors[domain] if b.enabled]
        
        # Sort by: priority (desc), success_rate (desc), usage_count (desc)
        sorted_behaviors = sorted(
            enabled_behaviors,
            key=lambda b: (b.priority, b.success_rate, b.usage_count),
            reverse=True
        )
        
        return sorted_behaviors[:top_k]
    
    def format_behaviors_for_prompt(self, domain: str) -> str:
        """
        Format relevant behaviors as a prompt section.
        
        Args:
            domain: The processing stage
            
        Returns:
            Formatted string to inject into prompt
        """
        behaviors = self.retrieve_behaviors(domain)
        
        if not behaviors:
            return ""
        
        formatted = "\n=== Available Reasoning Behaviors ===\n"
        formatted += "You can use these proven extraction patterns. When you use a behavior, cite it by name.\n\n"
        
        for i, behavior in enumerate(behaviors, 1):
            formatted += f"{i}. {behavior.format_for_prompt()}\n"
        
        formatted += "=== End of Behaviors ===\n"
        
        return formatted
    
    def extract_behaviors_from_solution(self, problem: str, solution: str, domain: str, 
                                       agent) -> List[Behavior]:
        """
        Use meta-cognitive reflection to extract reusable behaviors from a solution.
        
        This implements the three-step process:
        1. Solution already provided
        2. Reflection prompt → identify behaviors
        3. Behavior prompt → formalize behaviors
        
        Args:
            problem: The original problem/prompt
            solution: The model's solution
            domain: Which stage this applies to
            agent: The LLM agent to use for reflection
            
        Returns:
            List of extracted behaviors
        """
        # Step 2: Reflection prompt
        reflection_prompt = f"""You previously solved this problem:

PROBLEM:
{problem}

YOUR SOLUTION:
{solution}

Now, reflect on your reasoning process. Identify specific, reusable reasoning patterns or "behaviors" that you used to solve this problem. Focus on patterns that could be applied to similar problems in the future.

For each behavior you identify:
1. What specific pattern or strategy did you use?
2. When is this pattern applicable?
3. What are the key indicators to look for?

Provide your reflection in a structured format."""

        reflection_response = agent._tool_retrieve(messages=[{
            "role": "user",
            "content": reflection_prompt
        }], max_tokens=1000)
        
        # Step 3: Behavior formalization prompt
        behavior_prompt = f"""Based on this reflection:

{reflection_response}

Formalize the identified behaviors into structured format. For each behavior, provide:

behavior_name: [short_snake_case_name]
instruction: [clear, actionable instruction on how to apply this behavior]
example_input: [example text where this behavior applies]
example_output: [expected extraction result]

Provide behaviors in JSON array format."""

        behavior_response = agent._tool_retrieve(messages=[{
            "role": "user",
            "content": behavior_prompt
        }], max_tokens=1500)
        
        # Parse behaviors from response
        extracted_behaviors = self._parse_behaviors_from_response(behavior_response, domain)
        
        return extracted_behaviors
    
    def _parse_behaviors_from_response(self, response: str, domain: str) -> List[Behavior]:
        """Parse behavior definitions from LLM response."""
        behaviors = []
        
        try:
            # Try to find JSON array in response
            import re
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                behaviors_data = json.loads(json_match.group())
                
                for b_data in behaviors_data:
                    behavior = Behavior(
                        name=b_data.get('behavior_name', 'unnamed'),
                        instruction=b_data.get('instruction', ''),
                        domain=domain,
                        examples=[{
                            'input': b_data.get('example_input', ''),
                            'output': b_data.get('example_output', '')
                        }]
                    )
                    behaviors.append(behavior)
        except Exception as e:
            logging.warning(f"Failed to parse behaviors from response: {e}")
        
        return behaviors
    
    def update_behavior_stats(self, behavior_name: str, domain: str, success: bool):
        """Update behavior statistics based on usage outcome."""
        for behavior in self.behaviors.get(domain, []):
            if behavior.name == behavior_name:
                behavior.usage_count += 1
                
                # Update success rate with exponential moving average
                alpha = 0.1
                behavior.success_rate = (alpha * (1.0 if success else 0.0) + 
                                        (1 - alpha) * behavior.success_rate)
                
                self._save_statistics()
                break
    
    def _save_statistics(self):
        """Save behavior statistics (usage counts, success rates) to disk."""
        stats_data = {}
        for domain, behaviors in self.behaviors.items():
            stats_data[domain] = {}
            for behavior in behaviors:
                stats_data[domain][behavior.name] = {
                    'usage_count': behavior.usage_count,
                    'success_rate': behavior.success_rate
                }
        
        stats_path = os.path.join(self.playbook_dir, 'behavior_stats.json')
        with open(stats_path, 'w') as f:
            json.dump(stats_data, f, indent=2)
    
    def _load_statistics(self):
        """Load behavior statistics from disk and update behaviors."""
        stats_path = os.path.join(self.playbook_dir, 'behavior_stats.json')
        
        if os.path.exists(stats_path):
            try:
                with open(stats_path, 'r') as f:
                    stats_data = json.load(f)
                
                # Update behavior statistics
                for domain, behavior_stats in stats_data.items():
                    if domain in self.behaviors:
                        for behavior in self.behaviors[domain]:
                            if behavior.name in behavior_stats:
                                behavior.usage_count = behavior_stats[behavior.name]['usage_count']
                                behavior.success_rate = behavior_stats[behavior.name]['success_rate']
                
                logging.info(f"Loaded behavior statistics from {stats_path}")
            except Exception as e:
                logging.warning(f"Could not load behavior statistics: {e}")
    
    def get_stats(self) -> Dict:
        """Get statistics about the playbook."""
        stats = {}
        for domain, behaviors in self.behaviors.items():
            stats[domain] = {
                'count': len(behaviors),
                'avg_success_rate': sum(b.success_rate for b in behaviors) / len(behaviors) if behaviors else 0,
                'total_usage': sum(b.usage_count for b in behaviors)
            }
        return stats

