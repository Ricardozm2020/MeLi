import { useCallback, useEffect, useState } from "react";
import { type ApprovalRequest, type AuditEntry, core, isCoreUp, type Memory } from "./api/client";

export type CoreState = {
  status: "on" | "off" | "wait";
  memories: Memory[];
  audit: AuditEntry[];
  pending: ApprovalRequest[];
  refresh: () => Promise<void>;
  updateMemory: (id: string, content: string) => Promise<void>;
  deleteMemory: (id: string) => Promise<void>;
  decide: (approvalId: string, approve: string[]) => Promise<void>;
  addMemory: (content: string, sensitivity: 0 | 1 | 2 | 3) => Promise<void>;
  auditIntact: boolean | null;
};

/** Live data from the local core. When the core is not running, status is "off". */
export function useCore(): CoreState {
  const [status, setStatus] = useState<CoreState["status"]>("wait");
  const [memories, setMemories] = useState<Memory[]>([]);
  const [audit, setAudit] = useState<AuditEntry[]>([]);
  const [pending, setPending] = useState<ApprovalRequest[]>([]);
  const [auditIntact, setAuditIntact] = useState<boolean | null>(null);

  const refresh = useCallback(async () => {
    if (!(await isCoreUp())) {
      setStatus("off");
      return;
    }
    const [m, a, p, v] = await Promise.all([
      core.GET("/v1/memories"),
      core.GET("/v1/audit"),
      core.GET("/v1/approvals", { params: { query: { status: "pending" } } }),
      core.GET("/v1/audit/verify"),
    ]);
    setAuditIntact(v.data?.intact ?? null);
    setMemories(m.data ?? []);
    setAudit((a.data ?? []).slice().reverse());
    setPending(p.data ?? []);
    setStatus("on");
  }, []);

  useEffect(() => {
    void refresh();
    const timer = setInterval(() => void refresh(), 5000);
    return () => clearInterval(timer);
  }, [refresh]);

  const updateMemory = async (id: string, content: string) => {
    await core.PATCH("/v1/memories/{memory_id}", {
      params: { path: { memory_id: id } },
      body: { content },
    });
    await refresh();
  };

  const deleteMemory = async (id: string) => {
    await core.DELETE("/v1/memories/{memory_id}", { params: { path: { memory_id: id } } });
    await refresh();
  };

  const decide = async (approvalId: string, approve: string[]) => {
    await core.POST("/v1/approvals/{approval_id}/decision", {
      params: { path: { approval_id: approvalId } },
      body: { approve },
    });
    await refresh();
  };

  const addMemory = async (content: string, sensitivity: 0 | 1 | 2 | 3) => {
    await core.POST("/v1/memories", { body: { content, sensitivity } });
    await refresh();
  };

  return {
    status,
    memories,
    audit,
    pending,
    auditIntact,
    refresh,
    updateMemory,
    deleteMemory,
    decide,
    addMemory,
  };
}
