import { useEffect, useState } from "react";
import { health } from "./api";
import {
  audit,
  chat,
  type ChatItem,
  type ContextItem,
  memories,
  participants,
  rooms,
  SENSITIVITY_LABEL,
} from "./mock";

function Avatar({ id, size = 36 }: { id: string; size?: number }) {
  const p = participants[id];
  return (
    <span className={`avatar ${p.kind} av-${id}`} style={{ width: size, height: size }}>
      {p.avatar}
    </span>
  );
}

function Chip({ level }: { level: number }) {
  return <span className={`chip s${level}`}>{SENSITIVITY_LABEL[level]}</span>;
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
    const to = participants[item.recipient].name;
    return (
      <div className="context-card">
        <div className="context-head">
          <span className="shield">◆</span>
          <div>
            <div className="context-title">上下文网关 · 发给 {to}</div>
            <div className="context-task">任务：{item.task}</div>
          </div>
        </div>
        <div className="context-group">
          <div className="group-label">将会共享</div>
          <ul>{item.shared.map((i) => <ContextRow key={i.id} item={i} />)}</ul>
        </div>
        <div className="context-group pending">
          <div className="group-label">需要你批准</div>
          <ul>{item.pending.map((i) => <ContextRow key={i.id} item={i} />)}</ul>
        </div>
        <div className="context-group withheld">
          <div className="group-label">永不外发</div>
          <ul>{item.withheld.map((i) => <ContextRow key={i.id} item={i} />)}</ul>
        </div>
        <div className="context-actions">
          <button className="primary">批准并发送</button>
          <button>只发送已允许的</button>
          <span className="audit-note">本次外发会写入审计记录</span>
        </div>
      </div>
    );
  }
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

export function App() {
  const [core, setCore] = useState<"on" | "off" | "…">("…");

  useEffect(() => {
    health()
      .then(() => setCore("on"))
      .catch(() => setCore("off"));
  }, []);

  const room = rooms[0];

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <img src="/logo.svg" alt="" width={28} height={28} />
          <span>MeLi</span>
        </div>
        <nav className="nav">
          <a className="active">对话</a>
          <a>记忆</a>
          <a>外发记录</a>
          <a>设置</a>
        </nav>
        <div className="section-label">房间</div>
        <ul className="rooms">
          {rooms.map((r) => (
            <li key={r.id} className={r.active ? "active" : ""}>
              <span className="room-name">{r.name}</span>
              {r.unread > 0 && <span className="badge">{r.unread}</span>}
            </li>
          ))}
        </ul>
        <div className="e2ee">
          <span className="dot" /> 端到端加密 · Matrix
        </div>
        <div className={`core-status ${core}`}>
          本地核心 {core === "on" ? "已连接" : core === "off" ? "未启动" : "连接中"}
        </div>
      </aside>

      <main className="room">
        <header className="room-head">
          <div>
            <div className="room-title">{room.name}</div>
            <div className="room-sub">2 个人 · 2 个 Agent</div>
          </div>
          <div className="members">
            {room.members.map((m) => (
              <Avatar key={m} id={m} size={28} />
            ))}
          </div>
        </header>
        <div className="timeline">
          {chat.map((c) => (
            <ChatEntry key={c.id} item={c} />
          ))}
        </div>
        <footer className="composer">
          <span className="placeholder">发消息，@ 一个人或一个 Agent…</span>
          <button className="primary">发送</button>
        </footer>
      </main>

      <aside className="inspector">
        <section>
          <div className="panel-head">
            <span>MeLi 记得的</span>
            <a>全部 ›</a>
          </div>
          <ul className="memories">
            {memories.map((m) => (
              <li key={m.id}>
                <div className="memory-text">{m.content}</div>
                <div className="memory-meta">
                  <Chip level={m.sensitivity} />
                  <span>来源：{m.source}</span>
                  <span className="memory-actions">编辑 · 删除</span>
                </div>
              </li>
            ))}
          </ul>
        </section>
        <section>
          <div className="panel-head">
            <span>最近外发</span>
            <a>审计 ›</a>
          </div>
          <ul className="audit">
            {audit.map((a) => (
              <li key={a.id}>
                <div className="audit-top">
                  <strong>{a.recipient}</strong>
                  <span className="time">{a.time}</span>
                </div>
                <div className="audit-task">{a.task}</div>
                <div className="audit-counts">
                  <span className="ok">共享 {a.shared}</span>
                  <span className="wait">待批 {a.pending}</span>
                  <span className="no">拦截 {a.withheld}</span>
                </div>
              </li>
            ))}
          </ul>
        </section>
      </aside>
    </div>
  );
}
