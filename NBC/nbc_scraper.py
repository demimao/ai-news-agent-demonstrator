from constants import RSS, Article_object, Categories
import feedparser
import requests
from newspaper import Article
import json
from datetime import datetime

def get_nbc_articles(limit=5):
	# creating a list of URLs fetched from RSS using feedparser
	RSS_URL = RSS.nbc_rss
	feed = feedparser.parse(RSS_URL)
	urls = [e.link for e in feed.entries if any(s in e.link for s in ["/politics/", "/economy/", "/us-news/", "/world/"])]	# urls is a list of strings, so we can easily limit the amount of URLs here;; for this specific rss feed we filter nbcnews for only politics, economy, us-news and world.
	urls = urls[:limit]

	# fetching the HTML using response
	raw_html = []
	for url in urls:
		response = requests.get(url)
		html_content = response.text
		raw_html.append(html_content)

	# parsing the articles using newspaper
	parsed_articles = []
	SOURCE_NAME = "NBC"
	LANGUAGE = "en"
	retrieved_at = datetime.utcnow().isoformat() + "Z"



	for i, url in enumerate(urls, start=1):
		try:
			article = Article(url)
			article.download()
			article.parse()

			# try to extract geolocation from metadata
			og_data = article.meta_data.get("og", {})
			geolocation = og_data.get("locale", None)
			print("geolocation:", geolocation)

			title = article.title
			body = article.text
			published_at = article.publish_date.isoformat() + "Z" if article.publish_date else None
			word_count = len(body.split())

			# find category from url
			category = Categories.get_category(url)

			article_json = {
				"id": url,
				"title": title,
				"body": body,
				"language": LANGUAGE,
				"source": SOURCE_NAME,
				"published_at": published_at,
				"category": category
			}
			
			parsed_articles.append(article_json)

		except Exception as e:
			print("Error in Web-Scraper in NBC in nbc_scraper.py:", e)
			continue

	return parsed_articles