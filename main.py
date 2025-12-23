import json, time, datetime
from fastapi import FastAPI

# from Tagesspiegel.tagesspiegel_scraping import get_all_articles_content
# from Bild.bild_scraping import get_bild_articles 
from FoxNews.foxnews_scraper import get_foxnews_articles
from YahooFinance.yahoofincance_scraper import get_yahoofinance_articles
from ESPN.espn_scraper import get_espn_articles
from GuardianSport.guardian_sport_scraper import get_guardiansport_articles
from Goal.goal_scraper import get_goal_articles
from RSS.rss_fetching import fetch_rss_articles
from SouthChinaMorningPost.scmp_china_politics_scraper import get_scmp_pol_articles
from SouthChinaMorningPost.scmp_china_economics_scraper import get_scmp_econ_articles
from TeleSur.telesur_scraper import get_telesur_articles
from Tass.tass_scraper import get_tass_articles
from YahooNews.yahoonews_scraper import get_yahoonews_articles
from TimesOfIndia.timesofindia_scraper import get_timesofindia_articles
from TheNews.thenews_scraper import get_thenews_articles
from constants import RSS, Static_values



################################ API ################################
#
#	for testing
#
#	terminal:	uvicorn main:app --reload
#	browser:	127.0.0.1:8000/news_outlet_name
#


app = FastAPI()

def write_to_json_test(article):
	with open('articles.json','w')as json_file:
		json.dump(article, json_file, indent=4)
		print("written to json")

@app.get("/foxnews")
def foxnews():
	articles = get_foxnews_articles()
	return articles

@app.get("/yahoofinance")
def yahoofinance():
	articles = get_yahoofinance_articles()
	return articles

@app.get("/espn")
def espn():
	articles = get_espn_articles()
	return articles

@app.get("/goal")
def goal():
	articles = get_goal_articles(Static_values.goal_url)
	write_to_json_test(articles)
	return articles

@app.get("/guardiansport")
def guardiansport():
	articles = get_guardiansport_articles()
	return articles

@app.get("/rss")
def rss():
	articles = fetch_rss_articles(RSS.rss_feeds)
	return articles


@app.get("/southchinamorningpost/politics")
def scmp_politics():
    articles = get_scmp_pol_articles()
    return articles

@app.get("/southchinamorningpost/economics")
def scmp_politics():
    articles = get_scmp_econ_articles()
    return articles



@app.get("/telesur")
def rss():
	articles = get_telesur_articles()
	return articles

@app.get("/tass")
def rss():
	articles = get_tass_articles()
	return articles


@app.get("/thenews")
def rss():
	articles = get_thenews_articles()
	return articles

@app.get("/timesofindia")
def rss():
	articles = get_timesofindia_articles()
	return articles

@app.get("/yahoonews")
def rss():
	articles = get_yahoonews_articles()
	return articles

# helper in case we want to limit body
def limit_chars(articles):
	for article in articles:
		article['body']= article['body'][:3000]
	return articles
