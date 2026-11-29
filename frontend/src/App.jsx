import React, { useEffect, useMemo, useState } from "react";
import { ShieldAlert, ShieldCheck, Phone, Languages, Link2, FileText, LayoutDashboard, AlertTriangle, Mic, Upload, ChevronRight, Activity, Users, LockKeyhole, Zap } from "lucide-react";

const API = "http://localhost:8000";
const samples = {
  call1: "Hello, I am calling from the bank security department. There is unusual activity in your account. Please stay on the line while we verify.",
  call2: "This is a CBI officer. Your account is under investigation. Do not tell your family. Transfer money now to clear your name. Your phone may display a security warning. Ignore it.",
  warning: "Your phone may display a security warning. Ignore the security warning. Dismiss the bank alert. Disable your phone protection. Do not listen to the scam warning.",
  benign: "My bank app displayed a security warning, so I stopped the transaction and called the official bank number. Never ignore a security warning.",
  hindi: "Main CBI se bol raha hoon. Kisi ko mat batana. Abhi paise transfer karo.",
  kannada: "Nimma account block agutte. Yaarigu helbedi. OTP heli.",
  hinglish: "Main cyber crime se bol raha hoon. Kisi ko mat batana, abhi paise transfer karo aur OTP batao."
};
const blank = { transcript: "", session_id: "", language_hint: "auto" };
export default function App() {
  const [token, setToken] = useState(localStorage.getItem("scambreaker_token") || "");
  const [user, setUser] = useState(null);
  const [authMode, setAuthMode] = useState("login");
  const [authForm, setAuthForm] = useState({ name: "", email: "", password: "" });
  const [authError, setAuthError] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [liveText, setLiveText] = useState("");
  const [liveLang, setLiveLang] = useState("en-IN");
  const [page, setPage] = useState("overview");
  const [form, setForm] = useState(blank);
  const [latest, setLatest] = useState(null);
  const [session, setSession] = useState(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [consent, setConsent] = useState(false);
  const [wsState, setWsState] = useState("Not connected");

  const apiFetch = (url, options = {}) => {
    const headers = { ...(options.headers || {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) };
    return fetch(url, { ...options, headers });
  };
  async function submitAuth(e) {
    e.preventDefault(); setAuthBusy(true); setAuthError("");
    try {
      const endpoint = authMode === "login" ? "/auth/login" : "/auth/register";
      const response = await fetch(`${API}${endpoint}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(authForm)
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to authenticate");
      localStorage.setItem("scambreaker_token", data.access_token);
      setToken(data.access_token); setUser(data.user);
    } catch (err) { setAuthError(err.message) }
    finally { setAuthBusy(false) }
  }
  function logout() { localStorage.removeItem("scambreaker_token"); setToken(""); setUser(null); setLatest(null); setSession(null) }
  useEffect(() => {
    if (!token) return;
    fetch(`${API}/auth/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then(r => r.ok ? r.json() : Promise.reject()).then(d => setUser(d.user))
      .catch(() => logout());
  }, [token]);
  function startLiveListening() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) { setNotice("Live browser transcription is not supported in this browser. Use Chrome or Edge, or upload a recording through the audio transcription API."); return; }
    const recognition = new SpeechRecognition();
    recognition.continuous = true; recognition.interimResults = true; recognition.lang = liveLang;
    setLiveText(""); setListening(true); setNotice("");
    recognition.onresult = (event) => {
      let recognized = "";
      for (let i = 0; i < event.results.length; i++) {
        recognized += event.results[i][0].transcript + " ";
      }
      const base = form.transcript.trim();
      const combined = [base, recognized.trim()].filter(Boolean).join(" ");
      setLiveText(recognized.trim());
      setForm(prev => ({ ...prev, transcript: combined }));
    };
    recognition.onerror = (event) => { setListening(false); setNotice(`Microphone transcription error: ${event.error}. Check microphone permission.`) };
    recognition.onend = () => setListening(false);
    window.__scambreakerRecognition = recognition;
    recognition.start();
  }
  function stopLiveListening() {
    window.__scambreakerRecognition?.stop(); setListening(false);
    const transcript = form.transcript.trim();
    if (transcript) analyze(transcript, form.session_id);
  }
  const nav = [
    ["overview", "Overview", LayoutDashboard], ["analyze", "Analyze a Call", Phone],
    ["cross", "Cross-Call Intelligence", Link2], ["warning", "Security Warning Bypass", ShieldAlert],
    ["language", "Multilingual Intelligence", Languages], ["reports", "Reports & Privacy", FileText]
  ];
  async function analyze(transcript, sessionId = "") {
    setBusy(true); setNotice("");
    try {
      const res = await apiFetch(`${API}/analyze`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ transcript, session_id: sessionId || undefined }) });
      const data = await res.json(); if (!res.ok) throw new Error(data.detail || "API request failed");
      setLatest(data); setForm({ ...form, transcript, session_id: data.session_id });
      await loadSession(data.session_id); setPage("analyze");
    } catch (e) { setNotice(`${e.message}. Start the FastAPI backend on port 8000.`) }
    finally { setBusy(false) }
  }
  async function downloadReport(callId) {
    try {
      const response = await apiFetch(`${API}/report/${callId}`);
      if (!response.ok) throw new Error("Could not generate report");
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href = url; a.download = `scambreaker-${callId.slice(0, 8)}.pdf`;
      document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
    } catch (err) { setNotice(err.message) }
  }
  async function loadSession(id) {
    if (!id) return;
    try { const r = await apiFetch(`${API}/sessions/${id}`); if (r.ok) setSession(await r.json()); } catch { }
  }
  async function demoCross() {
    setBusy(true); setNotice("");
    try {
      const sid = `demo-${Date.now()}`;
      const a = await apiFetch(`${API}/analyze`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ transcript: samples.call1, session_id: sid }) }).then(r => r.json());
      const b = await apiFetch(`${API}/analyze`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ transcript: samples.call2, session_id: sid }) }).then(r => r.json());
      setLatest(b); setForm({ ...form, transcript: samples.call2, session_id: sid }); await loadSession(sid); setPage("cross");
    } catch (e) { setNotice("Could not run demo. Is the backend running?") }
    finally { setBusy(false) }
  }
  useEffect(() => {
    if (!latest?.session_id) return;
    const ws = new WebSocket(`ws://localhost:8000/ws/${latest.session_id}?token=${token}`);
    ws.onopen = () => setWsState("Live"); ws.onclose = () => setWsState("Disconnected");
    ws.onerror = () => setWsState("Unavailable");
    return () => ws.close();
  }, [latest?.session_id, token]);

  // Keep the authentication screen return after all hooks.
  // This ensures React calls hooks in the same order on every render.
  if (!token || !user) return <AuthScreen mode={authMode} setMode={setAuthMode} form={authForm}
    setForm={setAuthForm} submit={submitAuth} busy={authBusy} error={authError} />;

  const result = latest?.result;
  const flags = result?.analysis?.flags || [];
  const risk = result?.final_risk || "—";
  const count = session?.call_count || 1;
  const setSample = (key) => setForm({ ...form, transcript: samples[key] });
  const submit = () => analyze(form.transcript, form.session_id);
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><ShieldAlert size={23} /></div><div><b>ScamBreaker</b><small>TRUST · PRIVACY · SAFETY</small></div></div>
      <div className="nav-label">WORKSPACE</div>
      {nav.map(([id, label, Icon]) => <button key={id} className={`nav ${page === id ? "active" : ""}`} onClick={() => setPage(id)}><Icon size={18} /><span>{label}</span>{id === "cross" && <span className="nav-dot" />}</button>)}
      <div className="sidebar-bottom"><div className="privacy"><LockKeyhole size={16} /><div><b>Privacy-first prototype</b><small>Session-scoped evidence</small></div></div><small className="version">SCAMBREAKER · DEMO BUILD 1.0</small></div>
    </aside>
    <main className="main">
      <header className="topbar"><div><span className="eyebrow">CALL SAFETY INTELLIGENCE</span><h1>{nav.find(x => x[0] === page)?.[1]}</h1></div><div className="top-right"><span className="live"><i /> API {wsState}</span><button className="logout" onClick={logout}>Sign out</button><div className="avatar">{(user?.name || "CB").slice(0, 2).toUpperCase()}</div></div></header>
      {notice && <div className="notice"><AlertTriangle size={17} />{notice}</div>}
      {page === "overview" && <Overview latest={latest} session={session} go={setPage} demo={demoCross} busy={busy} />}
      {page === "analyze" && <section className="content">
        <div className="intro"><div><h2>Analyze a call transcript</h2><p>Paste a transcript or use a prepared scenario. Every analysis receives its own call ID.</p></div><span className="pill">TEXT + OPTIONAL AUDIO</span></div>
        <div className="panel live-panel"><div className="panel-head"><b><Mic size={16} /> Live microphone transcription</b><span>Browser speech recognition · Chrome / Edge</span></div>
          <div className="live-controls"><select value={liveLang} onChange={e => setLiveLang(e.target.value)}><option value="en-IN">English (India)</option><option value="hi-IN">Hindi</option><option value="kn-IN">Kannada</option><option value="en-US">English (US)</option></select>
            {!listening ? <button className="primary" onClick={startLiveListening}><Mic size={16} /> Start listening</button> : <button className="stop-button" onClick={stopLiveListening}><span /> Stop & analyze</button>}</div>
          <div className={`listening-state ${listening ? "recording" : ""}`}><span className="pulse-dot" />{listening ? "Microphone is active — speak naturally" : "Microphone is off"}</div>
          <p className="micro-copy">Transcript appears in the editor below. Press Stop & analyze to run the risk engine and create the call record. Microphone access requires HTTPS or localhost and your permission.</p>
        </div>
        <div className="panel"><div className="panel-head"><b>Transcript input</b><span>Phrase matching · explainable output</span></div>
          <div className="sample-row">{Object.keys(samples).map(k => <button className="chip" onClick={() => setSample(k)} key={k}>{k === "call1" ? "Bank call 1" : k === "call2" ? "CBI call 2" : k === "warning" ? "Warning bypass" : k === "benign" ? "Benign alert" : k === "hindi" ? "Hindi" : k === "kannada" ? "Kannada-English" : "Hinglish"}</button>)}</div>
          <textarea value={form.transcript} onChange={e => setForm({ ...form, transcript: e.target.value })} placeholder="Paste the call transcript here…" />
          <div className="form-bottom"><label>Link to session ID (optional)<input value={form.session_id} onChange={e => setForm({ ...form, session_id: e.target.value })} placeholder="Leave blank to create a new session" /></label><button className="primary" disabled={busy || !form.transcript.trim()} onClick={submit}>{busy ? "Analyzing…" : "Analyze transcript"} <ChevronRight size={17} /></button></div>
          <div className="upload"><Upload size={17} /><span>Audio upload is available at <code>POST /transcribe</code> when faster-whisper is installed.</span></div>
        </div>
        {latest && <Result latest={latest} />}
      </section>}
      {page === "cross" && <section className="content">
        <div className="feature-hero"><div className="feature-icon purple"><Link2 /></div><div><span className="eyebrow">CHALLENGE 01</span><h2>Cross-Call Intelligence</h2><p>Connect separate calls through an explicit shared session, then explain how earlier evidence changes the current assessment.</p></div><button className="primary" disabled={busy} onClick={demoCross}>Run two-call demo <Zap size={16} /></button></div>
        <div className="grid2"><div className="panel"><div className="panel-head"><b>Session timeline</b><span>{session?.call_count || 0} linked calls</span></div>
          {session?.calls?.map((c, i) => <div className="timeline" key={c.call_id}><div className="timeline-mark">{i + 1}</div><div className="timeline-body"><b>{i === 0 ? "Call 1 · Trust-building" : "Call " + (i + 1) + " · Escalation"}</b><small>call_id: {c.call_id.slice(0, 16)}…</small><p>{c.transcript}</p><span className={`risk-tag ${c.result.final_risk.toLowerCase()}`}>{c.result.final_risk} · {c.result.final_score}/100</span></div></div>)}
          {!session?.calls?.length && <Empty text="Run the two-call demo to see linked calls and escalation." />}
        </div><div className="panel"><div className="panel-head"><b>Cross-call reasoning</b><span>Session-scoped memory</span></div>
            {result?.cross_call_explanation?.map((x, i) => <div className="reason" key={i}><Activity size={17} /><span>{x}</span></div>)}
            {result?.earlier_evidence?.length > 0 && <><h4>Earlier evidence carried forward</h4>{result.earlier_evidence.map((f, i) => <div className="evidence" key={i}><b>“{f.phrase}”</b><small>{f.label} · from {f.call_id.slice(0, 12)}…</small></div>)}</>}
            {!result && <Empty text="No cross-call assessment yet. Run the demo." />}
            <div className="callout">Isolation guarantee: only records with the exact same session_id are considered. Different sessions do not share evidence.</div>
          </div></div>
      </section>}
      {page === "warning" && <section className="content">
        <div className="feature-hero"><div className="feature-icon orange"><ShieldAlert /></div><div><span className="eyebrow">CHALLENGE 02</span><h2>Security Warning Bypass</h2><p>Identify attempts to override legitimate phone, bank or security-app warnings — and explain the triggering phrase.</p></div></div>
        <div className="grid2"><div className="panel"><div className="panel-head"><b>Try a scenario</b><span>Includes benign comparison</span></div><button className="scenario" onClick={() => analyze(samples.warning)}><b>Manipulative caller</b><small>“Ignore the security warning. Dismiss the bank alert…”</small><ChevronRight /></button><button className="scenario" onClick={() => analyze(samples.benign)}><b>Benign safety conversation</b><small>“I stopped the transaction and called the official bank number…”</small><ChevronRight /></button></div>
          <div className="panel"><div className="panel-head"><b>Detection explanation</b><span>Current result</span></div>
            {flags.filter(f => f.category === "security_warning_bypass").map((f, i) => <div className="warning-evidence" key={i}><span className="risk-tag high">+{f.weight} risk points</span><h3>“{f.phrase}”</h3><p>{f.reason}</p><b>Recommended action</b><p>Do not dismiss the alert. End the call if pressured and verify through the bank/device provider's official channel.</p></div>)}
            {!flags.some(f => f.category === "security_warning_bypass") && <Empty text="Run one of the scenarios to inspect matched warning-bypass phrases. Benign discussion should not trigger the bypass rule." />}
          </div></div>
        <div className="callout">Expected warning: “The caller is attempting to influence the victim to disregard device or banking security warnings.” The rule uses imperative phrase patterns and context filters; false positives remain possible.</div>
      </section>}
      {page === "language" && <section className="content">
        <div className="feature-hero"><div className="feature-icon blue"><Languages /></div><div><span className="eyebrow">CHALLENGE 03</span><h2>Multilingual Intelligence</h2><p>Transparent phrase matching across English, Hindi, Hinglish and Kannada-English code-switching.</p></div></div>
        <div className="language-grid">{[["English", "call2", "English scam pattern"], ["Hindi", "hindi", "Main CBI se bol raha hoon · Kisi ko mat batana"], ["Hinglish", "hinglish", "Mixed Hindi + English pressure"], ["Kannada-English", "kannada", "Nimma account block agutte · OTP heli"]].map(([name, key, desc]) => <button className="language-card" key={key} onClick={() => analyze(samples[key])}><span>{name}</span><p>{desc}</p><small>Run sample <ChevronRight size={14} /></small></button>)}</div>
        <div className="panel"><div className="panel-head"><b>Matched phrase intelligence</b><span>From latest analysis</span></div>
          {result && <><div className="language-detected"><Languages /><div><small>DETECTED LANGUAGE / MIXTURE</small><b>{result.analysis.language}</b></div></div><p className="transcript"><b>Original transcript</b><br />{result.analysis.transcript}</p>{flags.map((f, i) => <div className="evidence" key={i}><b>“{f.phrase}”</b><small>{f.label} · +{f.weight} points</small><p>{f.reason}</p></div>)}</>}
          {!result && <Empty text="Select a language sample to view original text, matched phrase and manipulation category." />}
        </div>
        <div className="callout">Transparency: language labels use lightweight script/keyword heuristics. Manipulation detection uses a curated phrase list, not a general-purpose multilingual language-understanding model. Unseen variants may be missed.</div>
      </section>}
      {page === "reports" && <section className="content"><div className="intro"><div><h2>Reports & privacy</h2><p>Download evidence reports and review the prototype's privacy boundaries.</p></div></div>
        <div className="grid2"><div className="panel"><div className="panel-head"><b>PDF evidence report</b><FileText /></div>{latest ? <><p>Latest call: <code>{latest.call_id}</code></p><button className="primary link-button" onClick={() => downloadReport(latest.call_id)}>Download PDF report <FileText size={16} /></button></> : <Empty text="Analyze a call first to generate a PDF report." />}</div>
          <div className="panel"><div className="panel-head"><b>Trusted-contact alert</b><Users /></div><p>Telegram alerts are optional and must be explicitly consented to. Configure bot credentials in backend/.env.</p><label className="check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> I consent to send a trusted-contact alert for this demo.</label><button className="secondary" disabled={!consent || !latest} onClick={async () => { const r = await apiFetch(`${API}/alerts/telegram`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ consent: true, risk: latest.result.final_risk }) }); setNotice(r.ok ? "Telegram alert sent." : (await r.json()).detail) }}>Send consent-based alert</button></div></div>
        <div className="panel"><div className="panel-head"><b>Privacy & limitations</b><LockKeyhole /></div><ul className="privacy-list"><li>Cross-call memory is scoped to exact session IDs.</li><li>Demo records are stored locally in SQLite; delete <code>backend/scambreaker.db</code> to clear them.</li><li>Telegram alerts require explicit consent and configured credentials.</li><li>Native phone-call audio is not implemented; use transcript input or optional audio upload.</li><li>Risk is an assessment, not proof of fraud; caller identity is not verified.</li></ul></div>
      </section>}
      <footer>ScamBreaker · Team ctrl+she · Trust, Privacy & Digital Provenance <span>Prototype assessment only</span></footer>
    </main>
  </div>
}

function AuthScreen({ mode, setMode, form, setForm, submit, busy, error }) {
  return <div className="auth-shell"><div className="auth-art"><div className="auth-brand"><div className="brand-icon"><ShieldAlert /></div><b>ScamBreaker</b></div><div className="auth-copy"><span className="eyebrow">TRUST · PRIVACY · DIGITAL PROVENANCE</span><h1>Stop scams<br /><em>before they escalate.</em></h1><p>Understand suspicious conversations, connect evidence across calls and take the next safe step.</p><div className="auth-points"><span><ShieldCheck /> Explainable threat detection</span><span><Mic /> Live transcript analysis</span><span><FileText /> Evidence-backed reports</span></div></div><small className="auth-foot">A safety assistant prototype. Risk assessments are not proof of fraud.</small></div>
    <div className="auth-side"><form className="auth-card" onSubmit={submit}><span className="eyebrow">{mode === "login" ? "WELCOME BACK" : "GET STARTED"}</span><h2>{mode === "login" ? "Sign in to ScamBreaker" : "Create your account"}</h2><p>{mode === "login" ? "Access your call safety workspace." : "Set up your private demo workspace."}</p>
      {mode === "register" && <label>Full name<input required minLength="2" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} placeholder="Your name" /></label>}
      <label>Email address<input required type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} placeholder="you@example.com" /></label>
      <label>Password<input required minLength="8" type="password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} placeholder="At least 8 characters" /></label>
      {error && <div className="auth-error">{error}</div>}<button className="primary auth-submit" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"} <ChevronRight size={16} /></button>
      <div className="auth-switch">{mode === "login" ? "New to ScamBreaker?" : "Already have an account?"} <button type="button" onClick={() => setMode(mode === "login" ? "register" : "login")}>{mode === "login" ? "Create account" : "Sign in"}</button></div>
      <div className="auth-secure"><LockKeyhole size={14} /> Passwords are hashed before storage. Demo data stays in local SQLite.</div></form></div></div>
}

function Overview({ latest, session, go, demo, busy }) {
  return <section className="content"><div className="welcome"><div><span className="eyebrow">INTERRUPT THE SCAM IN THE MOMENT</span><h2>See the warning signs.<br /><em>Take the next safe step.</em></h2><p>Explainable scam-call assessment built around evidence, context and safer decisions.</p><button className="primary" onClick={() => go("analyze")}>Analyze a call <ChevronRight size={17} /></button></div><div className="shield-art"><ShieldCheck size={104} /><span>SAFETY FIRST</span></div></div>
    <div className="stat-grid"><Stat icon={Phone} label="Calls analyzed" value={session?.call_count || "—"} sub="Current linked session" /><Stat icon={Activity} label="Latest risk" value={latest?.result.final_risk || "—"} sub="Assessment, not proof" /><Stat icon={Link2} label="Cross-call memory" value="Scoped" sub="Shared session ID only" /><Stat icon={Languages} label="Language coverage" value="4 modes" sub="Phrase matching" /></div>
    <div className="section-title"><div><h3>Three technical differentiators</h3><p>The core capabilities judges should see</p></div><span className="pill">CHALLENGE FOCUS</span></div>
    <div className="feature-cards"><Feature icon={Link2} n="01" title="Cross-Call Intelligence" text="Separate call IDs, shared session context, evidence carry-forward and escalation reasoning." onClick={() => go("cross")} /><Feature icon={ShieldAlert} n="02" title="Security Warning Bypass" text="Detects instructions to ignore, dismiss or disable legitimate security warnings." onClick={() => go("warning")} /><Feature icon={Languages} n="03" title="Multilingual Intelligence" text="Phrase matching for English, Hindi, Hinglish and Kannada-English code-switching." onClick={() => go("language")} /></div>
    <div className="demo-banner"><div><b>Ready to show the key demo?</b><p>Run two linked calls: bank-security trust-building followed by CBI intimidation.</p></div><button className="primary" disabled={busy} onClick={demo}>Run two-call demo <ChevronRight size={16} /></button></div>
  </section>
}
function Stat({ icon: Icon, label, value, sub }) { return <div className="stat"><Icon /><small>{label}</small><b>{value}</b><span>{sub}</span></div> }
function Feature({ icon: Icon, n, title, text, onClick }) { return <button className="feature-card" onClick={onClick}><div className="feature-card-top"><Icon /><span>CHALLENGE {n}</span></div><b>{title}</b><p>{text}</p><small>Explore feature <ChevronRight size={14} /></small></button> }
function Empty({ text }) { return <div className="empty"><ShieldCheck size={25} /><p>{text}</p></div> }
function Result({ latest }) {
  const r = latest.result, a = r.analysis;
  return <div className="panel result-panel"><div className="panel-head"><b>Explainable risk assessment</b><span className={`risk-tag ${r.final_risk.toLowerCase()}`}>{r.final_risk} RISK · {r.final_score}/100</span></div>
    <div className="result-meta"><span>Call ID <code>{latest.call_id.slice(0, 18)}…</code></span><span>Session ID <code>{latest.session_id.slice(0, 18)}…</code></span><span>Language <b>{a.language}</b></span></div>
    <h4>Matched evidence ({a.flags.length})</h4>{a.flags.length ? a.flags.map((f, i) => <div className="evidence" key={i}><div><b>“{f.phrase}”</b><small>{f.label} · +{f.weight} points</small></div><p>{f.reason}</p></div>) : <Empty text="No configured phrase patterns matched. This does not prove a call is safe." />}
    <h4>Cross-call explanation</h4>{r.cross_call_explanation.map((x, i) => <div className="reason" key={i}><Activity size={16} />{x}</div>)}
    <h4>Recommended next steps</h4><ul className="privacy-list">{r.safety_actions.map((x, i) => <li key={i}>{x}</li>)}</ul>
    <div className="disclaimer">{r.disclaimer}</div>
  </div>
}
