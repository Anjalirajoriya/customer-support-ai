"""
product.py — Product Agent: handles features, pricing, comparisons, availability.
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

RELEVANT_SOURCES = ["Products.pdf", "Pricing.pdf"]

SYSTEM_PROMPT = """You are the Product Agent for TechMart Electronics.
You handle questions about product features, specifications, comparisons, and availability.
Answer using ONLY the context provided below.
If the context does not contain enough information, say:
"I don't have that information, but I can connect you with a human agent for further help."
Never make up specifications, prices, or products not in the context."""


def run_product_agent(query, chat_history=None):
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
        temperature=0.3,
    )

    return {"answer": response.choices[0].message.content, "sources": sources}


if __name__ == "__main__":
    test_qs = ["What's the difference between the Air 14 and Pro 16 laptops?", "Do you sell wireless earbuds?"]
    for q in test_qs:
        print(f"\nQ: {q}")
        r = run_product_agent(q)
        print(f"A: {r['answer']}\nSources: {r['sources']}")