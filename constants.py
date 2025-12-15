import json
from datetime import datetime

class Article_object:
    def __init__(self,id, source, url, title, body, language, published_at, retrieved_at):
        self.id = id
        self.source = source
        self.url = url
        self.title = title
        self.body = body
        self.language = language
        self.published_at = published_at
        self.retrieved_at = retrieved_at
    def create_json_item(self):
        return {
                'id':self.id,
                'source':self.source,
                'url':self.url,
                'title':self.title,
                'body':self.body,
                'language':self.language,
                'published_at':self.published_at, 
                'retrieved_at':self.retrieved_at
                }
class RSS():
	bbc_rss = "https://feeds.bbci.co.uk/news/rss.xml"
	ny_rss = "https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml"
	bild_rss = "https://www.bild.de/feed/alles.xml"
	foxnews_rss = "https://moxie.foxnews.com/google-publisher/world.xml"
	yahoofinance_rss = "https://finance.yahoo.com/news/rssindex" 
	espn_rss = "https://www.espn.com/espn/rss/news"
	guardiansport_rss = "https://www.theguardian.com/uk/sport/rss"
	guardian_rss = "https://www.theguardian.com/international/rss"
	nbc_rss = "https://feeds.nbcnews.com/nbcnews/public/news"
	yahoonews_rss = "http://rss.news.yahoo.com/rss/topstories"
	cnn_rss = "http://rss.cnn.com/rss/cnn_topstories.rss"
	chinadaily_rss = "http://www.chinadaily.com.cn/rss/world_rss.xml"
	abc_rss = "http://feeds.abcnews.com/abcnews/topstories"
	news24_rss = "http://feeds.news24.com/articles/news24/TopStories/rss"
	japantimes_rss = "https://www.japantimes.co.jp/feed/topstories/"
	timesofindia_rss = "https://timesofindia.indiatimes.com/rss.cms"
	jakartapost_rss = "https://news.google.com/rss/search?q=site:thejakartapost.com"
	thenews_rss = "https://www.thenews.com.pk/rss/"
	rss_feeds = [("BBC", bbc_rss), ("NY Times", ny_rss)]

class Categories():
	categories = [
		"politics",
		"economics",
		"sports",
		"culture",
		"health",
		"us-news",
		"business",
		"arts",
		"innovation",
		"earth",
		"science",
		"lifestyle",
		"media",
		"world"
	]

	def get_category(url):
		url = url.lower()

		for cat in Categories.categories:
			if f"/{cat}/" in url:
				return cat
		
		# ""edgecases""
		if "sport" in url:
			return "sports"
		if "international" in url:
			return "world"	
		
		return "none"


class Static_values():
	tagesspiegel_data_privacy ="Empfohlener redaktioneller InhaltAn dieser Stelle finden Sie einen von unseren Redakteuren ausgew\u00e4hlten, externen Inhalt, der den Artikel f\u00fcr Sie mit zus\u00e4tzlichen Informationen anreichert. Sie k\u00f6nnen sich hier den externen Inhalt mit einem Klick anzeigen lassen oder wieder ausblenden.Ich bin damit einverstanden, dass mir der externe Inhalt angezeigt wird. Damit k\u00f6nnen personenbezogene Daten an Drittplattformen \u00fcbermittelt werden.  Mehr Informationen dazu erhalten Sie in den Datenschutz-Einstellungen. Diese finden Sie ganz unten auf unserer Seite im Footer, sodass Sie Ihre Einstellungen jederzeit verwalten oder widerrufen k\u00f6nnen."
	headers = {
		"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
		"Accept-Language": "en-US,en;q=0.9",
		"Referer": "https://www.google.com/"
	}
	months = ["","Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Nov","Dec"]
	goal_url = "https://www.goal.com/en"


class Utils():
	def iso_now():
		"""Return current time in ISO 8601 UTC format"""
		return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

	def make_article_id(source: str, url: str, index: int) -> str:
		"""Create deterministic ID based on source + date + index."""
		date_str = datetime.utcnow().strftime("%Y%m%d")
		return f"{source}-{date_str}-{index+1:03d}"

	def clean_text(text: str) -> str:
		return text.strip().replace("\n", " ").replace("  ", " ")