import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Categories, RSS, Static_values, Utils
from datetime import datetime, timezone


def scrape_article(url):
    dom = requests.get(url)
    soup = BeautifulSoup(dom.text,"html.parser")
    paragraphs = soup.find("div",attrs={'class':'article-body'}).findChildren("p", recursive=True)
    title = soup.select("h1.headline")
    title = str(title).split('</h1>')[0].split('>')[1]
    publish_at = soup.find("time")['datetime']
    dt = datetime.fromisoformat(publish_at)
    publish_at_utc = dt.astimezone(timezone.utc)
    publish_at_utc = publish_at_utc.strftime('%Y-%m-%dT%H:%M:%SZ')
    content=""
    for p in paragraphs[:-1]:
        if not p.find("a", recursive=False):
            content += p.text.strip()
    content = Utils.clean_body(content, Static_values.encoding_artifacts, Static_values.foxnews_unrelevant_content)
    return content,title, publish_at_utc

def get_foxnews_articles(limit = None):
    links = fetch_article_links(RSS.foxnews_rss)
    articles = []
    counter = 1
    n_unsuccesfull = 0
    failed_articles = []
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            category = Categories.get_category(link)
            now_utc = datetime.now(timezone.utc)
            iso_format = now_utc.isoformat(timespec='seconds')
            retrieved_at = iso_format.replace('+00:00', 'Z')
            article_json = {
                "id": link,
                "title": title,
                "body": content,
                "language": "en",
                "source": "FoxNews",
                "published_at": publish_at,
                "retrieved_at":retrieved_at,
                "category": category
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
    Utils.failure_report(len(links), n_unsuccesfull, "FoxNews",failed_articles)
    return articles