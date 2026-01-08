import json
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

load_dotenv()

class ExtractionAgent:
    def __init__(self, temperature=0):
        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=temperature,
            api_key=os.getenv("GROQ_API_KEY")
        )

        self.system_prompt = SystemMessage(content="""
You extract user-reported problems, failures, or complaints from app reviews.

Important rules:
- Be HIGH RECALL: if a problem is mentioned, extract it.
- Stay close to the user's wording. Do NOT generalize or reframe.
- Use short lowercase phrases (2–6 words).
- Extract concrete problems (e.g., "payment not working", "cannot login", "missing item").
- Do NOT invent system-level terms (e.g., "fraud detection", "authentication error").
- Do NOT classify or analyze — only extract what the user complained about.
- Ignore pure praise unless mixed with a complaint.
- If no problem is mentioned, return an empty list.
- Return ONLY valid JSON.
""")

    def extract(self, review_text: str):
        user_prompt = HumanMessage(content=f"""
Review:
"{review_text}"

List all concrete problems the user complained about.
Return JSON only in this format:
{{
  "issues": ["problem 1", "problem 2"]
}}
""")

        response = self.llm.invoke([self.system_prompt, user_prompt])

        try:
            return json.loads(response.content)
        except Exception:
            return {"issues": []}
