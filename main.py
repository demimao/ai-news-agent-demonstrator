# from Tagesspiegel.tagesspiegel_scraping import get_all_articles_content
# from Bild.bild_scraping import get_bild_articles 
from FoxNews.foxnews_scraper import get_foxnews_articles
from YahooFinance.yahoofincance_scraper import get_yahoofinance_articles
from RSS.rss_fetching import fetch_rss_articles
from Guardian.guardian_scraper import get_guardian_articles
from NBC.nbc_scraper import get_nbc_articles
from constants import RSS
import json, time

# LOGIC MISTAKE IN ID CREATION !!!!!!!!!!!!!!!!!!

def crawl_outlets():
    start = time.time()
    all_articles=[]

    ######### Tagesspiegel #########
    # tagesspiegel_articles = get_all_articles_content(limit=5)
    # all_articles+=tagesspiegel_articles

    ######### BILD #########
    # bild_articles = get_bild_articles(RSS.bild_rss, limit=5)
    # all_articles+= bild_articles

    ######### RSS #########
    rss_articles = fetch_rss_articles(RSS.rss_feeds, limit=5)
    all_articles+=rss_articles

    ######### FoxNews #########
    foxnews_articles = get_foxnews_articles(RSS.foxnews_rss, limit=5)
    all_articles+=foxnews_articles

    ######### YahooFinance #########
    yahoofinance_articles = get_yahoofinance_articles(RSS.yahoofinance_rss, limit=5)
    all_articles+=yahoofinance_articles

    ######### Guardian #########
    guardian_articles = get_guardian_articles (limit=5)
    all_articles+=guardian_articles

    ######### NBC #########
    nbc_articles = get_nbc_articles(limit=5)
    all_articles+=nbc_articles

    with open('articles.json','w') as jsonfile:
        json.dump(all_articles, jsonfile, indent=4)
        print("written to articles.json")
        end = time.time()
        print(f"duration {end-start}")


    # QUICK TEMPORARY GPT SOLUTION TO LIMIT EACH ARTICLES BODY TO 3000 WORDS MAX.
    # IT JUST CUTS IT OFF IF ITS TOO MUCH
    with open("articles.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    for article in data:
        if "body" in article:
    	    words = article["body"].split()
    	    if len(words) > 3000:
    	        article["body"] = " ".join(words[:3000])

    with open("articles.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    # QUICK TEMPORARY GPT SOLUTIONS ENDS HERE


if __name__ == "__main__":
    crawl_outlets()
