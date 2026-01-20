import requests
from bs4 import BeautifulSoup
#local import
from constants import Article_object, Static_values, Utils, Categories, RSS
from Bild.bild_scraping import fetch_article_links


def scrape_article(url):
    article = f"{url}"
    dom = requests.get(article)
    soup = BeautifulSoup(dom.text, "html.parser")
    header = soup.find("header", attrs={'data-area':'intro'})
    title = header.find('h2').get_text(strip=True)
    publish_at = header.find_all('time')[0]['datetime']
    publish_at = publish_at.split(' ')
    publish_at_ISO = publish_at[0]+'T'+publish_at[1]+'Z'
    body = soup.find('div', attrs={'data-area':'body'})
    body_elements = body.find_all('div', attrs={'data-sara-click-el':'body_element'})
    content = ''
    for elem in body_elements:
        content+= elem.get_text(strip=True)
    if content==Static_values.spiegel_paywall:
        return None,None,None
    return content,title, publish_at_ISO

def get_spiegel_articles(limit = None):
    links = fetch_article_links(RSS.spiegel_rss)
    articles = []
    failed_articles = []
    n_unsuccesfull = 0
    counter = 1
    for link in links:
        try:
            if limit and counter>limit:
                return articles
            content, title, published_at = scrape_article(link)
            if content==None and title==None and published_at==None:
                pass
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