import feedparser
from newspaper import Article
from constants import Article_object
from datetime import date


def fetch_rss_articles(rss_feeds):
	articles = []
	for outlet, rss_link in rss_feeds:
		feed = feedparser.parse(rss_link)
		counter = 0
		for entry in feed.entries:
			url = entry.link
			article = Article(url)
			article.download()
			article.parse()
			content = article.text
			title = article.title
			url = article.url
			published_at = str(article.publish_date)
			id=f"{outlet}-{published_at}-{counter}"
			retrieved_at = str(date.today())
			article_object = Article_object(id, outlet,url,title,content,'en',published_at,retrieved_at)
			article_object = article_object.create_json_item()
			counter+=1
			articles.append(article_object)
	return articles

