import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
#local import
from constants import Article_object, Static_values, Utils, Categories, RSS

def scrape_welt_article(url):
    article = f"{url}"
    dom = requests.get(article)
    soup = BeautifulSoup(dom.text, "html.parser")
    title = soup.find("title").get_text(strip=True)
    now_utc = datetime.now(timezone.utc)
    publish_at = now_utc.strftime('%Y-%m-%dT%H:%M:%SZ')
    body = soup.find('div', attrs={'class':'c-article-page__text'})
    body_elements = body.find_all('p')
    content = ''
    for elem in body_elements:
        content+= elem.get_text(strip=True)
    return content,title, publish_at

def check_for_paywall(link):
    article = f"{link}"
    dom = requests.get(article)
    soup = BeautifulSoup(dom.text, "html.parser")
    titles = soup.find_all('title')
    if "<title>Weltplus Artikel</title>" in str(titles):
        return None
    return link

def get_welt_articles(limit = None):
    links = Utils.fetch_article_links(RSS.welt_rss)
    articles = Utils.process_articles("Welt","de",links,scrape_welt_article, paywall_detecter_function=None)
    return articles