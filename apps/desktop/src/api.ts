// Minimal client for the Python core. To be replaced by a client generated
// from the core's OpenAPI schema (GET /openapi.json).
export const CORE_URL = "http://127.0.0.1:8765";

export async function health(): Promise<{ status: string; version: string }> {
  const res = await fetch(`${CORE_URL}/health`);
  if (!res.ok) throw new Error(`core returned ${res.status}`);
  return res.json();
}
