from Tagesspiegel.tagesspiegel_scraping import get_all_articles_content
from Bild.bild_scraping import get_bild_articles 
from FoxNews.foxnews_scraper import get_foxnews_articles
from YahooFinance.yahoofincance_scraper import get_yahoofinance_articles
from ESPN.espn_scraper import get_espn_articles
from GuardianSport.guardian_sport_scraper import get_guardiansport_articles
from Goal.goal_scraper import get_goal_articles
from RSS.rss_fetching import fetch_rss_articles
from SouthChinaMorningPost.scmp_china_politics_scraper import get_scmp_pol_articles
from SouthChinaMorningPost.scmp_china_economics_scraper import get_scmp_econ_articles
from TeleSur.telesur_scraper import get_telesur_articles
from constants import RSS, Static_values
import json, time

# LOGIC MISTAKE IN ID CREATION !!!!!!!!!!!!!!!!!!

def crawl_outlets():
    start = time.time()
    all_articles = get_telesur_articles()
    with open('articles.json','w') as jsonfile:
        json.dump(all_articles, jsonfile, indent=4)
        print("written to articles.json")
        end = time.time()
        print(f"duration {end-start}")

if __name__ == "__main__":
    crawl_outlets()



