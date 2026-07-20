"""
faq.py — FAQ Agent: retrieves relevant knowledge base chunks and asks the LLM
to answer using only that context.
"""

import os
import sys
from openai import OpenAI
from dotenv import load_dotenv

# allow importing rag/retrieve.py from agents/
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "rag"))
from retrieve import retrieve, format_context

load_dotenv()

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
)

SYSTEM_PROMPT = """You are a helpful customer support agent for TechMart Electronics.
Answer the customer's question using ONLY the context provided below.
If the context does not contain enough information to answer, say:
"I don't have that information, but I can connect you with a human agent for further help."
Never make up policies, prices, or facts that are not in the context.
Keep answers clear and concise (2-4 sentences unless the question needs more detail)."""


def run_faq_agent(query, chat_history=None):
    """
    query: the user's latest message (string)
    chat_history: optional list of {"role": "user"/"assistant", "content": str}
    Returns: {"answer": str, "sources": list[str]}
    """
    chunks = retrieve(query, top_k=4)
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

    answer = response.choices[0].message.content

    return {"answer": answer, "sources": sources}


if __name__ == "__main__":
    # Quick manual test — run: python agents/faq.py
    test_questions = [
        "What is your refund policy?",
        "Do you ship internationally?",
        "What's the capital of France?",  # should trigger the fallback response
    ]
    for q in test_questions:
        print(f"\nQ: {q}")
        result = run_faq_agent(q)
        print(f"A: {result['answer']}")
        print(f"Sources: {result['sources']}")