import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, RSS
from datetime import date

def scrape_article(url):
    dom = requests.get(url)
    soup = BeautifulSoup(dom.text,"html.parser")
    maincontent = soup.find("div", id="maincontent")
    paragraphs = maincontent.find_all("p")
    title = soup.select("h1")
    title = str(title).split('</h1>')[0].split('>')[1]
    publish_at  = soup.find('details', attrs={'data-gu-name': 'dateline'})
    publish_at = publish_at.find("span")
    publish_at = str(publish_at).split('</span>')[0].split(">")[1].split(" ")
    publish_at = f"{publish_at[3]}-{Static_values.months.index(publish_at[2])}-{publish_at[1]}"
    content=""
    for p in paragraphs:
        content += p.text.strip()
    return content,title, publish_at

def get_guardiansport_articles(limit = None):
    links = fetch_article_links(RSS.guardiansport_rss)
    articles = []
    counter = 1
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, publish_at = scrape_article(link)
            if content:
                article_json = {
                    "id": link,
                    "title": title,
                    "body": content,
                    "language": "en",
                    "source": "Guardian",
                    "published_at": publish_at,
                    "category": "sports"
                }
                articles.append(article_json)
                counter+=1
        except:
            pass
    return articles
