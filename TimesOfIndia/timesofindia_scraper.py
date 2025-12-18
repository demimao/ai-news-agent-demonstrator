import feedparser
import requests
from newspaper import Article
from constants import RSS, Article_object, Categories, Static_values
from bs4 import BeautifulSoup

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
	for i, url in enumerate(urls, start=1):
		try:
			article = Article(url)
			article.download()
			article.parse()

			title = article.title
			body = article.text
			published_at = article.publish_date.isoformat() + "Z" if article.publish_date else None

			# find category from url
			category = Categories.get_category(url)
			article_json = {
				"id": url,
				"title": title,
				"body": body,
				"language": "en",
				"source": "The Times of India",
				"published_at": published_at,
				"category": category
			}
			parsed_articles.append(article_json)

		except Exception as e:
			print("Error in Web-Scraper in TimesOfIndia in timesofindia_scraper.py:", e)
			continue

	return parsed_articles