import requests
import datetime
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, Utils, Categories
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
                    category = Categories.get_category(link)
                    article = Article_object(id, "Tass", title, content, "en", publish_at, category)
                    article_json = article.create_json_item()
                missing_fields = [key for key, value in article_json.items() if value is None]
                if missing_fields:
                    n_unsuccesfull += 1
                    failed_articles.append(f"{missing_fields} missing in {link} \n")
                else:
                    articles.append(article_json)
        except Exception as e:
            print(f"Exception: {e} in:{link}")
            n_unsuccesfull+=1
            failed_articles.append(f"Exception: {e} in:{link} \n")
    Utils.failure_report(len(links), n_unsuccesfull, "Tass",failed_articles)
    return articles