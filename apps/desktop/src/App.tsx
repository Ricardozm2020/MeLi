import { useState } from "react";
import { detectLocale, strings } from "./i18n";
import { type ChatItem, type ContextItem, type MemoryItem, mock } from "./mock";
import { CORE_URL } from "./api/client";
import { useCore } from "./useCore";

const locale = detectLocale();
const t = strings[locale];
const sample = mock[locale];
const participants = sample.participants;
// ?demo shows the sample data (used for README screenshots).
const demo = new URLSearchParams(window.location.search).has("demo");

type CardModel = Extract<ChatItem, { kind: "context" }> & {
  recipientName: string;
  redactions?: number;
  onApprove?: () => void;
  onSendAllowed?: () => void;
};

type AuditRow = {
  id: string;
  time: string;
  recipient: string;
  task: string;
  shared: number;
  pending: number;
  withheld: number;
};

function Avatar({ id, size = 36 }: { id: string; size?: number }) {
  const p = participants[id];
  return (
    <span
      className={`avatar ${p.kind} av-${id}`}
      style={{ width: size, height: size, fontSize: Math.round(size * 0.36) }}
    >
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

function ContextCard({ card }: { card: CardModel }) {
  const groups: [string, string, ContextItem[]][] = [
    ["", t.willShare, card.shared],
    ["pending", t.needsApproval, card.pending],
    ["withheld", t.neverLeaves, card.withheld],
  ];
  return (
    <div className="context-card">
      <div className="context-head">
        <span className="shield">◆</span>
        <div>
          <div className="context-title">{t.gatewayTo(card.recipientName)}</div>
          <div className="context-task">
            {t.task}: {card.task}
          </div>
        </div>
      </div>
      {groups
        .filter(([, , items]) => items.length > 0)
        .map(([cls, label, items]) => (
          <div key={label} className={`context-group ${cls}`}>
            <div className="group-label">{label}</div>
            <ul>
              {items.map((i) => (
                <ContextRow key={i.id} item={i} />
              ))}
            </ul>
          </div>
        ))}
      {card.redactions ? <div className="redaction-note">{t.redacted(card.redactions)}</div> : null}
      <div className="context-actions">
        <button className="primary" onClick={card.onApprove}>
          {t.approve}
        </button>
        <button onClick={card.onSendAllowed}>{t.sendAllowed}</button>
        <span className="audit-note">{t.auditNote}</span>
      </div>
    </div>
  );
}

function Message({ item }: { item: Extract<ChatItem, { kind: "message" }> }) {
  const p = participants[item.sender];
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

function MemoryCard({
  memory,
  onSave,
  onDelete,
}: {
  memory: MemoryItem;
  onSave?: (content: string) => void;
  onDelete?: () => void;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  if (draft !== null) {
    return (
      <li>
        <textarea className="memory-edit" value={draft} onChange={(e) => setDraft(e.target.value)} />
        <div className="memory-meta">
          <span className="memory-actions">
            <a onClick={() => (onSave?.(draft), setDraft(null))}>{t.save}</a> ·{" "}
            <a onClick={() => setDraft(null)}>{t.cancel}</a>
          </span>
        </div>
      </li>
    );
  }
  return (
    <li>
      <div className="memory-text">{memory.content}</div>
      <div className="memory-meta">
        <Chip level={memory.sensitivity} />
        <span>
          {t.source}: {memory.source}
        </span>
        <span className="memory-actions">
          <a onClick={() => setDraft(memory.content)}>{t.edit}</a> ·{" "}
          <a onClick={onDelete}>{t.delete}</a>
        </span>
      </div>
    </li>
  );
}

function clock(iso: string) {
  return new Date(iso).toLocaleTimeString(locale === "zh" ? "zh-CN" : "en", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

type View = "chat" | "memory" | "audit" | "settings";
const VIEWS: View[] = ["chat", "memory", "audit", "settings"];

function MemoryPage({ core: c }: { core: ReturnType<typeof useCore> }) {
  const [text, setText] = useState("");
  const [level, setLevel] = useState<0 | 1 | 2 | 3>(1);
  const [query, setQuery] = useState("");
  const shown = c.memories.filter((m) => m.content.toLowerCase().includes(query.toLowerCase()));
  return (
    <div className="page">
      <h1>{t.memoryTitle}</h1>
      <p className="page-intro">{t.memoryIntro}</p>
      <form
        className="add-row"
        onSubmit={(e) => {
          e.preventDefault();
          if (text.trim()) void c.addMemory(text.trim(), level).then(() => setText(""));
        }}
      >
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder={t.newMemory} />
        <select value={level} onChange={(e) => setLevel(Number(e.target.value) as 0 | 1 | 2 | 3)}>
          {t.sensitivity.map((label, i) => (
            <option key={label} value={i}>
              {label}
            </option>
          ))}
        </select>
        <button className="primary" type="submit">
          {t.addMemory}
        </button>
      </form>
      <input
        className="search"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder={t.search}
      />
      <ul className="memories page-list">
        {shown.length === 0 && <li className="empty">{t.emptyMemories}</li>}
        {shown.map((m) => (
          <MemoryCard
            key={m.id}
            memory={{
              id: m.id!,
              content: m.content,
              sensitivity: m.sensitivity as 0 | 1 | 2 | 3,
              source: m.evidence?.length ? m.evidence.join(", ") : t.manual,
            }}
            onSave={(content) => void c.updateMemory(m.id!, content)}
            onDelete={() => void c.deleteMemory(m.id!)}
          />
        ))}
      </ul>
    </div>
  );
}

function AuditPage({ core: c }: { core: ReturnType<typeof useCore> }) {
  return (
    <div className="page">
      <h1>{t.auditTitle}</h1>
      <p className="page-intro">{t.auditIntro}</p>
      {c.auditIntact !== null && (
        <div className={`chain ${c.auditIntact ? "ok" : "broken"}`}>
          {c.auditIntact ? `✓ ${t.chainOk}` : `✗ ${t.chainBroken}`}
        </div>
      )}
      <table className="audit-table">
        <thead>
          <tr>
            <th>{t.colWhen}</th>
            <th>{t.colTo}</th>
            <th>{t.colTask}</th>
            <th>{t.shared}</th>
            <th>{t.pending}</th>
            <th>{t.blocked}</th>
          </tr>
        </thead>
        <tbody>
          {c.audit.map((a, i) => (
            <tr key={i}>
              <td>{new Date(a.at!).toLocaleString(locale === "zh" ? "zh-CN" : "en")}</td>
              <td>{a.recipient}</td>
              <td>{a.task}</td>
              <td className="ok">{a.shared.length}</td>
              <td className="wait">{a.pending_approval.length}</td>
              <td className="no">{a.withheld.length}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {c.audit.length === 0 && <p className="empty">{t.emptyAudit}</p>}
    </div>
  );
}

function SettingsPage({ core: c }: { core: ReturnType<typeof useCore> }) {
  const rows: [string, string][] = [
    [t.coreUrl, `${CORE_URL} · ${t.core[c.status]}`],
    [t.dataKey, t.dataKeyValue],
    [t.language, locale === "zh" ? "简体中文" : "English"],
  ];
  return (
    <div className="page">
      <h1>{t.settingsTitle}</h1>
      <dl className="settings">
        {rows.map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export function App() {
  const coreState = useCore();
  const [view, setView] = useState<View>("chat");
  const live = !demo && coreState.status === "on";
  const statusKey = demo ? "on" : coreState.status;

  const toItem = (i: { id?: string; content: string; sensitivity: number; source: string }) =>
    ({
      ...i,
      id: i.id ?? i.content,
      sensitivity: i.sensitivity as 0 | 1 | 2 | 3,
      source: i.source.startsWith("memory:") ? t.memorySource : i.source,
    }) as ContextItem;

  const memories: (MemoryItem & { live?: boolean })[] = live
    ? coreState.memories.map((m) => ({
        id: m.id!,
        content: m.content,
        sensitivity: m.sensitivity as 0 | 1 | 2 | 3,
        source: m.evidence?.length ? m.evidence.join(", ") : t.manual,
        live: true,
      }))
    : sample.memories;

  const audit: AuditRow[] = live
    ? coreState.audit.slice(0, 6).map((a, n) => ({
        id: String(n),
        time: clock(a.at!),
        recipient: a.recipient,
        task: a.task,
        shared: a.shared.length,
        pending: a.pending_approval.length,
        withheld: a.withheld.length,
      }))
    : sample.audit;

  const cards: CardModel[] = live
    ? coreState.pending
        .filter((r) => r.package)
        .map((r) => ({
          kind: "context" as const,
          id: r.id!,
          recipient: r.recipient.name,
          recipientName: r.recipient.name,
          task: r.task,
          shared: r.package!.shared.map(toItem),
          pending: r.package!.pending_approval.map(toItem),
          withheld: r.package!.withheld.map(toItem),
          redactions: (r.package!.redactions ?? []).reduce((n, x) => n + x.count, 0),
          onApprove: () => void coreState.decide(r.id!, r.pending_ids),
          onSendAllowed: () => void coreState.decide(r.id!, []),
        }))
    : [];

  const room = sample.rooms[0];

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <img src="/logo.svg" alt="" width={28} height={28} />
          <span>MeLi</span>
        </div>
        <nav className="nav">
          {t.nav.map((n, i) => (
            <a key={n} className={VIEWS[i] === view ? "active" : ""} onClick={() => setView(VIEWS[i])}>
              {n}
            </a>
          ))}
        </nav>
        <div className="section-label">{t.rooms}</div>
        <ul className="rooms">
          {sample.rooms.map((r) => (
            <li key={r.id} className={r.active ? "active" : ""}>
              <span className="room-name">{r.name}</span>
              {r.unread > 0 && <span className="badge">{r.unread}</span>}
            </li>
          ))}
        </ul>
        <div className="e2ee">
          <span className="dot" /> {t.e2ee}
        </div>
        <div className={`core-status ${statusKey}`}>{t.core[statusKey]}</div>
      </aside>

      {view !== "chat" && (
        <main className="room page-wrap">
          {!live && view !== "settings" ? (
            <div className="page">
              <p className="empty">{t.needsCore}</p>
            </div>
          ) : view === "memory" ? (
            <MemoryPage core={coreState} />
          ) : view === "audit" ? (
            <AuditPage core={coreState} />
          ) : (
            <SettingsPage core={coreState} />
          )}
        </main>
      )}
      {view === "chat" && (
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
        {!demo && coreState.status === "off" && <div className="sample-banner">{t.sample}</div>}
        <div className="timeline">
          {live ? (
            cards.length ? (
              cards.map((c) => <ContextCard key={c.id} card={c} />)
            ) : (
              <div className="empty">{t.emptyTimeline}</div>
            )
          ) : (
            sample.chat.map((c) =>
              c.kind === "message" ? (
                <Message key={c.id} item={c} />
              ) : (
                <ContextCard
                  key={c.id}
                  card={{ ...c, recipientName: participants[c.recipient].name }}
                />
              ),
            )
          )}
        </div>
        <footer className="composer">
          <span className="placeholder">{t.composer}</span>
          <button className="primary">{t.send}</button>
        </footer>
      </main>
      )}

      <aside className="inspector">
        <section>
          <div className="panel-head">
            <span>{t.remembers}</span>
            <a onClick={() => setView("memory")}>{t.all}</a>
          </div>
          <ul className="memories">
            {memories.length === 0 && <li className="empty">{t.emptyMemories}</li>}
            {memories.map((m) => (
              <MemoryCard
                key={m.id}
                memory={m}
                onSave={m.live ? (c) => void coreState.updateMemory(m.id, c) : undefined}
                onDelete={m.live ? () => void coreState.deleteMemory(m.id) : undefined}
              />
            ))}
          </ul>
        </section>
        <section>
          <div className="panel-head">
            <span>{t.recent}</span>
            <a onClick={() => setView("audit")}>{t.auditLink}</a>
          </div>
          <ul className="audit">
            {audit.length === 0 && <li className="empty">{t.emptyAudit}</li>}
            {audit.map((a) => (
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
