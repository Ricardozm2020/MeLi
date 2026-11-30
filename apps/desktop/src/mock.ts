// Prototype data for the UI while the core's messaging and memory APIs are
// being built. Shapes mirror core/src/meli (Message, Memory, ContextPackage).
import type { Locale } from "./i18n";

export type Sensitivity = 0 | 1 | 2 | 3;
export type Participant = { id: string; name: string; kind: "human" | "agent"; avatar: string };
export type ContextItem = { id: string; content: string; sensitivity: Sensitivity; source: string };

export type ChatItem =
  | { kind: "message"; id: string; sender: string; body: string; time: string }
  | {
      kind: "context";
      id: string;
      recipient: string;
      task: string;
      shared: ContextItem[];
      pending: ContextItem[];
      withheld: ContextItem[];
    };
export type MemoryItem = { id: string; content: string; sensitivity: Sensitivity; source: string };
export type AuditItem = {
  id: string;
  time: string;
  recipient: string;
  task: string;
  shared: number;
  pending: number;
  withheld: number;
};
export type Room = { id: string; name: string; members: string[]; unread: number; active?: boolean };

export type MockData = {
  participants: Record<string, Participant>;
  rooms: Room[];
  chat: ChatItem[];
  memories: MemoryItem[];
  audit: AuditItem[];
};

const en: MockData = {
  participants: {
    me: { id: "me", name: "Me", kind: "human", avatar: "Me" },
    meli: { id: "meli", name: "MeLi", kind: "agent", avatar: "M" },
    claude: { id: "claude", name: "Claude Code", kind: "agent", avatar: "C" },
    codex: { id: "codex", name: "Codex", kind: "agent", avatar: "X" },
    lin: { id: "lin", name: "Lin", kind: "human", avatar: "L" },
  },
  rooms: [
    { id: "r1", name: "MeLi dev", members: ["me", "meli", "claude", "lin"], unread: 0, active: true },
    { id: "r2", name: "Me & MeLi", members: ["me", "meli"], unread: 2 },
    { id: "r3", name: "Weekend plans", members: ["me", "meli", "lin"], unread: 0 },
    { id: "r4", name: "Paper club", members: ["me", "meli", "codex"], unread: 0 },
  ],
  chat: [
    { kind: "message", id: "m1", sender: "lin", time: "10:02", body: "Any chance memory export lands next week? I want to move my memories to a new laptop." },
    { kind: "message", id: "m2", sender: "me", time: "10:04", body: "@MeLi add an export endpoint to the memory module. Hand it to Claude Code and I'll review." },
    { kind: "message", id: "m3", sender: "meli", time: "10:04", body: "On it. I've prepared the context for this task. One item needs your OK before it goes to Claude Code." },
    {
      kind: "context",
      id: "c1",
      recipient: "claude",
      task: "Add an export endpoint to the memory module",
      shared: [
        { id: "a", content: "Repo Ricardozm2020/MeLi, core lives in core/src/meli", sensitivity: 0, source: "Project" },
        { id: "b", content: "Prefers Python + FastAPI; runs ruff and pytest before committing", sensitivity: 1, source: "Memory" },
      ],
      pending: [{ id: "c", content: "Lin's migration request (from this room)", sensitivity: 2, source: "Chat" }],
      withheld: [{ id: "d", content: "GitHub access token", sensitivity: 3, source: "Keychain" }],
    },
  ],
  memories: [
    { id: "1", content: "Main stack is Python and FastAPI; learning TypeScript", sensitivity: 1, source: "2 chats" },
    { id: "2", content: "Runs ruff and pytest before every commit", sensitivity: 1, source: "Repo" },
    { id: "3", content: "Keeps weekends free of work meetings", sensitivity: 2, source: "Calendar" },
    { id: "4", content: "MeLi repo: Ricardozm2020/MeLi", sensitivity: 0, source: "Manual" },
  ],
  audit: [
    { id: "1", time: "10:05", recipient: "Claude Code", task: "Memory export endpoint", shared: 2, pending: 1, withheld: 1 },
    { id: "2", time: "Yesterday", recipient: "Codex", task: "Summarize three papers", shared: 3, pending: 0, withheld: 0 },
    { id: "3", time: "Fri", recipient: "Claude Code", task: "Fix CI", shared: 1, pending: 0, withheld: 2 },
  ],
};

const zh: MockData = {
  participants: {
    me: { id: "me", name: "我", kind: "human", avatar: "我" },
    meli: { id: "meli", name: "MeLi", kind: "agent", avatar: "M" },
    claude: { id: "claude", name: "Claude Code", kind: "agent", avatar: "C" },
    codex: { id: "codex", name: "Codex", kind: "agent", avatar: "X" },
    lin: { id: "lin", name: "林同学", kind: "human", avatar: "林" },
  },
  rooms: [
    { id: "r1", name: "MeLi 开发", members: ["me", "meli", "claude", "lin"], unread: 0, active: true },
    { id: "r2", name: "我和 MeLi", members: ["me", "meli"], unread: 2 },
    { id: "r3", name: "周末计划", members: ["me", "meli", "lin"], unread: 0 },
    { id: "r4", name: "论文阅读", members: ["me", "meli", "codex"], unread: 0 },
  ],
  chat: [
    { kind: "message", id: "m1", sender: "lin", time: "10:02", body: "记忆导出功能下周能有吗？我想把自己的记忆迁到新电脑上。" },
    { kind: "message", id: "m2", sender: "me", time: "10:04", body: "@MeLi 给记忆模块加一个导出接口，交给 Claude Code 来写，写完我来 review。" },
    { kind: "message", id: "m3", sender: "meli", time: "10:04", body: "好的。我整理了这次任务需要的上下文，其中一项需要你确认后才会发给 Claude Code。" },
    {
      kind: "context",
      id: "c1",
      recipient: "claude",
      task: "为记忆模块实现导出接口",
      shared: [
        { id: "a", content: "仓库 Ricardozm2020/MeLi，核心在 core/src/meli", sensitivity: 0, source: "项目" },
        { id: "b", content: "偏好 Python + FastAPI，提交前跑 ruff 和 pytest", sensitivity: 1, source: "记忆" },
      ],
      pending: [{ id: "c", content: "林同学的迁移需求（来自本房间的对话）", sensitivity: 2, source: "对话" }],
      withheld: [{ id: "d", content: "GitHub 访问令牌", sensitivity: 3, source: "钥匙串" }],
    },
  ],
  memories: [
    { id: "1", content: "主要技术栈是 Python 和 FastAPI，正在学 TypeScript", sensitivity: 1, source: "2 次对话" },
    { id: "2", content: "代码提交前习惯先跑 ruff 和 pytest", sensitivity: 1, source: "仓库配置" },
    { id: "3", content: "周末一般不安排工作会议", sensitivity: 2, source: "日历" },
    { id: "4", content: "MeLi 仓库：Ricardozm2020/MeLi", sensitivity: 0, source: "手动添加" },
  ],
  audit: [
    { id: "1", time: "10:05", recipient: "Claude Code", task: "记忆导出接口", shared: 2, pending: 1, withheld: 1 },
    { id: "2", time: "昨天", recipient: "Codex", task: "总结三篇论文", shared: 3, pending: 0, withheld: 0 },
    { id: "3", time: "周五", recipient: "Claude Code", task: "修复 CI", shared: 1, pending: 0, withheld: 2 },
  ],
};

export const mock: Record<Locale, MockData> = { en, zh };
