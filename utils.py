from datetime import datetime

def iso_now():
    """Return current time in ISO 8601 UTC format"""
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def make_article_id(source: str, url: str, index: int) -> str:
    """Create deterministic ID based on source + date + index."""
    date_str = datetime.utcnow().strftime("%Y%m%d")
    return f"{source}-{date_str}-{index+1:03d}"

def clean_text(text: str) -> str:
    return text.strip().replace("\n", " ").replace("  ", " ")
