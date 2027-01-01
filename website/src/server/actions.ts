"use server";

import { redirect } from "next/navigation";
import type { FormState } from "@/components/form";
import { callApi, type ApiFailure, type User } from "./api";
import { endSession, startSession } from "./session";

const text = (form: FormData, name: string) => String(form.get(name) ?? "");

/** What the form shows after a failure. The password is never sent back. */
function failed(failure: ApiFailure, form: FormData): FormState {
  const hasFields = Object.keys(failure.fields).length > 0;
  return {
    message: hasFields ? undefined : failure.message,
    fields: failure.fields,
    values: { email: text(form, "email"), role: text(form, "role") },
  };
}

export async function register(_: FormState, form: FormData): Promise<FormState> {
  const result = await callApi("/auth/register", {
    body: {
      role: text(form, "role"),
      email: text(form, "email").trim(),
      password: text(form, "password"),
    },
  });
  if (!result.ok) return failed(result, form);
  redirect("/check-email");
}

export async function confirmEmail(_: FormState, form: FormData): Promise<FormState> {
  const result = await callApi("/auth/confirm-email", {
    body: { token: text(form, "token") },
  });
  if (!result.ok) return { message: result.message };
  redirect("/sign-in?done=confirmed");
}

export async function signIn(_: FormState, form: FormData): Promise<FormState> {
  const email = text(form, "email").trim();
  const password = text(form, "password");
  if (!password) {
    return { fields: { password: "Enter your password." }, values: { email } };
  }
  const result = await callApi<{ token: string; expires_at: number; user: User }>(
    "/auth/sign-in",
    { body: { email, password } },
  );
  if (!result.ok) return failed(result, form);
  await startSession(result.data.token, result.data.expires_at);
  redirect(`/${result.data.user.role}`);
}

export async function signOut() {
  await endSession();
  redirect("/sign-in?done=signed-out");
}

export async function forgotPassword(_: FormState, form: FormData): Promise<FormState> {
  const result = await callApi<{ message: string }>("/auth/forgot-password", {
    body: { email: text(form, "email").trim() },
  });
  if (!result.ok) return failed(result, form);
  return { done: result.data.message };
}

export async function resetPassword(_: FormState, form: FormData): Promise<FormState> {
  const result = await callApi("/auth/reset-password", {
    body: { token: text(form, "token"), password: text(form, "password") },
  });
  if (!result.ok) return failed(result, form);
  redirect("/sign-in?done=reset");
}
