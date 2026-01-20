import requests
from bs4 import BeautifulSoup
from datetime import datetime

#local import
from constants import Article_object, Static_values, Utils, Categories

def scrape_article(url):
    try:
        article = f"{url}"
        dom = requests.get(article)
        soup = BeautifulSoup(dom.text, "html.parser")
        paragraphs = soup.find_all("p")
        publish_at = soup.find("time")
        if publish_at and 'datetime' in publish_at.attrs:
            publish_at = publish_at['datetime'].split('T')[0]
        else:
            publish_at=None
        content = ""
        title=soup.select_one("h1").get_text()
        for p in paragraphs[1:-2]:
            content +=p.text.strip()
        content = content.replace(Static_values.tagesspiegel_data_privacy,' ')
        return content, publish_at, title
    except TypeError:
        return None,None,None

def scrape_article_links():
    outlet = "https://www.tagesspiegel.de/"
    dom = requests.get(outlet)
    soup = BeautifulSoup(dom.text, "html.parser")
    articles = soup.find_all("article")
    article_references = []
    for article in articles:
        links = article.find_all('a')
        for link in links:
            href = link.get("href")
            if href!=None:
                article_references.append(href)
    return article_references

def check_article_existence(link):
    dom = requests.get(link)
    soup = BeautifulSoup(dom.text, "html.parser")
    exclusiv = soup.find_all(True,id='paywall')
    return True if exclusiv else False
  
def get_all_articles_content(limit = None):
    outlet = "https://tagesspiegel.de"
    article_references = scrape_article_links()
    counter = 1
    articles = []
    failed_articles = []
    n_unsuccesfull = 0
    for link in article_references:
        try:
            if limit and counter>limit:
                return articles
            link = outlet+link
            if not check_article_existence(link):
                content,published_at,title = scrape_article(link)
                category=Categories.get_category(link)
                id=link
                article = Article_object(id, "Tagesspiegel", title, content, "de", published_at, category)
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
    Utils.failure_report(len(article_references), n_unsuccesfull, "Tagesspiegel",failed_articles)
    return articles

