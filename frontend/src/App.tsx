import { useEffect, useState } from "react";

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

// Readable text for each kind; Record makes TypeScript require every kind
const KIND_TEXT: Record<ProblemKind, string> = {
  missing_amount: "Missing amount",
  duplicate: "Duplicate invoice number",
  bad_date: "Bad date",
  missing_fields: "Missing fields",
  invalid_amount: "Invalid amount",
  non_positive_amount: "Non-positive amount",
};

function App() {
  const [result, setResult] = useState<CheckResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("http://127.0.0.1:8000/check")
      .then((res) => res.json())
      .then((data: CheckResult) => setResult(data))
      .catch((err) => setError(String(err)));
  }, []);

  if (error) return <p>Error: {error}</p>;
  if (!result) return <p>Loading…</p>;
  return (
    <div>
      <h1>Invoice Checker</h1>
      <p>{result.problem_count} problem(s) found</p>
      <table>
        <thead>
          <tr>
            <th>Row</th>
            <th>Invoice</th>
            <th>Problem</th>
            <th>Value</th>
          </tr>
        </thead>
        <tbody>
          {result.problems.map((problem) => (
            <tr key={`${problem.label}-${problem.kind}`}>
              <td>{problem.row_id}</td>
              <td>{problem.invoice_number}</td>
              <td>{KIND_TEXT[problem.kind]}</td>
              <td>{problem.value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default App;
