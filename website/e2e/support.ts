import { randomUUID } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { expect, type Page } from "@playwright/test";
import { OUTBOX_DIR } from "./settings";

export const PASSWORD = "correct horse battery";

/** A new address each time, so tests can run side by side. */
export const newEmail = () => `person-${randomUUID()}@example.com`;

function emailsTo(address: string): string[] {
  if (!existsSync(OUTBOX_DIR)) return []; // Nothing has been sent yet.
  return readdirSync(OUTBOX_DIR)
    .filter((name) => name.endsWith(".txt"))
    .sort()
    .map((name) => readFileSync(path.join(OUTBOX_DIR, name), "utf8"))
    .filter((email) => email.startsWith(`To: ${address}`));
}

/** Waits for an email with this subject and returns the link in it. */
export async function linkFrom(address: string, subject: string): Promise<string> {
  const find = () => emailsTo(address).findLast((email) => email.includes(`Subject: ${subject}`));
  await expect.poll(find, { message: `email "${subject}"` }).toBeTruthy();
  return find()!.match(/http\S+token=\S+/)![0];
}

export async function register(page: Page, role: "graduate" | "employer", email: string) {
  await page.goto("/");
  await page.getByRole("link", { name: `Register as a${role === "employer" ? "n" : ""} ${role}` }).click();
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();
  await page.goto(await linkFrom(email, "Confirm your email address"));
  await page.getByRole("button", { name: "Confirm my email address" }).click();
  await expect(page.getByText("Your email address is confirmed.")).toBeVisible();
}

export async function signIn(page: Page, email: string, password = PASSWORD) {
  await page.goto("/sign-in");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}
