import { useState } from "react";

export default function App() {
  const [repo, setRepo] = useState("pallets/flask");
  const [data, setData] = useState(null);
  const [scanned, setScanned] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function scan(event) {
    event.preventDefault();
    const name = repo.trim().replace(/^https?:\/\/github\.com\//, "").replace(/(\.git)?\/*$/, "");
    setLoading(true);
    setError("");
    setData(null);
    try {
      const res = await fetch(`/scan?repo=${encodeURIComponent(name)}&limit=50`);
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body.detail || "Check that the API is running, then try again.");
      setData(body);
      setScanned(name);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>FlakeSense</h1>
      <p>Find the Python tests worth checking first for flakiness.</p>

      <form onSubmit={scan}>
        <input
          value={repo}
          onChange={(e) => setRepo(e.target.value)}
          placeholder="owner/name"
          aria-label="GitHub repository"
          required
        />
        <button disabled={loading}>{loading ? "Scanning…" : "Scan repository"}</button>
      </form>

      {error && <p className="error" role="alert">{error}</p>}

      {data && (
        <>
          <p>
            {data.total === 0
              ? "No Python tests found in this repository."
              : `${data.total} tests found, showing the ${data.results.length} ranked highest.`}
            {data.cached && " Loaded from a saved scan."}
          </p>
          <ol>
            {data.results.map((t) => (
              <li key={`${t.file}:${t.line}`}>
                <a
                  href={`https://github.com/${scanned}/blob/HEAD/${t.file}#L${t.line}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  {t.test}
                </a>
                <small>{t.file}, line {t.line}</small>
                <meter min="0" max="1" value={t.risk_score} aria-label="Risk score" />
                <span>{t.risk_score.toFixed(2)}</span>
              </li>
            ))}
          </ol>
          <p><small>Scores rank tests against each other. They are not probabilities.</small></p>
        </>
      )}
    </main>
  );
}