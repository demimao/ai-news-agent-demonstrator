import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, Utils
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
    failed_articles = []
    n_unsuccesfull=0
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            if content:
                id=link
                category = "asian politics"
<<<<<<< HEAD
                article = Article_object(id, "South China Morning Post", title, content, "en", publish_at, category)
                article = article.create_json_item()
                articles.append(article)
                print(len(articles))
=======
                article = Article_object(id, "South China Morning Post Politics", title, content, "en", publish_at, category)
                article_json = article.create_json_item()
                for key,value in article_json.items():
                    if value==None:
                        n_unsuccesfull+=1
                        failed_articles.append(f"{key} missing in {link} \n")
                        break
                articles.append(article_json)
>>>>>>> WebCrawler/Anh
                counter+=1
        except Exception as e:
            print(f"Exception: {e} in:{link}")
            n_unsuccesfull+=1
            failed_articles.append(f"{link} \n")
    Utils.failure_report(len(links), n_unsuccesfull, "South CHina Morning Post Politics",failed_articles)
    return articles