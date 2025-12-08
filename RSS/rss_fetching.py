import feedparser
from newspaper import Article
from constants import Article_object
from datetime import date


def fetch_rss_articles(rss_feeds, limit = None):
	articles = []
	for outlet, rss_link in rss_feeds:
		feed = feedparser.parse(rss_link)
		counter = 1
		for entry in feed.entries:
			try:
				if limit and counter>limit:
					break
				url = entry.link
				article = Article(url)
				article.download()
				article.parse()
				content = article.text
				title = article.title
				url = article.url
				#As the BBC and NY Times RSS feed do handle the published_date data a bit different, we had to introduce this if case to obtain it
				if outlet=='BBC': 																			
					publish_data = entry.published_parsed
					published_at = f"{publish_data.tm_year}-{publish_data.tm_mon}-{publish_data.tm_mday}"
					category = "international news"
				elif outlet =='NY Times':
					published_at = str(article.publish_date).split(' ')[0]
					category = "us news"
				else:
					published_at = str(article.publish_date)
				id=f"{outlet}-{published_at}-{counter}"
				article_object = Article_object(id, outlet,title,content,'en',published_at,category)
				article_object = article_object.create_json_item()
				counter+=1
				articles.append(article_object)
			except Exception as e:
				print(e)
				
	return articles
