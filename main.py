from guardian_scraper import get_guardian_articles
from nytimes_scraper import get_nyt_articles
from nbc_scraper import get_nbc_articles
import json

def main():
    articles = []

    print("Scraping Guardian...")
    articles += get_guardian_articles(limit=5)

    print("Scraping NYT...")
    articles += get_nyt_articles(limit=5)

    print("Scraping NBC...")
    articles += get_nbc_articles(limit=5)

    # Save JSON
    with open("articles.json", "w") as f:
        json.dump(articles, f, indent=4, ensure_ascii=False)

    print(f"Saved {len(articles)} articles to articles.json")

if __name__ == "__main__":
    main()
