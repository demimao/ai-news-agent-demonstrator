import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object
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


def get_foxnews_articles(rss_link, limit = None):
    links = fetch_article_links(rss_link)
    articles = []
    counter = 1
    try:
        for link in links:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            id=f"FoxNews-{publish_at}-{counter}"
            article = Article_object(link, "FoxNews", link, title, content, "en", publish_at, str(date.today()))
            article = article.create_json_item()
            articles.append(article)
            counter+=1
    except:
        pass
    return articles