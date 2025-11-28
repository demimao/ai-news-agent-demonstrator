import requests
from bs4 import BeautifulSoup
from datetime import date

#local import
from constants import Article_object, Static_values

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
    try:
        for link in article_references:
            if limit and counter>limit:
                return articles
            link = outlet+link
            if not check_article_existence(link):
                content,published_at,title = scrape_article(link)
                retrieved_at = str(date.today())
                id=f'Tagesspiegel-{published_at}-{counter}'
                article = Article_object(link, "Tagesspiegel", link, title, content, "de", published_at, retrieved_at)
                article = article.create_json_item()
                articles.append(article)
                counter+=1
            else:
                pass
        return articles
    except requests.exceptions.ConnectionError:
        return articles


