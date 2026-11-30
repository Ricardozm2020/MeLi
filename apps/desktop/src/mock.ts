// Prototype data for the UI while the core's messaging and memory APIs are
// being built. Shapes mirror core/src/meli (Message, Memory, ContextPackage).

export type Sensitivity = 0 | 1 | 2 | 3;
export const SENSITIVITY_LABEL = ["公开", "个人", "敏感", "机密"] as const;

export type Participant = { id: string; name: string; kind: "human" | "agent"; avatar: string };

export const participants: Record<string, Participant> = {
  me: { id: "me", name: "我", kind: "human", avatar: "我" },
  meli: { id: "meli", name: "MeLi", kind: "agent", avatar: "M" },
  claude: { id: "claude", name: "Claude Code", kind: "agent", avatar: "C" },
  codex: { id: "codex", name: "Codex", kind: "agent", avatar: "X" },
  lin: { id: "lin", name: "林同学", kind: "human", avatar: "林" },
};

export const rooms = [
  { id: "r1", name: "MeLi 开发", members: ["me", "meli", "claude", "lin"], unread: 0, active: true },
  { id: "r2", name: "我和 MeLi", members: ["me", "meli"], unread: 2 },
  { id: "r3", name: "周末计划", members: ["me", "meli", "lin"], unread: 0 },
  { id: "r4", name: "论文阅读", members: ["me", "meli", "codex"], unread: 0 },
];

export type ContextItem = { id: string; content: string; sensitivity: Sensitivity; source: string };

export type ChatItem =
  | { kind: "message"; id: string; sender: string; body: string; time: string; mentions?: string[] }
  | {
      kind: "context";
      id: string;
      recipient: string;
      task: string;
      shared: ContextItem[];
      pending: ContextItem[];
      withheld: ContextItem[];
    };

export const chat: ChatItem[] = [
  {
    kind: "message",
    id: "m1",
    sender: "lin",
    body: "记忆导出功能下周能有吗？我想把自己的记忆迁到新电脑上。",
    time: "10:02",
  },
  {
    kind: "message",
    id: "m2",
    sender: "me",
    body: "@MeLi 给记忆模块加一个导出接口，交给 Claude Code 来写，写完我来 review。",
    time: "10:04",
    mentions: ["meli"],
  },
  {
    kind: "message",
    id: "m3",
    sender: "meli",
    body: "好的。我整理了这次任务需要的上下文，其中一项需要你确认后才会发给 Claude Code。",
    time: "10:04",
  },
  {
    kind: "context",
    id: "c1",
    recipient: "claude",
    task: "为记忆模块实现导出接口",
    shared: [
      { id: "a", content: "仓库 Ricardozm2020/MeLi，核心在 core/src/meli", sensitivity: 0, source: "项目" },
      { id: "b", content: "偏好 Python + FastAPI，提交前跑 ruff 和 pytest", sensitivity: 1, source: "记忆" },
    ],
    pending: [
      { id: "c", content: "林同学的迁移需求（来自本房间的对话）", sensitivity: 2, source: "对话" },
    ],
    withheld: [{ id: "d", content: "GitHub 访问令牌", sensitivity: 3, source: "钥匙串" }],
  },
];

export const memories = [
  { id: "1", content: "主要技术栈是 Python 和 FastAPI，正在学 TypeScript", sensitivity: 1 as Sensitivity, source: "2 次对话", tags: ["技术"] },
  { id: "2", content: "代码提交前习惯先跑 ruff 和 pytest", sensitivity: 1 as Sensitivity, source: "仓库配置", tags: ["习惯"] },
  { id: "3", content: "周末一般不安排工作会议", sensitivity: 2 as Sensitivity, source: "日历", tags: ["日程"] },
  { id: "4", content: "MeLi 仓库：Ricardozm2020/MeLi", sensitivity: 0 as Sensitivity, source: "手动添加", tags: ["项目"] },
];

export const audit = [
  { id: "1", time: "10:05", recipient: "Claude Code", task: "记忆导出接口", shared: 2, pending: 1, withheld: 1 },
  { id: "2", time: "昨天", recipient: "Codex", task: "总结三篇论文", shared: 3, pending: 0, withheld: 0 },
  { id: "3", time: "周五", recipient: "Claude Code", task: "修复 CI", shared: 1, pending: 0, withheld: 2 },
];
