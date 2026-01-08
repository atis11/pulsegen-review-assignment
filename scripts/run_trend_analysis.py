import os
from agents.trend_agent import TrendAnalyzer

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

TARGET_DATE = "2024-06-05"  # change as needed

analyzer = TrendAnalyzer()
df = analyzer.generate_trend_table(
    target_date=TARGET_DATE,
    window_days=5
)

# Save CSV
csv_path = os.path.join(OUTPUT_DIR, f"trend_report_{TARGET_DATE}.csv")
df.to_csv(csv_path, index=False)

# Save Markdown
md_path = os.path.join(OUTPUT_DIR, f"trend_report_{TARGET_DATE}.md")
with open(md_path, "w") as f:
    f.write(df.to_markdown(index=False))

print(f"Trend report generated for {TARGET_DATE}")
print(f"- {csv_path}")
print(f"- {md_path}")
