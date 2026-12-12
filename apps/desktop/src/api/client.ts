import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

export const core = createClient<paths>({ baseUrl: "http://127.0.0.1:8766" });
export type Schema = components["schemas"];
export type Task = Schema["Commitment"];
export type Board = Schema["Board"];
export type Lang = (zh: string, en: string) => string;

export async function unpack<T>(
  operation: Promise<{ data?: T; error?: unknown; response: Response }>,
) {
  const { data, error, response } = await operation;
  if (!response.ok || data === undefined)
    throw new Error(JSON.stringify(error));
  return data;
}
