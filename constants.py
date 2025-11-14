import json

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
    #reuters_rss = "https://ir.thomsonreuters.com/rss/news-releases.xml" 
    rss_feeds = [("BBC", bbc_rss), ("NY Times", ny_rss)]

