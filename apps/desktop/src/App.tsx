import { useEffect, useState } from "react";
import {
  core,
  unpack,
  type Board,
  type Lang,
  type Schema,
  type Task,
} from "./api/client";

type Submit = (operation: Promise<unknown>, done?: () => void) => void;
const time = (at: number) => new Date(at * 1000).toLocaleString();
const steps: Record<string, [string, string]> = {
  review: ["建议独立复核", "Independent review suggested"],
  pending: ["等待授权", "Approval needed"],
  draft: ["已有依据", "Verified"],
  verify: ["需要核实", "Check evidence"],
  active: ["跟进中", "Active"],
  paused: ["已暂停", "Paused"],
  withdrawn: ["已撤回", "Withdrawn"],
  fulfilled: ["已完成", "Completed"],
  resolve: ["存在分歧", "Resolve conflict"],
  wait: ["等待回复", "Waiting"],
  unknown: ["结果未知", "Outcome unknown"],
  started: ["执行中", "Running"],
  ready: ["准备执行", "Queued"],
  denied: ["已拒绝", "Denied"],
  expired: ["已过期", "Expired"],
  cancelled: ["已取消", "Cancelled"],
  returned: ["已有回执", "Receipt recorded"],
};
const label = (key: string, t: Lang) => (steps[key] ? t(...steps[key]) : key);
const groups = [
  ["需要我决定", "Decisions"],
  ["已备好", "Ready"],
  ["正在等", "Waiting"],
  ["已结束", "Closed"],
];
function group(step: string) {
  if (["withdrawn", "fulfilled"].includes(step)) return 3;
  if (["wait", "paused", "started", "ready"].includes(step)) return 2;
  return step === "draft" ? 1 : 0;
}

function Editor({
  task,
  t,
  save,
  close,
}: {
  task?: Task;
  t: Lang;
  save: (data: Schema["NewTask"]) => void;
  close: () => void;
}) {
  return (
    <form
      className="editor"
      onSubmit={(e) => {
        e.preventDefault();
        const values = new FormData(e.currentTarget);
        const get = (key: string) => String(values.get(key) ?? "").trim();
        save({
          goal: {
            title: get("title"),
            priority: Number(get("priority")),
            minutes: Number(get("minutes")),
            due: get("due") ? Date.parse(get("due")) / 1000 : null,
          },
          objective: get("objective"),
          acceptance: get("acceptance"),
          private: get("private"),
          revision: get("revision"),
          prior: get("prior"),
        });
      }}
    >
      <h2>
        {task ? t("调整目标", "Edit goal") : t("新建委托", "New commitment")}
      </h2>
      <label>
        {t("个人目标", "Personal goal")}
        <input
          name="title"
          defaultValue={task?.goal.title}
          required
          autoFocus
        />
      </label>
      {!task && (
        <>
          <label>
            {t("可交接的任务说明", "Shareable objective")}
            <input name="objective" required />
          </label>
          <label>
            {t("验收条件", "Acceptance criteria")}
            <input name="acceptance" required />
          </label>
          <label>
            {t("当前版本", "Current revision")}
            <input name="revision" />
          </label>
          <label>
            {t("仅自己可见的备注", "Private notes")}
            <input name="private" />
          </label>
          <label>
            {t("给接手者的历史判断", "Previous finding for implementers")}
            <input name="prior" />
          </label>
        </>
      )}
      <div className="row">
        <label>
          {t("优先级（越高越先）", "Priority (higher first)")}
          <input
            name="priority"
            type="number"
            defaultValue={task?.goal.priority ?? 0}
            required
          />
        </label>
        <label>
          {t("需要几分钟", "Minutes needed")}
          <input
            name="minutes"
            type="number"
            min={1}
            defaultValue={task?.goal.minutes ?? 15}
            required
          />
        </label>
      </div>
      <label>
        {t("截止时间（可选）", "Due date (optional)")}
        <input
          name="due"
          type="datetime-local"
          defaultValue={
            task?.goal.due
              ? new Date(
                  task.goal.due * 1000 -
                    new Date(task.goal.due * 1000).getTimezoneOffset() * 60000,
                )
                  .toISOString()
                  .slice(0, 16)
              : ""
          }
        />
      </label>
      <div className="row">
        <button className="primary">{t("保存", "Save")}</button>
        <button type="button" onClick={close}>
          {t("取消", "Cancel")}
        </button>
      </div>
    </form>
  );
}

function Approval({
  taskKey,
  run,
  t,
  submit,
}: {
  taskKey: string;
  run: Schema["Run"];
  t: Lang;
  submit: Submit;
}) {
  const [omit, setOmit] = useState<string[]>([]);
  const fields = Object.entries(run.proposal.content);
  const decide = (deny: boolean) =>
    submit(
      unpack(
        core.POST("/tasks/{key}/runs/{run}/decision", {
          params: { path: { key: taskKey, run: run.id! } },
          body: {
            decision: deny ? "deny" : omit.length ? "partial" : "approve",
            omit,
          },
        }),
      ),
    );
  return (
    <section className="approval">
      <h3>
        {t("确认交接范围", "Approve handoff")} · {run.proposal.recipient} /{" "}
        {run.proposal.purpose}
      </h3>
      {fields.map(([field, value]) => (
        <label className="choice" key={field}>
          <input
            type="checkbox"
            disabled={
              !!run.proposal.content.snapshot &&
              ["command", "revision", "snapshot"].includes(field)
            }
            checked={!omit.includes(field)}
            onChange={(e) =>
              setOmit(
                e.target.checked
                  ? omit.filter((k) => k !== field)
                  : [...omit, field],
              )
            }
          />
          <span>
            {field} · {value || "—"}
          </span>
        </label>
      ))}
      <div className="row">
        <button
          className="primary"
          disabled={omit.length === fields.length}
          onClick={() => decide(false)}
        >
          {t("批准并继续", "Approve and continue")}
        </button>
        <button onClick={() => decide(true)}>{t("拒绝", "Deny")}</button>
      </div>
    </section>
  );
}

function Detail({
  task,
  r,
  t,
  submit,
  edit,
}: {
  task: Task;
  r: Schema["Recommendation"];
  t: Lang;
  submit: Submit;
  edit: () => void;
}) {
  const path = { key: r.task_id };
  const comparison = r.comparison;
  const [github, setGithub] = useState(task.remote?.target ?? "");
  const [directory, setDirectory] = useState(task.directory);
  const [lesson, setLesson] = useState(r.correction?.text ?? "");
  const [reviewFirst, setReviewFirst] = useState(
    r.correction?.review_first ?? false,
  );
  const saveLesson = (confirm: boolean) =>
    submit(
      unpack(
        core.PUT("/tasks/{key}/correction", {
          params: { path },
          body: { text: lesson, confirm, review_first: reviewFirst },
        }),
      ),
    );
  const active = task.state === "active";
  const state = (state: Task["state"]) =>
    submit(
      unpack(
        core.POST("/tasks/{key}/state", { params: { path, query: { state } } }),
      ),
    );
  const purposeLabels = {
    review: t("独立复核", "Independent review"),
    implement: t("继续实施", "Continue work"),
    verify: t("验证", "Verify"),
  };
  const propose = (purpose: keyof typeof purposeLabels) =>
    submit(
      unpack(
        core.POST("/tasks/{key}/runs", {
          params: { path, query: { purpose } },
        }),
      ),
    );
  const [preview, setPreview] = useState<Schema["Preview"]>();
  useEffect(
    () => setPreview(undefined),
    [task.revision, task.state, task.evidence.length, task.conflict],
  );
  return (
    <article>
      <div className="row">
        <span className="status">{label(r.step, t)}</span>
        {r.selected && <small>{t("建议先做", "Suggested first")}</small>}
      </div>
      <h1>{task.goal.title}</h1>
      <div className="meta">
        {t("优先级", "Priority")} {r.priority} · {r.minutes} min ·{" "}
        {r.fits
          ? t("时间足够", "Fits your time")
          : t("超出可用时间", "Over budget")}
      </div>
      {r.due && (
        <p>
          {r.urgent ? t("即将到期", "Due soon") : t("截止时间", "Due")} ·{" "}
          {time(r.due)}
        </p>
      )}
      <section>
        <h3>{t("委托内容", "Objective")}</h3>
        <p>{task.objective}</p>
        <h3>{t("验收条件", "Acceptance criteria")}</h3>
        <p>{task.acceptance}</p>
        {task.private && (
          <p className="note">
            {t("仅自己可见", "Private")} · {task.private}
          </p>
        )}
        {task.conflict && <p className="warn">{task.conflict}</p>}
        {group(r.step) !== 3 && (
          <div className="row">
            <button onClick={edit}>{t("调整目标", "Edit goal")}</button>
            <button onClick={() => state(active ? "paused" : "active")}>
              {active ? t("暂停", "Pause") : t("继续", "Resume")}
            </button>
            <button onClick={() => state("fulfilled")}>
              {t("标为完成", "Mark done")}
            </button>
            <button onClick={() => state("withdrawn")}>
              {t("撤回", "Withdraw")}
            </button>
          </div>
        )}
      </section>
      {active &&
        task.runs
          .filter((run) => run.status === "pending")
          .map((run) => (
            <Approval
              key={run.id}
              run={run}
              t={t}
              taskKey={r.task_id}
              submit={submit}
            />
          ))}
      {task.remote && (
        <section>
          <h3>{task.remote.target}</h3>
          {task.remote.error && (
            <p className="warn">
              {t(
                "未能更新，只显示上次核实的状态",
                "Update failed. Last known status only",
              )}{" "}
              · {task.remote.error}
            </p>
          )}
          {task.remote.checked ? (
            <p>
              {time(task.remote.checked)} · {task.remote.state} ·{" "}
              {task.remote.version} · {task.remote.review}
            </p>
          ) : (
            <p>{t("尚未查询", "Not checked yet")}</p>
          )}
        </section>
      )}
      {active && (
        <section>
          <h3>{t("持续跟进", "Follow-up")}</h3>
          <label>
            {t("公开 GitHub PR（可选）", "Public GitHub PR (optional)")}
            <input
              value={github}
              placeholder="owner/repo#123"
              onChange={(e) => setGithub(e.target.value.trim())}
            />
          </label>
          {github && (
            <small>
              {t(
                "匿名只读查询 api.github.com，后台每 15 分钟最多检查一次。加密保存状态和审计。PR 关闭或最新评审撤回时停止委托。",
                "Anonymous reads from api.github.com at most every 15 min in background. Status and audit encrypted locally. Stop on closure or latest review dismissal.",
              )}
            </small>
          )}
          <label>
            {t(
              "本地事件目录（清空可取消）",
              "Local event directory (clear to stop)",
            )}
            <input
              value={directory}
              onChange={(e) => setDirectory(e.target.value)}
            />
          </label>
          <div className="row">
            <button
              onClick={() =>
                submit(
                  unpack(
                    core.PUT("/tasks/{key}/source", {
                      params: { path },
                      body: { directory, github },
                    }),
                  ),
                )
              }
            >
              {t("保存来源", "Save source")}
            </button>
            <button
              onClick={() =>
                submit(
                  unpack(
                    core.POST("/tasks/{key}/refresh", { params: { path } }),
                  ),
                )
              }
            >
              {t("立即检查", "Check now")}
            </button>
          </div>
          {task.directory_error && (
            <p className="warn">{task.directory_error}</p>
          )}
          {task.notified_due && task.notified_due === task.goal.due && (
            <p className="warn">
              {t("已到期", "Due")} · {time(task.notified_due)}
            </p>
          )}
          <h3>{t("本地验证 · macOS", "Local verification · macOS")}</h3>
          <label>
            {t(
              "选择同一目录的 Python 文件和测试",
              "Choose Python files and tests from one directory",
            )}
            <input
              type="file"
              accept=".py"
              multiple
              onChange={(e) => {
                const files = Array.from(e.currentTarget.files ?? []);
                if (!files.length) return;
                e.currentTarget.value = "";
                submit(
                  (async () => {
                    const body = Object.fromEntries(
                      await Promise.all(
                        files.map(async (f) => [f.name, await f.text()]),
                      ),
                    );
                    if (Object.keys(body).length !== files.length)
                      throw new Error(t("文件重名", "Duplicate file names"));
                    return unpack(
                      core.PUT("/tasks/{key}/snapshot", {
                        params: { path },
                        body,
                      }),
                    );
                  })(),
                );
              }}
            />
          </label>
          {Object.keys(task.snapshot).length > 0 && (
            <div>
              <p>{Object.keys(task.snapshot).join(" · ")}</p>
              <button onClick={() => propose("verify")}>
                {purposeLabels.verify}
              </button>
            </div>
          )}
          <h3>
            {Object.keys(task.snapshot).length
              ? t(
                  "离线 Python 助手 · 只读分析",
                  "Offline Python roles · read-only analysis",
                )
              : t("交接 · 本地模拟", "Handoff · local simulation")}
          </h3>
          {comparison.recommend_review && (
            <p>
              {t(
                "同一版本连续两次测试失败，建议独立复核。",
                "Tests failed twice on this version. Consider an independent review.",
              )}
            </p>
          )}
          <div className="row">
            {(["review", "implement"] as const).map((p) => (
              <button key={p} onClick={() => propose(p)}>
                {purposeLabels[p]}
              </button>
            ))}
            <button
              onClick={() =>
                submit(
                  unpack(
                    core.GET("/tasks/{key}/materials", {
                      params: { path, query: { audience: "public" } },
                    }),
                  ).then(setPreview),
                )
              }
            >
              {t("预览公开草稿", "Preview public draft")}
            </button>
          </div>
          {preview && (
            <p>
              {preview.draft ||
                t("缺少当前版本的核实结果。", "Current evidence is missing.")}
            </p>
          )}
        </section>
      )}
      {active && (
        <section>
          <h3>
            {t("个人纠正", "Personal correction")} · {task.goal.title}
          </h3>
          {r.advice.map((note, i) => (
            <p className="note" key={i}>
              {t("同目标经验", "Confirmed for this goal")} · {note}
            </p>
          ))}
          <label>
            {t(
              "仅自己可见，确认后用于同名目标",
              "Private. Confirm to reuse for goals with this title.",
            )}
            <input value={lesson} onChange={(e) => setLesson(e.target.value)} />
          </label>
          <label className="choice">
            <input
              type="checkbox"
              checked={reviewFirst}
              onChange={(e) => setReviewFirst(e.target.checked)}
            />
            {t("建议先独立复核", "Suggest an independent review first")}
          </label>
          <div className="row">
            <button disabled={!lesson.trim()} onClick={() => saveLesson(false)}>
              {t("仅用于本次", "This task only")}
            </button>
            {r.correction && (
              <button
                disabled={!lesson.trim()}
                onClick={() => saveLesson(true)}
              >
                {t("确认长期使用", "Confirm for future use")}
              </button>
            )}
          </div>
        </section>
      )}
      {comparison.extra.length +
        comparison.repeated.length +
        comparison.only_first.length >
        0 && (
        <section>
          <h3>
            {t("对照发现", "Compare findings")} · {comparison.elapsed_ms} ms · $
            {comparison.cost_usd}
          </h3>
          <p>
            {t("独立测试", "Independent tests")} · {comparison.tests}
          </p>
          <p>
            {t("复核新增", "New findings")} ·{" "}
            {comparison.extra.join(", ") || "—"}
          </p>
          <p>
            {t("两者重复", "Repeated")} ·{" "}
            {comparison.repeated.join(", ") || "—"}
          </p>
          <p>
            {t("仅实施者发现", "Implementation only")} ·{" "}
            {comparison.only_first.join(", ") || "—"}
          </p>
          {active && comparison.question && (
            <>
              <p>
                {t(
                  "测试只能核实覆盖的行为。请判断其余分歧。",
                  "Tests cover specific behavior. Review remaining differences.",
                )}
              </p>
              <button
                onClick={() =>
                  submit(
                    unpack(
                      core.POST("/tasks/{key}/resolve", {
                        params: { path, query: { pair: comparison.question } },
                      }),
                    ),
                  )
                }
              >
                {t("已核对分歧", "Acknowledge differences")}
              </button>
            </>
          )}
        </section>
      )}
      <section>
        <h3>
          {t("证据与变更", "Evidence and changes")} · {task.revision || "—"}
        </h3>
        <small>
          {t("最后核实", "Last checked")} ·{" "}
          {r.last_checked
            ? time(r.last_checked)
            : t("暂无记录", "No records yet")}
        </small>
        {r.stale && (
          <p className="warn">
            {t(
              "旧证据已过期，需要重验。",
              "Evidence expired. Check the current version.",
            )}
          </p>
        )}
        {[...task.evidence].reverse().map((e, i) => (
          <p key={i}>
            {e.verified ? t("已核实", "Verified") : t("未核实", "Unverified")} ·{" "}
            {e.revision} · {e.result}
            <small>
              {e.source} · {time(e.at)}
            </small>
          </p>
        ))}
        {[...task.observations].reverse().map((e, i) => (
          <p key={i}>
            {e.kind} · {e.value}
            <small>
              {e.source} · {time(e.at)}
            </small>
          </p>
        ))}
        {[...task.runs].reverse().map((run) => (
          <div key={run.id}>
            <p>
              {run.proposal.recipient} · {label(run.status, t)}
              {run.status === "expired" && (
                <small>
                  {run.receipt === "goal changed"
                    ? t("目标已更改", "Goal changed")
                    : run.receipt ||
                      t("版本或提案已更改", "Revision or proposal changed")}
                </small>
              )}
              <small>{run.id}</small>
            </p>
            {run.artifact && (
              <details>
                <summary>
                  {run.artifact.outcome} · {run.artifact.elapsed_ms} ms · exit{" "}
                  {run.artifact.exit_code}
                </summary>
                <p>
                  {run.artifact.environment} · {run.artifact.command} ·{" "}
                  {run.artifact.version}
                </p>
                <pre style={{ whiteSpace: "pre-wrap" }}>
                  {[...run.artifact.findings, run.artifact.output].join("\n")}
                </pre>
              </details>
            )}
          </div>
        ))}
      </section>
    </article>
  );
}

export function App() {
  const [zh, setZh] = useState(navigator.language.startsWith("zh"));
  const t: Lang = (cn, en) => (zh ? cn : en);
  const [board, setBoard] = useState<Board>();
  const [selected, select] = useState("");
  const [mode, setMode] = useState<"read" | "new" | "edit">("read");
  const [error, setError] = useState("");
  const [online, setOnline] = useState(false);
  const [minutes, setMinutes] = useState(30);
  const [busy, setBusy] = useState(false);
  async function refresh() {
    try {
      const data = await unpack(
        core.GET("/tasks", { params: { query: { minutes } } }),
      );
      setBoard(data);
      setOnline(true);
    } catch (err) {
      setOnline(false);
      setError(String(err));
    }
  }
  useEffect(() => {
    void refresh();
    const timer = setInterval(() => void refresh(), 5000);
    return () => clearInterval(timer);
  }, [minutes]);
  const submit: Submit = async (operation, done) => {
    setBusy(true);
    setError("");
    try {
      await operation;
      done?.();
      await refresh();
    } catch (err) {
      setError(String(err));
    } finally {
      setBusy(false);
    }
  };
  const rows = board?.recommendations ?? [];
  const row = rows.find((r) => r.task_id === selected) ?? rows[0];
  const current = row && board?.tasks[row.task_id];
  function save(data: Schema["NewTask"]) {
    const saved = (item: Task) => {
      select(item.id!);
      setMode("read");
    };
    if (mode === "edit")
      submit(
        unpack(
          core.PUT("/tasks/{key}/goal", {
            params: { path: { key: row.task_id } },
            body: data.goal,
          }),
        ).then(saved),
      );
    else submit(unpack(core.POST("/tasks", { body: data })).then(saved));
  }
  return (
    <div className="shell" lang={zh ? "zh-CN" : "en"}>
      <aside>
        <header>
          <img src="/logo.svg" alt="" width="30" />
          MeLi
          <button className="language" onClick={() => setZh(!zh)}>
            {zh ? "EN" : "中文"}
          </button>
        </header>
        <button
          className="primary new"
          disabled={!online}
          onClick={() => setMode("new")}
        >
          ＋ {t("新建委托", "New commitment")}
        </button>
        <label className="row">
          {t("可用时间", "Time available")}
          <select value={minutes} onChange={(e) => setMinutes(+e.target.value)}>
            {[15, 30, 60, 120].map((m) => (
              <option key={m} value={m}>
                {m} min
              </option>
            ))}
          </select>
        </label>
        <nav>
          {groups.map(([cn, en], index) => {
            const items = rows.filter((r) => group(r.step) === index);
            if (!items.length && index === 3) return null;
            return (
              <section key={index}>
                <h3>
                  {t(cn, en)} <span>{items.length}</span>
                </h3>
                {items.map((r) => (
                  <button
                    key={r.task_id}
                    aria-current={row?.task_id === r.task_id && mode !== "new"}
                    onClick={() => {
                      select(r.task_id);
                      setMode("read");
                    }}
                  >
                    {board!.tasks[r.task_id].goal.title}
                    <small>
                      {label(r.step, t)} · {r.minutes} min
                    </small>
                  </button>
                ))}
              </section>
            );
          })}
        </nav>
        {online && board && (
          <button
            disabled={busy}
            aria-pressed={board.background}
            onClick={() =>
              submit(
                unpack(
                  core.PUT("/background", {
                    params: { query: { enabled: !board.background } },
                  }),
                ),
              )
            }
          >
            {board.background
              ? t("后台跟进已开 · 关闭", "Background on · Stop")
              : t("后台跟进已关 · 开启", "Background off · Start")}
          </button>
        )}
        <footer>
          {online
            ? t("本地核心在线", "Local core online")
            : t("核心离线", "Core offline")}
        </footer>
      </aside>
      <main>
        {error && (
          <p role="alert">
            {error}
            <button
              onClick={() => {
                setError("");
                void refresh();
              }}
            >
              {t("刷新", "Refresh")}
            </button>
          </p>
        )}
        <fieldset disabled={busy || !online}>
          {mode !== "read" ? (
            <Editor
              key={mode + selected}
              t={t}
              task={mode === "edit" ? current : undefined}
              save={save}
              close={() => setMode("read")}
            />
          ) : current ? (
            <Detail
              key={row.task_id + current.goal.title}
              t={t}
              task={current}
              r={row}
              submit={submit}
              edit={() => {
                select(row.task_id);
                setMode("edit");
              }}
            />
          ) : (
            <div className="empty">
              <img src="/logo.svg" width="62" alt="" />
              <h1>{t("交给 MeLi 跟进", "What should MeLi follow up on?")}</h1>
              <p>
                {t(
                  "写下目标和验收条件。回来时，查看发生了什么变化。",
                  "Set a goal and define what counts as done. Return to see what changed.",
                )}
              </p>
            </div>
          )}
        </fieldset>
      </main>
    </div>
  );
}
