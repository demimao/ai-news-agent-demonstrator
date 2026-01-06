#!/usr/bin/env python3
"""Quick test script for /cluster_summary endpoint"""

import sys
import os

# Add src to path if needed
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import requests
import json
import time

url = "http://localhost:8000/cluster_summary"

payload = {
    "request_id": "test_001",
    "filters_used": {},
    "articles": [
        {
            "url": "https://www.foxnews.com/world/north-korea-test-launches-hypersonic-missile-system-front-kim-nation-says",
            "title": "North Korea test-launches hypersonic missile system in front of Kim, nation says",
            "body": "Fox News Flash top headlines are here. Check out what's clicking on FoxNews.com.North Korean leader Kim Jong Un oversaw test-flights of hypersonic missiles and called for a stronger nuclear war deterrent, state media said Monday, as Pyongyang ramps up weapons displays ahead of a major political conference.",
            "language": "en",
            "source": "FoxNews",
            "published_at": "2026-01-05",
            "category": "world"
        },
        {
            "url": "https://www.foxnews.com/world/israel-shuts-door-turkey-gaza-trump-praises-erdogan-plays-down-clash",
            "title": "Israel shuts door on Turkey in Gaza as Trump praises Erdogan, plays down clash",
            "body": "Israeli Prime Minister Benjamin Netanyahu discusses the ceasefire in the Middle East, efforts to get to phase two of the peace deal and buzz about Iran rebuilding its nuclear program on 'Special Report.'Tensions between Israel and Turkey are rising amid competing visions for Gaza's reconstruction and widening strategic friction in Syria.",
            "language": "en",
            "source": "FoxNews",
            "published_at": "2026-01-05",
            "category": "world"
        },
        {
            "url": "https://www.foxnews.com/world/north-korea-test-launches-hypersonic-missile-system-front-kim-nation-says",
            "title": "North Korea test-launches hypersonic missile system in front of Kim, nation says",
            "body": "Fox News Flash top headlines are here. Check out what's clicking on FoxNews.com.North Korean leader Kim Jong Un oversaw test-flights of hypersonic missiles and called for a stronger nuclear war deterrent, state media said Monday, as Pyongyang ramps up weapons displays ahead of a major political conference.North Korea’s state-run Korean Central News Agency said Sunday’s drill involving a hypersonic weapon system was designed to test combat readiness, sharpen missile troops’ operational skills and assess the country’s overall war deterrent.\"Through today’s launching drill, we can confirm that a very important technology task for national defense has been carried out,\" Kim said, according to KCNA. \"We must continuously upgrade the military means, especially offensive weapon systems.\"The announcement came a day after South Korea and Japan said they detected multiple North Korean missile launches, which they condemned as provocations. The tests also took place just hours before South Korean President Lee Jae Myung departed for China to meet with President Xi Jinping.HEGSETH APPLAUDS SOUTH KOREA'S PLAN TO TAKE LARGER ROLE IN DEFENSE AGAINST NORTH KOREAN AGGRESSIONIn this photo provided by the North Korean government, leader Kim Jong Un, center, inspects test-flights of hypersonic missiles, in Pyongyang, North Korea, Sunday, Jan. 4, 2026. Independent journalists were not given access to cover the event depicted in this image distributed by the North Korean government. The content of this image is as provided and cannot be independently verified. (Korean Central News Agency/Korea News Service via AP)If fully operational, a hypersonic missile would give North Korea the ability to evade U.S. and South Korean missile defense systems. While Pyongyang has conducted a series of hypersonic tests in recent years, many foreign experts remain skeptical that the weapons have achieved the necessary speed and maneuverability.In this photo provided by the North Korean government, leader Kim Jong Un walks on a road as he inspects test-flights of hypersonic missiles, in Pyongyang, North Korea, Sunday, Jan. 4, 2026. (Korean Central News Agency/Korea News Service via AP)The latest tests follow recent launches of what North Korea described as long-range strategic cruise missiles and new anti-air systems, along with state-released images showing progress on what it claims is its first nuclear-powered submarine.Experts say the regime is showcasing its weapons advancements ahead of the ruling Workers’ Party congress, its first in five years. The meeting is expected to review military achievements and could signal whether Kim plans to shift his approach toward the U.S. or revive long-stalled nuclear talks.NORTH KOREA FIRES BALLISTIC MISSILE DAYS AFTER HEGSETH WRAPS SOUTH KOREA VISITNorth Korea’s nuclear program is also expected to be discussed during the summit between Lee and Xi. Lee’s office said the South Korean president plans to urge China — Pyongyang’s main ally and economic lifeline — to play \"a constructive role\" in easing tensions on the Korean Peninsula.South Korean President Lee Jae Myung, center left, and his wife Kim Hea Kyung arrive to depart for China at the Seoul airport in Seongnam, South Korea, Sunday, Jan. 4, 2026. (AP Photo/Lee Jin-man)Defending his push for nuclear expansion, Kim cited growing global instability.\"Why it is necessary is exemplified by the recent geopolitical crisis and complicated international events,\" he said.The missile launches followed Saturday’s dramatic U.S. military operation that removed Venezuelan strongman Nicolás Maduro from power and brought him to the U.S. to face narco-terrorism conspiracy charges. North Korea condemned the operation, calling it further proof of what it described as \"the rogue and brutal nature of the U.S.\"CLICK HERE TO DOWNLOAD THE FOX NEWS APPAnalysts say the move is likely to reinforce Kim’s push to expand North Korea’s nuclear arsenal, which he views as essential to regime survival and national sovereignty in the face of what Pyongyang sees as U.S.-led hostility.The Associated Press contributed to this report.",
            "language": "en",
            "source": "FoxNews",
            "published_at": "2026-01-05",
            "category": "world"
        },
        {
            "url": "https://www.foxnews.com/world/israel-shuts-door-turkey-gaza-trump-praises-erdogan-plays-down-clash",
            "title": "Israel shuts door on Turkey in Gaza as Trump praises Erdogan, plays down clash",
            "body": "Israeli Prime Minister Benjamin Netanyahu discusses the ceasefire in the Middle East, efforts to get to phase two of the peace deal and buzz about Iran rebuilding its nuclear program on 'Special Report.'Tensions between Israel and Turkey are rising amid competing visions for Gaza’s reconstruction and widening strategic friction in Syria, even as both countries remain embedded in a U.S.-led diplomatic framework following the ceasefire with Hamas.Israel has made clear it will not allow Turkish armed forces to operate inside Gaza, viewing Ankara as a destabilizing actor despite its public efforts to present itself as a reconstruction partner. Turkish sources told Fox News Digital that Ankara does not seek to deploy troops in Gaza, instead focusing on humanitarian aid, infrastructure projects and political influence.Dan Diker, president of the Jerusalem Center for Security and Foreign Affairs, said Israel views Turkey as a strategic threat rather than a neutral actor.\"From Israel’s point of view, Turkey is the arsonist behaving like the firefighter in Gaza,\" Diker told Fox News Digital. \"If Turkey is allowed to enter Gaza with several thousand armed men, you can guarantee that this Muslim Brotherhood country will destabilize Gaza and dismantle the very 20-point plan that President Trump has bet the farm on.\"BENJAMIN NETANYAHU PUSHES BACK ON 'FAKE SPINS' SUGGESTING TENSION BETWEEN HIM AND TRUMPU.S. President Donald Trump speaks to the media next to Israeli Prime Minister Benjamin Netanyahu upon arrival for meetings at Trump's Mar-a-Lago club in Palm Beach, Florida, U.S., Dec. 29, 2025. (Jonathan Ernst/Reuters)Diker said President Recep Tayyip Erdogan’s ambitions extend beyond Gaza, pointing to Turkey’s military presence in northwestern Syria and what he described as Ankara’s long-standing role enabling radical Islamist groups inside the country.In Trump’s remarks at Mar-a-Lago on Monday at his press conference with Prime Minister Benjamin Netanyahu, he repeatedly praised Erdogan and downplayed concerns about a possible Israel-Turkey confrontation.\"I know President Erdogan very well… he’s a very good friend of mine,\" Trump said. \"Bibi respects him… They’re not going to have a problem. Nothing’s going to happen.\" Netanyahu smiled and didn’t comment.At the same time, Trump aligned himself publicly with Netanyahu on Gaza’s future, issuing his strongest statement yet that Hamas must disarm.\"They made an agreement that they were going to disarm,\" Trump said. \"If they’re not going to disarm, those same countries will go and wipe out Hamas.\"TRUMP SIGNALS NEW TRUST IN ERDOGAN, RAISING CONCERNS OVER TURKEY’S AMBITIONS IN GAZA AND BEYONDU.S. President Donald Trump (R) delivers remarks during a meeting with President of Turkey Recep Tayyip Erdogan in the Oval Office at the White House on Sept. 25, 2025 in Washington, D.C. (Andrew Harnik/Getty Images)According to Diker, the president is deliberately managing tensions with Ankara by keeping Erdogan inside the diplomatic framework rather than confronting him publicly.\"President Trump is very, very good at keeping adversaries close, together with allies,\" Diker said. \"That’s why he keeps saying that he likes Erdogan. He wants to keep Erdogan in the party. He wants to keep him close.\"Diker said Trump understands his own leverage in the region and believes he can coalesce Arab and Muslim states when it serves U.S. and Israeli interests, citing coordination during the first phase of the hostage deal.Diker said Netanyahu is now walking a narrow line, trying not to undermine the framework Trump has built while ensuring Israel’s security red lines are maintained.The IDF announced that as part of the ceasefire agreement and in accordance with the directive of the political echelon, IDF troops under the Southern Command have begun marking the Yellow Line in the Gaza Strip to establish tactical clarity on the ground. (IDF)\"Israel will not allow Turkish Armed Forces in Gaza. It’s not going to happen,\" Diker said, adding that Israel may still be forced into limited compromises to preserve Trump’s broader support, particularly on Iran.Beyond Gaza, Israel sees Turkey’s role in Syria as a growing point of friction. Ankara maintains influence across large swaths of northern Syria, while Israel has continued air operations aimed at Iranian targets.Sinan Ciddi, a senior fellow at the Foundation for Defense of Democracies, warned in an analysis that Turkey views Israel-aligned regional cooperation as a direct challenge to its ambitions.TRUMP FACES MIDDLE EAST TEST AS NETANYAHU BALKS AT ERDOGAN’S GAZA TROOP HOPESDestroyed buildings lie in Gaza, as seen from the Israeli side of the border, July 28, 2025. (Reuters)Ciddi cited a trilateral summit between Israel, Greece and Cyprus in Jerusalem as a flashpoint, arguing it signaled resistance to Turkey’s \"Blue Homeland\" doctrine and broader maritime claims in the Eastern Mediterranean.Following the summit, pro-Erdogan media outlets described Israel as a major threat, while Turkey increased military activity that alarmed U.S. allies, including airspace violations near Greece and reported efforts to expand radar coverage in Syria that could hinder Israeli operations against Iran.Diker said Israel’s recognition of Somaliland adds another layer to the rivalry, particularly in the Red Sea region. \"The Turks are working in Somalia. They are also working to control and influence what happens in the Red Sea region,\" Diker said. \"Which is why Somaliland's development is very, very important.\"He argued that the move gives Israel a strategic foothold along a vital maritime corridor.\"Israel then has a strategic base, a forward base in Somaliland on the Red Sea,\" Diker said. \"Very, very important, because it checkmates Turkey.\"Diker said the move was viewed in Ankara as a direct challenge to Turkish ambitions in the Horn of Africa, adding that the Trump administration had \"expressed its understanding\" of Israel’s decision.CLICK HERE TO DOWNLOAD THE FOX NEWS APPA Turkey-backed fighter looks out from a military position in the Syrian area of Jibrin in Aleppo's eastern countryside, towards the Kurdish-controlled area of Tal Rifaat, on July 19, 2022. (Bakr Alkasem / AFP via Getty Images)Despite Erdogan’s harsh rhetoric toward Israel and vocal support for the Palestinian cause, Turkish diplomatic sources say Ankara is acting pragmatically. While Turkey sees financial and political opportunity in Gaza’s reconstruction, those sources say Erdogan is aware there is little domestic appetite for sending Turkish troops into the enclave.That gap between rhetoric and policy, analysts say, is likely to persist. As Diker put it, Trump is trying to keep the diplomatic structure intact while Israel works to contain what it sees as Turkey’s expanding regional footprint. \"Trump does not want to topple the apple cart,\" Diker said. \"He wants to try to keep everyone together so that they can move to stage two of the 20-point plan in Gaza.\"Efrat Lachter is an investigative reporter and war correspondent. Her work has taken her to 40 countries, including Ukraine, Russia, Iraq, Syria, Sudan and Afghanistan. She is a recipient of the 2024 Knight-Wallace Fellowship for Journalism. Lachter can be followed on X @efratlachter.",
            "language": "en",
            "source": "FoxNews",
            "published_at": "2026-01-05",
            "category": "world"
        },
        {
            "url": "https://www.foxnews.com/world/uk-confirms-joint-airstrike-targeting-suspected-isis-weapons-facility-syria",
            "title": "UK confirms joint airstrike targeting suspected ISIS weapons facility in Syria",
            "body": "British warplanes join French to strike a suspected ISIS weapons facility in Syria. (Credit: UK MOD CROWN COPYRIGHT)British and French warplanes struck an underground facility believed to have been used by Islamic State militants to store weapons and explosives, the U.K. Ministry of Defence confirmed Sunday.The strike took place Saturday evening in a mountainous region north of Palmyra, in Syria’s Homs province.In a statement, the Ministry of Defence said Royal Air Force Typhoon FGR4 fighter jets, supported by a Voyager refueling tanker, operated with French aircraft to strike access tunnels leading to the underground site.Paveway IV precision-guided bombs were also used in the operation.HERE’S WHERE TRUMP LAUNCHED AIRSTRIKES AROUND THE WORLD IN 2025: 'PROTECT THE HOMELAND'Royal Air Force Typhoon aircraft preparing for take-off for a Syria strike. (UK Ministry of Defence)An assessment was ongoing, but initial indications suggested that the target was successfully hit, the ministry said.Britain and France are partners in the U.S.-led Global Coalition to Defeat ISIS, which was formed to combat the extremist group after it had previously seized large areas of Iraq and Syria.U.K. Secretary of State for Defence Sir John Healey said the strike showed Britain’s determination to prevent any resurgence of Islamic State and to stand \"shoulder to shoulder with our allies\" against extremist violence in the Middle East.WAR SEC. HEGSETH ISSUES STATEMENT AFTER TWO U.S. SOLDIERS KILLED IN SYRIA ARE IDENTIFIEDNight shot of a Royal Air Force Typhoon. (UK Ministry of Defence)The operation came amid continued U.S. military activity in Syria, where American forces have conducted counterterrorism missions in the country.In December, the Trump administration also ordered large-scale U.S. strikes across central Syria.This was in retaliation for an ambush near Palmyra that killed two U.S. troops and an American civilian interpreter.HERE’S WHERE TRUMP LAUNCHED AIRSTRIKES AROUND THE WORLD IN 2025: 'PROTECT THE HOMELAND'Military forces reportedly conducted strikes in Syria on ISIS targets, amid President Donald Trump's vow of revenge on the terror group for the deaths of two U.S. soldiers in the country last week. (Anna Moneymaker/Getty Images)As previously reported by Fox News Digital, according to U.S. Central Command, ISIS remains an active and persistent threat despite sustained pressure from coalition forces.CENTCOM said recent U.S. operations in the region have also targeted infrastructure and weapons sites across central Syria.CLICK HERE TO DOWNLOAD THE FOX NEWS APP\"We will not relent,\" Adm. Brad Cooper, commander of CENTCOM, said in a statement on Dec. 30.\"We are steadfast in commitment to working with regional partners to root out the ISIS threat posed to U.S. and regional security.\"Fox News Digital has reached out to the U.K. Ministry of Defence for comment.Emma Bussey is a breaking news writer for Fox News Digital. Before joining Fox, she worked at The Telegraph with the U.S. overnight team, across desks including foreign, politics, news, sport and culture.",
            "language": "en",
            "source": "FoxNews",
            "published_at": "2026-01-04",
            "category": "world"
        }
    ]
}

print("Sending request to /cluster_summary...")
print(f"Articles: {len(payload['articles'])}")
num_articles = len(payload['articles'])
if num_articles >= 5:
    print(f"⚠️  With {num_articles} articles, this may take 2-4 minutes (multiple clusters + LLaMA calls)")
else:
    print(f"⚠️  This may take 1-2 minutes ({num_articles} articles)")
print("   Watch server terminal for detailed progress logs...")
print("")

start_time = time.time()

try:
    # Increased timeout for larger batches (6 articles = potentially multiple clusters)
    # Each cluster: ~60-90s, so 3 clusters could take 180-270s
    # With LDA keywords: add ~10-20s per cluster
    # Total: could be 300-400s for 3 clusters
    response = requests.post(url, json=payload, timeout=600)  # 10 minutes
    elapsed = time.time() - start_time
    
    print(f"Response received in {elapsed:.2f} seconds")
    print(f"Status Code: {response.status_code}")
    print("")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Success!")
        print(f"Clusters: {data.get('cluster_count', 0)}")
        
        # Show cluster details
        if 'clusters' in data and data['clusters']:
            for i, cluster in enumerate(data['clusters'][:2]):  # Show first 2 clusters
                print(f"\nCluster {i}:")
                print(f"  Category: {cluster.get('category', 'N/A')}")
                print(f"  Subcategory: {cluster.get('subcategory', 'N/A')}")
                print(f"  Articles: {cluster.get('article_count', 0)}")
                if 'keywords' in cluster:
                    lda_kw = cluster['keywords'].get('lda', [])
                    tfidf_kw = cluster['keywords'].get('tfidf', [])
                    print(f"  LDA Keywords: {len(lda_kw)} - {lda_kw[:2] if lda_kw else 'None'}")
                    print(f"  TF-IDF Keywords: {len(tfidf_kw)} - {tfidf_kw[:3] if tfidf_kw else 'None'}")
        
        print("")
        print("Full Response (first 1000 chars):")
        print(json.dumps(data, indent=2)[:1000])
    else:
        print("❌ Error:")
        print(response.text)
        
except requests.exceptions.Timeout:
    elapsed = time.time() - start_time
    print(f"❌ Request timed out after {elapsed:.0f} seconds (600s limit)")
    print("   This suggests the request is taking longer than expected.")
    print("   Check server logs to see where it's stuck.")
except Exception as e:
    print(f"❌ Error: {e}")
