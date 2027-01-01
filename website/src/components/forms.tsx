"use client";

import {
  confirmEmail,
  forgotPassword,
  register,
  resetPassword,
  signIn,
} from "@/server/actions";
import { Field, Form, RoleChoice } from "./form";

const NEW_PASSWORD_HINT = "At least 10 characters. Several words together work well.";

export function RegisterForm({ role }: { role?: string }) {
  return (
    <Form
      action={register}
      submit="Create account"
      initial={role ? { values: { role } } : undefined}
    >
      {(state) => (
        <>
          <RoleChoice state={state} />
          <Field
            label="Email address"
            name="email"
            type="email"
            autoComplete="email"
            state={state}
          />
          <Field
            label="Password"
            name="password"
            type="password"
            autoComplete="new-password"
            hint={NEW_PASSWORD_HINT}
            state={state}
          />
        </>
      )}
    </Form>
  );
}

export function SignInForm() {
  return (
    <Form action={signIn} submit="Sign in">
      {(state) => (
        <>
          <Field
            label="Email address"
            name="email"
            type="email"
            autoComplete="email"
            state={state}
          />
          <Field
            label="Password"
            name="password"
            type="password"
            autoComplete="current-password"
            state={state}
          />
        </>
      )}
    </Form>
  );
}

export function ConfirmEmailForm({ token }: { token: string }) {
  return (
    <Form action={confirmEmail} submit="Confirm my email address">
      {() => <input type="hidden" name="token" value={token} />}
    </Form>
  );
}

export function ForgotPasswordForm() {
  return (
    <Form action={forgotPassword} submit="Send the link">
      {(state) => (
        <Field
          label="Email address"
          name="email"
          type="email"
          autoComplete="email"
          state={state}
        />
      )}
    </Form>
  );
}

export function ResetPasswordForm({ token }: { token: string }) {
  return (
    <Form action={resetPassword} submit="Change password">
      {(state) => (
        <>
          <input type="hidden" name="token" value={token} />
          <Field
            label="New password"
            name="password"
            type="password"
            autoComplete="new-password"
            hint={NEW_PASSWORD_HINT}
            state={state}
          />
        </>
      )}
    </Form>
  );
}
