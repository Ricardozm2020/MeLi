import { useEffect, useState } from "react";
import { health } from "./api";
import { detectLocale, strings } from "./i18n";
import { type ChatItem, type ContextItem, mock } from "./mock";

const locale = detectLocale();
const t = strings[locale];
const data = mock[locale];

function Avatar({ id, size = 36 }: { id: string; size?: number }) {
  const p = data.participants[id];
  return (
    <span className={`avatar ${p.kind} av-${id}`} style={{ width: size, height: size, fontSize: Math.round(size * 0.36) }}>
      {p.avatar}
    </span>
  );
}

function Chip({ level }: { level: number }) {
  return <span className={`chip s${level}`}>{t.sensitivity[level]}</span>;
}

function ContextRow({ item }: { item: ContextItem }) {
  return (
    <li>
      <Chip level={item.sensitivity} />
      <span className="ctx-content">{item.content}</span>
      <span className="ctx-source">{item.source}</span>
    </li>
  );
}

function ChatEntry({ item }: { item: ChatItem }) {
  if (item.kind === "context") {
    return (
      <div className="context-card">
        <div className="context-head">
          <span className="shield">◆</span>
          <div>
            <div className="context-title">{t.gatewayTo(data.participants[item.recipient].name)}</div>
            <div className="context-task">
              {t.task}: {item.task}
            </div>
          </div>
        </div>
        <div className="context-group">
          <div className="group-label">{t.willShare}</div>
          <ul>{item.shared.map((i) => <ContextRow key={i.id} item={i} />)}</ul>
        </div>
        <div className="context-group pending">
          <div className="group-label">{t.needsApproval}</div>
          <ul>{item.pending.map((i) => <ContextRow key={i.id} item={i} />)}</ul>
        </div>
        <div className="context-group withheld">
          <div className="group-label">{t.neverLeaves}</div>
          <ul>{item.withheld.map((i) => <ContextRow key={i.id} item={i} />)}</ul>
        </div>
        <div className="context-actions">
          <button className="primary">{t.approve}</button>
          <button>{t.sendAllowed}</button>
          <span className="audit-note">{t.auditNote}</span>
        </div>
      </div>
    );
  }
  const p = data.participants[item.sender];
  const mine = item.sender === "me";
  return (
    <div className={`msg ${mine ? "mine" : ""}`}>
      {!mine && <Avatar id={item.sender} />}
      <div className="bubble-wrap">
        {!mine && (
          <div className="msg-meta">
            {p.name}
            {p.kind === "agent" && <span className="agent-tag">Agent</span>}
            <span className="time">{item.time}</span>
          </div>
        )}
        <div className="bubble">{item.body}</div>
      </div>
    </div>
  );
}

export function App() {
  const [core, setCore] = useState<"on" | "off" | "wait">("wait");

  useEffect(() => {
    document.documentElement.lang = locale === "zh" ? "zh-CN" : "en";
    health()
      .then(() => setCore("on"))
      .catch(() => setCore("off"));
  }, []);

  const room = data.rooms[0];

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <img src="/logo.svg" alt="" width={28} height={28} />
          <span>MeLi</span>
        </div>
        <nav className="nav">
          {t.nav.map((n, i) => (
            <a key={n} className={i === 0 ? "active" : ""}>
              {n}
            </a>
          ))}
        </nav>
        <div className="section-label">{t.rooms}</div>
        <ul className="rooms">
          {data.rooms.map((r) => (
            <li key={r.id} className={r.active ? "active" : ""}>
              <span className="room-name">{r.name}</span>
              {r.unread > 0 && <span className="badge">{r.unread}</span>}
            </li>
          ))}
        </ul>
        <div className="e2ee">
          <span className="dot" /> {t.e2ee}
        </div>
        <div className={`core-status ${core}`}>{t.core[core]}</div>
      </aside>

      <main className="room">
        <header className="room-head">
          <div>
            <div className="room-title">{room.name}</div>
            <div className="room-sub">{t.roomSub}</div>
          </div>
          <div className="members">
            {room.members.map((m) => (
              <Avatar key={m} id={m} size={28} />
            ))}
          </div>
        </header>
        <div className="timeline">
          {data.chat.map((c) => (
            <ChatEntry key={c.id} item={c} />
          ))}
        </div>
        <footer className="composer">
          <span className="placeholder">{t.composer}</span>
          <button className="primary">{t.send}</button>
        </footer>
      </main>

      <aside className="inspector">
        <section>
          <div className="panel-head">
            <span>{t.remembers}</span>
            <a>{t.all}</a>
          </div>
          <ul className="memories">
            {data.memories.map((m) => (
              <li key={m.id}>
                <div className="memory-text">{m.content}</div>
                <div className="memory-meta">
                  <Chip level={m.sensitivity} />
                  <span>
                    {t.source}: {m.source}
                  </span>
                  <span className="memory-actions">{t.editDelete}</span>
                </div>
              </li>
            ))}
          </ul>
        </section>
        <section>
          <div className="panel-head">
            <span>{t.recent}</span>
            <a>{t.auditLink}</a>
          </div>
          <ul className="audit">
            {data.audit.map((a) => (
              <li key={a.id}>
                <div className="audit-top">
                  <strong>{a.recipient}</strong>
                  <span className="time">{a.time}</span>
                </div>
                <div className="audit-task">{a.task}</div>
                <div className="audit-counts">
                  <span className="ok">
                    {t.shared} {a.shared}
                  </span>
                  <span className="wait">
                    {t.pending} {a.pending}
                  </span>
                  <span className="no">
                    {t.blocked} {a.withheld}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </section>
      </aside>
    </div>
  );
}
