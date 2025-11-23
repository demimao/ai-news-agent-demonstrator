from constants import RSS, Article_object, Utils
import feedparser
from newspaper import Article as NPArticle


def clean_text(text: str) -> str:
        return text.strip().replace("\n", " ").replace("  ", " ")


def get_guardian_articles(limit=5):     # ARTICLE AMOUNT LIMIT PER NEWSOUTLET
    results = []

    feed = feedparser.parse(RSS.guardian_rss)

     # Filter URLs to include only /politics/ or /world/
     # we can remove this filter once we dont need it anymore. then it will jsut fetch all types of articles
    filtered_entries = [entry for entry in feed.entries if "/politics/" in entry.link or "/world/" in entry.link]

    for entry in filtered_entries:
        print(entry.link)
    entries = filtered_entries[:limit]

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
        
        article_json = Article_object(id= Utils.make_article_id("Guardian", url, idx),
                                      source= "Guardian",
                                      url= url,
                                      title= clean_text(entry.title),
                                      body= body,
                                      language= "en",
                                      published_at= published_at,
                                      retrieved_at= Utils.iso_now(),
                                      meta= {
                                            "word_count": word_count
                                        }
                                    )
        article_json = article_json.create_json_item()
        results.append(article_json)

    return results