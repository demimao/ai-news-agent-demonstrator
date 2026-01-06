import feedparser
import requests
from newspaper import Article
from constants import RSS, Article_object, Categories, Static_values, Utils
from bs4 import BeautifulSoup
from datetime import datetime, timezone

def get_rss_feed():
	homepage = "https://timesofindia.indiatimes.com/rss.cms"
	dom = requests.get(homepage, headers=Static_values.headers)
	soup = BeautifulSoup(dom.text,"html.parser")
	trs = soup.find_all("tr")
	for tr in trs:
		link = tr.find("a",string="India")
		if link and 'rssfeeds' in link['href']:
			return link['href']

def get_timesofindia_articles(limit=None):
	# creating a list of URLs fetched from RSS using feedparser
	RSS_URL = get_rss_feed()
	feed = feedparser.parse(RSS_URL)
	urls = [e.link for e in feed.entries]
	urls = urls[:limit]
	# fetching the HTML using response
	raw_html = []
	for url in urls:
		response = requests.get(url)
		html_content = response.text
		raw_html.append(html_content)

	# parsing the articles using newspaper
	parsed_articles = []
	failed_articles = []
	n_unsuccesfull = 0
	for i, url in enumerate(urls, start=1):
		try:
			article = Article(url)
			article.download()
			article.parse()
			print(article.pubDate)

			title = article.title
			body = article.text
			published_at = article.publish_date.isoformat() + "Z" if article.publish_date else None
			print(published_at)
			clean_str = published_at.rstrip('Z')
			dt = datetime.fromisoformat(clean_str)
			published_date = str(dt.astimezone(timezone.utc))
			published_date = (published_date.split(' ')[0]+'T'+published_date.split(' ')[1]).replace('+00:00','Z')
			now_utc = datetime.now(timezone.utc)
			iso_format = now_utc.isoformat(timespec='seconds')
			retrieved_at = iso_format.replace('+00:00', 'Z')
			# find category from url
			category = Categories.get_category(url)
			article_json = {
				"id": url,
				"title": title,
				"body": body,
				"language": "en",
				"source": "The Times of India",
				"published_at": published_date,
				"retrieved_at":retrieved_at,
				"category": category
			}
			parsed_articles.append(article_json)
			for key,value in article_json.items():
				if value==None:
					n_unsuccesfull+=1
					failed_articles.append(f"{key} missing in {url} \n")
					break
		except Exception as e:
			print(f"Exception: {e} in:{url}")
			n_unsuccesfull+=1
			failed_articles.append(f"{url} \n")
	Utils.failure_report(len(urls), n_unsuccesfull, "Times of India",failed_articles)
	return parsed_articles