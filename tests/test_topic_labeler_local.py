import asyncio
from llm_engine.topic_labeler_llama import LlamaTopicLabeler


test_text = """
Germany's government announced new economic relief packages today as inflation continues to rise.
Several European leaders are expected to meet next week to discuss coordinated economic policies.
"""

async def main():
    labeler = LlamaTopicLabeler()
    result = await labeler.label_topics(test_text)
    print("LLM result:")
    print(result)

if __name__ == "__main__":
    asyncio.run(main())
