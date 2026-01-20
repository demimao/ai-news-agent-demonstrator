import requests
import feedparser
from bs4 import BeautifulSoup
from datetime import datetime
from constants import Article_object, Utils, RSS, Categories

def scrape_bild_article(link):
    try:
        dom = requests.get(link)
        soup = BeautifulSoup(dom.text,"html.parser")
        paragraphs = soup.select("div.article-body p")
        publish_at = soup.find("time")
        if publish_at and 'datetime' in publish_at.attrs:
            publish_at = publish_at['datetime']
            try: 
                datetime.fromisoformat(publish_at.replace('Z', '+00:00'))
            except ValueError:
                return None,None,None
        else:
            publish_at=None
        content = ""
        title = soup.find("span",class_="headline")
        title = title.text
        for p in paragraphs:
            content += p.text.strip()
        return content,publish_at, title
    except TypeError:
        return None,None,None

def fetch_article_links(rss_link):
    feed = feedparser.parse(rss_link)
    links = []
    for entry in feed.entries:
        links.append(entry.link)
    return links

def check_bild_exclusiv(link):
    dom = requests.get(link)
    soup = BeautifulSoup(dom.text, "html.parser")
    exclusiv = soup.find(True,class_='offer-module')
    return True if exclusiv else False

def get_bild_articles(limit=None):
    links = fetch_article_links(RSS.bild_rss)
    articles = []
    failed_articles = []
    n_unsuccesfull = 0
    counter = 1
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            if not check_bild_exclusiv(link):
                content,published_at,title = scrape_bild_article(link)
                id=link
                category=Categories.get_category(link)
                article = Article_object(id, "Bild", title, content, "de", published_at, category)
                article_json = article.create_json_item()
                missing_fields = [key for key, value in article_json.items() if value is None]
                if missing_fields:
                    n_unsuccesfull += 1
                    failed_articles.append(f"{missing_fields} missing in {link} \n")
                else:
                    articles.append(article_json)
                counter += 1
        except Exception as e:
            n_unsuccesfull+=1
            failed_articles.append(f"Exception: {e} in:{link} \n")
    Utils.failure_report(len(links), n_unsuccesfull, "Bild",failed_articles)
    return articles
