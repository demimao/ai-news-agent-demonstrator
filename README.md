# Web Crawler

## Status of Scrapers
- [ ] ABC
- [ ] China Daily
- [ ] CNN
- [x] ESPN
- [x] Fox News
- [x] Goal
- [x] Guardian
- [x] Guradian (Sport)
- [ ] The Jakarta Post
- [x] The Japan Times
- [x] NBC
- [ ] News24
- [x] South China Morning Post (economics)
- [x] South China Morning Post (politics)
- [x] TeleSur
- [ ] The News International
- [ ] The Times of India
- [x] Yahoo Finance
- [ ] Yahoo News

## Current Format

| Field			| Type										| Required		| Description			|
|---------------|-------------------------------------------|---------------|-----------------------|
| `url`			| `string`									| yes			| URL					|
| `title`		| `string`									| yes			| Headline				|
| `body`		| `string`									| yes			| Full article text		|
| `language`	| `string`									| yes			| `en` or `de`			|
| `source`		| `string`									| yes			| Publisher				|
| `published_at`| `string` (ISO8601 date and time in UTC)	| yes			| 2026-01-06T12:23:33Z	|
| `category`	| `string`									| optional		| Category				|

## Dependencies
- requests
- bs4
- feedparser
- newspaper3k
- json
- fastapi
- (only for testing) uvicorn[standard]