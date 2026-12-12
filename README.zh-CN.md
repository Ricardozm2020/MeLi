<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.zh-CN.png">
  <img src="docs/images/banner-light.zh-CN.png" alt="MeLi · 跨会话跟进承诺的个人 Agent。A 版测试通过，B 版更新后需要重新验证。" width="100%">
</picture>

<div align="center">
  <p>
    <a href="README.md">English</a> · <strong>简体中文</strong>
  </p>
  <p>
    <a href="https://github.com/Ricardozm2020/MeLi/actions/workflows/ci.yml"><img src="https://github.com/Ricardozm2020/MeLi/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="Apache-2.0"></a>
    <img src="https://img.shields.io/badge/python-%3E%3D3.11-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/desktop-Tauri%202-24C8DB?logo=tauri&logoColor=white" alt="Tauri 2">
    <img src="https://img.shields.io/badge/status-early%20preview-orange" alt="早期预览">
  </p>
  <p><a href="#快速体验">快速体验</a> · <a href="docs/design/README.zh-CN.md">设计文档</a> · <a href="docs/evaluation.md">演示与评测</a> · <a href="docs/zh-CN/CONTRIBUTING.md">参与贡献</a></p>
</div>

# MeLi

**MeLi 是面向开发者的开源、本地优先的个人 Agent。** 你交给它一件需要持续跟进的事。换了会话、换了助手，或上次的结论已经过期，仍然能查到原来的目标、手上的证据和下一步需要你做的决定。

> [!NOTE]
> 当前是 macOS 源码预览。排序和复核使用本地规则，无需模型密钥。选中 Python 文件后可以做离线分析和隔离测试。未选文件时交接使用模拟器。公开回复只生成本地草稿。

## 今晚只有 30 分钟

你答应维护者核实一个提醒问题。离开期间，代码更新了，评审意见又来了一遍，明天的面试也提前了。

| 发生了什么 | 回来时能看到什么 |
| --- | --- |
| 面试提前，你把面试准备调到更高优先级 | 先准备面试案例。回复维护者的承诺仍在列表里 |
| 同一条评审重复送达，代码从 A 版变成 B 版 | 重复事件只处理一次。A 版通过的测试仍可追溯，B 版显示待验证 |
| 你要求另一个助手独立复核 | 先看它能接手哪些材料。上一个助手的判断和你的面试笔记不进入复核提案 |
| 复核前需求被撤回 | 停止尚未派发的工作。已经派发的结果即使迟到，也只保留为历史 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/app-dark.zh-CN.png">
  <img src="docs/images/app-light.zh-CN.png" alt="任务面板中，面试准备排在前面。右侧展示改期提醒的复核范围、文件版本和批准按钮。" width="100%">
</picture>

*桌面构建截图，使用合成数据。对照“仅自己可见”和下方的交接清单，可以看到哪些信息留在本人视图。*

## 快速体验

准备 [uv](https://docs.astral.sh/uv/) 和 Python 3.11 或更高版本。先在临时工作区运行两种结局，无需 GitHub 账号或模型密钥。

```bash
git clone https://github.com/Ricardozm2020/MeLi.git
cd MeLi/core
uv sync --locked
uv run python -m meli.personal.demo
```

输出中，`old_result_expired` 为真表示旧证据已失效。两次回放分别以 `draft` 和 `withdrawn` 结束。这里的测试结果由样例提供。

<details>
<summary><strong>打开中英文任务面板</strong></summary>

在刚才的 core 目录启动核心。

```bash
uv run meli
```

另开终端，从仓库根目录启动前端。需要 Node.js 22 和 pnpm 10。

```bash
cd apps/desktop
pnpm install --frozen-lockfile
pnpm dev
```

打开 http://localhost:1420。核心只监听 127.0.0.1 的 8766 端口。使用原生窗口时，先安装 [Rust 与 Tauri 开发依赖](https://tauri.app/start/prerequisites/)，将最后一条命令换成 `pnpm tauri dev`。手动启动的核心由你在原终端关闭。

</details>

<details>
<summary><strong>用真实测试走完继续复核和撤回两条路径</strong></summary>

准备 macOS、独立 Python 解释器、Chrome 和空闲的 1420、8766 端口。在仓库根目录执行。

```bash
(cd apps/desktop && pnpm install --frozen-lockfile && pnpm build)
bash scripts/check-fresh.sh
```

脚本构建并安装 Python 包，在临时目录启动核心，通过 Chrome 操作桌面构建，检查测试回执、命令行与审计记录。查看[90 秒演示、验收结果和失败复盘](docs/evaluation.md)。

</details>

## 谁能看到什么

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/context-gateway-dark.zh-CN.png">
  <img src="docs/images/context-gateway-light.zh-CN.png" alt="独立复核从本人视图生成审批清单。版本变化使原提案过期，复核进程只分析选中的文件。" width="100%">
</picture>

| 动作 | 范围 |
| --- | --- |
| 继续实施 | 提案可以附上获批的历史判断。离线工具为简单的 Python 空值比较生成补丁建议，不改源文件 |
| 独立复核 | 提案排除先前判断。单独扫描所选文件，区分新增发现和重复发现 |
| 验证 | 另行批准固定的 unittest 命令，回执记录快照摘要、环境、退出状态和输出 |
| 公开草稿 | 使用可公开的任务说明、当前版本和核实摘要。发送由你决定 |

个人纠正可以只用于本次。确认长期使用后，同名目标可以优先建议复核。每次具体操作仍需单独批准。

## 架构

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/architecture-dark.zh-CN.png">
  <img src="docs/images/architecture-light.zh-CN.png" alt="桌面与命令行共用本地核心。核心连接加密存储、隔离执行器和可选的 GitHub 只读来源。" width="100%">
</picture>

- **持续跟进**由你开启。核心运行时检查到期时间和指定事件目录。关闭原生窗口后可以继续运行，关机时不工作。
- **GitHub 只读来源**需要指定公开 PR。通过网关匿名查询 PR 与评审，整个工作区每 15 分钟最多自动检查一个对象，支持手动刷新。PR 关闭或最新评审被撤回时停止委托。
- **本地数据**保存在 ~/.meli-personal。加密数据库和密钥位于同一目录，请使用可信单用户电脑和可信样例。新版独立建库，不读取或迁移 ~/.meli，不兼容旧版房间客户端。

[设计取舍](docs/design/README.zh-CN.md) · [事件格式与恢复规则](docs/runtime.md) · [安全边界](SECURITY.md)

## 进展与待验证项

- [x] 跨进程恢复、按目标排序、按用途交接、隔离执行与后台跟进
- [x] 12 组对照场景和从全新安装开始的两条端到端路径
- [x] 用本仓库 [PR #18](https://github.com/Ricardozm2020/MeLi/pull/18) 实测从开放到关闭，待批准复核随之取消
- [ ] 真实评审撤回、物理休眠和唤醒后的持续跟进
- [ ] 两周内至少五次真实跨会话接续，比较手工回忆、交接文档和 MeLi 的净用时

当前没有外部模型调用、跨供应商助手联调或签名安装包。[变更记录](CHANGELOG.md)

## 参与贡献

欢迎带来一个让 MeLi 判断出错的[具体场景](https://github.com/Ricardozm2020/MeLi/issues)。例如，助手说已经修好，但新版本没有测试记录，面板应该显示什么？请用虚构数据，避免上传个人记录。

| 从这里开始 | 可以做什么 |
| --- | --- |
| [验收样本](core/tests/test_personal_contract.py) | 添加一组只改一个条件的反例 |
| [核心运行时](core/src/meli/personal) | 改进判断规则、恢复行为或离线执行器 |
| [桌面端](apps/desktop) | 优化交接预览与证据呈现 |
| [设计与配图源文件](docs/design) | 复现界面截图、更新架构图和双语说明 |

提交前请读[贡献指南](docs/zh-CN/CONTRIBUTING.md)。安全问题请按[安全政策](SECURITY.md)私下报告。

## 致谢与许可

感谢 [FastAPI](https://github.com/fastapi/fastapi)、[React](https://github.com/facebook/react)、[Tauri](https://github.com/tauri-apps/tauri) 和 [Playwright](https://github.com/microsoft/playwright) 社区提供的开发与验证工具。

[Apache-2.0](LICENSE)
