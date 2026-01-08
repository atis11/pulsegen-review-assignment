import os
import json
from datetime import datetime, timedelta

from agents.extraction_agent import ExtractionAgent
from agents.topic_matching_agent import TopicMatchingAgent
from agents.trend_agent import TrendAnalyzer


RAW_REVIEWS_DIR = "data/raw_reviews"
EXTRACTED_DIR = "data/extracted_issues"
CANONICAL_DIR = "data/canonical_topics"
OUTPUT_DIR = "output"


def ensure_dirs():
    for d in [EXTRACTED_DIR, CANONICAL_DIR, OUTPUT_DIR]:
        os.makedirs(d, exist_ok=True)


def get_date_window(target_date, days):
    target = datetime.strptime(target_date, "%Y-%m-%d").date()
    return {
        (target - timedelta(days=i)).isoformat()
        for i in range(days)
    }


def run_extraction(target_date, days):
    print("\n[Phase 2] Issue Extraction")
    extractor = ExtractionAgent()

    valid_dates = get_date_window(target_date, days)

    for file_name in sorted(os.listdir(RAW_REVIEWS_DIR)):
        if not file_name.endswith(".json"):
            continue

        date_str = file_name.replace(".json", "")
        if date_str not in valid_dates:
            continue

        input_path = os.path.join(RAW_REVIEWS_DIR, file_name)

        with open(input_path, "r", encoding="utf-8") as f:
            reviews = json.load(f)

        extracted_issues = []

        for review in reviews:
            result = extractor.extract(review)
            extracted_issues.extend(result.get("issues", []))

        out_path = os.path.join(EXTRACTED_DIR, f"{date_str}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(extracted_issues, f, indent=2)

        print(f"  {date_str}: extracted {len(extracted_issues)} issues")


def run_topic_matching(target_date, days):
    print("\n[Phase 3] Topic Matching & Evolution")
    matcher = TopicMatchingAgent()

    valid_dates = get_date_window(target_date, days)

    for file_name in sorted(os.listdir(EXTRACTED_DIR)):
        if not file_name.endswith(".json"):
            continue

        date_str = file_name.replace(".json", "")
        if date_str not in valid_dates:
            continue

        input_path = os.path.join(EXTRACTED_DIR, file_name)

        with open(input_path, "r", encoding="utf-8") as f:
            issues = json.load(f)

        canonical_topics = []

        for issue in issues:
            topic = matcher.match_or_create_topic(issue, date_str)
            canonical_topics.append(topic)

        out_path = os.path.join(CANONICAL_DIR, f"{date_str}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(canonical_topics, f, indent=2)

        print(f"  {date_str}: mapped {len(canonical_topics)} issues to topics")


def run_trend_analysis(target_date, days):
    print("\n[Phase 4] Trend Analysis")
    analyzer = TrendAnalyzer(canonical_dir=CANONICAL_DIR)

    df = analyzer.generate_trend_table(
        target_date=target_date,
        window_days=days
    )

    csv_path = os.path.join(OUTPUT_DIR, f"trend_report_{target_date}.csv")
    md_path = os.path.join(OUTPUT_DIR, f"trend_report_{target_date}.md")

    df.to_csv(csv_path, index=False)
    with open(md_path, "w") as f:
        f.write(df.to_markdown(index=False))

    print("\nTrend report generated:")
    print(f"  CSV → {csv_path}")
    print(f"  MD  → {md_path}")


if __name__ == "__main__":
    ensure_dirs()

    TARGET_DATE = "2024-06-30"
    DAYS = 10

    print("=== Pulsegen Review Trend Analysis Pipeline ===")

    run_extraction(TARGET_DATE, DAYS)
    run_topic_matching(TARGET_DATE, DAYS)
    run_trend_analysis(TARGET_DATE, DAYS)

    print("\nPipeline completed successfully ✅")
