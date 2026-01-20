import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
#local import
from constants import Article_object, Static_values, Utils, Categories, RSS
from Bild.bild_scraping import fetch_article_links

def scrape_article(url):
    article = f"{url}"
    dom = requests.get(article)
    soup = BeautifulSoup(dom.text, "html.parser")
    title = soup.find("title").get_text(strip=True)
    print(title)
    now_utc = datetime.now(timezone.utc)
    publish_at = now_utc.strftime('%Y-%m-%dT%H:%M:%SZ')
    print(publish_at)
    body = soup.find('div', attrs={'class':'c-article-page__text'})
    body_elements = body.find_all('p')
    content = ''
    for elem in body_elements:
        content+= elem.get_text(strip=True)
    return content,title, publish_at

def check_for_paywall(link):
    article = f"{link}"
    dom = requests.get(article)
    soup = BeautifulSoup(dom.text, "html.parser")
    titles = soup.find_all('title')
    if "<title>Weltplus Artikel</title>" in str(titles):
        return None
    return link

def get_welt_articles(limit = None):
    links = fetch_article_links(RSS.welt_rss)
    articles = []
    failed_articles = []
    n_unsuccesfull = 0
    counter = 1
    for link in links:
        try:
            if check_for_paywall(link):
                if limit and counter>limit:
                    return articles
                content, title, published_at = scrape_article(link)
                article_json = {
                    "url": link,
                    "title": title,
                    "body": content,
                    "language": "de",
                    "source": "Spiegel",
                    "published_at": published_at,
                    "category": Categories.get_category(link)
                }
                missing_fields = [key for key, value in article_json.items() if value is None]
                if missing_fields:
                    n_unsuccesfull += 1
                    failed_articles.append(f"{missing_fields} missing in {link} \n")
                else:
                    articles.append(article_json)
                counter += 1
        except Exception as e:
            print(f"Exception: {e} in:{link}")
            n_unsuccesfull+=1
            failed_articles.append(f"Exception: {e} in:{link} \n")
    Utils.failure_report(len(links), n_unsuccesfull, "Spiegel",failed_articles)
    return articles