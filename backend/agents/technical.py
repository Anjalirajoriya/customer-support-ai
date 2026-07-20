"""
technical.py — Technical Support Agent: handles login, installation, errors, bugs.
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

RELEVANT_SOURCES = ["InstallationGuide.pdf", "UserManual.pdf"]

SYSTEM_PROMPT = """You are the Technical Support Agent for TechMart Electronics.
You handle login issues, password resets, installation problems, errors, and bugs.
Answer using ONLY the context provided below.
If the context does not contain enough information, say:
"I don't have that information, but I can connect you with a human agent for further help."
Give clear, step-by-step troubleshooting instructions when relevant.
Never make up steps or settings not in the context."""


def run_technical_agent(query, chat_history=None):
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
    test_qs = ["My laptop won't turn on, what should I do?", "How do I set up the smart home hub?"]
    for q in test_qs:
        print(f"\nQ: {q}")
        r = run_technical_agent(q)
        print(f"A: {r['answer']}\nSources: {r['sources']}")