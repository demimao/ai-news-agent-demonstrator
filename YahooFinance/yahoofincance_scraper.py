import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, RSS
from datetime import date

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    paragraphs = soup.select("div.bodyItems-wrapper p")
    title = soup.select("h1.cover-title")
    try:
        title = str(title).split('</h1>')[0].split('>')[1]
    except IndexError:
        return None, None, None
    publish_at = soup.find("time")
    if publish_at and 'datetime' in publish_at.attrs:
        publish_at = publish_at['datetime'].split('T')[0]
    else:
        publish_at=None
    content=""
    for p in paragraphs:
        content += p.text.strip()
    return content,title, publish_at

def get_yahoofinance_articles(limit = None):
    links = fetch_article_links(RSS.yahoofinance_rss)
    articles = []
    counter = 1
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            if content and title and publish_at:

                article_json = {
                    "id": link,
                    "title": title,
                    "body": content,
                    "language": "en",
                    "source": "YahooFinance",
                    "published_at": publish_at,
                    "category": "business"
                }
                articles.append(article_json)
                counter+=1
            else:
                pass
        except:
            pass
    return articles