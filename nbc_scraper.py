import feedparser
import requests
from newspaper import Article
import json
from datetime import datetime


def get_nbc_articles(limit=None):
	# creating a list of URLs fetched from RSS using feedparser
	RSS_URL = "https://feeds.nbcnews.com/nbcnews/public/news"
	print("Fetching URLs...")
	feed = feedparser.parse(RSS_URL)
	urls = [entry.link for entry in feed.entries if "/video/" not in entry.link]	# urls is a list of strings, so we can easily limit the amount of URLs here.
	# for this specific rss feed i filtered out the /video, as those dont offer articles
	"""
	for url in urls:
		print(url)
	"""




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

			article_json = {
				"id": f"{SOURCE_NAME}-{datetime.utcnow().strftime('%Y%m%d')}-{i:03d}",
				"source": SOURCE_NAME,
				"url": url,
				"title": title,
				"body": body,
				"language": LANGUAGE,
				"published_at": published_at,
				"retrieved_at": retrieved_at,
				"meta": {
					"word_count": word_count
				}
			}

			parsed_articles.append(article_json)

		except Exception as e:
			print("Error:", e)
			continue




	# output everything as JSON
	json_output = json.dumps(parsed_articles, indent=2)
	# print(json_output)
	with open("articles.json", "w", encoding="utf-8") as f:
		f.write(json_output)
