import json

class Article:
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