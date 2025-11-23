import requests
import feedparser
from newspaper import Article
from bs4 import BeautifulSoup
from datetime import date
from constants import Article_object

def scrape_bild_article(link):
    try:
        dom = requests.get(link)
        soup = BeautifulSoup(dom.text,"html.parser")
        paragraphs = soup.select("div.article-body p")
        publish_at = soup.find("time")
        if publish_at and 'datetime' in publish_at.attrs:
            publish_at = publish_at['datetime'].split('T')[0]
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

def get_bild_articles(rss_link, limit=None):
    links = fetch_article_links(rss_link)
    articles = []
    counter = 1
    try:
        for link in links:
            if limit and counter>limit:
                return articles
            if not check_bild_exclusiv(link):
                content,published_at,title = scrape_bild_article(link)
                if len(content)<=1000:
                    pass
                else:
                    retrieved_at = str(date.today())
                    id=f'Bild-{published_at}-{counter}'
                    article = Article_object(id, "Bild", link, title, content, "de", published_at, retrieved_at)
                    article = article.create_json_item()
                    articles.append(article)
                    counter+=1            
            else:
                pass
        return articles
    except:
        return articles
