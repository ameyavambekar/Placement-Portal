"use client";

import { useActionState, useId, useState, type ReactNode } from "react";

export type FormState = {
  message?: string;
  fields?: Record<string, string>;
  values?: Record<string, string>;
  done?: string;
};

type FieldProps = {
  label: string;
  name: string;
  type?: "email" | "password" | "text";
  autoComplete?: string;
  hint?: string;
  state: FormState;
};

export function Field({ label, name, type = "text", autoComplete, hint, state }: FieldProps) {
  const id = useId();
  const [shown, setShown] = useState(false);
  const error = state.fields?.[name];
  const notes = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ");
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {hint && (
        <p id={`${id}-hint`} className="hint">
          {hint}
        </p>
      )}
      <input
        id={id}
        name={name}
        type={type === "password" && shown ? "text" : type}
        autoComplete={autoComplete}
        defaultValue={type === "password" ? undefined : state.values?.[name]}
        aria-invalid={error ? true : undefined}
        aria-describedby={notes || undefined}
      />
      {error && (
        <p id={`${id}-error`} className="error">
          {error}
        </p>
      )}
      {type === "password" && (
        <label className="choice small">
          <input
            type="checkbox"
            checked={shown}
            onChange={(event) => setShown(event.target.checked)}
          />
          Show password
        </label>
      )}
    </div>
  );
}

export function RoleChoice({ state }: { state: FormState }) {
  const id = useId();
  const error = state.fields?.role;
  return (
    <fieldset className="field" aria-describedby={error ? `${id}-error` : undefined}>
      <legend>I am</legend>
      <div className="choices">
        {[
          ["graduate", "A graduate looking for work"],
          ["employer", "An employer with jobs to fill"],
        ].map(([value, label]) => (
          <label key={value} className="choice card">
            <input
              type="radio"
              name="role"
              value={value}
              defaultChecked={state.values?.role === value}
            />
            {label}
          </label>
        ))}
      </div>
      {error && (
        <p id={`${id}-error`} className="error">
          {error}
        </p>
      )}
    </fieldset>
  );
}

type FormProps = {
  action: (state: FormState, form: FormData) => Promise<FormState>;
  submit: string;
  initial?: FormState;
  children: (state: FormState) => ReactNode;
};

/** A form that sends itself to a server action and shows what came back. */
export function Form({ action, submit, initial = {}, children }: FormProps) {
  const [state, send, pending] = useActionState(action, initial);
  if (state.done) {
    return (
      <p className="notice" role="status">
        {state.done}
      </p>
    );
  }
  return (
    // noValidate: the API explains mistakes, so they look the same in every browser.
    <form action={send} noValidate>
      {state.message && (
        <p className="notice bad" role="alert">
          {state.message}
        </p>
      )}
      {children(state)}
      <button type="submit" disabled={pending}>
        {pending ? "Please wait…" : submit}
      </button>
    </form>
  );
}
