from typing import Optional
from llm_engine import llama_client

def build_topic_label_prompt(
    summary: str,
    max_words: int = 4,
) -> str:
    return (
        "You are a news editor.\n"
        "Generate a short topic label for the following news summary.\n"
        f"The label must be at most {max_words} words.\n"
        "Use title case.\n"
        "Do not use punctuation.\n"
        "Do not mention 'news', 'report', or 'update'.\n\n"
        f"SUMMARY:\n{summary}\n\n"
        "TOPIC LABEL:"
    )


def generate_cluster_topic_label(
    cluster_summary: str,
    max_words: int = 4,
) -> str:
    if not cluster_summary.strip():
        return "Miscellaneous"

    prompt = build_topic_label_prompt(cluster_summary, max_words)

    raw = llama_client.generate_raw(
        prompt=prompt,
        max_tokens=16,
    )

    label = raw.strip().split("\n")[0]
    label = label.replace('"', "").replace("'", "")
    words = label.split()

    return " ".join(words[:max_words]) if words else "Miscellaneous"
