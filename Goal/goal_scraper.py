import requests
from bs4 import BeautifulSoup
from Bild.bild_scraping import fetch_article_links
from constants import Article_object, Static_values, Utils
from datetime import datetime,timezone


def get_article_links(url):
    links = [] 
    dom = requests.get(url, headers=Static_values.headers)
    soup = BeautifulSoup(dom.text,"html.parser")
    content = soup.find("section", attrs= {'card-group-type':"TOP_STORIES"})
    articles = content.find_all("li", attrs={'data-type':'CardComponent'})
    for article in articles:
        href = article.select("article")[0].find("div").find('a')['href']
        if href:
            link = url+str(href)
            links.append(link)
    return links

def scrape_article(link):
    dom = requests.get(link)
    soup = BeautifulSoup(dom.text,"html.parser")
    try:
        title = soup.find("h1", attrs={'data-testid':'article-title'})
        title = str(title).split('</h1>')[0].split('>')[1]
        main_content = soup.find("div", attrs={'data-testid':'article-body'})
        ul = soup.find("ul", attrs={'aria-label':'List'})
        if ul:
            li_elems = ul.find_all('li',attrs={'aria-label':'Standard Slide'})
        paragraphs = main_content.find_all("p")
        content = ""
        for p in paragraphs:
            content+=p.text.strip()
        if ul and li_elems:
            for li in li_elems:
                paragraphs = li.find_all("p")
                for p in paragraphs:
                    content+=p.text.strip()
        publish_at = soup.find("time", attrs={'data-testid':'publish-time'})['datetime']
        publish_at = publish_at.replace('.000','')
    except Exception as e:
        print(f"exception in scrape-article: {e}")
        return None, None, None
    return content, title, publish_at

def get_goal_articles(url):
    links = get_article_links(url)
    articles = []
    counter = 0
    n_unsuccesfull= 0
    failed_articles = []
    for link in links:
        try:
            content, title, publish_at = scrape_article(link)
            now_utc = datetime.now(timezone.utc)
            iso_format = now_utc.isoformat(timespec='seconds')
            retrieved_at = iso_format.replace('+00:00', 'Z')
            if content:
                article_json = {
                    "id": link,
                    "title": title,
                    "body": content,
                    "language": "en",
                    "source:": "Goal",
                    "published_at": publish_at,
                    "retrieved_at":retrieved_at,
                    "category": "sports"
                }
            for key,value in article_json.items():
                if value==None:
                    n_unsuccesfull+=1
                    failed_articles.append(f"{key} missing in {link} \n")
                    break
            articles.append(article_json)
            counter+=1
        except Exception as e:
            print(f"Exception: {e} in:{link}")
            n_unsuccesfull+=1
            failed_articles.append(f"Exception: {e} in:{link} \n")
    Utils.failure_report(len(links), n_unsuccesfull, "Goal",failed_articles)
    return articles

        

