import { Fragment, useEffect, useState } from "react";

const API_URL = "http://127.0.0.1:8000";

type ProblemKind =
  | "missing_amount"
  | "duplicate"
  | "bad_date"
  | "missing_fields"
  | "invalid_amount"
  | "non_positive_amount";

type Problem = {
  label: string;
  row_id: number | null;
  invoice_number: string | null;
  kind: ProblemKind;
  value: string | null;
};

type CheckResult = {
  problem_count: number;
  problems: Problem[];
};

type Suggestion = {
  likely_cause: string;
  next_step: string;
  value_recoverable: boolean;
};

// Per-row state of the "Suggest fix" request
type SuggestState =
  | { status: "loading" }
  | { status: "done"; suggestion: Suggestion }
  | { status: "error"; message: string };

// Readable text for each kind; Record makes TypeScript require every kind
const KIND_TEXT: Record<ProblemKind, string> = {
  missing_amount: "Missing amount",
  duplicate: "Duplicate invoice number",
  bad_date: "Bad date",
  missing_fields: "Missing fields",
  invalid_amount: "Invalid amount",
  non_positive_amount: "Non-positive amount",
};

const COLUMN_COUNT = 5;

function problemKey(problem: Problem) {
  return `${problem.label}-${problem.kind}`;
}

async function fetchSuggestion(problem: Problem): Promise<Suggestion> {
  const res = await fetch(`${API_URL}/suggest`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ row_id: problem.row_id, kind: problem.kind }),
  });
  if (!res.ok) {
    // Use the server's error text when it sends one
    const body = await res.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `HTTP ${res.status}`;
    throw new Error(detail);
  }
  return res.json();
}

function App() {
  const [result, setResult] = useState<CheckResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [suggestions, setSuggestions] = useState<Record<string, SuggestState>>({});

  useEffect(() => {
    fetch(`${API_URL}/check`)
      .then((res) => res.json())
      .then((data: CheckResult) => setResult(data))
      .catch((err) => setError(String(err)));
  }, []);

  // Only ever called from a button click, never automatically
  async function requestSuggestion(problem: Problem) {
    const key = problemKey(problem);
    setSuggestions((prev) => ({ ...prev, [key]: { status: "loading" } }));
    try {
      const suggestion = await fetchSuggestion(problem);
      setSuggestions((prev) => ({ ...prev, [key]: { status: "done", suggestion } }));
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      setSuggestions((prev) => ({ ...prev, [key]: { status: "error", message } }));
    }
  }

  let content;
  if (error) {
    content = <p className="status error">Error: {error}</p>;
  } else if (!result) {
    content = <p className="status">Loading…</p>;
  } else {
    content = (
      <section className="card">
        <p className="summary">
          {result.problem_count} {result.problem_count === 1 ? "problem" : "problems"} found
        </p>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th className="num">Row</th>
                <th>Invoice</th>
                <th>Problem</th>
                <th>Value</th>
                <th className="action">Suggestion</th>
              </tr>
            </thead>
            <tbody>
              {result.problems.map((problem) => {
                const key = problemKey(problem);
                const state = suggestions[key];
                return (
                  <Fragment key={key}>
                    <tr className="problem-row">
                      <td className="num">{problem.row_id}</td>
                      <td>{problem.invoice_number}</td>
                      <td>
                        <span className={`badge badge-${problem.kind}`}>
                          {KIND_TEXT[problem.kind]}
                        </span>
                      </td>
                      <td className="value">
                        {problem.value === null || problem.value === "" ? (
                          <span className="empty">—</span>
                        ) : (
                          problem.value
                        )}
                      </td>
                      <td className="action">
                        {problem.row_id !== null && (
                          <button
                            onClick={() => requestSuggestion(problem)}
                            disabled={state?.status === "loading"}
                          >
                            {state?.status === "loading" ? "Suggesting…" : "Suggest fix"}
                          </button>
                        )}
                      </td>
                    </tr>
                    {state?.status === "done" && (
                      <tr className="suggestion-row">
                        <td colSpan={COLUMN_COUNT}>
                          <dl className="suggestion">
                            <dt>Likely cause</dt>
                            <dd>{state.suggestion.likely_cause}</dd>
                            <dt>Next step</dt>
                            <dd>{state.suggestion.next_step}</dd>
                            <dt>Value recoverable</dt>
                            <dd>{state.suggestion.value_recoverable ? "Yes" : "No"}</dd>
                          </dl>
                        </td>
                      </tr>
                    )}
                    {state?.status === "error" && (
                      <tr className="error-row">
                        <td colSpan={COLUMN_COUNT}>Error: {state.message}</td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    );
  }

  return (
    <main className="page">
      <header className="page-header">
        <h1>Invoice Checker</h1>
        <p className="subtitle">Validation problems found in the staging table</p>
      </header>
      {content}
    </main>
  );
}

export default App;
