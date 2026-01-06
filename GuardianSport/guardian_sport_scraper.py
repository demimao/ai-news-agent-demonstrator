import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, RSS, Utils
from datetime import datetime,timezone

def scrape_article(url):
    dom = requests.get(url)
    soup = BeautifulSoup(dom.text,"html.parser")
    maincontent = soup.find("div", id="maincontent")
    paragraphs = maincontent.find_all("p")
    title = soup.select("h1")
    title = str(title).split('</h1>')[0].split('>')[1]
    publish_at  = soup.find('details', attrs={'data-gu-name': 'dateline'})
    publish_at = publish_at.find("span")
    publish_at = str(publish_at).split('</span>')[0].split(">")[1].split(" ")
    year = int(publish_at[3])
    month = Static_values.months.index(publish_at[2])
    day = int(publish_at[1])
    hour = int(publish_at[4].split('.')[0])
    minute = int(publish_at[4].split('.')[1])
    tz = publish_at[-1]
    publish_date = Utils.to_iso8601(year,month,day,hour,minute,tz)
    content=""
    for p in paragraphs:
        content += p.text.strip()
    return content,title, publish_date

def get_guardiansport_articles(limit = None):
    links = fetch_article_links(RSS.guardiansport_rss)
    articles = []
    counter = 1
    failed_articles = []
    n_unsuccesfull = 0
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            now_utc = datetime.now(timezone.utc)
            iso_format = now_utc.isoformat(timespec='seconds')
            retrieved_at = iso_format.replace('+00:00', 'Z')
            if content:
                article_json = {
                    "id": link,
                    "title": title,
                    "body": content,
                    "language": "en",
                    "source": "Guardian",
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
    Utils.failure_report(len(links), n_unsuccesfull, "GuardianSport",failed_articles)
    return articles
