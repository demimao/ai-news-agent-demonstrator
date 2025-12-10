"""
topic_labeler.py
================
Generate topic labels for clusters using LLaMA.
"""
# pyright: reportAttributeAccessIssue=false


def generate_cluster_label(cluster_summary: str) -> str:
    """
    Generate a topic label for a cluster using LLaMA.
    
    Parameters
    ----------
    cluster_summary : str
        Summary text of the cluster.
    
    Returns
    -------
    str
        Short topic label (2-4 words).
    """
    from llm_engine import llama_client
    
    prompt = f"""You are a topic labeling assistant.
Given this summary of news articles, generate a short, descriptive topic label (2-4 words).

Summary:
{cluster_summary}

Topic label:"""
    
    try:
        label = llama_client.generate_raw(
            prompt=prompt,
            max_tokens=20,
        )
        return label.strip().strip('"').strip("'")
    except Exception:
        return f"cluster-{id(cluster_summary) % 1000}"  # Fallback