import requests
from bs4 import BeautifulSoup

def scrape_article(url):
    article = f"{url}"
    dom = requests.get(article)
    soup = BeautifulSoup(dom.text, "html.parser")
    paragraphs = soup.find_all("p")
    content = ""
    for p in paragraphs:
        content +=p.text.strip()
    return content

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
            article_references.append(href)
    return article_references
        
def get_all_articles_content():
    outlet = "https://tagesspiegel.de"
    article_references = scrape_article_links()
    with open('articles.txt','w') as file:
        for link in article_references:
            link = outlet+link
            content = scrape_article(link)   
            content = content.split('.')
            for line in content:
                file.write(line)
                file.write('\n')

            break


get_all_articles_content()
