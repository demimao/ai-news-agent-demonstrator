import streamlit as st
import requests
import json


# CONFIGURATION
N8N_WEBHOOK_URL = "http://host.docker.internal:5678/webhook-test/cluster-summary"

# HARDCODED DUMMY DATA ensures the demo works even if the backend is empty
CATEGORIES = [
    "Technology",
    "Global Politics",
    "Economy",
    "Sports",
    "Health"
]

DEFAULTS = {
    "Technology": "AI, machine learning",
    "Global Politics": "election, diplomacy",
    "Economy": "inflation, market",
    "Sports": "football, olympics",
    "Health": "vaccine, research"
}

# UI LAYOUT
st.set_page_config(page_title="News Cluster Demo", layout="wide")
st.title("News Clustering Dashboard (Demo)")

# Sidebar for inputs
with st.sidebar:
    st.header("Search Settings")
    selected_category = st.selectbox("Select Category", CATEGORIES)
    
    # Auto-fill keywords based on selection
    default_kws = DEFAULTS.get(selected_category, "")
    keywords_str = st.text_input("Keywords (comma separated)", value=default_kws)
    
    # Hidden fields required by Enise's new JSON logic
    time_window = "last_7_days" 
    style_version = "Neutral"
    
    run_btn = st.button("Generate Summary")


if run_btn:
    st.info(f"Sending request to n8n for '{selected_category}'...")
    
    try:
        payload = {
            "time_window": time_window,
            "category": selected_category,
            "keywords": [k.strip() for k in keywords_str.split(",")],
            "size": 50,
            "style_version": style_version,
            "sentiment_target": "None"
        }
        
        # Send Request (Timeout 120s)
        response = requests.post(N8N_WEBHOOK_URL, json=payload, timeout=120)
        
        if response.status_code == 200:
            data = response.json()
            
            # Display Summary
            summary_text = data.get("summary", data.get("final_summary", str(data)))
            st.success("Analysis Complete!")
            st.markdown("### Cluster Summary")
            st.write(summary_text)
            
            # Display Articles Table (if available)
            if "articles" in data:
                st.write("### Source Articles")
                st.table(data["articles"])
                
        else:
            st.error(f"Error from n8n: {response.status_code}")
            st.write(response.text)

    except requests.exceptions.ConnectionError:
        st.error(f"Could not connect to n8n at {N8N_WEBHOOK_URL}")
        st.warning("NOTE: If you are running this locally, this error is normal because n8n is on the other machine")
    except Exception as e:
        st.error(f"An unexpected error occurred: {e}")
