import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import { Banner, Card, ErrorBox, Loading } from "../components/ui";
import type { RtScenario } from "../types/api";

const PAGES = [
  { to: "/live", img: "live_attack", title: "Live detection", text: "Start a simulated attack and watch it being detected second by second." },
  { to: "/", img: "overview", title: "Overview", text: "Totals, alerts by risk level and the most frequent predicted attack categories." },
  { to: "/alerts", img: "alerts", title: "Alerts and review", text: "Every flagged or uncertain record with prediction, confidence and risk." },
  { to: "/model", img: "model", title: "Model performance", text: "The three classifiers compared, with per-class results and confusion matrix." },
  { to: "/risk-rules", img: "rules", title: "Risk rules", text: "How a prediction and its confidence become a risk level." },
  { to: "/upload", img: "upload", title: "Upload and analyze", text: "Score your own flow CSV file." },
];

export function VionaPage() {
  const navigate = useNavigate();
  const { data: catalog, error, loading, reload } = useAsync(() => api.rtScenarios(), []);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<ApiError | Error | null>(null);

  const run = async (name: string, scenario: RtScenario) => {
    setBusy(name);
    setErr(null);
    try {
      await api.rtStart({ mode: "simulation", scenario });
      navigate("/live");
    } catch (e) {
      setErr(e instanceof Error ? e : new Error(String(e)));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="page">
      <div className="page-head">
        <h1>Viona</h1>
        <p className="muted">
          A tour of the system for students. Tap any screen to open the real page, or run a simulated attack below and watch it being detected.
        </p>
      </div>

      <Card title="Run a simulated attack" subtitle="Each button starts a controlled simulation and takes you to Live detection.">
        {loading && <Loading />}
        {error && <ErrorBox error={error} onRetry={reload} />}
        {err && <ErrorBox error={err} />}
        {catalog && !catalog.available && <Banner tone="warn"><div>{catalog.error ?? "Simulation is not available because the model has no simulation pool."}</div></Banner>}
        {catalog && catalog.available && (
          <div className="stack">
            <div className="grid c2">
              {catalog.presets.map((p) => (
                <div key={p.name} className="card" style={{ padding: 14 }}>
                  <strong>{p.name}</strong>
                  <p className="muted small" style={{ margin: "6px 0 10px" }}>{p.description}</p>
                  <button className="btn primary" disabled={busy !== null} onClick={() => run(p.name, p.scenario)}>
                    {busy === p.name ? "Starting..." : "Run this attack"}
                  </button>
                </div>
              ))}
            </div>
            <p className="muted small" style={{ margin: 0 }}>
              To build your own attack (choose the attack class, start time, length and rate), open <Link to="/live">Live detection</Link> and use Add attack phase.
              No packets are sent over any network. Flagged records are potential intrusions, not confirmed attacks.
            </p>
          </div>
        )}
      </Card>

      <Card title="Interface preview" subtitle="Tap a screen to open that page.">
        <div className="grid c3 viona-shots">
          {PAGES.map((p) => (
            <Link key={p.to} to={p.to} className="viona-shot">
              <img src={`/viona/${p.img}.jpg`} alt={`${p.title} page`} loading="lazy" />
              <strong>{p.title}</strong>
              <span className="muted small">{p.text}</span>
            </Link>
          ))}
        </div>
      </Card>

      <Card title="Real attack traffic" subtitle="Only inside the isolated lab.">
        <p style={{ margin: 0 }}>
          The simulator never touches a network. To see real traffic detected, the lab guide (docs/lab.md in the project) sets up host-only virtual machines,
          the Kora Goods practice shop as the target, a flow extractor and a forwarder that sends flows to Live detection through the External feed.
          Do not aim any tool at a network or site you do not own.
        </p>
      </Card>
    </div>
  );
}
