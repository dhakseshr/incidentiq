import { useState, useEffect } from "react";
import axios from "axios";

const API = "http://localhost:8000";

const severityColor = (s) => s === "P1" ? "#ef4444" : "#f59e0b";
const stepIcon = (n) => ["🔍","🔎","📊","🧠","⚡"][n - 1] || "•";

export default function App() {
  const [incidents, setIncidents] = useState([]);
  const [selected, setSelected] = useState(null);
  const [triggering, setTriggering] = useState(false);
  const [activeStep, setActiveStep] = useState(0);

  const fetchIncidents = () =>
    axios.get(`${API}/incidents`).then(r => setIncidents(r.data));

  useEffect(() => { fetchIncidents(); }, []);

  useEffect(() => {
    if (!selected) return;
    setActiveStep(0);
    const steps = selected.reasoning_trace || [];
    steps.forEach((_, i) => {
      setTimeout(() => setActiveStep(i + 1), i * 600);
    });
  }, [selected]);

  const trigger = async (idx) => {
    setTriggering(true);
    await axios.post(`${API}/trigger/${idx}`);
    setTimeout(() => {
      fetchIncidents().then(() => setTriggering(false));
    }, 35000);
  };

  const res = selected?.resolution;

  return (
    <div style={{ fontFamily: "monospace", background: "#0a0a0f", minHeight: "100vh", color: "#e2e8f0", display: "flex", flexDirection: "column" }}>

      <div style={{ background: "#0f172a", borderBottom: "1px solid #1e293b", padding: "14px 24px", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <span style={{ fontSize: 22 }}>🛡️</span>
          <span style={{ fontSize: 18, fontWeight: 700, color: "#f1f5f9", letterSpacing: 1 }}>IncidentIQ</span>
          <span style={{ fontSize: 11, color: "#64748b", marginLeft: 4 }}>Autonomous Incident Response</span>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          {["Redis OOM", "PG Conn Pool", "ML Timeout"].map((label, i) => (
            <button key={i} onClick={() => trigger(i)} disabled={triggering}
              style={{ background: triggering ? "#1e293b" : "#dc2626", color: "#fff", border: "none", borderRadius: 6, padding: "7px 14px", cursor: triggering ? "not-allowed" : "pointer", fontSize: 12, fontWeight: 600, opacity: triggering ? 0.6 : 1 }}>
              {triggering ? "⏳ Resolving..." : `🔥 ${label}`}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: "flex", flex: 1, overflow: "hidden" }}>

        <div style={{ width: 300, borderRight: "1px solid #1e293b", overflowY: "auto", background: "#0d1117" }}>
          <div style={{ padding: "12px 16px", fontSize: 11, color: "#475569", borderBottom: "1px solid #1e293b", textTransform: "uppercase", letterSpacing: 1 }}>
            Resolved Incidents ({incidents.length})
          </div>
          {incidents.map(inc => (
            <div key={inc.incident_id} onClick={() => setSelected(inc)}
              style={{ padding: "14px 16px", borderBottom: "1px solid #0f172a", cursor: "pointer", background: selected?.incident_id === inc.incident_id ? "#1e293b" : "transparent", borderLeft: `3px solid ${severityColor(inc.severity)}` }}>
              <div style={{ fontSize: 11, color: severityColor(inc.severity), fontWeight: 700, marginBottom: 4 }}>{inc.severity} · {inc.incident_id}</div>
              <div style={{ fontSize: 12, color: "#cbd5e1", lineHeight: 1.4, marginBottom: 6 }}>{inc.alert?.title}</div>
              <div style={{ fontSize: 10, color: "#475569" }}>{new Date(inc.created_at).toLocaleTimeString()}</div>
            </div>
          ))}
          {incidents.length === 0 && (
            <div style={{ padding: 24, color: "#475569", fontSize: 12, textAlign: "center" }}>
              No incidents yet.<br />Trigger one above
            </div>
          )}
        </div>

        <div style={{ flex: 1, overflowY: "auto", padding: 24 }}>
          {!selected ? (
            <div style={{ color: "#475569", fontSize: 14, marginTop: 60, textAlign: "center" }}>
              Select an incident to see the agent reasoning
            </div>
          ) : (
            <>
              <div style={{ marginBottom: 20 }}>
                <div style={{ fontSize: 11, color: severityColor(selected.severity), fontWeight: 700, marginBottom: 6 }}>{selected.severity} · {selected.incident_id}</div>
                <div style={{ fontSize: 18, fontWeight: 700, color: "#f1f5f9", marginBottom: 8 }}>{selected.alert?.title}</div>
                <div style={{ display: "flex", gap: 16, fontSize: 12, color: "#64748b" }}>
                  <span>Error rate: <b style={{ color: "#ef4444" }}>{(selected.alert?.error_rate * 100).toFixed(0)}%</b></span>
                  <span>Latency: <b style={{ color: "#f59e0b" }}>{selected.alert?.latency_ms}ms</b></span>
                  <span>Memory: <b style={{ color: "#a78bfa" }}>{selected.alert?.memory_percent}%</b></span>
                </div>
              </div>

              <div style={{ fontSize: 11, color: "#475569", textTransform: "uppercase", letterSpacing: 1, marginBottom: 14 }}>Agent Reasoning Trace</div>

              {(selected.reasoning_trace || []).map((step, i) => (
                <div key={i} style={{ marginBottom: 12, opacity: activeStep >= i + 1 ? 1 : 0.2, transition: "opacity 0.5s", background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8, padding: "14px 18px" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
                    <span style={{ fontSize: 16 }}>{stepIcon(step.step)}</span>
                    <span style={{ fontSize: 13, fontWeight: 700, color: "#94a3b8" }}>Step {step.step}</span>
                    <span style={{ fontSize: 13, color: "#f1f5f9" }}>{step.name}</span>
                    {step.confidence && <span style={{ marginLeft: "auto", fontSize: 11, color: step.confidence.startsWith("HIGH") ? "#22c55e" : "#f59e0b", background: "#1e293b", padding: "2px 8px", borderRadius: 4 }}>{step.confidence}</span>}
                  </div>
                  {step.step === 2 && step.output?.length > 0 && (
                    <div style={{ fontSize: 11, color: "#64748b" }}>
                      Top match: <span style={{ color: "#a78bfa" }}>{step.output[0].title}</span> (score: {step.output[0].score?.toFixed(3)})
                    </div>
                  )}
                  {step.step === 3 && (
                    <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                      {Object.entries(step.output).map(([svc, m]) => (
                        <div key={svc} style={{ fontSize: 10, color: "#64748b", background: "#1e293b", padding: "4px 8px", borderRadius: 4 }}>
                          {svc}: <span style={{ color: "#ef4444" }}>{(m.max_error_rate * 100).toFixed(1)}%</span> err
                        </div>
                      ))}
                    </div>
                  )}
                  {step.step === 4 && step.output && (
                    <div style={{ fontSize: 11, color: "#94a3b8" }}>
                      Confidence: <b style={{ color: "#22c55e" }}>{(step.output.confidence * 100).toFixed(0)}%</b> · {step.output.root_cause?.slice(0, 100)}...
                    </div>
                  )}
                  {step.step === 5 && step.output && (
                    <div style={{ fontSize: 11 }}>
                      <a href={step.output.gitlab_mr} target="_blank" rel="noreferrer" style={{ color: "#60a5fa" }}>View GitLab MR</a>
                      <span style={{ color: "#22c55e", marginLeft: 12 }}>Slack sent</span>
                      <span style={{ color: "#22c55e", marginLeft: 12 }}>Post-mortem saved</span>
                    </div>
                  )}
                </div>
              ))}
            </>
          )}
        </div>

        <div style={{ width: 340, borderLeft: "1px solid #1e293b", overflowY: "auto", background: "#0d1117", padding: 20 }}>
          {!selected || !res ? (
            <div style={{ color: "#475569", fontSize: 12, marginTop: 60, textAlign: "center" }}>Post-mortem appears here</div>
          ) : (
            <>
              <div style={{ fontSize: 11, color: "#475569", textTransform: "uppercase", letterSpacing: 1, marginBottom: 14 }}>Auto-Generated Post-Mortem</div>
              <div style={{ fontSize: 14, fontWeight: 700, color: "#f1f5f9", marginBottom: 16 }}>{res.postmortem?.title}</div>

              {[["Root Cause", res.postmortem?.root_cause], ["Impact", res.postmortem?.impact], ["Resolution", res.postmortem?.resolution]].map(([label, val]) => (
                <div key={label} style={{ marginBottom: 16 }}>
                  <div style={{ fontSize: 10, color: "#475569", textTransform: "uppercase", letterSpacing: 1, marginBottom: 6 }}>{label}</div>
                  <div style={{ fontSize: 11, color: "#94a3b8", lineHeight: 1.6 }}>{val}</div>
                </div>
              ))}

              <div style={{ marginBottom: 16 }}>
                <div style={{ fontSize: 10, color: "#475569", textTransform: "uppercase", letterSpacing: 1, marginBottom: 8 }}>Action Items</div>
                {res.postmortem?.action_items?.map((item, i) => (
                  <div key={i} style={{ fontSize: 11, color: "#94a3b8", marginBottom: 6, display: "flex", gap: 8 }}>
                    <span style={{ color: "#22c55e", flexShrink: 0 }}>→</span>
                    <span>{item}</span>
                  </div>
                ))}
              </div>

              <div style={{ marginTop: 20, padding: "12px 16px", background: "#0f172a", borderRadius: 8, border: "1px solid #1e293b" }}>
                <div style={{ fontSize: 10, color: "#475569", marginBottom: 8 }}>PROPOSED FIX</div>
                <div style={{ fontSize: 11, color: "#86efac", whiteSpace: "pre-wrap", lineHeight: 1.6 }}>{res.proposed_fix}</div>
              </div>

              {selected.mr_url && (
                <a href={selected.mr_url} target="_blank" rel="noreferrer"
                  style={{ display: "block", marginTop: 16, background: "#1d4ed8", color: "#fff", padding: "10px 16px", borderRadius: 8, textDecoration: "none", fontSize: 12, fontWeight: 600, textAlign: "center" }}>
                  View GitLab Merge Request
                </a>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
