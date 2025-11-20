import feedparser
from newspaper import Article as NPArticle
from utils import iso_now, make_article_id, clean_text

GUARDIAN_RSS = "https://www.theguardian.com/international/rss"

def get_guardian_articles(limit=5):     # ARTICLE AMOUNT LIMIT PER NEWSOUTLET
    results = []

    feed = feedparser.parse(GUARDIAN_RSS)
    entries = feed.entries[:limit]

    for idx, entry in enumerate(entries):
        url = entry.link

        body = ""
        word_count = 0
        try:
            art = NPArticle(url)
            art.download()
            art.parse()
            body = clean_text(art.text)
            word_count = len(body.split())
        except Exception as e:
            print(f"Failed to parse {url}: {e}")

        published_at = ""
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            t = entry.published_parsed
            published_at = f"{t.tm_year:04d}-{t.tm_mon:02d}-{t.tm_mday:02d}T{t.tm_hour:02d}:{t.tm_min:02d}:{t.tm_sec:02d}Z"

        article_json = {
            "id": make_article_id("Guardian", url, idx),
            "source": "Guardian",
            "url": url,
            "title": clean_text(entry.title),
            "body": body,
            "language": "en",
            "published_at": published_at,
            "retrieved_at": iso_now(),
            "meta": {
                "word_count": word_count
            }
        }

        results.append(article_json)

    return results
