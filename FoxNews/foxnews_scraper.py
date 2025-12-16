import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Categories, RSS
from datetime import date


def scrape_article(url):
    dom = requests.get(url)
    soup = BeautifulSoup(dom.text,"html.parser")
    paragraphs = soup.select("div.article-body p")
    title = soup.select("h1.headline")
    title = str(title).split('</h1>')[0].split('>')[1]
    publish_at = soup.find("time")
    if publish_at and 'datetime' in publish_at.attrs:
        publish_at = publish_at['datetime'].split('T')[0]
    else:
        publish_at=None
    content=""
    for p in paragraphs:
        content += p.text.strip()
    return content,title, publish_at


def get_foxnews_articles(limit = None):
    links = fetch_article_links(RSS.foxnews_rss)
    articles = []
    counter = 1
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            category = Categories.get_category(link)
            article_json = {
                "id": link,
                "title": title,
                "body": content,
                "language": "en",
                "source": "FoxNews",
                "published_at": publish_at,
                "category": category
            }
            articles.append(article_json)
            counter+=1
        except:
            pass
    return articles