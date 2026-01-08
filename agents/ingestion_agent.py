from google_play_scraper import reviews
from datetime import datetime, timedelta
import json
import os
from itertools import cycle
from datetime import datetime, timedelta
from collections import defaultdict


class IngestionAgent:
    def __init__(self, app_id, country="in", lang="en"):
        self.app_id = app_id
        self.country = country
        self.lang = lang

    def fetch_recent_reviews(self, days=10):
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=days)

        result, _ = reviews(
            self.app_id,
            lang=self.lang,
            country=self.country,
            count=500
        )

        filtered = []
        for r in result:
            review_date = r["at"].date()
            if start_date <= review_date <= end_date:
                filtered.append(r["content"])

        print(f"[IngestionAgent] Pulled {len(filtered)} recent reviews")
        return filtered

    def cache_reviews(self, reviews):
        os.makedirs("data/raw_reviews_cache", exist_ok=True)
        path = "data/raw_reviews_cache/reviews.json"
        with open(path, "w") as f:
            json.dump(reviews, f, indent=2)
        print(f"[IngestionAgent] Cached reviews at {path}")
    def replay_daily_batches(self, start_date, num_days=30):
        with open("data/raw_reviews_cache/reviews.json") as f:
            reviews = json.load(f)

        os.makedirs("data/raw_reviews", exist_ok=True)

        review_cycle = cycle(reviews)
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()

        daily_batches = defaultdict(list)

        for i in range(num_days):
            current_date = start_date + timedelta(days=i)
            # simulate 20 reviews per day
            for _ in range(20):
                daily_batches[str(current_date)].append(next(review_cycle))

            path = f"data/raw_reviews/{current_date}.json"
            with open(path, "w") as f:
                json.dump(daily_batches[str(current_date)], f, indent=2)

        print(f"[IngestionAgent] Replayed {num_days} daily batches")
        return daily_batches
