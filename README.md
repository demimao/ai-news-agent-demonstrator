# Web Crawler

## Globals

### ```get_category(url)```

```get_category(url)``` is in the ```constants.py``` file and can be used like this: ```category = Categories.get_category(url)```  
Then we can just add the category to the json. This version only searches for the category in the URL, not in the meta data. Remember to import the file using ```from constants import Categories```

## Dependencies
- requests
- bs4
- feedparser
- newspaper3k
- json
- fastapi
- uvicorn[standard]