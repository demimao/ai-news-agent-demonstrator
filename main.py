# from Tagesspiegel.tagesspiegel_scraping import get_all_articles_content
# from Bild.bild_scraping import get_bild_articles 
from FoxNews.foxnews_scraper import get_foxnews_articles
from YahooFinance.yahoofincance_scraper import get_yahoofinance_articles
# from ESPN.espn_scraper import get_espn_articles
from GuardianSport.guardian_sport_scraper import get_guardiansport_articles
from Goal.goal_scraper import get_goal_articles
from RSS.rss_fetching import fetch_rss_articles
from Guardian.guardian_scraper import get_guardian_articles
from NBC.nbc_scraper import get_nbc_articles
from YahooNews.yahoonews_scraper import get_yahoonews_articles
from CNN.cnn_scraper import get_cnn_articles
from ChinaDaily.chinadaily_scraper import get_chinadaily_articles
from constants import RSS, Static_values
import json, time

# fast api
from fastapi import FastAPI

################################ API ################################
#
#	terminal:	uvicorn main:app --reload
#	browser:	127.0.0.1:8000/news_outlet_name
#

app = FastAPI()

@app.get("/health")
def health():
	return "up"

# these 2 dont have the proper json format yet
# @app.get("/foxnews")
# def foxnews():
# 	articles = get_foxnews_articles(RSS.foxnews_rss)
# 	return articles

# @app.get("/yahoofinance")
# def yahoofinance():
# 	articles = get_yahoofinance_articles(RSS.yahoofinance_rss)
# 	return articles

@app.get("/guardian")
def guardian():
	articles = get_guardian_articles()
	return articles

@app.get("/nbc")
def nbc():
	articles = get_nbc_articles()
	return articles

# doesnt work
# @app.get("/espn")
# def espn():
# 	articles = get_espn_articles(RSS.espn_rss)
# 	return articles

# doesnt have the right json format yet
# @app.get("/goal")
# def goal():
# 	articles = get_goal_articles(Static_values.goal_url)
# 	return articles

# @app.get("/guardiansport")
# def guardiansport():
# 	articles = get_guardiansport_articles(RSS.guardian_sport_rss)
# 	return articles

# no published and category
# @app.get("/yahoonews")
# def yahoonews():
# 	articles = get_yahoonews_articles()
# 	return articles

@app.get("/cnn")
def cnn():
	articles = get_cnn_articles()
	return articles



################################ API ###############################

def crawl_outlets():
	start = time.time()
	all_articles=[]

	# print("######## Tagesspiegel ########")
	# tagesspiegel_articles = get_all_articles_content(limit=5)
	# all_articles+=tagesspiegel_articles

	# print("######## BILD ########")
	# bild_articles = get_bild_articles(RSS.bild_rss, limit=5)
	# all_articles+= bild_articles

	# print("######## RSS ########")
	# rss_articles = fetch_rss_articles(RSS.rss_feeds, limit=5)
	# all_articles+=rss_articles

	# print("######## FoxNews ########")
	# foxnews_articles = get_foxnews_articles(RSS.foxnews_rss, limit=5)
	# all_articles+=foxnews_articles

	# print("######## YahooFinance ########")
	# yahoofinance_articles = get_yahoofinance_articles(RSS.yahoofinance_rss, limit=5)
	# all_articles+=yahoofinance_articles

	# print("######## Guardian ########")
	# guardian_articles = get_guardian_articles(limit=5)
	# all_articles+=guardian_articles

	# print("######## NBC ########")
	# nbc_articles = get_nbc_articles(limit=5)
	# all_articles+=nbc_articles

	# print("######## ESPN ########")
	# espn_articles = get_espn_articles(RSS.espn_rss)
	# all_articles+=espn_articles

	# print("######## Goal ########")
	# goal_articles = get_goal_articles(Static_values.goal_url)
	# all_articles+=goal_articles

	# print("######## GuardianSport ########")
	# guardiansport_articles = get_guardiansport_articles(RSS.guardian_sport_rss)
	# all_articles+=guardiansport_articles

	# print("######## YahooNews ########")
	# yahoonews_articles = get_yahoonews_articles(limit=5)
	# all_articles+=yahoonews_articles

	# print("######## CNN ########")
	# cnn_articles = get_cnn_articles(limit=5)
	# all_articles+=cnn_articles

	# scraper doesnt work yet, has no categories in url
	# print("######## China Daily ########")
	# chinadaily_articles = get_chinadaily_articles(limit=5)
	# all_articles+=chinadaily_articles

	print("######## Limit Article Bodies to 3000 Characters ########")
	for article in all_articles:
		article['body']= article['body'][:3000]
	########################### END ############################

	with open('articles.json','w') as jsonfile:
		json.dump(all_articles, jsonfile, indent=4)
		print("written to articles.json")
		end = time.time()
		print(f"duration {end-start}")


if __name__ == "__main__":
	crawl_outlets()
