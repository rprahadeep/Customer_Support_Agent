import json
import logging
import os
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from rank_bm25 import BM25Okapi


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
MODEL_NAME = "openai/gpt-oss-120b:free"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
APP_NAME = "Customer Support Response Agent"
APP_URL = "http://127.0.0.1:5173"
NO_MATCH_THRESHOLD = 1.5

load_dotenv(ROOT_DIR / ".env")

DATA_PATH = BASE_DIR / "data" / "policies.json"
LOG_PATH = BASE_DIR / "logs" / "app.log"
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

app = Flask(__name__)
CORS(app)


STRICT_PROMPT = """You are a professional customer support assistant.

Use ONLY the provided policy context.
Do not add extra assumptions.

Context:
{docs}

Customer Issue:
{query}

Give a clear and concise response."""

FRIENDLY_PROMPT = """You are a polite and empathetic support agent.

Use the policy context but respond in a friendly tone.
Do not invent policies or outcomes that are not in the context.

Context:
{docs}

Customer Issue:
{query}
"""

FALLBACK_RESPONSE = "Please escalate this issue to a human support agent."
MODE_CONFIG = {
    "strict": {
        "temperature": 0.2,
        "max_tokens": 150,
        "prompt_template": STRICT_PROMPT,
    },
    "friendly": {
        "temperature": 0.7,
        "max_tokens": 200,
        "prompt_template": FRIENDLY_PROMPT,
    },
}


def load_policies() -> list[dict[str, str]]:
    with DATA_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


POLICIES = load_policies()
TOKENIZED_POLICIES = [
    f"{policy['title']} {policy['content']}".lower().split() for policy in POLICIES
]
BM25 = BM25Okapi(TOKENIZED_POLICIES)


def retrieve_documents(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    query_tokens = query.lower().split()
    scores = BM25.get_scores(query_tokens)
    ranked = sorted(
        (
            {
                "title": policy["title"],
                "content": policy["content"],
                "score": float(scores[index]),
            }
            for index, policy in enumerate(POLICIES)
        ),
        key=lambda item: item["score"],
        reverse=True,
    )
    return ranked[:top_k]


def build_context(documents: list[dict[str, Any]]) -> str:
    return "\n\n".join(
        f"Title: {doc['title']}\nContent: {doc['content']}" for doc in documents
    )


def get_openrouter_headers() -> dict[str, str]:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY is not set.")

    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": APP_URL,
        "X-Title": APP_NAME,
    }


def extract_response_text(payload: dict[str, Any]) -> str:
    choices = payload.get("choices") or []
    if not choices:
        raise ValueError("OpenRouter returned no choices.")

    message = choices[0].get("message") or {}
    content = message.get("content")

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        parts = [
            item.get("text", "")
            for item in content
            if isinstance(item, dict) and item.get("type") == "text"
        ]
        text = "".join(parts).strip()
        if text:
            return text

    raise ValueError("OpenRouter returned an unexpected response format.")


def generate_response(prompt: str, temperature: float, max_tokens: int) -> str:
    request_body = {
        "model": MODEL_NAME,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }

    with httpx.Client(timeout=60.0) as client:
        response = client.post(
            OPENROUTER_URL,
            headers=get_openrouter_headers(),
            json=request_body,
        )

    if response.status_code >= 400:
        try:
            error_payload = response.json()
        except json.JSONDecodeError:
            error_payload = {"message": response.text}
        raise ValueError(f"OpenRouter request failed: {error_payload}")

    return extract_response_text(response.json())


@app.get("/api/health")
def healthcheck():
    return jsonify({"status": "ok", "provider": "openrouter", "model": MODEL_NAME})


@app.post("/api/generate")
def generate():
    payload = request.get_json(silent=True) or {}
    query = (payload.get("query") or "").strip()
    mode = (payload.get("mode") or "strict").strip().lower()

    if not query:
        return jsonify({"error": "Query is required."}), 400

    if mode not in MODE_CONFIG:
        return jsonify({"error": "Mode must be either strict or friendly."}), 400

    retrieved_docs = retrieve_documents(query)
    best_score = retrieved_docs[0]["score"] if retrieved_docs else 0.0

    if best_score < NO_MATCH_THRESHOLD:
        logging.info(
            "query=%s | docs=%s | prompt=FALLBACK | params=%s",
            query,
            json.dumps(retrieved_docs),
            json.dumps({"temperature": 0, "max_tokens": 0}),
        )
        return jsonify(
            {
                "response": FALLBACK_RESPONSE,
                "sources": retrieved_docs,
                "mode": "fallback",
                "provider": "openrouter",
                "model": MODEL_NAME,
                "prompt": "No relevant policy found.",
            }
        )

    config = MODE_CONFIG[mode]
    prompt = config["prompt_template"].format(
        docs=build_context(retrieved_docs),
        query=query,
    )

    try:
        response_text = generate_response(
            prompt=prompt,
            temperature=config["temperature"],
            max_tokens=config["max_tokens"],
        )
    except Exception as error:
        logging.exception("OpenRouter generation failed for query=%s", query)
        return jsonify({"error": str(error)}), 500

    logging.info(
        "query=%s | docs=%s | prompt=%s | params=%s",
        query,
        json.dumps(retrieved_docs),
        prompt,
        json.dumps(
            {
                "temperature": config["temperature"],
                "max_tokens": config["max_tokens"],
                "provider": "openrouter",
                "model": MODEL_NAME,
            }
        ),
    )

    return jsonify(
        {
            "response": response_text,
            "sources": retrieved_docs,
            "mode": mode,
            "provider": "openrouter",
            "model": MODEL_NAME,
            "prompt": prompt,
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
