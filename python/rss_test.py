import feedparser
from newspaper import Article

feed = feedparser.parse("https://feeds.bbci.co.uk/news/world/rss.xml")

for entry in feed.entries:
	print(entry.title)
	print(entry.link)
	print(entry.published)

	# only last
	url = entry.link
	article = Article(url)
	article.download()
	article.parse()

	print(article.title)
	print(article.text)
	print(article)
	print(type(article), type(article.title), type(article.text))
# für venv: source venv/bin/activate
