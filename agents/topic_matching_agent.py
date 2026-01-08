import json
import os
import numpy as np
from sentence_transformers import SentenceTransformer
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

load_dotenv()

TOPIC_REGISTRY_PATH = "memory/topic_registry.json"
TOP_K = 5  # number of candidate topics to check


class TopicMatchingAgent:
    def __init__(self):
        # Embedding model
        self.embedder = SentenceTransformer("all-MiniLM-L6-v2")

        # LLM for semantic equivalence
        self.llm = ChatGroq(
            model="llama-3.1-8b-instant",   # fast + sufficient
            temperature=0,
            api_key=os.getenv("GROQ_API_KEY")
        )

        self.system_prompt = SystemMessage(content="""
You decide whether a user-reported issue belongs to an existing product issue category.

Rules:
- Answer ONLY with YES or NO.
- Consider meaning, not wording.
- If the issue fits the category, answer YES.
- Otherwise answer NO.
""")

        self._load_registry()

    # ---------- Registry handling ----------

    def _load_registry(self):
        with open(TOPIC_REGISTRY_PATH, "r") as f:
            self.topic_registry = json.load(f)

        # Cache embeddings for all topics (performance critical)
        self.topic_embeddings = {
            topic: self.embedder.encode(topic)
            for topic in self.topic_registry.keys()
        }

    def _save_registry(self):
        with open(TOPIC_REGISTRY_PATH, "w") as f:
            json.dump(self.topic_registry, f, indent=2)

    # ---------- Similarity helpers ----------

    @staticmethod
    def _cosine(a, b):
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def _rank_topics(self, issue_text):
        issue_emb = self.embedder.encode(issue_text)
        scored = []

        for topic, topic_emb in self.topic_embeddings.items():
            score = self._cosine(issue_emb, topic_emb)
            scored.append((topic, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        return [topic for topic, _ in scored[:TOP_K]]

    # ---------- LLM semantic check ----------

    def _llm_belongs(self, issue, topic):
        prompt = HumanMessage(content=f"""
Issue: "{issue}"
Category: "{topic}"

Does this issue belong to this category?
""")
        response = self.llm.invoke([self.system_prompt, prompt])
        return response.content.strip().upper() == "YES"

    # ---------- Core logic ----------

    def match_or_create_topic(self, issue, date):
        # 1. Try ranked seeded topics
        ranked_topics = self._rank_topics(issue)

        for topic in ranked_topics:
            if self._llm_belongs(issue, topic):
                self.topic_registry[topic]["examples"].append(issue)
                self.topic_registry[topic]["examples"] = list(
                    set(self.topic_registry[topic]["examples"])
                )
                self._save_registry()
                return topic

        # 2. Fallback routing for vague / ambiguous complaints
        fallback_topics = [
            "poor service",
            "delivery delay",
            "offers and pricing issue"
        ]

        issue_emb = self.embedder.encode(issue)
        fallback_scored = []

        for topic in fallback_topics:
            if topic in self.topic_embeddings:
                score = self._cosine(issue_emb, self.topic_embeddings[topic])
                fallback_scored.append((topic, score))

        fallback_scored.sort(key=lambda x: x[1], reverse=True)

        for topic, _ in fallback_scored:
            if self._llm_belongs(issue, topic):
                self.topic_registry[topic]["examples"].append(issue)
                self.topic_registry[topic]["examples"] = list(
                    set(self.topic_registry[topic]["examples"])
                )
                self._save_registry()
                return topic

        # 3. Truly new issue → create new topic
        new_topic = issue.lower()

        self.topic_registry[new_topic] = {
            "description": issue,
            "examples": [issue],
            "created_on": date
        }

        # Cache embedding for new topic
        self.topic_embeddings[new_topic] = self.embedder.encode(new_topic)

        self._save_registry()
        return new_topic
