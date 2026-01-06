import requests
import time
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, RSS, Utils
from datetime import datetime,timezone

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    paragraphs = soup.find("div",attrs={'class':'article-body'}).find_all("p", recursive=False)
    title = soup.select("header.article-header h1")
    title = str(title).split('</h1>')[0].split('>')[1]
    publish_at = soup.select("div.article-meta span.timestamp")
    publish_at = str(publish_at).split('</span>')[0].split(">")[1].split(',')
    year = int(publish_at[1])
    month = Static_values.months.index(publish_at[0].split(' ')[0])
    day = int(publish_at[0].split(' ')[1])
    hour = int(publish_at[-1].split(':')[0])
    pm_am = publish_at[-1].split(':')[1].split(' ')[1]
    hour = hour if pm_am=='am' else hour+12
    minute = int(publish_at[-1].split(':')[1].split(' ')[0])
    tz = publish_at[-1].split(':')[1].split(' ')[2]
    publish_date = Utils.to_iso8601(year, month, day, hour, minute,tz)
    print(publish_date)
    content=""
    for p in paragraphs:
        content += p.text.strip()
    return content,title, publish_date

def get_espn_articles(limit = None):
    links = fetch_article_links(RSS.espn_rss)
    articles = []
    counter = 1
    n_unsuccesfull= 0
    failed_articles = []    
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            now_utc = datetime.now(timezone.utc)
            iso_format = now_utc.isoformat(timespec='seconds')
            retrieved_at = iso_format.replace('+00:00', 'Z')
            article_json = {
				"id": link,
				"title": title,
				"body": content,
				"language": "en",
				"source": "ESPN",
				"published_at": publish_at,
                "retrieved_at":retrieved_at,
				"category": "sports"
			}
            for key,value in article_json.items():
                if value==None:
                    n_unsuccesfull+=1
                    failed_articles.append(f"{key} missing in {link} \n")
                    break
            articles.append(article_json)
            counter+=1
        except Exception as e:
            print(f"Exception: {e} in:{link}")
            n_unsuccesfull+=1
            failed_articles.append(f"Exception: {e} in:{link} \n")
    Utils.failure_report(len(links), n_unsuccesfull, "ESPN",failed_articles)
    return articles
