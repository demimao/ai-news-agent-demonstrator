from tagesspiegel.tagesspiegel_scraping import get_all_articles_content
from Bild.bild_scraping import get_bild_articles 
from RSS.rss_fetching import fetch_rss_articles
from constants import RSS

import json

# LOGIC MISTAKE IN ID CREATION !!!!!!!!!!!!!!!!!!

tagesspiegel_articles = get_all_articles_content()
bild_articles = get_bild_articles(RSS.bild_rss)
rss_articles = fetch_rss_articles(RSS.rss_feeds)
all_articles = tagesspiegel_articles+rss_articles+bild_articles
with open('articles.json','w') as jsonfile:
    json.dump(all_articles, jsonfile, indent=4)