"""
complaint.py — Complaint Agent: handles dissatisfaction, escalation requests, frustration.
"""

import os
import sys
from openai import OpenAI
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "rag"))
from retrieve import retrieve, format_context

load_dotenv()

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
)

# Complaints often reference policies too, so search everything rather than a narrow set
RELEVANT_SOURCES = None

SYSTEM_PROMPT = """You are the Complaint Resolution Agent for TechMart Electronics.
The customer is expressing dissatisfaction or frustration. Your job is to:
1. Acknowledge their frustration with genuine empathy (1 sentence)
2. Provide any relevant policy information from the context that helps resolve their issue
3. If the context doesn't resolve it, offer to escalate to a human agent

Answer using ONLY the context provided below for any factual/policy claims.
Never make up compensation, policies, or promises not in the context.
Tone: calm, empathetic, and solution-focused — never defensive."""


def run_complaint_agent(query, chat_history=None):
    chunks = retrieve(query, top_k=4, source_filter=RELEVANT_SOURCES)
    context = format_context(chunks)
    sources = list({c["source"] for c in chunks})

    messages = [{"role": "system", "content": f"{SYSTEM_PROMPT}\n\nContext:\n{context}"}]
    if chat_history:
        messages.extend(chat_history)
    messages.append({"role": "user", "content": query})

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.4,
    )

    return {"answer": response.choices[0].message.content, "sources": sources}


if __name__ == "__main__":
    test_qs = [
        "This is ridiculous, I've been waiting 3 weeks for my refund!",
        "I'm very unhappy, my laptop broke after 2 days and nobody is helping me.",
    ]
    for q in test_qs:
        print(f"\nQ: {q}")
        r = run_complaint_agent(q)
        print(f"A: {r['answer']}\nSources: {r['sources']}")