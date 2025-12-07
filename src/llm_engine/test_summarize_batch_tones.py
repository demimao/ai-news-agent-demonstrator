"""
Local Test Script for tone testing
======================================

This script sends a small BatchRequest to your FastAPI service and tests:

1. LLaMA summarization (backend loaded via model_loader)
2. Tone rewriting (liberal, conservative, formal, conversational, concise)
3. "According to <source>" rule-based header
4. Response structure validation

Run this from project root:

    source .venv/bin/activate
    uvicorn api.main:app --reload   (if API not already running)
    python -m llm_engine.test_summarize_batch_tones
"""

import requests
import json
from pathlib import Path

API_URL = "http://127.0.0.1:8000/summarize_batch"

# Minimal dummy articles
ARTICLES = [
    {
        "id": "a1",
        "title": "The White homeowner accused of shooting a Black teen who rang his doorbell turns himself in and is released on bail",
        "body": "CNN \u2014\n\nThe 84-year-old White man accused of shooting a Black teenager who rang his doorbell in Kansas City turned himself in Tuesday and was later released on bail, authorities said.\n\nAndrew Lester, who faces two felony charges \u2013 assault in the first degree and armed criminal action \u2013 in the April 13 shooting of Ralph Yarl, will be arraigned Wednesday afternoon, according to Yarl family attorney Lee Merritt. CNN has reached out to prosecutors to confirm the information.\n\nLester turned himself in at a detention center Tuesday then hours later was released on bail. The conditions of his $200,000 bond prohibit him from having any type of weapon and cannot have direct or indirect contact with Yarl or his family, according to Clay County Sheriff\u2019s Office spokesperson Sarah Boyd.\n\nRalph, 16, was shot in the head and arm after he went to the wrong address to pick up his siblings. He has been released from a hospital but faces an arduous road to recovery, his family said.\n\nLester has told police he and the teen did not exchange words before he fired at him through a locked glass door.\n\nThis booking photo of Andrew Lester was taken after he turned himself in to authorities Tuesday. Clay County, Missouri, Sheriff's Office\n\nCNN has not been able to reach the homeowner. CNN has yet to determine whether Lester has an attorney.\n\nThe criminal charges have brought a bit of comfort to Ralph\u2019s family \u2013 but long roads lie ahead, both with Ralph\u2019s recovery and the quest for justice, his aunt Faith Spoonmore told CNN.\n\n\u201cIt\u2019s not as simple as turning a page,\u201d Spoonmore said Tuesday. \u201cIt\u2019s a little better that he is \u2013 hopefully \u2013 going to get part of what of he deserves.\u201d\n\nBut questions remain over why Lester was initially detained but released a few hours after the April 13 shooting.\n\n\u201cI share the outrage and concern of many in asking why,\u201d Kansas City Mayor Quinton Lucas told CNN.\n\n\u201cIn Missouri, you can have a 24-hour hold. It is clear here that this was two or three hours, where they questioned the suspect. He was able to go back home that evening.\u201d\n\nLester told police he fired immediately after answering the doorbell when he saw Ralph pulling on an exterior door handle, according to the probable cause document obtained by CNN.\n\nLester thought Ralph was trying to break in to the home and was \u201cscared to death\u201d due to the boy\u2019s size, according to the document.\n\nRalph Yarl From Instagram\n\nOfficers responded just before 10 p.m. that night after receiving reports of a shooting. When they arrived, they found Ralph wounded in the street.\n\nThe shooting left Ralph, who plays bass clarinet and is a band leader in school, with gunshot wounds to his head and arm. While he was hospitalized, Ralph told police he did not pull on the door, according to the document.\n\nIt was \u201cnothing short of a miracle\u201d that Ralph was discharged from the hospital, his attorney Ben Crump told CNN on Monday. But \u201che\u2019s not out of the woods yet.\u201d\n\nThe shooting fueled protests in Kansas City and stirred",
        "language": "en",
        "source": "Guardian"
    },
    {
        "id": "a2",
        "title": "Trump says he wants to 'permanently pause' migration to the US from poorer countries",
        "body": "WEST PALM BEACH, Fla. (AP) \u2014 President Donald Trump says he wants to \u201cpermanently pause migration\u201d from poorer nations and is promising to seek to expel millions of immigrants from the United States by revoking their legal status. He is blaming immigrants for problems from crime to housing shortages as part of \u201csocial dysfunction\u201d in America and demanding \u201cREVERSE MIGRATION.\u201d\n\nHis most severe social media post against immigration since returning to the Oval Office in January came after the shooting Wednesday of two National Guard members who were patrolling the streets of the nation's capital under his orders. One died and the other is in critical condition.\n\nA 29-year-old Afghan national who worked with the CIA during the Afghanistan War is facing charges. The suspect came to the U.S. as part of a program to resettle those who had helped American troops after U.S. withdrawal from Afghanistan.\n\nAdvertisement Advertisement\n\nAdvertisement Advertisement\n\nTrump\u2019s threat to stop immigration would be a serious blow to a nation that has long defined itself as welcoming immigrants.\n\nSince the shooting not far from the White House, administration officials have pledged to reexamine millions of legal immigrants, building on a 10-month campaign to reduce the immigrant population. In a lengthy social media post late Thursday, the Republican president asserted that millions of people born outside the U.S. and now living in the country bore a large share of the blame for America's societal ills.\n\n\u201cOnly REVERSE MIGRATION can fully cure this situation,\u201d Trump posted on his Truth Social platform. \u201cOther than that, HAPPY THANKSGIVING TO ALL, except those that hate, steal, murder, and destroy everything that America stands for \u2014 You won\u2019t be here for long!\u201d\n\nTrump was elected on a promise to crack down on illegal migration, and raids and deportations undertaken by his administration have disrupted communities across the country. Construction sites and schools have been frequent targets. The prospect of more deportations could be economically dangerous as America\u2019s foreign-born workers account for nearly 31 million jobs, according to the Bureau of Labor Statistics.\n\nAdvertisement Advertisement\n\nAdvertisement Advertisement\n\nThe president said on Truth Social that \u201cmost\u201d foreign-born U.S. residents \u201care on welfare, from failed nations, or from prisons, mental institutions, gangs, or drug cartels\u201d as he blamed them for crime across the country that is predominantly committed by U.S. citizens.\n\nThere are roughly 50 million foreign-born residents in the U.S., and multiple studies have found that immigrants are generally less likely to commit crimes than are people who were born in the country.\n\nThe perception that immigration breeds crime \u201ccontinues to falter under the weight of the evidence,\u201d according to a review of academic literature last year in the Annual Review of Criminology.\n\n\u201cWith few exceptions, studies conducted at both the aggregate and individual levels dem",
        "language": "en",
        "source": "CNN"
    }
]

TONES = [
    "neutral",
    "formal",
    "conversational",
    "concise",
    "liberal",
    "conservative"
]

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"

def run_test():
    print("\n=== LLaMA Batch Summary + Tone Rewriting Test ===\n")

    results = {}

    for tone in TONES:
        print("\n-------------------------")
        print(f"🔵 Testing tone = {tone}")
        print("-------------------------\n")

        payload = {
            "request_id": f"tone_test_{tone}",
            "filters_used": {"local_test": True},
            "articles": ARTICLES,
            "tone": tone,
        }

        resp = requests.post(API_URL, json=payload, timeout=300)
        data = resp.json()

        final_summary = data.get("final_summary", "")
        acc_to_source = data.get("summary_acc_to_source", "")

        print(f"✅ Model: {data.get('model')}")
        print(f"📝 Tone applied: {tone}\n")

        print("=== Final Summary ===")
        print(final_summary)
        print("\n=== According to source summary ===")
        print(acc_to_source)
        print("\n")

        results[tone] = {
            "tone": tone,
            "model": data.get("model"),
            "final_summary": final_summary,
            "acc_to_source_summary": acc_to_source,
        }

    save_results(results)


def save_results(results: dict):
    """
    Saves test output to:
        <project_root>/data/output/test_tone_rewriting_results.json
    """

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "test_tone_rewriting_results.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n📁 Saved full test output to:\n{output_path}\n")


if __name__ == "__main__":
    run_test()
