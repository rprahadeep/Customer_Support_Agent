# Customer Support Response Agent

This project implements the assignment as a lightweight retrieval-augmented support drafting tool with:

- a Python Flask backend
- BM25 retrieval over a local JSON policy dataset
- OpenRouter for LLM generation
- the model `openai/gpt-oss-120b:free`
- a React frontend built with Vite

## Stack

- Backend: Flask, `rank-bm25`, `httpx`, `python-dotenv`
- Frontend: React, Vite
- Provider: OpenRouter

## Environment

Add your OpenRouter key to [.env](./.env):

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

The backend uses these built-in defaults directly in code:

- Provider endpoint: `https://openrouter.ai/api/v1/chat/completions`
- Model: `openai/gpt-oss-120b:free`
- Frontend API base URL: `http://127.0.0.1:8000`

## Install

Backend:

```powershell
python -m pip install -r backend/requirements.txt
```

Frontend:

```powershell
cd frontend
npm install
```

## Run

Backend:

```powershell
python backend/app.py
```

Frontend:

```powershell
cd frontend
npm run dev
```

## Workflow

1. Enter a customer complaint in the frontend.
2. The backend retrieves the top 3 local policy matches using BM25.
3. The selected prompt mode builds a policy-grounded prompt.
4. The backend sends the prompt to OpenRouter using the GPT OSS model.
5. The UI shows the generated draft and the retrieved sources.

## Features

- Strict mode with lower temperature for deterministic, policy-first replies
- Friendly mode with higher temperature for warmer language
- Fallback handling when no strong policy match is found
- Logging of query, retrieved docs, prompt, and model parameters
- Minimal modern UI with separate request and results areas

## Notes

- The dataset stays local in [backend/data/policies.json](./backend/data/policies.json)
- No embeddings or vector database are used
- If you change the provider or model later, update [backend/app.py](./backend/app.py)
