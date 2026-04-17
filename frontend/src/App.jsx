import { useState } from "react";

const API_BASE_URL = "http://127.0.0.1:8000";

const modeDescriptions = {
  strict: "Precise, policy-first, low creativity",
  friendly: "Warmer tone, same policy grounding",
};

export default function App() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState("strict");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_BASE_URL}/api/generate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ query, mode }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Something went wrong.");
      }

      setResult(data);
    } catch (requestError) {
      setResult(null);
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="app-shell">
      <section className="intro-band">
        <div className="intro-copy">
          <p className="kicker">Customer support response lab</p>
          <h1>Simple retrieval, sharper replies, cleaner surface.</h1>
          <p className="lead">
            A lightweight support drafting workspace powered by BM25 retrieval,
            local policies, and OpenRouter using the GPT OSS free model.
          </p>
        </div>

        <div className="intro-stack">
          <div className="stat-card">
            <span>Provider</span>
            <strong>OpenRouter</strong>
          </div>
          <div className="stat-card">
            <span>Model</span>
            <strong>GPT OSS 120B</strong>
          </div>
          <div className="stat-card">
            <span>Retrieval</span>
            <strong>Top 3 BM25 matches</strong>
          </div>
        </div>
      </section>

      <section className="studio-grid">
        <form className="composer-card" onSubmit={handleSubmit}>
          <div className="section-head">
            <p className="section-label">Request</p>
            <h2>Draft a support response</h2>
          </div>

          <label className="input-group">
            <span>Customer issue</span>
            <textarea
              rows="8"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="My package arrived 6 days late and the item inside was damaged. Can I get a refund or replacement?"
              required
            />
          </label>

          <div className="mode-switcher" role="radiogroup" aria-label="Response mode">
            {Object.entries(modeDescriptions).map(([value, description]) => (
              <button
                key={value}
                type="button"
                className={`mode-card ${mode === value ? "active" : ""}`}
                onClick={() => setMode(value)}
              >
                <span className="mode-title">
                  {value === "strict" ? "Strict mode" : "Friendly mode"}
                </span>
                <span className="mode-description">{description}</span>
              </button>
            ))}
          </div>

          <button className="submit-button" type="submit" disabled={loading}>
            {loading ? "Generating..." : "Generate draft"}
          </button>
        </form>

        <section className="output-column">
          {error ? <div className="message-card error-card">{error}</div> : null}

          {result ? (
            <>
              <article className="response-card">
                <div className="section-head">
                  <p className="section-label">Result</p>
                  <h2>Generated reply</h2>
                </div>

                <div className="response-meta">
                  <span>{result.provider}</span>
                  <span>{result.model}</span>
                  <span>{result.mode}</span>
                </div>

                <p className="response-body">{result.response}</p>
              </article>

              <article className="sources-card">
                <div className="section-head">
                  <p className="section-label">Sources</p>
                  <h2>Retrieved policy context</h2>
                </div>

                <div className="source-list">
                  {result.sources.map((source) => (
                    <div className="source-item" key={source.title}>
                      <div className="source-header">
                        <h3>{source.title}</h3>
                        <span>{source.score.toFixed(2)}</span>
                      </div>
                      <p>{source.content}</p>
                    </div>
                  ))}
                </div>
              </article>
            </>
          ) : (
            <article className="placeholder-card">
              <p className="section-label">Ready</p>
              <h2>Response, model details, and source policies will appear here.</h2>
              <p>
                Choose a mode, enter a complaint, and the app will retrieve the
                strongest local policy matches before asking OpenRouter for a draft.
              </p>
            </article>
          )}
        </section>
      </section>
    </main>
  );
}
