import { useEffect, useState } from "react";
import { health } from "./api";

export function App() {
  const [status, setStatus] = useState("connecting…");

  useEffect(() => {
    health()
      .then((h) => setStatus(`core ${h.version} ${h.status}`))
      .catch(() => setStatus("core not running (cd core && uv run meli)"));
  }, []);

  return (
    <main style={{ fontFamily: "system-ui", padding: 24 }}>
      <h1>MeLi</h1>
      <p>{status}</p>
      <ul>
        <li>对话：人和 Agent 在同一个房间里</li>
        <li>记忆：查看、修改、删除 Agent 记住的内容</li>
        <li>外发记录：每次给其他 Agent 的上下文</li>
      </ul>
    </main>
  );
}
