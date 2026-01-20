import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, Utils
from datetime import datetime,timezone

def scrape_article(url):
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    if soup.find(attrs={'data-qa':'GenericArticle-PaywallContainer'}):
        print(f"{url} is paywall protected")
    content_container = soup.find("div", attrs={'data-qa':'GenericArticle-Content'})
    paragraphs = content_container.find_all(attrs={'data-qa':'Component-Component'})
    title = soup.find("h1", attrs={'data-qa':'ContentHeadline-ContainerWithTag'})
    title = title.find("span", attrs={'data-qa':'ContentHeadline-Headline'}).text
    publish_at = soup.select("time")[0]
    publish_date = publish_at['datetime'].replace('.000','')
    content=""
    for p in paragraphs:
        content += p.text.strip()
    if content=="":
        return None,None,None
    return content,title, publish_date

def get_scmp_econ_articles(limit = None):
    links = fetch_article_links("https://www.scmp.com/rss/318421/feed/")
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
                category='economics'
                article = Article_object(id, "South China Morning Post Economics", title, content, "en", publish_at, category)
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
    Utils.failure_report(len(links), n_unsuccesfull, "South CHina Morning Post Economics",failed_articles)
    return articles