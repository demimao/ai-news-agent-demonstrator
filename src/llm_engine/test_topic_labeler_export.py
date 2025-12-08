import json
import asyncio
from llm_engine.topic_labeler_llama import LlamaTopicLabeler

# Input JSON files containing article data
files = [
    r"C:\Users\there\cswspws25\src\m2_articles_1.json",
    r"C:\Users\there\cswspws25\src\m2_articles_2.json",
]

# Output file where results will be stored
output_path = r"C:\Users\there\cswspws25\src\topic_label_results.json"


async def main():
    labeler = LlamaTopicLabeler()
    results = []

    total = 0      # number of processed articles
    matches = 0    # number of exact matches between crawler and LLM category

    for path in files:
        print(f"\n--- Processing file: {path} ---\n")

        # Load article list from the JSON file
        with open(path, "r", encoding="utf8") as f:
            articles = json.load(f)

        # Process each article one by one
        for article in articles:
            total += 1

            title = article.get("title")
            text = article.get("body") or article.get("text") or ""
            crawler_cat = article.get("category") or ""

            # Get raw result from the LLM topic labeler
            llm_raw = await labeler.label_topics(text)

            # Ensure the LLM output is valid JSON
            if isinstance(llm_raw, str):
                try:
                    llm_out = json.loads(llm_raw)
                except json.JSONDecodeError:
                    # If JSON parsing fails, keep entry empty
                    print("\nWarning: LLM output is not valid JSON:")
                    print(llm_raw)
                    llm_out = {}
            else:
                llm_out = llm_raw

            llm_cat = llm_out.get("primary_category")

            # Compare crawler category with LLM primary category
            match = (llm_cat and crawler_cat and llm_cat.lower() == crawler_cat.lower())
            if match:
                matches += 1

            # Store result as a combined dictionary
            result_item = {
                "title": title,
                "crawler_category": crawler_cat,
                "llm_category": llm_cat,
                "llm_secondary_tags": llm_out.get("secondary_tags"),
                "llm_confidence": llm_out.get("confidence"),
                "match": match,
            }

            results.append(result_item)

            print(f"Processed: {title}")
            print(f"Crawler category: {crawler_cat}")
            print(f"LLM category: {llm_cat}\n")

    # Save full results into JSON file
    with open(output_path, "w", encoding="utf8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print("\nExport complete.")
    print(f"File saved to: {output_path}\n")

    # Summary metrics for comparison
    print("Summary metrics:")
    print(f"Total articles: {total}")
    print(f"Matches: {matches}")

    if total > 0:
        accuracy = round(matches / total * 100, 2)
        print(f"Accuracy: {accuracy} percent")
    else:
        print("No articles found.")


asyncio.run(main())
