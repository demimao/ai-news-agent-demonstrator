import streamlit as st
import requests
import json
import sys
import os
from requests.auth import HTTPBasicAuth


# CONFIGURATION
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook/cluster-summary")

# OpenSearch configuration
OPENSEARCH_URLS = [
    "https://opensearch:9200",
    "https://host.docker.internal:9200",
    "https://localhost:9200"
]
OPENSEARCH_USER = os.getenv("OPENSEARCH_USER", "admin")
OPENSEARCH_PASS = os.getenv("OPENSEARCH_PASS", "admin")

# Fallback categories if OpenSearch is unavailable
FALLBACK_CATEGORIES = [
    "Technology",
    "Global Politics",
    "Economy",
    "Sports",
    "Health"
]

# DICTIONARY FOR UI TRANSLATIONS
TRANSLATIONS = {
    "EN": {
        "title": "News Clustering Dashboard",
        "loading_cats": "Loading categories...",
        "header_settings": "Search Settings",
        "lbl_language": "Language / Sprache",
        "lbl_category": "Select Category",
        "lbl_subcategory": "Select Subcategory (Optional)",
        "lbl_keywords": "Keywords",  # removed "comma separated, optional"
        "lbl_timewindow": "Time Window",
        "btn_generate": "Generate Summary",
        "header_browse": "Browse Clusters",
        "info_clusters_found": "Found {} clusters in this category",
        "lbl_mega_summary": "📰 Overall Summary (Mega Summary)",
        "lbl_topic_summary": "Topic Summary:",
        "lbl_articles": "Articles in this cluster:",
        "warn_no_clusters": "No clusters found for this category. Try a different category or generate a new summary.",
        "msg_processing": "Processing... This may take up to 15 minutes",
        "msg_success": "Analysis Complete!",
        "metric_batches": "Batches Processed",
        "metric_clusters": "Source Clusters",
        "metric_category": "Category",
        "header_summary": "### Cluster Summary",
        "expander_source": "View Source Articles",
        # neue Labels EN
        "lbl_writing_style": "Writing Style",
        "lbl_output_format": "Output Format",
        "lbl_editorial_tone": "Editorial Tone",
        # Button für die drei Dropdowns
        "btn_apply": "Run",
        "msg_apply_sent": "Preferences sent",
        "err_apply": "Error sending preferences",
        "err_timeout": "Request timed out after 15 minutes",
        "err_connect": "Could not connect to n8n",
        "err_unexpected": "An unexpected error occurred: {}"
    },
    "DE": {
        "title": "Nachrichten-Cluster Dashboard",
        "loading_cats": "Lade Kategorien...",
        "header_settings": "Such-Einstellungen",
        "lbl_language": "Sprache / Language",
        "lbl_category": "Kategorie wählen",
        "lbl_subcategory": "Unterkategorie wählen (Optional)",
        "lbl_keywords": "Schlüsselwörter",  # entfernt: "kommagetrennt, optional"
        "lbl_timewindow": "Zeitfenster",
        "btn_generate": "Zusammenfassung erstellen",
        "header_browse": "Cluster durchsuchen",
        "info_clusters_found": "{} Cluster in dieser Kategorie gefunden",
        "lbl_mega_summary": "📰 Gesamtzusammenfassung (Mega Summary)",
        "lbl_topic_summary": "Themen-Zusammenfassung:",
        "lbl_articles": "Artikel in diesem Cluster:",
        "warn_no_clusters": "Keine Cluster für diese Kategorie gefunden. Versuchen Sie eine andere Kategorie.",
        "msg_processing": "Verarbeite... Dies kann bis zu 15 Minuten dauern",
        "msg_success": "Analyse abgeschlossen!",
        "metric_batches": "Verarbeitete Batches",
        "metric_clusters": "Quell-Cluster",
        "metric_category": "Kategorie",
        "header_summary": "### Cluster Zusammenfassung",
        "expander_source": "Quell-Artikel anzeigen",
        # neue Labels DE
        "lbl_writing_style": "Schreibstil",
        "lbl_output_format": "Ausgabeformat",
        "lbl_editorial_tone": "Editorialer Ton",
        # Button für die drei Dropdowns
        "btn_apply": "Anwenden",
        "msg_apply_sent": "Einstellungen gesendet",
        "err_apply": "Fehler beim Senden der Einstellungen",
        "err_timeout": "Zeitüberschreitung der Anfrage nach 15 Minuten",
        "err_connect": "Verbindung zu n8n fehlgeschlagen",
        "err_unexpected": "Ein unerwarteter Fehler ist aufgetreten: {}"
    }
}

# Neue Kategorie-Übersetzungen (erweiterbar)
CATEGORY_TRANSLATIONS = {
    "Technology": {"EN": "Technology", "DE": "Technologie"},
    "Global Politics": {"EN": "Global Politics", "DE": "Globale Politik"},
    "Economy": {"EN": "Economy", "DE": "Wirtschaft"},
    "Sports": {"EN": "Sports", "DE": "Sport"},
    "Health": {"EN": "Health", "DE": "Gesundheit"},
    # Fallback / Steuerwert für Subkategorie-Auswahl
    "All": {"EN": "All", "DE": "Alle"}
}

# Neue Zeitfenster-Übersetzungen
TIMEWINDOW_TRANSLATIONS = {
    "last_6_hours":  {"EN": "Last 6 hours",  "DE": "Letzte 6 Stunden"},
    "last_12_hours": {"EN": "Last 12 hours", "DE": "Letzte 12 Stunden"},
    "last_24_hours": {"EN": "Last 24 hours", "DE": "Letzte 24 Stunden"},
    "last_3_days":   {"EN": "Last 3 days",   "DE": "Letzte 3 Tage"},
    "last_7_days":   {"EN": "Last 7 days",   "DE": "Letzte 7 Tage"},
}

# Neue Übersetzungen für Dropdown-Optionen (EN/DE)
WRITING_STYLE_TRANSLATIONS = {
    "Default":     {"EN": "Default",     "DE": "Standard"},
    "Journalistic": {"EN": "Journalistic", "DE": "Journalistisch"},
    "Academic":    {"EN": "Academic",    "DE": "Akademisch"},
    "Executive":   {"EN": "Executive",   "DE": "Für Führungskräfte"},
    "LinkedIn":    {"EN": "LinkedIn",    "DE": "LinkedIn"}
}

OUTPUT_FORMAT_TRANSLATIONS = {
    "Default":       {"EN": "Default",    "DE": "Standard"},
    "Paragraph":    {"EN": "Paragraph",    "DE": "Fließtext"},
    "Bullet Point": {"EN": "Bullet Point", "DE": "Stichpunkte"},
    "TL;DR":        {"EN": "TL;DR",        "DE": "Kurzfassung"},
    "Sections":     {"EN": "Sections",     "DE": "Abschnitte"}
}

EDITORIAL_TONE_TRANSLATIONS = {
    "Default":       {"EN": "Default",       "DE": "Standard"},
    "Neutral":       {"EN": "Neutral",       "DE": "Neutral"},
    "Institutional": {"EN": "Institutional", "DE": "Institutionell"}
}

def translate_category(cat, lang):
    """Return a display label for category 'cat' according to lang ('EN' or 'DE')."""
    if cat is None:
        return cat
    # direct mapping
    mapped = CATEGORY_TRANSLATIONS.get(cat)
    if mapped:
        return mapped.get(lang, cat)
    # fallback: return original (unknown categories remain as-is)
    return cat

def translate_timewindow(key, lang):
    """Return a human-friendly label for a timewindow key according to lang."""
    if not key:
        return key
    mapped = TIMEWINDOW_TRANSLATIONS.get(key)
    if mapped:
        return mapped.get(lang, key.replace("_", " ").title())
    # fallback: replace underscores and title-case
    return key.replace("_", " ").title()

def translate_option(mapping, key, lang):
    """Return a display label for option key according to lang ('EN' or 'DE')."""
    if key is None:
        return key
    mapped = mapping.get(key)
    if mapped:
        return mapped.get(lang, key)
    return key

@st.cache_data(ttl=300)  # Cache for 5 minutes
def fetch_categories_from_opensearch():
    """Fetch unique categories from news_cluster_summaries index"""

    errors = []
    
    for base_url in OPENSEARCH_URLS:
        try:
            query = {
                "size": 0,
                "aggs": {
                    "unique_categories": {
                        "terms": {
                            "field": "category.keyword",
                            "size": 100
                        }
                    }
                }
            }
            
            url = f"{base_url}/news_cluster_summaries/_search"
            print(f"[DEBUG] Trying URL: {url}", file=sys.stderr)
            
            response = requests.post(
                url,
                json=query,
                auth=HTTPBasicAuth(OPENSEARCH_USER, OPENSEARCH_PASS),
                verify=False,
                timeout=5
            )
            
            print(f"[DEBUG] Response status: {response.status_code}", file=sys.stderr)
            
            if response.status_code == 200:
                data = response.json()
                buckets = data.get("aggregations", {}).get("unique_categories", {}).get("buckets", [])
                categories = [bucket["key"] for bucket in buckets if bucket["key"]]
                
                if categories:
                    print(f"[DEBUG] Successfully loaded {len(categories)} categories from {base_url}", file=sys.stderr)
                    return sorted(categories), base_url, None
                    
        except Exception as e:
            print(f"[ERROR] {base_url}: {str(e)}", file=sys.stderr)
            continue
    
    print("[WARNING] All OpenSearch URLs failed, using fallback categories", file=sys.stderr)
    return FALLBACK_CATEGORIES, None, errors


@st.cache_data(ttl=300)
def fetch_subcategories_from_opensearch(category, opensearch_url):
    """Fetch subcategories for a given category"""

    if not opensearch_url:
        return []
    
    try:
        query = {
            "size": 0,
            "query": {
                "bool": {
                    "must": [{"term": {"category.keyword": category}}]
                }
            },
            "aggs": {
                "unique_subcategories": {
                    "terms": {
                        "field": "subcategory.keyword",
                        "size": 100
                    }
                }
            }
        }
        
        url = f"{opensearch_url}/news_cluster_summaries/_search"
        response = requests.post(
            url,
            json=query,
            auth=HTTPBasicAuth(OPENSEARCH_USER, OPENSEARCH_PASS),
            verify=False,
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            buckets = data.get("aggregations", {}).get("unique_subcategories", {}).get("buckets", [])
            subcategories = [bucket["key"] for bucket in buckets if bucket["key"] and bucket["key"].strip()]
            return sorted(subcategories)
            
    except Exception as e:
        print(f"[ERROR] Subcategory fetch error: {str(e)}", file=sys.stderr)
    
    return []


@st.cache_data(ttl=300)
def fetch_clusters_from_opensearch(category, subcategory, opensearch_url):
    """Fetch clusters for a given category (and optionally subcategory)"""

    if not opensearch_url:
        return [], None
    
    try:
        # Build query
        must_conditions = [{"term": {"category.keyword": category}}]
        
        if subcategory:
            must_conditions.append({"term": {"subcategory.keyword": subcategory}})
        
        query = {
            "size": 100,
            "query": {
                "bool": {
                    "must": must_conditions
                }
            },
            "sort": [
                {"processed_at": {"order": "desc"}}
            ]
        }
        
        url = f"{opensearch_url}/news_cluster_summaries/_search"
        response = requests.post(
            url,
            json=query,
            auth=HTTPBasicAuth(OPENSEARCH_USER, OPENSEARCH_PASS),
            verify=False,
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            hits = data.get("hits", {}).get("hits", [])
            clusters = []
            mega_summary = None
            
            for hit in hits:
                source = hit["_source"]
                
                # Get mega_summary from first cluster (they all have the same one)
                if mega_summary is None:
                    mega_summary = source.get("mega_summary", "")
                
                clusters.append({
                    "cluster_id": source.get("cluster_id"),
                    "id": source.get("id"),
                    "request_id": source.get("request_id"),
                    "topic_summary": source.get("topic_summary", ""),
                    "topic_label": source.get("topic_label", ""),
                    "articles": source.get("articles", []),
                    "article_count": source.get("article_count", 0),
                    "processed_at": source.get("processed_at", "")
                })
            
            return clusters, mega_summary
            
    except Exception as e:
        print(f"[ERROR] Cluster fetch error: {str(e)}", file=sys.stderr)
    
    return [], None


# UI LAYOUT
st.set_page_config(page_title="News Cluster Dashboard", layout="wide")

# -- LANGUAGE SELECTION --
# This needs to be defined early so we can pick the right text
if "language" not in st.session_state:
    st.session_state.language = "EN"

# Ensure a separate radio state exists to avoid race conditions
if "lang_radio" not in st.session_state:
    st.session_state.lang_radio = "English" if st.session_state.language == "EN" else "Deutsch"

# Sidebar for inputs
with st.sidebar:
    # Language Toggle at the top
    st.header("Language / Sprache")

    # on_change callback to reliably update language in session_state on single click
    def _on_lang_change():
        sel = st.session_state.get("lang_radio", "English")
        st.session_state.language = "EN" if sel == "English" else "DE"
        # Streamlit will re-run after widget change automatically

    lang_choice = st.radio(
        "Select Language",
        options=["English", "Deutsch"],
        index=0 if st.session_state.lang_radio == "English" else 1,
        key="lang_radio",
        on_change=_on_lang_change,
        horizontal=True,
        label_visibility="collapsed"
    )


    # Get current text pack
    T = TRANSLATIONS[st.session_state.language]

    st.markdown("---")
    st.header(T["header_settings"])

    # Fetch categories from OpenSearch
    with st.spinner(T["loading_cats"]):
        categories, opensearch_url, errors = fetch_categories_from_opensearch()

    if opensearch_url:
        print(f"[INFO] Successfully connected to OpenSearch at {opensearch_url}", file=sys.stderr)
    else:
        print("[WARNING] Using fallback categories", file=sys.stderr)

    # Category selection
    # Show translated labels, but keep internal values unchanged via format_func
    selected_category = st.selectbox(
        T["lbl_category"],
        options=categories,
        format_func=lambda x: translate_category(x, st.session_state.language)
    )

    # Subcategory selection (dynamic based on category)
    subcategories = fetch_subcategories_from_opensearch(selected_category, opensearch_url) if opensearch_url else []
    selected_subcategory = None
    if subcategories:
        # Translate the "All" label as needed; leave other subcategories as-is
        selected_subcategory = st.selectbox(
            T["lbl_subcategory"],
            options=["All"] + subcategories,
            format_func=lambda x: translate_category(x, st.session_state.language) if x == "All" else x
        )
        if selected_subcategory == "All":
            selected_subcategory = None

    # Keywords input
    keywords_str = st.text_input(T["lbl_keywords"], value="")

    # Time window - Updated options (use internal keys, show translated labels)
    time_window_options = ["last_6_hours", "last_12_hours", "last_24_hours", "last_3_days", "last_7_days"]
    time_window = st.selectbox(
        T["lbl_timewindow"],
        options=time_window_options,
        index=2,  # Default to last_24_hours
        format_func=lambda k: translate_timewindow(k, st.session_state.language)
    )

    # Fixed advanced options - Updated max articles to 15
    style_version = "Neutral"
    sentiment_target = "None"
    size = 15  # Changed from 50 to 15

    st.caption(f"Using defaults: Style={style_version}, Sentiment={sentiment_target}, Max Articles={size}")

    run_btn = st.button(T["btn_generate"], type="primary")

# -- MAIN PAGE --
T = TRANSLATIONS[st.session_state.language]  # Ensure main page uses correct lang
st.title(T["title"])

# --- Neue rechte Spalte für zusätzliche Dropdowns ---
# Erstelle zwei Spalten: Hauptbereich und rechte kleine Spalte für Controls
main_col, right_col = st.columns([3, 1])

with right_col:
    # Optionen verwenden als interne Werte; format_func zeigt sprachabhängige Labels
    writing_style_options = ["Default"] + [k for k in WRITING_STYLE_TRANSLATIONS.keys() if k != "Default"]
    writing_style = st.selectbox(
        T["lbl_writing_style"],
        options=writing_style_options,
        index=0,
        key="writing_style_select",
        format_func=lambda k: translate_option(WRITING_STYLE_TRANSLATIONS, k, st.session_state.language)
    )

    output_format_options = ["Default"] + [k for k in OUTPUT_FORMAT_TRANSLATIONS.keys() if k != "Default"]
    output_format = st.selectbox(
        T["lbl_output_format"],
        options=output_format_options,
        index=0,
        key="output_format_select",
        format_func=lambda k: translate_option(OUTPUT_FORMAT_TRANSLATIONS, k, st.session_state.language)
    )

    editorial_tone_options = ["Default"] + [k for k in EDITORIAL_TONE_TRANSLATIONS.keys() if k != "Default"]
    editorial_tone = st.selectbox(
        T["lbl_editorial_tone"],
        options=editorial_tone_options,
        index=0,
        key="editorial_tone_select",
        format_func=lambda k: translate_option(EDITORIAL_TONE_TRANSLATIONS, k, st.session_state.language)
    )

    # Neuer Button unter den Dropdowns: Label abhängig von Sprache
    apply_clicked = st.button(T["btn_apply"], key="apply_prefs")
    if apply_clicked:
        # kleines Payload mit den ausgewählten Werten (inkl. Kategorie/Subkategorie, Zeitfenster, Keywords und Sprache)
        lang_code = "en" if st.session_state.language == "EN" else "de"

        # Wenn "Default" gewählt wurde, sende None um "keine Veränderung" zu signalisieren
        writing_style_payload = None if writing_style == "Default" else writing_style
        output_format_payload = None if output_format == "Default" else output_format
        editorial_tone_payload = None if editorial_tone == "Default" else editorial_tone

        payload = {
            "action": "apply_preferences",
            "language": lang_code,
            "category": selected_category,
            "subcategory": selected_subcategory,
            "time_window": time_window,
            "keywords": [k.strip() for k in keywords_str.split(",") if k.strip()],
            "size": size,
            "style_version": style_version,
            "sentiment_target": sentiment_target,
            # interne Keys werden so an n8n gesendet
            "writing_style": writing_style_payload,
            "output_format": output_format_payload,
            "editorial_tone": editorial_tone_payload
        }

        print(f"[DEBUG] Apply payload: {json.dumps(payload)}", file=sys.stderr)
        try:
            with st.spinner(T["msg_processing"]):
                # Kurzer Timeout für Preference-Requests; bei Bedarf anpassen
                resp = requests.post(N8N_WEBHOOK_URL, json=payload, timeout=10)

            print(f"[DEBUG] Apply response status: {getattr(resp, 'status_code', 'no-response')}", file=sys.stderr)

            if getattr(resp, "status_code", None) == 200:
                # Bei erfolgreichem Senden Rückmeldung an Nutzer
                st.success(T["msg_apply_sent"])
            else:
                st.error(f"{T['err_apply']}: {getattr(resp, 'status_code', 'no-status')}")
                try:
                    st.code(resp.text)
                except Exception:
                    pass
        except requests.exceptions.Timeout:
            print(f"[ERROR] Apply request timed out", file=sys.stderr)
            st.error(T["err_timeout"])
        except requests.exceptions.ConnectionError as e:
            print(f"[ERROR] Apply connection error: {str(e)}", file=sys.stderr)
            st.error(T["err_connect"])
        except Exception as e:
            print(f"[ERROR] Apply unexpected error: {str(e)}", file=sys.stderr)
            st.error(T["err_unexpected"].format(e))

# NEW: Browse clusters view (when subcategory is not available or empty)
if opensearch_url and not run_btn:
    st.markdown("---")
    # Anzeige der Kategorie übersetzen, intern bleibt selected_category unverändert
    display_cat = translate_category(selected_category, st.session_state.language)
    st.subheader(f"{T['header_browse']}: {display_cat}")

    # Fetch clusters for the selected category
    with st.spinner(T["loading_cats"]): # Reusing loading text or could add new key
        clusters, mega_summary = fetch_clusters_from_opensearch(selected_category, selected_subcategory, opensearch_url)

    if clusters:
        st.info(T["info_clusters_found"].format(len(clusters)))
        
        # Display mega summary if available
        if mega_summary:
            with st.expander(T["lbl_mega_summary"], expanded=True):
                st.markdown("**Global overview of all clusters in this category:**")
                st.markdown(mega_summary)
                st.caption(f"Based on {len(clusters)} clusters")
        
        st.markdown("---")
        
        # Group clusters by request_id to show related clusters together
        clusters_by_request = {}
        for cluster in clusters:
            request_id = cluster.get("request_id", "unknown")
            if request_id not in clusters_by_request:
                clusters_by_request[request_id] = []
            clusters_by_request[request_id].append(cluster)
        
        # Display clusters grouped by request
        for request_id, request_clusters in clusters_by_request.items():
            if len(clusters_by_request) > 1:
                st.caption(f"{len(request_clusters)} clusters in this request")
            
            for cluster in request_clusters:
                cluster_id = cluster.get("cluster_id", "N/A")
                topic_label = cluster.get("topic_label", "")
                topic_summary = cluster.get("topic_summary", "")
                article_count = cluster.get("article_count", 0)
                processed_at = cluster.get("processed_at", "")[:19]  # Trim to datetime
                
                # Cluster header
                header_text = f"**Cluster {cluster_id}**"
                if topic_label:
                    header_text += f" - {topic_label}"
                header_text += f" ({article_count} articles)"
                
                with st.expander(header_text):
                    # Show topic summary
                    if topic_summary:
                        st.markdown(f"**{T['lbl_topic_summary']}**")
                        st.markdown(topic_summary)
                        st.markdown("---")
                    
                    # Show metadata
                    st.caption(f"Processed: {processed_at}")
                    
                    # Show articles
                    articles = cluster.get("articles", [])
                    if articles:
                        st.markdown(f"**{T['lbl_articles']}**")
                        for i, article in enumerate(articles, 1):
                            article_id = article.get("id", "N/A")
                            title = article.get("title", "No title")
                            url = article.get("url", "")
                            
                            st.markdown(f"{i}. **{title}**")
                            st.caption(f"ID: {article_id}")
                            
                            if url and url.startswith("http"):
                                st.caption(f"[Link]({url})")
                            
                            st.markdown("")
                    else:
                        # corrected: ensure valid Python call with parentheses
                        st.caption("No articles found in this cluster")
            
            if len(clusters_by_request) > 1:
                st.markdown("---")
    else:
        st.warning(T["warn_no_clusters"])


if run_btn:
    # Für UI-Meldungen die übersetzte Anzeige verwenden
    display_cat = translate_category(selected_category, st.session_state.language)
    print(f"[INFO] User requested summary for category: '{selected_category}'", file=sys.stderr)
    st.info(f"Generating summary for category: '{display_cat}'...")

    try:
        # Determine language code for backend
        lang_code = "en" if st.session_state.language == "EN" else "de"

        payload = {
            "time_window": time_window,
            "category": selected_category,
            "subcategory": selected_subcategory,
            "keywords": [k.strip() for k in keywords_str.split(",") if k.strip()],
            "size": size,
            "style_version": style_version,
            "sentiment_target": sentiment_target,
            "use_cluster_filter": True,
            "language": lang_code,  # NEW: Sending language to backend
            # Zusätzliche Dropdown-Werte an Backend senden (None bedeutet "Default / no transform")
            "writing_style": None if writing_style == "Default" else writing_style,
            "output_format": None if output_format == "Default" else output_format,
            "editorial_tone": None if editorial_tone == "Default" else editorial_tone
        }

        print(f"[DEBUG] Request payload: {json.dumps(payload, indent=2)}", file=sys.stderr)

        # Send Request
        print(f"[INFO] Sending request to n8n", file=sys.stderr)
        with st.spinner(T["msg_processing"]):
            response = requests.post(N8N_WEBHOOK_URL, json=payload, timeout=900)

        print(f"[DEBUG] n8n response status: {response.status_code}", file=sys.stderr)
        
        if response.status_code == 200:
            data = response.json()
            print(f"[INFO] Received successful response from n8n", file=sys.stderr)
            
            # Check if no results found
            if data.get("batches_processed", 0) == 0 or data.get("source_clusters", 0) == 0:
                print(f"[WARNING] No results found: {data.get('message', 'N/A')}", file=sys.stderr)
                st.warning(f"{data.get('message', 'No articles found matching your filters')}")
                st.info("Try adjusting your filters or selecting a different category.")
            else:
                # Display Summary
                summary_text = data.get("final_summary", data.get("summary", ""))
                print(f"[INFO] Summary generated successfully. Length: {len(summary_text)} chars", file=sys.stderr)
                st.success(T["msg_success"])
                
                # Show metadata
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric(T["metric_batches"], data.get("batches_processed", 0))
                with col2:
                    st.metric(T["metric_clusters"], data.get("source_clusters", 0))
                with col3:
                    # Kategorie-Metrik als übersetzte Anzeige
                    st.metric(T["metric_category"], translate_category(selected_category, st.session_state.language))

                # Display summary
                st.markdown(T["header_summary"])
                st.markdown(summary_text)
                
                # Article titles button
                all_clusters = data.get("all_clusters", [])
                if all_clusters:
                    with st.expander(T["expander_source"]):
                        for i, cluster in enumerate(all_clusters, 1):
                            st.markdown(f"**Cluster {i}** ({cluster.get('category', 'N/A')})")
                            
                            articles = cluster.get("articles", [])
                            if articles:
                                for j, article in enumerate(articles, 1):
                                    title = article.get("title", "No title")
                                    source = article.get("source", "Unknown")
                                    published = article.get("published_at", "Unknown")
                                    body = article.get("body", "")
                                    
                                    # Show article header
                                    st.markdown(f"**{j}. {title}**")
                                    st.caption(f"Source: {source} | Published: {published[:10]}")
                                    
                                    # Show more button for article body
                                    if body:
                                        with st.expander(f"Read article {j}"):
                                            st.write(body[:500] + "..." if len(body) > 500 else body)
                                    
                                    st.markdown("---")
                            else:
                                # corrected: ensure valid Python call with parentheses
                                st.caption("No articles in this cluster")

                            st.markdown("")
                
                # Display individual batch summaries
                if data.get("individual_summaries"):
                    with st.expander("Individual Batch Summaries"):
                        for i, summary in enumerate(data["individual_summaries"], 1):
                            st.markdown(f"**Batch {i}**")
                            st.write(summary.get("summary", ""))
                            st.markdown("---")
                
        else:
            print(f"[ERROR] n8n returned error status: {response.status_code}", file=sys.stderr)
            st.error(f"Error from n8n: {response.status_code}")
            st.code(response.text)

    except requests.exceptions.Timeout:
        print("[ERROR] Request to n8n timed out after 15 minutes", file=sys.stderr)
        st.error(T["err_timeout"])
        st.info("The summarization process is taking longer than expected. Try reducing the number of articles or time window.")
    except requests.exceptions.ConnectionError as e:
        print(f"[ERROR] Connection error to n8n: {str(e)}", file=sys.stderr)
        st.error(T["err_connect"])
        st.warning("Make sure n8n is running and the webhook URL is correct")
    except Exception as e:
        print(f"[ERROR] Unexpected error: {type(e).__name__} - {str(e)}", file=sys.stderr)
        st.error(T["err_unexpected"].format(e))