import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values
from datetime import date

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    content_container = soup.find("div", class_="content-area__text__full") 
    paragraphs = content_container.find_all("p")
    title = soup.find("h1", class_="content-area__title").text.strip()
    publish_at = soup.find("div", class_='date-header').text.strip()
    content=""
    for p in paragraphs:
        content += p.text.strip()
    if content=="":
        return None,None,None
    return content,title, publish_at

def get_telesur_articles(limit = None):
    links = fetch_article_links("https://www.telesurenglish.net//rss")
    articles = []
    counter = 1
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            if content:
                print(content[:10])
                id=link
                category = "south american news"
                article = Article_object(id, "Telesur", title, content, "en", publish_at, category)
                article = article.create_json_item()
                articles.append(article)
                counter+=1
        except:
            pass
    return articles