import json
import asyncio
from llm_engine.topic_labeler_llama import LlamaTopicLabeler

# Pfade zu deinen Dateien
files = [
    r"C:\Users\there\cswspws25\src\m2_articles_1.json",
    r"C:\Users\there\cswspws25\src\m2_articles_2.json",
]

async def main():
    labeler = LlamaTopicLabeler()

    for path in files:
        print(f"\n--- Testing file: {path} ---\n")
        with open(path, "r", encoding="utf-8") as f:
            articles = json.load(f)

        for idx, article in enumerate(articles):
            text = article.get("body") or article.get("text") or ""

            print(f"\nArticle {idx+1}: {article.get('title')}\n")

            # LLaMA aufrufen
            result = await labeler.label_topics(text)

            print("LLM result:")
            print(result)

asyncio.run(main())
