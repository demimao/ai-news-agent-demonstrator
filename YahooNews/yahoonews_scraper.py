import feedparser
import requests
import json
from newspaper import Article
from datetime import datetime
from constants import RSS, Article_object, Categories


def get_yahoonews_articles(limit=None):
	# creating a list of URLs fetched from RSS using feedparser
	RSS_URL = RSS.yahoonews_rss
	feed = feedparser.parse(RSS_URL)
	urls = [e.link for e in feed.entries if "finance" not in e.link and "video" not in e.link] # we already have finance.yahoo, this rss feed also sometimes includes that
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
			print(url, category)
			article_json = {
				"id": url,
				"title": title,
				"body": body,
				"language": "en",
				"source": "YahooNews",
				"published_at": published_at,
				"category": category
			}
			parsed_articles.append(article_json)

		except Exception as e:
			print("Error in Web-Scraper in YahooNews in yahoonews_scraper.py:", e)
			continue

	return parsed_articles