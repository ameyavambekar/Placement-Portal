import "server-only";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { callApi, type Role, type User } from "./api";

// Browsers accept a "__Host-" cookie only if it is secure and belongs to this exact site.
// They treat http://localhost as secure, so this also works during development.
const COOKIE = "__Host-session";

export async function startSession(token: string, expiresAt: number) {
  (await cookies()).set(COOKIE, token, {
    httpOnly: true, // Scripts on the page cannot read it.
    secure: true,
    sameSite: "lax",
    path: "/",
    expires: new Date(expiresAt * 1000),
  });
}

export async function endSession() {
  const store = await cookies();
  const token = store.get(COOKIE)?.value;
  if (token) await callApi("/auth/sign-out", { token, method: "POST" });
  store.set(COOKIE, "", { secure: true, path: "/", maxAge: 0 });
}

/** For pages meant for visitors who are signed out. */
export async function redirectIfSignedIn() {
  const token = (await cookies()).get(COOKIE)?.value;
  if (!token) return;
  const me = await callApi<User>("/me", { token });
  if (me.ok) redirect(`/${me.data.role}`);
}

/**
 * Gets data that belongs to one role. Visitors who are signed out go to the sign-in
 * page. Returns null for an account of another role: the API decides, not the website.
 */
export async function getForRole<T>(role: Role, path: string): Promise<T | null> {
  const token = (await cookies()).get(COOKIE)?.value;
  if (!token) redirect("/sign-in");
  const result = await callApi<T>(`/${role}${path}`, { token });
  if (result.ok) return result.data;
  if (result.status === 401) redirect("/sign-in");
  if (result.status === 403) return null;
  throw new Error(`The API answered ${result.status} (${result.code})`);
}
