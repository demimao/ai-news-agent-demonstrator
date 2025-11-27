from Tagesspiegel.tagesspiegel_scraping import get_all_articles_content
from Bild.bild_scraping import get_bild_articles 
from FoxNews.foxnews_scraper import get_foxnews_articles
from YahooFinance.yahoofincance_scraper import get_yahoofinance_articles
from ESPN.espn_scraper import get_espn_articles
from GuardianSport.guardian_sport_scraper import get_guardiansport_articles
from Goal.goal_scraper import get_goal_articles
from RSS.rss_fetching import fetch_rss_articles
from constants import RSS, Static_values
import json, time

# LOGIC MISTAKE IN ID CREATION !!!!!!!!!!!!!!!!!!

def crawl_outlets():
    start = time.time()
    # tagesspiegel_articles = get_all_articles_content(limit=5)
    # bild_articles = get_bild_articles(RSS.bild_rss, limit=5)
    # rss_articles = fetch_rss_articles(RSS.rss_feeds, limit=5)
    # foxnews_articles = get_foxnews_articles(RSS.foxnews_rss, limit=5)
    # yahoofinance_articles = get_yahoofinance_articles(RSS.yahoofinance_rss, limit=5)
    # all_articles = tagesspiegel_articles+bild_articles+foxnews_articles+yahoofinance_articles+rss_articles
    all_articles = get_goal_articles(Static_values.goal_url)
    with open('articles.json','w') as jsonfile:
        json.dump(all_articles, jsonfile, indent=4)
        print("written to articles.json")
        end = time.time()
        print(f"duration {end-start}")

if __name__ == "__main__":
    crawl_outlets()



