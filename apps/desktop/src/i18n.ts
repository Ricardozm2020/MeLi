export type Locale = "en" | "zh";

export function detectLocale(): Locale {
  const param = new URLSearchParams(window.location.search).get("lang");
  if (param === "en" || param === "zh") return param;
  return navigator.language.toLowerCase().startsWith("zh") ? "zh" : "en";
}

export const strings = {
  en: {
    sensitivity: ["Public", "Personal", "Sensitive", "Secret"],
    nav: ["Chat", "Memory", "Disclosures", "Settings"],
    rooms: "ROOMS",
    e2ee: "E2E encrypted · Matrix",
    core: { on: "Local core connected", off: "Local core not running", wait: "Connecting to local core" },
    roomSub: "2 people · 2 agents",
    gatewayTo: (to: string) => `Context gateway · to ${to}`,
    task: "Task",
    willShare: "WILL BE SHARED",
    needsApproval: "NEEDS YOUR APPROVAL",
    neverLeaves: "NEVER LEAVES",
    approve: "Approve and send",
    sendAllowed: "Send allowed only",
    auditNote: "This disclosure will be audited",
    composer: "Message a person or @ an agent…",
    send: "Send",
    remembers: "What MeLi remembers",
    all: "All ›",
    source: "Source",
    editDelete: "Edit · Delete",
    recent: "Recent disclosures",
    auditLink: "Audit ›",
    shared: "Shared",
    pending: "Pending",
    blocked: "Blocked",
  },
  zh: {
    sensitivity: ["公开", "个人", "敏感", "机密"],
    nav: ["对话", "记忆", "外发记录", "设置"],
    rooms: "房间",
    e2ee: "端到端加密 · Matrix",
    core: { on: "本地核心 已连接", off: "本地核心 未启动", wait: "本地核心 连接中" },
    roomSub: "2 个人 · 2 个 Agent",
    gatewayTo: (to: string) => `上下文网关 · 发给 ${to}`,
    task: "任务",
    willShare: "将会共享",
    needsApproval: "需要你批准",
    neverLeaves: "永不外发",
    approve: "批准并发送",
    sendAllowed: "只发送已允许的",
    auditNote: "本次外发会写入审计记录",
    composer: "发消息，@ 一个人或一个 Agent…",
    send: "发送",
    remembers: "MeLi 记得的",
    all: "全部 ›",
    source: "来源",
    editDelete: "编辑 · 删除",
    recent: "最近外发",
    auditLink: "审计 ›",
    shared: "共享",
    pending: "待批",
    blocked: "拦截",
  },
};
