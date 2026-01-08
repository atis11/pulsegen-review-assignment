import os
import json
from agents.topic_matching_agent import TopicMatchingAgent

ISSUE_DIR = "data/extracted_issues"
OUT_DIR = "data/canonical_topics"

os.makedirs(OUT_DIR, exist_ok=True)

agent = TopicMatchingAgent()

for file_name in sorted(os.listdir(ISSUE_DIR)):
    if not file_name.endswith(".json"):
        continue

    date = file_name.replace(".json", "")
    input_path = os.path.join(ISSUE_DIR, file_name)

    with open(input_path, "r", encoding="utf-8") as f:
        issues = json.load(f)

    canonical_topics = []

    for issue in issues:
        topic = agent.match_or_create_topic(issue, date)
        canonical_topics.append(topic)

    output_path = os.path.join(OUT_DIR, f"{date}.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(canonical_topics, f, indent=2)

    print(f"[{date}] Mapped {len(issues)} issues → canonical topics")
