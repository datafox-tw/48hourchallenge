import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import ReactMarkdown from "react-markdown";
import {
  Activity,
  AudioLines,
  BellRing,
  CheckCircle2,
  ClipboardPlus,
  FileText,
  LogOut,
  Mic,
  Pill,
  Send,
  Square,
  Stethoscope,
  Trash2,
  XCircle,
  UserRound,
  UsersRound
} from "lucide-react";
import "./styles.css";

const SESSION_KEY = "medbuddy_session";
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const DEMO_SESSIONS = {
  doctor: {
    account: {
      id: 1,
      username: "doctor",
      role: "doctor",
      display_name: "王柏仁醫師",
      patient_id: null,
      doctor_id: 1
    },
    default_route: "/doctor"
  },
  tcm: {
    account: {
      id: 4,
      username: "tcm",
      role: "doctor",
      display_name: "林映竹中醫師",
      patient_id: null,
      doctor_id: 2
    },
    default_route: "/doctor"
  },
  patient: {
    account: {
      id: 2,
      username: "patient",
      role: "patient",
      display_name: "陳阿嬤",
      patient_id: 1,
      doctor_id: null
    },
    default_route: "/patient"
  },
  lin: {
    account: {
      id: 3,
      username: "lin",
      role: "patient",
      display_name: "林先生",
      patient_id: 2,
      doctor_id: null
    },
    default_route: "/patient"
  },
  caregiver: {
    account: {
      id: 5,
      username: "caregiver",
      role: "caregiver",
      display_name: "陳小美",
      patient_id: null,
      doctor_id: null
    },
    default_route: "/caregiver"
  }
};

async function api(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, options);
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed: ${response.status}`);
  }
  return response.json();
}

function App() {
  const [session, setSession] = useState(() => {
    const saved = localStorage.getItem(SESSION_KEY);
    return saved ? JSON.parse(saved) : null;
  });

  function handleLogin(nextSession) {
    localStorage.setItem(SESSION_KEY, JSON.stringify(nextSession));
    setSession(nextSession);
    window.history.replaceState(null, "", nextSession.default_route);
  }

  function logout() {
    localStorage.removeItem(SESSION_KEY);
    setSession(null);
    window.history.replaceState(null, "", "/login");
  }

  if (!session) {
    return <LoginView onLogin={handleLogin} />;
  }

  const role = session.account.role;
  const view = role === "doctor" ? "doctor" : role === "caregiver" ? "caregiver" : "patient";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Stethoscope size={24} />
          <div>
            <strong>MedBuddy</strong>
            <span>{session.account.display_name}</span>
          </div>
        </div>
        <nav>
          {role === "patient" && (
            <a className={view === "patient" ? "active" : ""} href="/patient">
              <UserRound size={18} /> Patient
            </a>
          )}
          {role === "doctor" && (
            <a className={view === "doctor" ? "active" : ""} href="/doctor">
              <ClipboardPlus size={18} /> Doctor
            </a>
          )}
          {role === "caregiver" && (
            <a className={view === "caregiver" ? "active" : ""} href="/caregiver">
              <UsersRound size={18} /> Caregiver
            </a>
          )}
          <button className="nav-button" onClick={logout}>
            <LogOut size={18} /> Logout
          </button>
        </nav>
      </aside>
      <main>
        {role === "doctor" ? (
          <DoctorView account={session.account} />
        ) : role === "caregiver" ? (
          <CaregiverView account={session.account} />
        ) : (
          <PatientView account={session.account} patientId={session.account.patient_id} />
        )}
      </main>
    </div>
  );
}

function LoginView({ onLogin }) {
  const [username, setUsername] = useState("doctor");
  const [password, setPassword] = useState("demo123");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function login(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const data = await api("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
      });
      onLogin(data);
    } catch (loginError) {
      const demoSession = password === "demo123" ? DEMO_SESSIONS[username.trim()] : null;
      if (demoSession) {
        onLogin(demoSession);
        return;
      }
      setError("帳號或密碼不正確");
    } finally {
      setBusy(false);
    }
  }

  function openDemoSession(demoUsername) {
    setUsername(demoUsername);
    setPassword("demo123");
    onLogin(DEMO_SESSIONS[demoUsername]);
  }

  return (
    <main className="login-screen">
      <section className="login-panel">
        <div className="brand login-brand">
          <Stethoscope size={26} />
          <div>
            <strong>MedBuddy</strong>
            <span>Simple profile login</span>
          </div>
        </div>
        <form className="login-form" onSubmit={login}>
          <label>
            Account
            <input value={username} onChange={(event) => setUsername(event.target.value)} />
          </label>
          <label>
            Password
            <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          {error && <p className="form-error">{error}</p>}
          <button className="primary-action" disabled={busy}>
            Login
          </button>
        </form>
        <div className="quick-login-grid">
          <button onClick={() => openDemoSession("patient")}>Open Patient</button>
          <button onClick={() => openDemoSession("doctor")}>Open Doctor</button>
          <button onClick={() => openDemoSession("tcm")}>Open TCM</button>
          <button onClick={() => openDemoSession("caregiver")}>Open Caregiver</button>
        </div>
        <div className="demo-accounts">
          <span>Demo accounts</span>
          <button onClick={() => { setUsername("doctor"); setPassword("demo123"); }}>doctor / demo123</button>
          <button onClick={() => { setUsername("tcm"); setPassword("demo123"); }}>tcm / demo123</button>
          <button onClick={() => { setUsername("patient"); setPassword("demo123"); }}>patient / demo123</button>
          <button onClick={() => { setUsername("lin"); setPassword("demo123"); }}>lin / demo123</button>
          <button onClick={() => { setUsername("caregiver"); setPassword("demo123"); }}>caregiver / demo123</button>
        </div>
      </section>
    </main>
  );
}

function describeVoiceSource(source, trace = []) {
  const label = source || "none";
  if (trace.length > 1 && source === "mock") return "mock fallback";
  return label;
}

function speakWithBrowser(text) {
  if (!("speechSynthesis" in window) || !text) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "zh-TW";
  utterance.rate = 0.95;
  window.speechSynthesis.speak(utterance);
}

function describeMedicationComprehension(item) {
  const name = (item.medication_name || item.name || "").toLowerCase();
  const instructions = item.instructions || "";
  const timing = item.scheduled_time || item.scheduledTime || item.timing || item.frequency || "依醫囑";
  if (name.includes("amlodipine")) {
    return {
      purpose: "協助控制血壓，降低心血管風險",
      timing,
      log: "血壓數值、頭暈/胸悶、是否已服用",
    };
  }
  if (name.includes("metformin")) {
    return {
      purpose: "協助血糖控制",
      timing,
      log: "早餐前血糖、是否已服用、腸胃不適",
    };
  }
  if (name.includes("血壓")) {
    return {
      purpose: "追蹤居家血壓趨勢，供醫師調整照護",
      timing,
      log: "收縮壓/舒張壓、脈搏、量測時間、身體感受",
    };
  }
  if (name.includes("睡眠") || name.includes("體感") || name.includes("茶飲")) {
    return {
      purpose: "協助中醫師追蹤睡眠、胃口與體感變化",
      timing,
      log: "睡眠品質、手腳冷熱、胃口、精神狀態",
    };
  }
  return {
    purpose: instructions || "依醫師醫囑執行",
    timing,
    log: "是否完成、身體感受、想回診詢問的問題",
  };
}

function formatLocalDateTimeInput(date = new Date()) {
  const offsetDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return offsetDate.toISOString().slice(0, 16);
}

function PatientView({ account, patientId }) {
  const [activePage, setActivePage] = useState("chat");
  const [home, setHome] = useState(null);
  const [messages, setMessages] = useState([
    {
      role: "agent",
      text: "您好，我可以協助記錄用藥、血壓與基本衛教問題。醫療診斷或藥物交互作用請回診確認。"
    }
  ]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [thinking, setThinking] = useState(false);
  const [recording, setRecording] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [voiceInputMode, setVoiceInputMode] = useState("mandarin");
  const [demoRecordedAt, setDemoRecordedAt] = useState(() => formatLocalDateTimeInput());
  const [voiceStatus, setVoiceStatus] = useState({ mode: "華語", asr: "waiting", tts: "waiting" });
  const [reminderNotes, setReminderNotes] = useState({});
  const [patientPersona, setPatientPersona] = useState("");
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);

  async function loadHome() {
    const data = await api(`/api/patient/home/${account.id}`);
    setHome(data);
    setPatientPersona(data.patient.persona_summary || "");
  }

  useEffect(() => {
    loadHome().catch(console.error);
  }, [account.id]);

  async function sendText(event) {
    event?.preventDefault();
    if (!text.trim() || busy) return;
    const outgoing = text.trim();
    setText("");
    setMessages((items) => [...items, { role: "patient", text: outgoing }]);
    setBusy(true);
    setThinking(true);
    try {
      const data = await api("/api/patient/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ account_id: account.id, patient_id: patientId, text_message: outgoing })
      });
      setMessages((items) => [...items, { role: "agent", text: data.agent_response, sources: data.sources || [] }]);
    } catch (error) {
      setMessages((items) => [...items, { role: "agent error", text: error.message }]);
    } finally {
      setThinking(false);
      setBusy(false);
    }
  }

  async function startRecording() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const recorder = new MediaRecorder(stream);
    chunksRef.current = [];
    recorder.ondataavailable = (event) => chunksRef.current.push(event.data);
    recorder.onstop = () => {
      stream.getTracks().forEach((track) => track.stop());
      submitVoice();
    };
    mediaRecorderRef.current = recorder;
    recorder.start();
    setRecording(true);
  }

  function stopRecording() {
    mediaRecorderRef.current?.stop();
    setRecording(false);
  }

  async function submitVoice() {
    setBusy(true);
    setThinking(true);
    const blob = new Blob(chunksRef.current, { type: "audio/webm" });
    const formData = new FormData();
    formData.append("account_id", String(account.id));
    formData.append("patient_id", String(patientId));
    formData.append("asr_profile", voiceInputMode);
    formData.append("demo_recorded_at", demoRecordedAt);
    formData.append("audio_file", blob, "patient-voice.webm");
    try {
      const data = await api("/api/patient/voice", { method: "POST", body: formData });
      setTranscript(data.transcribed_text);
      setMessages((items) => [
        ...items,
        { role: "patient", text: data.transcribed_text },
        { role: "agent", text: data.agent_response_text, sources: data.sources || [] }
      ]);
      if (data.agent_response_audio_url) {
        new Audio(data.agent_response_audio_url).play();
      } else if (data.tts_source === "browser_fallback") {
        speakWithBrowser(data.agent_response_text);
      }
      setVoiceStatus({
        mode: voiceInputMode === "taigi" ? "台語" : "華語",
        asr: describeVoiceSource(data.asr_source, data.asr_fallback_trace),
        tts: describeVoiceSource(data.tts_source, data.tts_fallback_trace)
      });
    } catch (error) {
      setMessages((items) => [...items, { role: "agent error", text: error.message }]);
    } finally {
      setThinking(false);
      setBusy(false);
    }
  }

  async function submitMedicationCheckIn(reminder, status) {
    setBusy(true);
    try {
      await api("/api/patient/medication-check-in", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          account_id: account.id,
          patient_id: patientId,
          reminder_id: reminder.id,
          status,
          note: reminderNotes[reminder.id] || ""
        })
      });
      setReminderNotes((items) => ({ ...items, [reminder.id]: "" }));
      await loadHome();
      setMessages((items) => [
        ...items,
        {
          role: "agent",
          text: `已記錄 ${reminder.medication_name} 的用藥回報。`
        }
      ]);
    } catch (error) {
      setMessages((items) => [...items, { role: "agent error", text: error.message }]);
    } finally {
      setBusy(false);
    }
  }

  async function savePatientPersona() {
    setBusy(true);
    try {
      const data = await api(`/api/patient/profile/${account.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ persona_summary: patientPersona })
      });
      setHome(data);
      setPatientPersona(data.patient.persona_summary || "");
    } finally {
      setBusy(false);
    }
  }

  const medicationWorkspace = useMemo(
    () => buildMedicationWorkspace({
      doctors: home?.doctors || [],
      visits: home?.latest_visit ? [home.latest_visit] : [],
      medication_reminders: home?.medication_reminders || []
    }),
    [home]
  );

  return (
    <section className="workspace patient-workspace">
      <header className="topbar">
        <div>
          <p>Patient View</p>
          <h1>{home?.patient?.name || account.display_name} 的照護對話</h1>
        </div>
        <div className="status-pill">
          <AudioLines size={16} /> STT/TTS cascade
        </div>
      </header>

      <PageTabs
        active={activePage}
        onChange={setActivePage}
        items={[
          ["chat", "聊天"],
          ["medications", "用藥"],
          ["persona", "Persona"]
        ]}
      />

      {activePage === "chat" && (
        <div className="chat-layout">
          <section className="chat-panel">
            <div className="chat-feed">
              {messages.map((message, index) => (
                <article className={`bubble ${message.role.replace(" ", "-")}`} key={`${message.role}-${index}`}>
                  {message.text}
                  {!!message.sources?.length && (
                    <div className="source-chip-row">
                      {message.sources.map((source) => (
                        <span className="source-chip" key={source}>{source}</span>
                      ))}
                    </div>
                  )}
                </article>
              ))}
              {thinking && (
                <article className="bubble agent thinking-bubble">
                  <span>MedBuddy 正在思考</span>
                  <span className="thinking-dots" aria-hidden="true">
                    <i />
                    <i />
                    <i />
                  </span>
                </article>
              )}
            </div>
            <form className="composer" onSubmit={sendText}>
              <input
                value={text}
                onChange={(event) => setText(event.target.value)}
                placeholder="輸入用藥、血壓或衛教問題"
                disabled={busy}
              />
              <button type="submit" title="Send message" disabled={busy || !text.trim()}>
                <Send size={18} />
              </button>
              <button
                type="button"
                title={recording ? "Stop recording" : "Start recording"}
                className={recording ? "danger" : ""}
                onClick={recording ? stopRecording : startRecording}
                disabled={busy}
              >
                {recording ? <Square size={18} /> : <Mic size={18} />}
              </button>
            </form>
          </section>
          <aside className="info-panel">
            <div className="metric voice-mode-metric">
              <AudioLines size={20} />
              <div>
                <span>Voice input</span>
                <div className="segmented-control" aria-label="Voice input language">
                  <button
                    className={voiceInputMode === "mandarin" ? "active" : ""}
                    onClick={() => setVoiceInputMode("mandarin")}
                    type="button"
                  >
                    華語
                  </button>
                  <button
                    className={voiceInputMode === "taigi" ? "active" : ""}
                    onClick={() => setVoiceInputMode("taigi")}
                    type="button"
                  >
                    台語
                  </button>
                </div>
              </div>
            </div>
            <div className="metric">
              <Activity size={20} />
              <div>
                <span>Demo recorded time</span>
                <input
                  className="compact-datetime-input"
                  type="datetime-local"
                  value={demoRecordedAt}
                  onChange={(event) => setDemoRecordedAt(event.target.value)}
                />
              </div>
            </div>
            <div className="metric">
              <Activity size={20} />
              <div>
                <span>Latest voice transcript</span>
                <strong>{transcript || "等待錄音"}</strong>
              </div>
            </div>
            <div className="metric">
              <AudioLines size={20} />
              <div>
                <span>Voice pipeline</span>
                <strong>{voiceStatus.mode} · STT {voiceStatus.asr} · TTS {voiceStatus.tts}</strong>
              </div>
            </div>
            <div className="metric">
              <UsersRound size={20} />
              <div>
                <span>Care team</span>
                <strong>{(home?.doctors || []).map((doctor) => doctor.name).join("、") || "Loading"}</strong>
              </div>
            </div>
          </aside>
        </div>
      )}

      {activePage === "medications" && (
        <div className="medication-page-grid">
          <section className="panel medication-workspace">
            <h2>整合用藥區</h2>
            {medicationWorkspace.map((item, index) => (
              <MedicationComprehensionCard item={item} itemKey={`${item.name}-${item.source}-${index}`} key={`${item.name}-${item.source}-${index}`} />
            ))}
          </section>
          <aside className="info-panel">
            <MedicationReminderPanel
              reminders={home?.medication_reminders || []}
              checkIns={home?.medication_check_ins || []}
              notes={reminderNotes}
              setNotes={setReminderNotes}
              onCheckIn={submitMedicationCheckIn}
              busy={busy}
            />
          </aside>
        </div>
      )}

      {activePage === "persona" && (
        <div className="profile-grid">
          <section className="panel profile-panel">
            <h2>我的 Persona</h2>
            <textarea value={patientPersona} onChange={(event) => setPatientPersona(event.target.value)} />
            <button className="primary-action" onClick={savePatientPersona} disabled={busy}>
              Save Persona
            </button>
          </section>
          <section className="panel profile-panel">
            <h2>我的照護團隊</h2>
            {(home?.doctors || []).map((doctor) => (
              <article className="persona-card" key={doctor.id}>
                <strong>{doctor.name} · {doctor.specialty}</strong>
                <span>{doctor.clinic_name}</span>
                <p>{doctor.persona_summary}</p>
              </article>
            ))}
          </section>
        </div>
      )}
    </section>
  );
}

function MedicationReminderPanel({ reminders, checkIns, notes, setNotes, onCheckIn, busy }) {
  return (
    <section className="reminder-panel">
      <div className="reminder-heading">
        <BellRing size={20} />
        <div>
          <span>Medication reminders</span>
          <strong>今日用藥提醒</strong>
        </div>
      </div>
      {reminders.map((reminder) => {
        const latest = latestCheckInFor(reminder.id, checkIns);
        const comprehension = describeMedicationComprehension(reminder);
        return (
          <article className="reminder-card" key={reminder.id}>
            <div className="reminder-title">
              <strong>{reminder.scheduled_time} · {reminder.medication_name}</strong>
              <span>{reminder.dose}</span>
            </div>
            <p>{reminder.instructions}</p>
            <div className="comprehension-grid compact">
              <div><span>用途</span><strong>{comprehension.purpose}</strong></div>
              <div><span>時間</span><strong>{comprehension.timing}</strong></div>
              <div><span>紀錄</span><strong>{comprehension.log}</strong></div>
            </div>
            {latest && (
              <small className={`checkin-status ${latest.status}`}>
                今日狀態：{formatStatus(latest.status)}{latest.note ? ` · ${latest.note}` : ""}
              </small>
            )}
            <textarea
              value={notes[reminder.id] || ""}
              onChange={(event) => setNotes((items) => ({ ...items, [reminder.id]: event.target.value }))}
              placeholder="備註，例如：有點頭暈、血壓 136/80"
            />
            <div className="reminder-actions">
              <button onClick={() => onCheckIn(reminder, "taken")} disabled={busy} title="Taken">
                <CheckCircle2 size={16} /> 已吃
              </button>
              <button onClick={() => onCheckIn(reminder, "missed")} disabled={busy} title="Missed">
                <XCircle size={16} /> 未吃
              </button>
              <button onClick={() => onCheckIn(reminder, "later")} disabled={busy} title="Later">
                稍後
              </button>
            </div>
          </article>
        );
      })}
    </section>
  );
}

function MedicationComprehensionCard({ item, itemKey }) {
  const comprehension = describeMedicationComprehension(item);
  return (
    <article className="medication-row-card" key={itemKey}>
      <div>
        <strong>{item.name}</strong>
        <span>{item.dose} · {item.frequency || item.scheduledTime} · {item.timing || item.instructions}</span>
      </div>
      <div className="comprehension-grid">
        <div><span>用途</span><strong>{comprehension.purpose}</strong></div>
        <div><span>時間</span><strong>{comprehension.timing}</strong></div>
        <div><span>紀錄</span><strong>{comprehension.log}</strong></div>
      </div>
      <small>{item.sortLabel} · {item.doctorName || "Unscoped"} · {item.source}</small>
    </article>
  );
}

function PageTabs({ active, onChange, items }) {
  return (
    <div className="page-tabs">
      {items.map(([id, label]) => (
        <button className={active === id ? "active" : ""} key={id} onClick={() => onChange(id)}>
          {label}
        </button>
      ))}
    </div>
  );
}

function DoctorView({ account }) {
  const [activePage, setActivePage] = useState("workbench");
  const [dashboard, setDashboard] = useState(null);
  const [selectedPatientId, setSelectedPatientId] = useState(null);
  const [patientDashboard, setPatientDashboard] = useState(null);
  const [summary, setSummary] = useState("");
  const [busy, setBusy] = useState(false);
  const [doctorPersona, setDoctorPersona] = useState("");
  const [form, setForm] = useState({
    visit_date: "2026-06-07",
    status_notes: "血壓穩定，需持續追蹤居家紀錄。",
    doctor_orders: "請每天早上飯後服藥，晚間量血壓並記錄。若持續頭暈、胸悶或血壓明顯異常，請回診或聯絡診所。"
  });
  const [medicationRows, setMedicationRows] = useState([
    { name: "Amlodipine", dose: "5mg", frequency: "每日一次", timing: "早上飯後" }
  ]);

  async function loadDashboard() {
    const data = await api(`/api/doctor/dashboard/${account.id}`);
    setDashboard(data);
    setDoctorPersona(data.doctor.persona_summary || "");
    const firstPatientId = data.patients[0]?.patient?.id;
    setSelectedPatientId((current) => current || firstPatientId || null);
  }

  async function loadPatient(patientId) {
    if (!patientId) return;
    const data = await api(`/api/doctor/patient/${patientId}?account_id=${account.id}`);
    setPatientDashboard(data);
  }

  useEffect(() => {
    loadDashboard().catch(console.error);
  }, [account.id]);

  useEffect(() => {
    loadPatient(selectedPatientId).catch(console.error);
    setSummary("");
  }, [selectedPatientId]);

  const latestMedication = useMemo(
    () => formatMedication(patientDashboard?.latest_visit?.medications),
    [patientDashboard]
  );

  const medicationWorkspace = useMemo(
    () => buildMedicationWorkspace(patientDashboard),
    [patientDashboard]
  );

  async function saveVisit(event) {
    event.preventDefault();
    if (!selectedPatientId) return;
    setBusy(true);
    try {
      await api("/api/doctor/visit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          account_id: account.id,
          patient_id: selectedPatientId,
          doctor_id: account.doctor_id,
          ...form,
          medications: JSON.stringify(medicationRows.filter((row) => row.name.trim()))
        })
      });
      await loadPatient(selectedPatientId);
      await loadDashboard();
    } finally {
      setBusy(false);
    }
  }

  async function generateSummary() {
    if (!selectedPatientId) return;
    setBusy(true);
    try {
      const data = await api(`/api/doctor/summary/${selectedPatientId}?account_id=${account.id}`);
      setSummary(data.markdown_summary);
    } finally {
      setBusy(false);
    }
  }

  async function saveDoctorPersona() {
    setBusy(true);
    try {
      const data = await api(`/api/doctor/profile/${account.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ persona_summary: doctorPersona })
      });
      setDashboard(data);
      setDoctorPersona(data.doctor.persona_summary || "");
    } finally {
      setBusy(false);
    }
  }

  async function deleteInteractionLog(logId) {
    if (!selectedPatientId) return;
    setPatientDashboard((current) => current
      ? {
          ...current,
          recent_interactions: current.recent_interactions.filter((log) => log.id !== logId)
        }
      : current
    );
    setBusy(true);
    try {
      await api(`/api/doctor/interaction/${logId}?account_id=${account.id}`, { method: "DELETE" });
      await loadPatient(selectedPatientId);
      await loadDashboard();
    } catch (error) {
      if (!error.message.includes("404")) {
        await loadPatient(selectedPatientId);
        throw error;
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="workspace doctor-workspace">
      <header className="topbar">
        <div>
          <p>Doctor View</p>
          <h1>{dashboard?.doctor?.name || account.display_name} 的病患管理</h1>
          <span className="persona-line">{dashboard?.doctor?.persona_summary}</span>
        </div>
        <button className="primary-action" onClick={generateSummary} disabled={busy || !selectedPatientId}>
          <FileText size={18} /> Generate Summary
        </button>
      </header>

      <PageTabs
        active={activePage}
        onChange={setActivePage}
        items={[
          ["workbench", "上班工作台"],
          ["overview", "用戶概況"],
          ["profile", "我的介紹"]
        ]}
      />

      {activePage === "workbench" && (
      <div className="doctor-grid">
        <section className="panel patient-list-panel">
          <h2>Patient List</h2>
          {(dashboard?.patients || []).map((item) => (
            <button
              className={`patient-list-item ${item.patient.id === selectedPatientId ? "selected" : ""}`}
              key={item.patient.id}
              onClick={() => setSelectedPatientId(item.patient.id)}
            >
              <strong>{item.patient.name}</strong>
              <span>{item.patient.main_condition}</span>
              <small>{item.relationship_label}</small>
            </button>
          ))}
        </section>

        <section className="panel patient-card">
          <h2>{patientDashboard?.patient?.name || "Select patient"}</h2>
          <dl>
            <div><dt>Age/Gender</dt><dd>{patientDashboard?.patient?.age} / {patientDashboard?.patient?.gender}</dd></div>
            <div><dt>Main Condition</dt><dd>{patientDashboard?.patient?.main_condition}</dd></div>
            <div className="persona-highlight"><dt>Patient Persona</dt><dd>{patientDashboard?.patient?.persona_summary || "尚未建立"}</dd></div>
            <div><dt>Care Team</dt><dd>{(patientDashboard?.doctors || []).map((doctor) => doctor.name).join("、")}</dd></div>
            <div><dt>Medication</dt><dd>{latestMedication}</dd></div>
          </dl>
        </section>

        <form className="panel visit-form" onSubmit={saveVisit}>
          <div className="section-title-row">
            <h2>Visit Record</h2>
            <span>{patientDashboard?.patient?.name ? `For ${patientDashboard.patient.name}` : "Select patient first"}</span>
          </div>
          <div className="kv-grid">
            <label>
              Patient
              <input value={patientDashboard?.patient?.name || ""} readOnly />
            </label>
            <label>
              Doctor scope
              <input value={dashboard?.doctor ? `${dashboard.doctor.name} · ${dashboard.doctor.specialty}` : ""} readOnly />
            </label>
            <label>
              Visit date
              <input type="date" value={form.visit_date} onChange={(event) => setForm({ ...form, visit_date: event.target.value })} />
            </label>
          </div>
          <label>
            Status notes
            <textarea value={form.status_notes} onChange={(event) => setForm({ ...form, status_notes: event.target.value })} />
          </label>
          <label>
            Doctor orders
            <textarea value={form.doctor_orders} onChange={(event) => setForm({ ...form, doctor_orders: event.target.value })} />
          </label>
          <MedicationRows rows={medicationRows} setRows={setMedicationRows} />
          <button className="primary-action" disabled={busy || !selectedPatientId}>
            <ClipboardPlus size={18} /> Save Visit
          </button>
        </form>

        <section className="panel summary-panel">
          <h2>Doctor-ready Summary</h2>
          <div className="markdown-body">
            {summary ? <ReactMarkdown>{summary}</ReactMarkdown> : <p>Generate a one-page clinical handoff summary.</p>}
          </div>
        </section>
      </div>
      )}

      {activePage === "overview" && (
        <div className="overview-grid">
          <section className="panel patient-list-panel">
            <h2>All Patients</h2>
            {(dashboard?.patients || []).map((item) => (
              <button
                className={`patient-list-item ${item.patient.id === selectedPatientId ? "selected" : ""}`}
                key={item.patient.id}
                onClick={() => setSelectedPatientId(item.patient.id)}
              >
                <strong>{item.patient.name}</strong>
                <span>{item.patient.main_condition}</span>
                <small>{item.relationship_label}</small>
              </button>
            ))}
          </section>
          <section className="panel patient-card">
            <h2>{patientDashboard?.patient?.name || "Select patient"}</h2>
            <dl>
              <div><dt>Age/Gender</dt><dd>{patientDashboard?.patient?.age} / {patientDashboard?.patient?.gender}</dd></div>
              <div><dt>Main Condition</dt><dd>{patientDashboard?.patient?.main_condition}</dd></div>
              <div className="persona-highlight"><dt>Patient Persona</dt><dd>{patientDashboard?.patient?.persona_summary || "尚未建立"}</dd></div>
              <div><dt>Care Team</dt><dd>{(patientDashboard?.doctors || []).map((doctor) => `${doctor.name}（${doctor.specialty}）`).join("、")}</dd></div>
            </dl>
          </section>
          <section className="panel medication-workspace">
            <h2>Medication Workspace</h2>
            {medicationWorkspace.length ? (
              medicationWorkspace.map((item, index) => (
                <MedicationComprehensionCard item={item} itemKey={`${item.name}-${item.doctorName}-${index}`} key={`${item.name}-${item.doctorName}-${index}`} />
              ))
            ) : (
              <p className="empty-state">尚無用藥或提醒資料。</p>
            )}
          </section>
          <section className="panel log-panel">
            <h2>Recent Interaction Logs</h2>
            {(patientDashboard?.recent_interactions || []).map((log) => (
              <article className="log-row" key={log.id}>
                <div className="log-row-header">
                  <span>{new Date(log.timestamp).toLocaleString()}</span>
                  <button
                    className="icon-danger-button"
                    disabled={busy}
                    onClick={() => deleteInteractionLog(log.id)}
                    title="Delete interaction log"
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
                <p>{log.user_message}</p>
                <small>{log.extracted_adherence_event ? "Adherence event" : "General"}</small>
              </article>
            ))}
          </section>
          <section className="panel checkin-panel">
            <h2>Medication Check-ins</h2>
            {(patientDashboard?.medication_check_ins || []).length ? (
              patientDashboard.medication_check_ins.map((item) => (
                <article className="log-row" key={item.id}>
                  <span>{new Date(item.created_at).toLocaleString()}</span>
                  <p>{item.reminder.medication_name} · {formatStatus(item.status)}</p>
                  <small>{item.note || "No note"}</small>
                </article>
              ))
            ) : (
              <p className="empty-state">目前沒有用藥回報。病人回報後會出現在這裡。</p>
            )}
          </section>
        </div>
      )}

      {activePage === "profile" && (
        <div className="profile-grid">
          <section className="panel profile-panel">
            <h2>我的醫師介紹</h2>
            <dl>
              <div><dt>Name</dt><dd>{dashboard?.doctor?.name}</dd></div>
              <div><dt>Specialty</dt><dd>{dashboard?.doctor?.specialty}</dd></div>
              <div><dt>Clinic</dt><dd>{dashboard?.doctor?.clinic_name}</dd></div>
            </dl>
            <textarea value={doctorPersona} onChange={(event) => setDoctorPersona(event.target.value)} />
            <button className="primary-action" onClick={saveDoctorPersona} disabled={busy}>
              Save Persona
            </button>
          </section>
          <section className="panel profile-panel">
            <h2>患者會看到什麼</h2>
            <article className="persona-card">
              <strong>{dashboard?.doctor?.name} · {dashboard?.doctor?.specialty}</strong>
              <span>{dashboard?.doctor?.clinic_name}</span>
              <p>{doctorPersona}</p>
            </article>
          </section>
        </div>
      )}
    </section>
  );
}

function CaregiverView({ account }) {
  const [dashboard, setDashboard] = useState(null);
  const [selectedPatientId, setSelectedPatientId] = useState(null);

  async function loadDashboard() {
    const data = await api(`/api/caregiver/dashboard/${account.id}`);
    setDashboard(data);
    setSelectedPatientId((current) => current || data.patients[0]?.patient?.id || null);
  }

  useEffect(() => {
    loadDashboard().catch(console.error);
  }, [account.id]);

  const selected = (dashboard?.patients || []).find((item) => item.patient.id === selectedPatientId);
  const medicationWorkspace = useMemo(
    () =>
      selected
        ? buildMedicationWorkspace({
            doctors: selected.doctors,
            visits: selected.latest_visits,
            medication_reminders: selected.medication_reminders
          })
        : [],
    [selected]
  );

  return (
    <section className="workspace caregiver-workspace">
      <header className="topbar">
        <div>
          <p>Caregiver View</p>
          <h1>{account.display_name} 的照護觀測區</h1>
          <span className="persona-line">僅顯示照護摘要、醫囑、用藥與異常追蹤，不顯示完整病患聊天內容。</span>
        </div>
      </header>

      <div className="overview-grid">
        <section className="panel patient-list-panel">
          <h2>Care Recipients</h2>
          {(dashboard?.patients || []).map((item) => (
            <button
              className={`patient-list-item ${item.patient.id === selectedPatientId ? "selected" : ""}`}
              key={item.patient.id}
              onClick={() => setSelectedPatientId(item.patient.id)}
            >
              <strong>{item.patient.name}</strong>
              <span>{item.patient.main_condition}</span>
              <small>{item.relationship_label}</small>
            </button>
          ))}
        </section>

        <section className="panel caregiver-summary-panel">
          <h2>{selected?.patient?.name || "Select patient"}</h2>
          {selected ? (
            <>
              <div className="summary-metric">
                <strong>吃藥狀況概覽</strong>
                <span>{selected.adherence_overview}</span>
              </div>
              <div className="summary-metric">
                <strong>回診概覽</strong>
                <span>{selected.follow_up_overview}</span>
              </div>
              <div className="summary-metric">
                <strong>異常情況追蹤</strong>
                <span>{selected.flagged_issue_overview}</span>
              </div>
              <div className="summary-metric">
                <strong>病患 Persona</strong>
                <span>{selected.patient.persona_summary}</span>
              </div>
            </>
          ) : (
            <p className="empty-state">尚無照護對象。</p>
          )}
        </section>

        <section className="panel profile-panel">
          <h2>醫師與醫囑</h2>
          {(selected?.doctors || []).map((doctor) => (
            <article className="persona-card" key={doctor.id}>
              <strong>{doctor.name} · {doctor.specialty}</strong>
              <span>{doctor.clinic_name}</span>
              <p>{doctor.persona_summary}</p>
            </article>
          ))}
          {(selected?.latest_visits || []).map((visit) => (
            <article className="log-row" key={visit.id}>
              <span>{visit.visit_date}</span>
              <p>{visit.doctor_orders}</p>
              <small>{formatMedication(visit.medications)}</small>
            </article>
          ))}
        </section>

        <section className="panel medication-workspace">
          <h2>用藥與提醒</h2>
          {medicationWorkspace.map((item, index) => (
            <MedicationComprehensionCard item={item} itemKey={`${item.name}-${item.source}-${index}`} key={`${item.name}-${item.source}-${index}`} />
          ))}
        </section>

        <section className="panel checkin-panel">
          <h2>近期用藥回報</h2>
          {(selected?.medication_check_ins || []).length ? (
            selected.medication_check_ins.map((item) => (
              <article className="log-row" key={item.id}>
                <span>{new Date(item.created_at).toLocaleString()}</span>
                <p>{item.reminder.medication_name} · {formatStatus(item.status)}</p>
                <small>{item.note || "No note"}</small>
              </article>
            ))
          ) : (
            <p className="empty-state">目前沒有用藥回報。</p>
          )}
        </section>
      </div>
    </section>
  );
}

function MedicationRows({ rows, setRows }) {
  function updateRow(index, key, value) {
    setRows((items) => items.map((item, itemIndex) => (itemIndex === index ? { ...item, [key]: value } : item)));
  }

  function addRow() {
    setRows((items) => [...items, { name: "", dose: "", frequency: "", timing: "" }]);
  }

  function removeRow(index) {
    setRows((items) => items.filter((_item, itemIndex) => itemIndex !== index));
  }

  return (
    <section className="medication-editor">
      <div className="section-title-row">
        <h2>Medications</h2>
        <button type="button" onClick={addRow}>Add</button>
      </div>
      {rows.map((row, index) => (
        <div className="medication-edit-row" key={index}>
          <input placeholder="Name" value={row.name} onChange={(event) => updateRow(index, "name", event.target.value)} />
          <input placeholder="Dose" value={row.dose} onChange={(event) => updateRow(index, "dose", event.target.value)} />
          <input placeholder="Frequency" value={row.frequency} onChange={(event) => updateRow(index, "frequency", event.target.value)} />
          <input placeholder="Timing" value={row.timing} onChange={(event) => updateRow(index, "timing", event.target.value)} />
          <button type="button" onClick={() => removeRow(index)} disabled={rows.length === 1}>Remove</button>
        </div>
      ))}
    </section>
  );
}

function latestCheckInFor(reminderId, checkIns) {
  const today = new Date().toISOString().slice(0, 10);
  return checkIns.find((item) => item.reminder_id === reminderId && item.taken_date === today);
}

function formatStatus(status) {
  return {
    taken: "已吃藥",
    missed: "未吃藥",
    later: "稍後提醒"
  }[status] || status;
}

function buildMedicationWorkspace(patientDashboard) {
  if (!patientDashboard) return [];
  const doctorsById = Object.fromEntries((patientDashboard.doctors || []).map((doctor) => [doctor.id, doctor]));
  const visitItems = (patientDashboard.visits || []).flatMap((visit) =>
    parseMedications(visit.medications).map((medication) => ({
      name: medication.name,
      dose: medication.dose,
      frequency: medication.frequency,
      timing: medication.timing,
      doctorName: doctorsById[visit.doctor_id]?.name,
      source: "Visit prescription",
      sortLabel: medication.timing || visit.visit_date,
      sortValue: medicationSortValue(medication.timing || visit.visit_date)
    }))
  );
  const reminderItems = (patientDashboard.medication_reminders || []).map((reminder) => ({
    name: reminder.medication_name,
    dose: reminder.dose,
    scheduledTime: reminder.scheduled_time,
    instructions: reminder.instructions,
    doctorName: doctorsById[reminder.doctor_id]?.name,
    source: "Reminder",
    sortLabel: reminder.scheduled_time,
    sortValue: medicationSortValue(reminder.scheduled_time)
  }));
  return dedupeMedicationItems([...visitItems, ...reminderItems])
    .sort((a, b) => a.sortValue - b.sortValue || a.name.localeCompare(b.name));
}

function dedupeMedicationItems(items) {
  const byMedication = new Map();
  for (const item of items) {
    const key = `${String(item.name || "").trim().toLowerCase()}|${String(item.dose || "").trim().toLowerCase()}`;
    const current = byMedication.get(key);
    if (!current || medicationDisplayPriority(item) < medicationDisplayPriority(current)) {
      byMedication.set(key, item);
    }
  }
  return Array.from(byMedication.values());
}

function medicationDisplayPriority(item) {
  if (item.source === "Reminder") return 0;
  if (item.source === "Visit prescription") return 1;
  return 2;
}

function medicationSortValue(value = "") {
  const normalized = String(value);
  const timeMatch = normalized.match(/(\d{1,2}):(\d{2})/);
  if (timeMatch) return Number(timeMatch[1]) * 60 + Number(timeMatch[2]);
  if (normalized.includes("早")) return 8 * 60;
  if (normalized.includes("午")) return 12 * 60;
  if (normalized.includes("晚")) return 20 * 60;
  if (normalized.includes("睡")) return 22 * 60;
  return 24 * 60;
}

function parseMedications(medications) {
  if (!medications) return [];
  try {
    const parsed = JSON.parse(medications);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function formatMedication(medications) {
  if (!medications) return "No medication recorded";
  const parsed = parseMedications(medications);
  return parsed.length ? parsed.map((item) => `${item.name} ${item.dose} ${item.frequency}`).join(", ") : medications;
}

createRoot(document.getElementById("root")).render(<App />);
