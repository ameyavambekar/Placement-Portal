import "server-only";

export type Role = "graduate" | "employer" | "admin";
export type User = { email: string; role: Role };

export type ApiFailure = {
  ok: false;
  status: number;
  code: string;
  message: string;
  fields: Record<string, string>;
};
export type ApiResult<T> = { ok: true; data: T } | ApiFailure;

const UNAVAILABLE: ApiFailure = {
  ok: false,
  status: 503,
  code: "unavailable",
  message: "The portal is not available right now. Try again in a few minutes.",
  fields: {},
};

/** The only way the website reaches data. Runs on the server, never in the browser. */
export async function callApi<T = unknown>(
  path: string,
  options: { body?: object; token?: string; method?: "GET" | "POST" } = {},
): Promise<ApiResult<T>> {
  const headers: Record<string, string> = {};
  if (options.body) headers["Content-Type"] = "application/json";
  if (options.token) headers["Authorization"] = `Bearer ${options.token}`;
  try {
    const response = await fetch(
      `${process.env.API_URL ?? "http://127.0.0.1:8000"}/v1${path}`,
      {
        method: options.method ?? (options.body ? "POST" : "GET"),
        headers,
        body: options.body && JSON.stringify(options.body),
        cache: "no-store",
        signal: AbortSignal.timeout(25_000),
      },
    );
    if (response.status === 204) return { ok: true, data: undefined as T };
    const data = await response.json();
    if (response.ok) return { ok: true, data };
    return { ok: false, status: response.status, ...data.error };
  } catch {
    return UNAVAILABLE;
  }
}
