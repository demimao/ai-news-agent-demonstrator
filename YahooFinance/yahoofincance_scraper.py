import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, RSS, Utils
from datetime import datetime,timezone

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
        publish_at = publish_at['datetime'].replace(".000","")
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
    n_unsuccesfull = 0
    failed_articles = []
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            if content and title and publish_at:
                now_utc = datetime.now(timezone.utc)
                iso_format = now_utc.isoformat(timespec='seconds')
                retrieved_at = iso_format.replace('+00:00', 'Z')
                article_json = {
                    "id": link,
                    "title": title,
                    "body": content,
                    "language": "en",
                    "source": "YahooFinance",
                    "published_at": publish_at,
                    "retrieved_at":retrieved_at,
                    "category": "business"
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
    Utils.failure_report(len(links), n_unsuccesfull, "YahooFinance",failed_articles)
    return articles
