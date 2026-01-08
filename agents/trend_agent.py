# Trend Agent
# Handles trend analysis and generation
import os
import json
import pandas as pd
from datetime import datetime, timedelta


class TrendAnalyzer:
    def __init__(self, canonical_dir="data/canonical_topics"):
        self.canonical_dir = canonical_dir

    def _load_day(self, date_str):
        path = os.path.join(self.canonical_dir, f"{date_str}.json")
        if not os.path.exists(path):
            return []
        with open(path, "r") as f:
            return json.load(f)

    def generate_trend_table(self, target_date, window_days=30):
        target_date = datetime.strptime(target_date, "%Y-%m-%d").date()
        dates = [
            target_date - timedelta(days=i)
            for i in range(window_days - 1, -1, -1)
        ]

        all_topics = set()
        daily_counts = {}

        # Load data
        for d in dates:
            date_str = str(d)
            topics = self._load_day(date_str)
            counts = {}

            for t in topics:
                counts[t] = counts.get(t, 0) + 1
                all_topics.add(t)

            daily_counts[date_str] = counts

        # Build DataFrame
        data = []
        for topic in sorted(all_topics):
            row = {"Topic": topic}
            for d in dates:
                date_str = str(d)
                row[date_str] = daily_counts[date_str].get(topic, 0)
            data.append(row)

        df = pd.DataFrame(data)
        return df


