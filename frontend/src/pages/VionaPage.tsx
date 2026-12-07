import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError, SHOP_URL } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import { Banner, Card, ErrorBox, Loading } from "../components/ui";
import type { RtScenario } from "../types/api";
import { SHOP_SCREENS } from "./ShopPage";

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
          Viona watches the traffic going to a website and flags potential intrusions. This page shows the website being protected, and lets you launch a simulated attack against it.
        </p>
      </div>

      <Card title="The website being attacked: Kora Goods" subtitle="A complete fictional online shop built for the lab. Open it, or tap a screen to see what an attacker would go after.">
        <div className="grid c3 viona-shots">
          {SHOP_SCREENS.map((p) => (
            <Link key={p.id} to={`/viona/shop#${p.id}`} className="viona-shot">
              <img src={`/viona/shop_${p.id}.jpg`} alt={`Kora Goods ${p.title}`} loading="lazy" />
              <strong>{p.title}</strong>
              <span className="muted small">{p.short}</span>
            </Link>
          ))}
        </div>
        <div className="row" style={{ marginTop: 14 }}>
          <a className="btn primary" href={SHOP_URL} target="_blank" rel="noopener noreferrer">Open the Kora Goods shop</a>
          <Link className="btn" to="/viona/shop">What an attacker would go after</Link>
        </div>
        <p className="muted small" style={{ margin: "8px 0 0" }}>The shop is a complete working website: browse, search, add to cart, sign in (demo / demo-pass) and place a test order. Nothing is sold and no payment is taken.</p>
      </Card>

      <Card title="Run a simulated attack" subtitle="Each button starts a controlled simulation against Kora Goods traffic and takes you to Live detection.">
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
              To build your own attack (choose the attack type, start time, length and rate), open <Link to="/live">Live detection</Link> and use Add attack phase.
              No packets are sent over any network. Flagged records are potential intrusions, not confirmed attacks.
            </p>
          </div>
        )}
      </Card>

      <Card title="Real attack traffic" subtitle="Only inside the isolated lab.">
        <p style={{ margin: 0 }}>
          The simulator never touches a network. To see real traffic against Kora Goods detected, the lab guide (docs/lab.md in the project) sets up host-only virtual machines,
          a flow extractor and a forwarder that sends the flows to Live detection through the External feed.
          Do not aim any tool at a network or site you do not own.
        </p>
      </Card>
    </div>
  );
}
