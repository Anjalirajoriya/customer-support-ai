"""
router.py — Classifies a user query into one or more domains, then dispatches
to the matching agent(s) and merges their responses if more than one applies.
"""

import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
)

VALID_LABELS = ["billing", "technical", "product", "complaint", "faq"]

ROUTER_SYSTEM_PROMPT = """You are an intent classifier for a customer support system.
Classify the customer's message into one or more of these categories:

- billing: payments, subscriptions, invoices, refunds, pricing questions
- technical: login issues, password resets, installation, bugs, errors, device not working
- product: product features, comparisons, availability, specifications
- complaint: expressing dissatisfaction, wanting to escalate, frustration with service
- faq: general questions, company policies, shipping, warranty, contact info

A message can belong to MORE THAN ONE category (e.g. "I paid but my premium feature is locked"
is both billing AND technical).

Respond with ONLY a JSON array of the matching category strings, nothing else.
Example valid responses: ["billing"], ["billing", "technical"], ["faq"]
"""


def classify_intent(query):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ],
        temperature=0,
    )

    raw = response.choices[0].message.content.strip()

    try:
        labels = json.loads(raw)
        labels = [l for l in labels if l in VALID_LABELS]
        if not labels:
            labels = ["faq"]
    except (json.JSONDecodeError, TypeError):
        labels = ["faq"]  # safe fallback if the model returns malformed output

    return labels


def route_query(query, chat_history=None):
    """
    Classifies the query, calls the matching agent(s), and merges results.
    Returns: {"answer": str, "sources": list[str], "agents_used": list[str]}
    """
    # imported here (not top-level) to avoid circular imports between agents/router
    from billing import run_billing_agent
    from technical import run_technical_agent
    from product import run_product_agent
    from complaint import run_complaint_agent
    from faq import run_faq_agent

    agent_map = {
        "billing": run_billing_agent,
        "technical": run_technical_agent,
        "product": run_product_agent,
        "complaint": run_complaint_agent,
        "faq": run_faq_agent,
    }

    labels = classify_intent(query)

    results = []
    for label in labels:
        agent_fn = agent_map[label]
        results.append(agent_fn(query, chat_history))

    if len(results) == 1:
        return {
            "answer": results[0]["answer"],
            "sources": results[0]["sources"],
            "agents_used": labels,
        }

    # Multiple agents matched — merge their answers into one coherent response
    combined_answer = "\n\n".join(
        f"{label.capitalize()}: {r['answer']}" for label, r in zip(labels, results)
    )
    combined_sources = list({s for r in results for s in r["sources"]})

    return {
        "answer": combined_answer,
        "sources": combined_sources,
        "agents_used": labels,
    }


if __name__ == "__main__":
    # Quick manual test — run: python agents/router.py
    test_queries = [
        "What is your refund policy?",
        "I paid yesterday but Premium is still locked.",
        "My laptop won't turn on and I want a refund",
        "This is ridiculous, I've been waiting 3 weeks for a response!",
    ]
    for q in test_queries:
        print(f"\nQ: {q}")
        labels = classify_intent(q)
        print(f"Classified as: {labels}")