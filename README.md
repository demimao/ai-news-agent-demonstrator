# Web Crawler

## Globals

### ```get_category(url)```

```get_category(url)``` is in the ```constants.py``` file and can be used like this: ```category = Categories.get_category(url)```  
Then we can just add the category to the json. This version only searches for the category in the URL, not in the meta data. Remember to import the file using ```from constants import Categories```

## Status of Scrapers

### Template
Language:
Country:
- [ ] fully functional
- [ ] returns articles
- [ ] uses current JSON-format
- [ ] uses ISO-time
- [ ] has categories

### ABC
Language: English
Country: Australia
- [x] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [x] uses ISO-time
- [x] has categories

### China Daily
Language:
Country:
- [ ] fully functional
- [ ] returns articles
- [ ] uses current JSON-format
- [ ] uses ISO-time
- [ ] has categories

### CNN
Language:
Country:
- [x] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [x] uses ISO-time
- [x] has categories

### ESPN
Language:
Country:
- [ ] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [ ] uses ISO-time
- [x] has categories

### Fox News
Language:
Country:
- [ ] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [ ] uses ISO-time
- [x] has categories

### Goal
Language:
Country:
- [ ] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [ ] uses ISO-time
- [x] has categories

### Guardian
Language:
Country:
- [x] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [x] uses ISO-time
- [x] has categories

### Guradian (Sport)
Language:
Country:
- [ ] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [ ] uses ISO-time
- [x] has categories

### The Japan Times
Language:
Country:
- [x] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [x] uses ISO-time
- [x] has categories

### NBC
Language:
Country:
- [x] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [x] uses ISO-time
- [x] has categories

### News24
Language:
Country:
- [x] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [x] uses ISO-time
- [x] has categories

### South China Morning Post (economics)
Language:
Country:
- [ ] fully functional
- [ ] returns articles
- [ ] uses current JSON-format
- [ ] uses ISO-time
- [ ] has categories

### South China Morning Post (politics)
Language:
Country:
- [ ] fully functional
- [x] returns articles
- [ ] uses current JSON-format
- [ ] uses ISO-time
- [x] has categories

### TeleSur
Language:
Country:
- [ ] fully functional
- [ ] returns articles
- [ ] uses current JSON-format
- [ ] uses ISO-time
- [ ] has categories

### The Times of India
Language:
Country:
- [ ] fully functional
- [ ] returns articles
- [ ] uses current JSON-format
- [ ] uses ISO-time
- [ ] has categories

### Yahoo Finance
Language:
Country:
- [ ] fully functional
- [x] returns articles
- [x] uses current JSON-format
- [ ] uses ISO-time
- [x] has categories

### Yahoo News
Language:
Country:
- [ ] fully functional
- [ ] returns articles
- [ ] uses current JSON-format
- [ ] uses ISO-time
- [ ] has categories

## Dependencies
- requests
- bs4
- feedparser
- newspaper3k
- json
- fastapi
- uvicorn[standard]