# Web Crawler

## Status of Scrapers
- [ ] ABC
- [ ] China Daily
- [x] CNN
- [ ] ESPN
- [ ] Fox News
- [ ] Goal
- [x] Guardian
- [ ] Guradian (Sport)
- [ ] The Jakarta Post
- [x] The Japan Times
- [x] NBC
- [ ] News24
- [ ] South China Morning Post (economics)
- [ ] South China Morning Post (politics)
- [ ] Tass
- [ ] TeleSur
- [ ] The News International
- [ ] The Times of India
- [ ] Yahoo Finance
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

## JSON Example

```json
{
	"url":"https://www.cnn.com/business/live-news/fox-news-dominion-trial-04-18-23/index.html",
	"title":"Settlement reached in Fox vs Dominion lawsuit",
	"body":"Justin Nelson, Dominion's lead counsel, appears on CNN. (CNN)\n\nDominion Voting Systems had two goals in its [...]",
	"language":"en",
	"source":"CNN",
	"published_at":"2023-04-18T15:02:55Z",
	"category":"business"
}
```

## Dependencies
- requests
- bs4
- feedparser
- newspaper3k
- json
- fastapi
- (only for testing) uvicorn[standard]