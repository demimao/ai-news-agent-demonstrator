import requests
from bs4 import BeautifulSoup

url = "https://www.tagesspiegel.de/gesellschaft/panorama/bei-festnahme-allahu-akbar-geschrien-autofahrer-fahrt-absichtlich-mehrere-passanten-in-frankreich-an--zehn-verletzte-14762246.html"
article1 = ""
article2 = "https://www.tagesspiegel.de/politik/fuhlen-uns-im-stich-gelassen-von-unserer-partei-in-der-jungen-union-wachst-der-unmut-uber-merz-regierungspolitik-14766881.html"
response = requests.get(article2)

soup = BeautifulSoup(response.text, "html.parser")

paragraphs = soup.find_all("p", class_='tspALhg')

for p in paragraphs:
    print(p.text.strip())

