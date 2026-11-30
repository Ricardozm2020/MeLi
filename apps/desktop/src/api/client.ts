import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

// Typed client generated from the core's OpenAPI schema (scripts/gen-api.sh).
export const CORE_URL = "http://127.0.0.1:8765";
export const core = createClient<paths>({ baseUrl: CORE_URL });

export type Memory = components["schemas"]["Memory"];
export type AuditEntry = components["schemas"]["AuditEntry"];
export type ApprovalRequest = components["schemas"]["ApprovalRequest"];
export type ContextItem = components["schemas"]["ContextItem"];

export async function isCoreUp(): Promise<boolean> {
  try {
    const { response } = await core.GET("/health");
    return response.ok;
  } catch {
    return false;
  }
}
