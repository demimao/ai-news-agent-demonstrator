import requests
import datetime
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, RSS
from datetime import date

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
    dt_object_utc = datetime.datetime.fromtimestamp(int(timevalue), tz=datetime.timezone.utc)
    content = ""
    for p in paragraphs:
        content += p.text.strip()
    return content, title, dt_object_utc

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
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            else:
                content, title, publish_at = scrape_article(link)
                if content:
                    id=link
                    category = "Russian news"
                    article = Article_object(id, "Tass", title, content, "en", publish_at, category)
                    article = article.create_json_item()
                    articles.append(article)
                    counter+=1
        except:
            pass
    return articles
