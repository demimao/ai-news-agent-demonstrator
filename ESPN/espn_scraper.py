import requests
import time
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, RSS
from datetime import date

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    paragraphs = soup.select("div.article-body p")
    title = soup.select("header.article-header h1")
    title = str(title).split('</h1>')[0].split('>')[1]
    publish_at = soup.select("div.article-meta span.timestamp")
    publish_at = str(publish_at).split('</span>')[0].split(">")[1].split(',')
    publish_date = publish_at[1]+' '+Static_values.months.index(publish_at[0].split(' ')[0])+publish_at[0].split(' ')[1]
    content=""
    for p in paragraphs:
        content += p.text.strip()
    print(title)
    print(publish_date)
    print(content[:10])
    return content,title, publish_date

def get_espn_articles(limit = None):
    links = fetch_article_links(RSS.espn_rss)
    articles = []
    counter = 1
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)	
            article_json = {
				"id": link,
				"title": title,
				"body": content,
				"language": "en",
				"source": "ESPN",
				"published_at": publish_at,
				"category": "sports"
			}
            articles.append(article_json)
            counter+=1
        except:
            pass
    return articles

