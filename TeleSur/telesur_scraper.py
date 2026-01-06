import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, Utils
from datetime import datetime,timezone

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    content_container = soup.find("div", class_="content-area__text__full") 
    paragraphs = content_container.find_all("p", recursive=False)
    title = soup.find("h1", class_="content-area__title").text.strip()
    publish_at = soup.find("div", class_='date-header').text.strip()
    year = int(publish_at.split(',')[1])
    month = Static_values.months.index(publish_at.split(',')[0].split(' ')[0][:3])
    day = int(publish_at.split(',')[0].split(' ')[1])
    hour = 0
    minute = 0
    tz = "GMT"
    publish_date = Utils.to_iso8601(year,month,day,hour,minute,tz)
    content=""
    for p in paragraphs[:-3]:
        content += p.text.strip()
    if content=="":
        return None,None,None
    return content,title, publish_date


def get_telesur_articles(limit = None):
    links = fetch_article_links("https://www.telesurenglish.net//rss")
    articles = []
    counter = 1
    failed_articles = []
    n_unsuccesfull = 0
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            if content:
                id=link
                category = "south american news"
                now_utc = datetime.now(timezone.utc)
                iso_format = now_utc.isoformat(timespec='seconds')
                retrieved_at = iso_format.replace('+00:00', 'Z')
                article = Article_object(id, "Telesur", title, content, "en", publish_at,retrieved_at, category)
                article_json = article.create_json_item()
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
            failed_articles.append(f"{link} \n")
    Utils.failure_report(len(links), n_unsuccesfull, "TeleSur",failed_articles)
    return articles