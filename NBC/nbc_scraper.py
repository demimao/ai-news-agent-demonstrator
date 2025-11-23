from constants import RSS, Article_object
import feedparser
import requests
from newspaper import Article
import json
from datetime import datetime


def get_nbc_articles(limit=5):
	# creating a list of URLs fetched from RSS using feedparser
	RSS_URL = RSS.nbc_rss
	print("Fetching URLs...")
	feed = feedparser.parse(RSS_URL)
	urls = [e.link for e in feed.entries if any(s in e.link for s in ["/politics/", "/economy/", "/us-news/", "/world/"])]	# urls is a list of strings, so we can easily limit the amount of URLs here.
	# for this specific rss feed we filter nbcnews for only politics, economy, us-news and world.
	"""
	for url in urls:
		print(url)
	"""

	urls = urls[:limit]

	# fetching the HTML using response
	print("Fetching raw HTML...")
	raw_html = []
	for url in urls:
		response = requests.get(url)
		html_content = response.text
		# print(html_content)
		raw_html.append(html_content)

	# parsing the articles using newspaper
	print("Parsing articles...")
	parsed_articles = []

	SOURCE_NAME = "NBC"
	LANGUAGE = "en"
	retrieved_at = datetime.utcnow().isoformat() + "Z"

	for i, url in enumerate(urls, start=1):
		print("Processing article " + str(i) + ":", url)

		try:
			article = Article(url)
			article.download()
			article.parse()

			title = article.title
			body = article.text
			published_at = article.publish_date.isoformat() + "Z" if article.publish_date else None
			word_count = len(body.split())

			article_json = Article_object(
				id=f"{SOURCE_NAME}-{datetime.utcnow().strftime('%Y%m%d')}-{i:03d}",
				source= SOURCE_NAME,
				url= url,
				title= title,
				body= body,
				language= LANGUAGE,
				published_at= published_at,
				retrieved_at= retrieved_at,
				meta= {
					"word_count": word_count
				}
			)
			article_json = article_json.create_json_item()
			parsed_articles.append(article_json)

		except Exception as e:
			print("Error:", e)
			continue


	# return the articles to main so it can put it into the JSON
	return parsed_articles
