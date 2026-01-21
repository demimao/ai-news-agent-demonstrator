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

def check_bild_exclusiv(link):
    dom = requests.get(link)
    soup = BeautifulSoup(dom.text, "html.parser")
    exclusiv = soup.find(True,class_='offer-module')
    return True if exclusiv else False

def get_bild_articles(limit=None):
    links = Utils.fetch_article_links(RSS.bild_rss)
    articles = Utils.process_articles("Bild","de",links,scrape_bild_article, check_bild_exclusiv)
    return articles