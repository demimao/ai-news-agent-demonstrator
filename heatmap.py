import json
from collections import Counter
import plotly.express as px

# Your JSON file with articles
json_file = "articles.json"

# Load the JSON
with open(json_file, "r") as f:
    articles = json.load(f)

# Map news sources to countries
source_to_country = {
    "CNN": "USA",
    "ESPN": "USA",
    "South China Morning Post Economics": "China",
    "South China Mornin Post Politics": "China",
    "Fox News": "USA",
    "Goal": "USA",  # adjust if needed
    "Guardian": "UK",
    "The Japan Times": "Japan",
    "NBC": "Australia",
    "The Times of India": "India",
    "Tass": "Russia",
    "Telesur": "Venezuela",
    "YahooFinance": "USA",
    "YahooNews": "USA",
}

# Count articles per country
countries = []
for article in articles:
    source = article.get("source")
    country = source_to_country.get(source)
    if country:
        countries.append(country)

country_counts = Counter(countries)

# Prepare data for plotly
data = {
    "country": list(country_counts.keys()),
    "count": list(country_counts.values())
}

# Build the heatmap
fig = px.scatter_geo(
    data,
    locations="country",
    locationmode="country names",
    size="count",
    projection="natural earth",
    title="Article Counts by Country",
    size_max=50
)

fig.show()
