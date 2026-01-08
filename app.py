import streamlit as st
import json
import os
from datetime import date

from agents.extraction_agent import ExtractionAgent
from agents.topic_matching_agent import TopicMatchingAgent
from agents.trend_agent import TrendAnalyzer


RAW_REVIEWS_DIR = "data/raw_reviews"
EXTRACTED_DIR = "data/extracted_issues"
CANONICAL_DIR = "data/canonical_topics"
OUTPUT_DIR = "output"
TOPIC_REGISTRY_PATH = "memory/topic_registry.json"


# ---------- Utilities ----------

def ensure_dirs():
    for d in [EXTRACTED_DIR, CANONICAL_DIR, OUTPUT_DIR, "memory"]:
        os.makedirs(d, exist_ok=True)


def load_topic_registry():
    with open(TOPIC_REGISTRY_PATH, "r") as f:
        return json.load(f)


def save_topic_registry(registry):
    with open(TOPIC_REGISTRY_PATH, "w") as f:
        json.dump(registry, f, indent=2)


# ---------- Streamlit UI ----------

st.set_page_config(page_title="Pulsegen Review Trends", layout="wide")
st.title("📊 Pulsegen Review Trend Analysis")

st.markdown("""
This app demonstrates an **agentic pipeline** that:
- Extracts issues from app reviews
- Canonicalizes them into stable topics
- Generates rolling trend reports
""")

ensure_dirs()

# ---------- Sidebar Inputs ----------

st.sidebar.header("Configuration")

target_date = st.sidebar.date_input(
    "Target Date (T)",
    value=date(2024, 6, 30)
)

window_days = st.sidebar.slider(
    "Window Days (T - N → T)",
    min_value=7,
    max_value=60,
    value=30
)

st.sidebar.divider()

st.sidebar.subheader("Initial Topic Registry")

registry = load_topic_registry()
registry_text = st.sidebar.text_area(
    "Edit topic_registry.json before running",
    value=json.dumps(registry, indent=2),
    height=400
)

# ---------- Run Pipeline ----------

run_pipeline = st.button("🚀 Run Trend Analysis")

if run_pipeline:
    try:
        # Save edited registry
        updated_registry = json.loads(registry_text)
        save_topic_registry(updated_registry)
        st.success("Topic registry updated")

        # Phase 2 — Extraction
        st.info("Phase 2: Extracting issues...")
        extractor = ExtractionAgent()

        for file_name in sorted(os.listdir(RAW_REVIEWS_DIR)):
            if not file_name.endswith(".json"):
                continue

            date_str = file_name.replace(".json", "")
            input_path = os.path.join(RAW_REVIEWS_DIR, file_name)

            with open(input_path, "r", encoding="utf-8") as f:
                reviews = json.load(f)

            extracted = []
            for r in reviews:
                extracted.extend(extractor.extract(r).get("issues", []))

            with open(os.path.join(EXTRACTED_DIR, f"{date_str}.json"), "w") as f:
                json.dump(extracted, f, indent=2)

        # Phase 3 — Topic Matching
        st.info("Phase 3: Matching topics...")
        matcher = TopicMatchingAgent()

        for file_name in sorted(os.listdir(EXTRACTED_DIR)):
            if not file_name.endswith(".json"):
                continue

            date_str = file_name.replace(".json", "")
            with open(os.path.join(EXTRACTED_DIR, file_name)) as f:
                issues = json.load(f)

            topics = [
                matcher.match_or_create_topic(issue, date_str)
                for issue in issues
            ]

            with open(os.path.join(CANONICAL_DIR, f"{date_str}.json"), "w") as f:
                json.dump(topics, f, indent=2)

        # Phase 4 — Trend Analysis
        st.info("Phase 4: Generating trend report...")
        analyzer = TrendAnalyzer(canonical_dir=CANONICAL_DIR)

        df = analyzer.generate_trend_table(
            target_date=str(target_date),
            window_days=window_days
        )

        # Save output
        csv_path = os.path.join(
            OUTPUT_DIR,
            f"trend_report_{target_date}.csv"
        )
        df.to_csv(csv_path, index=False)

        # ---------- Display Results ----------

        st.success("✅ Trend report generated!")

        st.subheader("📈 Trend Table")
        st.dataframe(df, use_container_width=True)

        st.subheader("🧠 Final Topic Registry")
        st.json(load_topic_registry())

        with open(csv_path, "rb") as f:
            st.download_button(
                "⬇️ Download CSV",
                f,
                file_name=os.path.basename(csv_path),
                mime="text/csv"
            )

    except Exception as e:
        st.error(f"Pipeline failed: {e}")
