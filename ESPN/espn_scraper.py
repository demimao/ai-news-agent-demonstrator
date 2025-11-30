import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values
from datetime import date

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    paragraphs = soup.select("div.article-body p")
    title = soup.select("header.article-header h1")
    title = str(title).split('</h1>')[0].split('>')[1]
    publish_at = soup.select("div.article-meta span")
    publish_at = str(publish_at).split('</span>')[0].split(">")[1].split(',')
    publish_date = f"{publish_at[1]}-{Static_values.months.index(publish_at[0].split(" ")[0])}-{publish_at[0].split(" ")[1]}"
    content=""
    for p in paragraphs:
        content += p.text.strip()
    return content,title, publish_date

def get_espn_articles(rss_link, limit = None):
    links = fetch_article_links(rss_link)
    articles = []
    counter = 1
    try:
        for link in links:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)		
            
            article_json = {
				"id": link,
				"title": title,
				"body": content,
				"language": "en",
				"source:": "ESPN",
				"published_at": publish_at,
				"category": "sports"
			}
            articles.append(article_json)
            counter+=1
    except:
        pass
    return articles

