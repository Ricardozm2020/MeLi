# MeLi 产品定位

[English](../positioning.md)

**一句话**：数据在你手里、真正记得你的个人 Agent。面向全球用户，中英文双语。

MeLi 不从零重写通用 Agent 能力（工具调用、技能、定时任务、模型接入），这些直接基于 [nanobot](https://github.com/HKUDS/nanobot)，并参考 [Hermes Agent](https://github.com/NousResearch/hermes-agent) 的技能和自我学习设计。MeLi 只在三件事上做到最好：

## 1. 隐私与按需上下文（上下文网关）

真实场景里，个人 Agent 经常要把任务交给别的 Agent，比如让 Claude Code 或 Codex 写代码。MeLi 是你所有数据和记忆的唯一持有者，它决定"这次给对方哪些上下文"：

- 每条数据和记忆都有敏感级别：公开 / 个人 / 敏感 / 机密
- 委派任务时只打包完成任务所需的最小上下文；敏感级需要你批准；机密级永远不出本机
- 每次外发都记入审计日志：给了谁、给了什么、为什么

## 2. 可控的个人记忆

记忆不是黑箱向量库。每条记忆都能查看、修改、删除，并保留来源（为什么 MeLi 这么认为）。

## 3. 自带通讯系统

MeLi 有自己的端到端加密通讯系统，而不是只接入飞书、Telegram 等外部渠道。人和 Agent 是同等的参与者：你、你的 MeLi、其他 Agent、你的朋友可以在同一个房间里对话和协作。

- 第一版基于 [Matrix](https://matrix.org) 协议（Element 使用的协议）：加密成熟、支持群聊和多设备、可以自托管
- 代码里通过 `Transport` 抽象隔离协议，以后可以加入 SimpleX 作为高隐私模式
- 不自己发明加密协议

## 端形态

- 桌面端优先（Tauri 2），Python 核心作为本地进程运行，默认只监听本机
- 手机端第一版不做原生 App，后续用 Tauri 2 移动端或其他方案
