import requests
import datetime
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, Utils
from datetime import datetime,timezone

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    content_container = soup.find("div", attrs={'data-io-article-url':url})
    paragraphs = content_container.find("div", attrs={'class':'text-content'}).find_all("p")
    title = soup.find("h1", attrs={'class':'news-header__title'}).text
    publish_at = soup.find("div", attrs={'class':'news-header__date'})
    publish_at = publish_at.find("span")
    publish_at = publish_at.find("dateformat")
    timevalue = publish_at['time']
    dt_object_utc = str(datetime.fromtimestamp(int(timevalue), tz=timezone.utc))
    publish_date = dt_object_utc.replace('+00:00','Z')
    publish_date = publish_date.split(' ')[0]+'T'+publish_date.split(' ')[1]
    content = ""
    for p in paragraphs:
        content += p.text.strip()
    return content, title, publish_date

def get_all_links():
    homepage = "https://tass.com"
    dom = requests.get(homepage, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    topstories = soup.find("div", attrs={"class":"main-news__top-news"})
    top_stories_links = topstories.find_all("a")
    top_stories_links = [homepage+link['href'] for link in top_stories_links]
    news = soup.find("div", attrs={'class':'news-list'})
    news_links = news.find_all("a")
    news_links = [homepage+link['href'] for link in news_links]
    return top_stories_links+news_links
    

def get_tass_articles(limit = None):
    links = get_all_links()
    counter = 0
    articles = []
    failed_articles = []
    n_unsuccesfull = 0
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            else:
                content, title, publish_at = scrape_article(link)
                if content:
                    id=link
                    category = "Russian news"
                    now_utc = datetime.now(timezone.utc)
                    iso_format = now_utc.isoformat(timespec='seconds')
                    retrieved_at = iso_format.replace('+00:00', 'Z')
                    article = Article_object(id, "Tass", title, content, "en", publish_at,retrieved_at, category)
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
            failed_articles.append(f"Exception: {e} in:{link} \n")
    Utils.failure_report(len(links), n_unsuccesfull, "Tass",failed_articles)
    return articles