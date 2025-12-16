import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values
from datetime import date

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    content_container = soup.find("div", attrs={'data-qa':'GenericArticle-Content'})
    paragraphs = content_container.find_all("p")
    title = soup.find("h1", attrs={'data-qa':'ContentHeadline-ContainerWithTag'})
    title = title.find("span", attrs={'data-qa':'ContentHeadline-Headline'}).text
    publish_at = soup.select("time")[0]
    publish_date = publish_at['datetime']
    publish_date = publish_date.split("T")[0]
    content=""
    for p in paragraphs:
        content += p.text.strip()
    if content=="":
        return None,None,None
    return content,title, publish_date

def get_scmp_pol_articles(limit = None):
    links = fetch_article_links("https://www.scmp.com/rss/318198/feed/")
    articles = []
    counter = 1
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            if content:
                id=link
                category = "asian politics"
                print("1")
                article = Article_object(id, "South China Morning Post", title, content, "en", publish_at, category)
                print("2")
                article = article.create_json_item()
                articles.append(article)
                print(len(articles))
                counter+=1
        except:
            pass
    return articles