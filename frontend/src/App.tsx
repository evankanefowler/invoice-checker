import { useEffect, useState } from "react";

type CheckResult = {
  problem_count: number;
  problems: string[];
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
      <ul>
        {result.problems.map((problem) => (
          <li key={problem}>{problem}</li>
        ))}
      </ul>
    </div>
  );
}

export default App;
