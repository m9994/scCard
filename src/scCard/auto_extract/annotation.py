import scanpy as sc
import pandas as pd
import anndata as ad
import warnings
from typing import List, Dict

from .parse_params import Params

def get_marker_genes(adata: ad.AnnData,
                     params: Params,
                     fast_mode: bool = False,
                     ) -> tuple[ad.AnnData, dict]:
    """
    Find marker genes for each cluster.
    """
    
    cluster_key = params.get_params['unsupervised_cluster_method']
    
    warnings.filterwarnings('ignore', category=RuntimeWarning)    
    warnings.simplefilter(action="ignore", category=pd.errors.PerformanceWarning)
    # use wilcoxon rank sum test to find differentially expressed genes
    if not fast_mode:
        sc.tl.rank_genes_groups(adata, cluster_key, method='wilcoxon', n_genes=20, tie_correct=True, use_raw=False)
    else:
        sc.tl.rank_genes_groups(adata, cluster_key, method='t-test', n_genes=20, use_raw=False)
    
    marker_genes = {}
    for cluster in adata.obs[cluster_key].cat.categories:
        marker_genes[int(cluster)] = list(adata.uns['rank_genes_groups']['names'][cluster][:10].copy())

    return adata, marker_genes
    
def annotate(adata: ad.AnnData,
             annotation_dict: Dict[int, List[str]],
             params: Params,
             final: bool = False,
             verbose_annot: bool = False,
             ) -> ad.AnnData:
    """
    Annotate clusters based on marker genes.
    """
    
    cluster_key = params.get_params['unsupervised_cluster_method']
    
    adata.obs[cluster_key] = adata.obs[cluster_key].astype(int)
    
    rename_dict = {key: value[0] for key, value in annotation_dict.items()}
    certainty_dict = {key: value[1] for key, value in annotation_dict.items()}
    source_dict = {key: value[2] for key, value in annotation_dict.items()}
    if verbose_annot:
        tissue_dict = {key: value[3] for key, value in annotation_dict.items()}
        disease_dict = {key: value[4] for key, value in annotation_dict.items()}
        developmental_stage_dict = {key: value[5] for key, value in annotation_dict.items()}
    
    adata.obs['Certainty'] = adata.obs[cluster_key].map(certainty_dict)
    adata.obs['Source'] = adata.obs[cluster_key].map(source_dict)
    if verbose_annot:
        adata.obs['Tissue'] = adata.obs[cluster_key].map(tissue_dict)
        adata.obs['Disease'] = adata.obs[cluster_key].map(disease_dict)
        adata.obs['Developmental_stage'] = adata.obs[cluster_key].map(developmental_stage_dict)

    if final:
        adata.obs[cluster_key] = adata.obs[cluster_key].map(rename_dict).str.replace('/', '|').astype('category')
    else:
        adata.obs[f"{cluster_key}_rough"] = adata.obs[cluster_key].map(rename_dict).str.replace('/', '|').astype('category')
    
    return adata

def query_datasets(adata: ad.AnnData,
                   params: Params,
                   percision: int = 3, # Precision of the mean expression values
                     ) -> Dict[str, List[float]]:
    
    query_df = adata.obs.copy()
    # query mean expression of clusters
    mean_expression_dict = {}
    for gene in params['genes_to_query']:
        if gene not in adata.var_names:
            continue
        query_df[gene] = adata.raw[:, gene].X.toarray().flatten()
        mean_expression_dict[gene] = query_df.groupby(params.get_params['unsupervised_cluster_method'])[gene].mean().tolist()
        mean_expression_dict[gene] = [round(x, percision) for x in mean_expression_dict[gene]]
    
    return mean_expression_dict

def simple_annotate(adata: ad.AnnData,
                    annotation_dict: Dict[int, str],
                    params: Params,
                    key_added: str,
                    cluster_key: str = None,
                    ) -> ad.AnnData:
    
    if cluster_key is None:
        cluster_key = params.get_params['unsupervised_cluster_method']
    
    if key_added in adata.obs.keys():
        raise ValueError(f"{key_added} already exists in adata.obs.")
    
    try:
        adata.obs[cluster_key] = adata.obs[cluster_key].astype(int)
    except:
        pass
    
    adata.obs[key_added] = adata.obs[cluster_key].map(annotation_dict)
    adata.obs[key_added] = adata.obs[key_added].astype('category')
    
    return adata

def perform_subpopulation_analysis(adata: ad.AnnData,
                                 cell_type_name: str,
                                 cell_type_profile: dict,
                                 marker_genes: dict,
                                 params: Params,
                                 claude_agent) -> ad.AnnData:
    """
    Perform subpopulation analysis for a specific cell type
    """
    import logging
    from termcolor import colored
    
    logging.info(colored(f'Performing subpopulation analysis for {cell_type_name}', color='cyan', attrs=['bold']))
    
    # Get cells of this specific cell type
    cluster_key = params.get_params['unsupervised_cluster_method']
    cell_type_clusters = adata.obs[adata.obs[cluster_key].str.contains(cell_type_name, case=False, na=False)]
    
    if len(cell_type_clusters) == 0:
        logging.warning(f'No clusters found for cell type: {cell_type_name}')
        return adata
    
    # Extract cells belonging to this cell type
    cell_type_mask = adata.obs[cluster_key].str.contains(cell_type_name, case=False, na=False)
    cell_type_adata = adata[cell_type_mask].copy()
    
    if cell_type_adata.n_obs < 100:  # Need sufficient cells for subpopulation analysis
        logging.warning(f'Insufficient cells ({cell_type_adata.n_obs}) for subpopulation analysis of {cell_type_name}')
        return adata
    
    logging.info(f'Found {cell_type_adata.n_obs} cells for {cell_type_name} subpopulation analysis')
    
    # Generate subpopulation analysis prompt
    subpopulation_prompt = params.get_prompt('SUBPOPULATION_ANALYSIS_PROMPT').format(
        cell_type_name=cell_type_name,
        cell_type_profile=str(cell_type_profile),
        marker_genes=str(marker_genes)
    )
    
    # Get LLM response for subpopulation analysis
    subpopulation_response = claude_agent.chat(subpopulation_prompt)
    logging.info(colored(f'Subpopulation analysis response for {cell_type_name}:', color='yellow'))
    logging.info(subpopulation_response)
    
    # Parse subpopulation analysis parameters
    try:
        import re
        import json
        
        # Extract subpopulation analysis from response
        subpop_match = re.search(r'subpopulation_analysis\s*[:=]\s*({.*?})', subpopulation_response, re.DOTALL)
        if subpop_match:
            subpop_analysis = json.loads(subpop_match.group(1))
            
            # Get clustering parameters
            clustering_params = subpop_analysis.get('clustering_parameters', {})
            resolution = clustering_params.get('resolution', 0.3)
            min_cluster_size = clustering_params.get('min_cluster_size', 50)
            expected_subclusters = clustering_params.get('expected_subclusters', 5)
            
            # Perform subpopulation clustering
            if resolution != 'default':
                sc.pp.neighbors(cell_type_adata, n_neighbors=15)
                sc.tl.leiden(cell_type_adata, resolution=resolution, key_added=f'{cell_type_name}_subclusters')
                
                # Filter small subclusters
                subcluster_counts = cell_type_adata.obs[f'{cell_type_name}_subclusters'].value_counts()
                small_subclusters = subcluster_counts[subcluster_counts < min_cluster_size].index
                
                if len(small_subclusters) > 0:
                    logging.info(f'Removing {len(small_subclusters)} small subclusters for {cell_type_name}')
                    for small_cluster in small_subclusters:
                        large_clusters = subcluster_counts[subcluster_counts >= min_cluster_size].index
                        if len(large_clusters) > 0:
                            target_cluster = large_clusters[0]
                            cell_type_adata.obs[f'{cell_type_name}_subclusters'] = cell_type_adata.obs[f'{cell_type_name}_subclusters'].replace(small_cluster, target_cluster)
                
                # Find marker genes for subclusters
                sc.tl.rank_genes_groups(cell_type_adata, f'{cell_type_name}_subclusters', 
                                      method='wilcoxon', n_genes=10)
                
                # Update the main adata with subcluster information
                subcluster_key = f'{cell_type_name}_subclusters'
                adata.obs[subcluster_key] = adata.obs[cluster_key].copy()
                adata.obs.loc[cell_type_mask, subcluster_key] = cell_type_adata.obs[f'{cell_type_name}_subclusters']
                
                # Store subpopulation analysis results
                adata.uns[f'{cell_type_name}_subpopulation_analysis'] = subpop_analysis
                adata.uns[f'{cell_type_name}_subclusters'] = cell_type_adata.uns.get('rank_genes_groups', {})
                
                logging.info(colored(f'Successfully identified {len(cell_type_adata.obs[f"{cell_type_name}_subclusters"].unique())} subpopulations for {cell_type_name}', color='green'))
            else:
                logging.info(f'Using default resolution for {cell_type_name} subpopulation analysis')
                
    except Exception as e:
        logging.error(f'Error in subpopulation analysis for {cell_type_name}: {str(e)}')
    
    return adata