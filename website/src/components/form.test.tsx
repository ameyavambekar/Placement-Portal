import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { Field } from "./form";

afterEach(cleanup);

test("a field shows its mistake and ties it to the input", () => {
  const state = { fields: { email: "Enter a valid email address." }, values: { email: "asha" } };
  render(<Field label="Email address" name="email" type="email" state={state} />);
  const input = screen.getByLabelText<HTMLInputElement>("Email address");
  expect(input.value).toBe("asha");
  expect(input.getAttribute("aria-invalid")).toBe("true");
  const note = document.getElementById(input.getAttribute("aria-describedby")!);
  expect(note?.textContent).toBe("Enter a valid email address.");
});

test("a password is never filled back in", () => {
  const state = { values: { password: "secret" } };
  render(<Field label="Password" name="password" type="password" state={state} />);
  expect(screen.getByLabelText<HTMLInputElement>("Password").value).toBe("");
});
