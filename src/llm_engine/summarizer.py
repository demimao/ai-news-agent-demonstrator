"""
summarizer.py
========
This module implements the LLM-based summarization component using a
pre-trained BART model from Hugging Face. It provides a single function,
`summarize_text()`, which generates summaries for cleaned article text and
supports configurable parameters such as `min_length`, `max_length`, and
`do_sample`. The model is loaded lazily for efficiency. This module serves as
the core summarization logic and integrates with the pipeline and API.
"""

from typing import Union, List, Dict, Any, Optional

from transformers import pipeline

# Global pipeline instance so we only load the model once
_summarization_pipeline = None


def _get_summarization_pipeline(
    model_name: str = "facebook/bart-large-cnn",
    # device: -1=CPU, 0=GPU
    device: int = -1,
):
    """
    Lazily initialize and return the Hugging Face summarization pipeline.

    Parameters
    ----------
    model_name : str
        HF model ID to use for summarization.
    device : int
        -1 for CPU, 0 for first GPU, etc.
    """
    global _summarization_pipeline

    # Only load the pipeline if it has not been created already
    if _summarization_pipeline is None:
        _summarization_pipeline = pipeline(
            task="summarization",
            model=model_name,
            tokenizer=model_name,
            device=device,
        )
    return _summarization_pipeline


def summarize_text(
    text: Union[str, List[str]],
    min_length: int = 30,
    max_length: int = 120,
    do_sample: bool = False,
    model_name: str = "facebook/bart-large-cnn",
    device: int = -1,
    **generate_kwargs: Any,
) -> Union[str, List[str]]:
    """
    Summarize a single cleaned article text or a list of texts.

    Parameters
    ----------
    text : str | List[str]
        Input text(s), assumed to be pre-cleaned by the preprocessing module.
    min_length : int
        Minimum length of the generated summary (in tokens).
    max_length : int
        Maximum length of the generated summary (in tokens).
    do_sample : bool
        If True, use sampling (more diverse summaries).
        If False, use deterministic decoding (greedy/beam).
    model_name : str
        Hugging Face model identifier for summarization.
    device : int
        -1 for CPU, 0 for first GPU, etc.
    **generate_kwargs :
        Additional generation parameters (num_beams, temperature, top_p, etc).

    Returns
    -------
    str | List[str]
        Summary (for single string input) or list of summaries.
    """
    # Handle trivial empty input
    if isinstance(text, str):
        if not text.strip():
            return ""
    else:
        if not text:
            return [] 

    # Load BART summarization model
    pipe = _get_summarization_pipeline(model_name=model_name, device=device)

    params: Dict[str, Any] = {
        "min_length": min_length,
        "max_length": max_length,
        "do_sample": do_sample,
    }
    params.update(generate_kwargs)

    # HF pipeline supports both str and List[str]
    result = pipe(text, **params)

    # Result is always a list of dicts: [{"summary_text": "..."}]
    # Ensure same structure as input (string in → string out; list in → list out)
    if isinstance(text, str):
        return result[0]["summary_text"]
    else:
        return [r["summary_text"] for r in result]
    
# Chunk function
"""
This splits long text into overlapping chunks of at most 'max_words' words.
Overlap helps to keep some context between chunks
"""
def chunk_text(
    text: str,
    max_words: int = 400,
    overlap_words: int = 50 
) -> List[str]:  
    words = text.split()
    n = len(words)
    if n <= max_words:
        return [" ".join(words)]

    chunks = []
    start = 0

    while start < n:
        end = min(start + max_words, n)
        chunk_words = words[start:end]
        chunks.append(" ".join(chunk_words))

        if end == n:
            break

        # move start forward but keep an overlap
        start = end - overlap_words

    return chunks 

# hierarchical summary
"""
Hierarchical summarization for long texts:
1. Chunk the text into ~max_words word chunks.
2. Summarize each chunk individually.
3. If there is more than one chunk, summarize the concatenation
of all partial summaries again to get a final mega-summary.
 """    
def hierarchical_summarize(
    text: str,
    max_words: int = 400,
    overlap_words: int = 50
) -> str:
    
    # Chunk long text
    chunks = chunk_text(text, max_words=max_words, overlap_words=overlap_words)
    print(f"Number of chunks: {len(chunks)}")

    # Summarize each chunk
    partial_summaries = []
    for chunk in chunks:
        partial = summarize_text(chunk)
        partial_summaries.append(partial)

    # If we have only one chunk, we’re done
    if len(partial_summaries) == 1:
        return partial_summaries[0]
    
    # If more, summarize the summaries
    combined = " ".join(partial_summaries)
    final_summary = summarize_text(combined)
    return final_summary
                                 

if __name__ == "__main__":
    # Simple manual test with mock "cleaned" text
    sample_text = (
        "Brands and publishers seeking esports sponsorship opportunities have often struggled to get a clear picture of ROI. "
        "As viewership soars during the COVID-19 pandemic, however, new solutions are emerging to provide better insights and "
        "drive strategy. Since mid-March, traditional live sports have ground to a social-distancing-driven halt. Esports, however,"
        " is helping to fill the void: Thanks to the nature of video gaming competitions, it is easier for esports to pivot to an"
        " entirely virtual presence. Many sports-loving spectators, meanwhile, are eager to be entertained from the comfort of "
        "their living rooms. Those factors have propelled esports to new heights over the past few months. Viewership on Amazon-owned"
        " Twitch, for example, an interactive livestreaming platform with live gaming and esports tournaments, was estimated to "
        "be up 31% in March, while there was a 13% increase in total hours watched on YouTube Gaming's live-streaming services from "
        "the previous quarter. And eNASCAR's iRacing Pro Invitational Series event on March 29 drew 1.3 million viewers, beating the "
        "record for esports TV viewership set by the previous week's race. Even before the pandemic, esports enjoyed a fast-growing "
        "viewership as well as a coveted youthful audience that has become increasingly difficult to reach via more traditional media."
        " Indeed, the global esports audience was already poised to reach nearly half a billion this year, with industry revenues "
        "projected to achieve $1.5 billion in 2020, doubling from there by 2022. By some measures, esports audience sizes have become"
        " comparable to traditional sports audiencesthe largest esports league, League of Legends, boasts higher viewership than MLB, "
        "the NBA, or the NHL. Esports has yet to fully monetize this expanded viewership. Without the lucrative deals for broadcast "
        "media rights enjoyed by traditional sports, the bulk of esports revenues today are generated by brand sponsorships of leagues,"
        " events, teams, and players. Those revenues are climbing fast, however, as more mainstream brands move into the space. A Nascent"
        " Advertising Ecosystem Brands entering the esports advertising ecosystem may face an unfamiliar landscapeone in which they can't"
        " rely on traditional strategies, models, and metrics. One of the more significant challenges is getting a clear picture of the "
        "ROI for esports sponsorship and advertising. The esports ecosystem is still immature, and available metrics will be new to "
        "traditional brand marketers. Metrics can also be inconsistent and difficult for brands to interpret and trust when compared "
        "with those long used for traditional media. Apples-to-apples comparisons to traditional sports and media metrics do not exist."
        " Fortunately, AI-based data and analytics solutions are emerging to provide brands and publishers with a better way to"
        " demonstrate and quantify the value and ROI of esports sponsorship and advertising investments. Deloitte recently commissioned "
        "and analyzed data collected by Hive, an AI company specializing in computer vision and logo detection technology, to compare "
        "brand sponsor presence and prominence across different esports events. Representative game streams from some of the most popular"
        " esports, including League of Legends, Call of Duty, and Overwatch, were analyzed. The same analysis was then performed on a "
        "traditional NBA game broadcast, as well as on its popular esport pro basketball equivalent, for comparison. The study measured"
        " the gameplay content of each event for two main factors: The total time a brand was visible on-screen and the prominence of the"
        " brand's placements, in terms of size and location on screen. 'Brands entering the esports advertising ecosystem may face an "
        "unfamiliar landscapeone in which they can't rely on traditional strategies, models, and metrics.' 'Brands entering the esports"
        " advertising ecosystem may face an unfamiliar landscapeone in which they can't rely on traditional strategies, models, and "
        "metrics.' Some esports, the research showed, have more advanced sponsorship strategies with many visible in-game placements,"
        " while others are more limited. Also, while some teams have multiple tier-one sponsors, there is high variability in terms of "
        "the frequency and quality of these placements. Both individually and as a group, esports events displayed less than half the "
        "number of brand sponsors than the traditional NBA game, according to the research. Further, only two or three sponsors "
        "dominated the brand opportunities. This is indicative of esports' early maturity in attracting the breadth of sponsorship "
        "interest enjoyed by traditional sports. However, it also indicates the strong potential upside for esports, both as more "
        "brands increase their investment in the space and also as publishers expand their in-game opportunities for brand placements."
        " Brands moving into the ecosystem earlier can take advantage of available real estate before these opportunities become more"
        " competitive and expensive. Branding Opportunities Notably, overall brand exposuremeasured in on-screen duration and placement"
        " prominencein the esports events was similarly muted in comparison with the traditional NBA game, with one exception. The esport"
        " basketball event had more than three times the overall brand exposure of the other esports events analyzed, and nearly twice "
        "that of even the traditional NBA game. It is unsurprising that esports based on traditional sports are more mature in terms of"
        " sponsorship and advertising opportunities, as traditional sports have laid the groundwork for viewer expectations. Traditional"
        " sports fans expect to see logos on jerseys and brand messaging on virtual signage around the playing field and venue, for "
        "example. By contrast, esports not based on traditional sports have evolved from a gaming ecosystem where players have typically"
        " paid for content and are less accustomed to brand advertising within that content. However, as game players generate audiences"
        " in growing numbers, those audiences can expect to be increasingly supported by brand sponsorship and advertising levels more "
        "typical of traditional sports. Publishers of games unrelated to traditional sports will increasingly expand and diversify "
        "in-game opportunities for brands to reach these attractive audiences. Especially for businesses that get the formula and balance"
        " right and demonstrate ROI to brands through effective results metrics, the research shows there is ample upside. ***** Esports"
        " publishers will continue to be creative about increasing their opportunities for brand exposure during their events, especially"
        " as they begin to objectively quantify the value of those opportunities. Brands investing in esports sponsorship and advertising"
        " should choose their partners carefully and look to publishers to help them quantify the ROI associated with different offerings."
        " This involves not only measuring viewership but also evaluating the specific brand exposuretime on screen and prominence "
        "scoresoffered by each opportunity. by Stephen Bradley, managing director; Adam Deutsch, managing director; and Graham Pearson,"
        " senior consultant, Deloitte Consulting LLP May 5, 2020, 3:00 pm Follow us on Twitter @DeloitteUS An error has occurred, "
        "please try again later. Thank you This article has been sent to Deloitte Insights for CMOs brings together industry leaders,"
        " visionaries and innovators all in one place to provide their latest insights. Through research, growth perspectives, case "
        "studies and more, Deloitte Insights keeps CMOs informed on the topics that matter most. Learn more For relevant content at your"
        " fingertips, download the Dow Jones and Deloitte Insights app. Subscribe NowSign In WSJ Membership Customer Service Tools & "
        "Features Ads More "
    )

    print((hierarchical_summarize(sample_text)))

    # sample_text = (
    #     "The government of Lesotho has announced a new initiative to improve digital infrastructure "
    #     "across rural areas. The multi-year project aims to provide reliable internet access to "
    #     "underserved communities, supporting education, healthcare and local businesses. Officials "
    #     "expect that better connectivity will boost economic development and access to online services."
    # )



    


    # print("=== ORIGINAL TEXT ===")
    # print(sample_text)

    # summary = summarize_text(
    #     sample_text,
    #     min_length=20,
    #     max_length=60,
    #     do_sample=False,
    # )

    # print("\n=== GENERATED SUMMARY ===")
    # print(summary)