import { expect, test } from "@playwright/test";
import { ADMIN } from "./settings";
import { linkFrom, newEmail, PASSWORD, register, signIn } from "./support";

for (const role of ["graduate", "employer"] as const) {
  test(`${role} registers, signs in and signs out`, async ({ page, context }) => {
    const email = newEmail();
    await register(page, role, email);
    await signIn(page, email);
    await expect(page).toHaveURL(`/${role}`);
    await expect(page.getByText(`Signed in as ${email}`)).toBeVisible();

    const [cookie] = await context.cookies();
    expect(cookie).toMatchObject({ httpOnly: true, secure: true, sameSite: "Lax" });
    expect(cookie.expires).toBeGreaterThan(Date.now() / 1000);

    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByText("You are signed out.")).toBeVisible();
    expect(await context.cookies()).toEqual([]);
    await page.goto(`/${role}`);
    await expect(page).toHaveURL("/sign-in");
  });
}

test("admin signs in and lands on the admin home page", async ({ page }) => {
  await signIn(page, ADMIN.email, ADMIN.password);
  await expect(page.getByRole("heading", { name: "Admin home" })).toBeVisible();
});

test("pages that need sign-in send visitors to the sign-in page", async ({ page }) => {
  for (const path of ["/graduate", "/employer", "/admin"]) {
    await page.goto(path);
    await expect(page).toHaveURL("/sign-in");
  }
});

test("a page for another role refuses to open", async ({ page }) => {
  const email = newEmail();
  await register(page, "graduate", email);
  await signIn(page, email);
  await expect(page).toHaveURL("/graduate");
  await page.goto("/admin");
  await expect(page.getByText("This page is for another kind of account")).toBeVisible();
  await expect(page.getByText("Admin home")).toBeHidden();
  await page.getByRole("link", { name: "Go to your home page" }).click();
  await expect(page).toHaveURL("/graduate");
});

test("mistakes are explained next to the field", async ({ page }) => {
  await page.goto("/register");
  await page.getByLabel("Email address").fill("not-an-email");
  await page.getByLabel("Password", { exact: true }).fill("short");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByLabel("Email address")).toHaveAccessibleDescription(
    /Enter a valid email address/,
  );
  await expect(page.getByLabel("Password", { exact: true })).toHaveAccessibleDescription(
    /Use 10 to 128 characters/,
  );
  await expect(page.getByText("Choose graduate or employer.")).toBeVisible();
  await expect(page.getByLabel("Email address")).toHaveValue("not-an-email");
});

test("a wrong password is refused", async ({ page }) => {
  await signIn(page, newEmail(), "not the password");
  await expect(page.getByText("The email address or password is not right.")).toBeVisible();
});

test("a forgotten password is reset with an emailed link that works once", async ({ page }) => {
  const email = newEmail();
  await register(page, "graduate", email);
  await page.goto("/sign-in");
  await page.getByRole("link", { name: "Forgotten your password?" }).click();
  await expect(page.getByRole("heading", { name: "Reset your password" })).toBeVisible();
  await page.getByLabel("Email address").fill(email);
  await page.getByRole("button", { name: "Send the link" }).click();
  await expect(page.getByText("If that address has an account")).toBeVisible();

  const link = await linkFrom(email, "Reset your password");
  const choose = async (password: string) => {
    await page.goto(link);
    await page.getByLabel("New password").fill(password);
    await page.getByRole("button", { name: "Change password" }).click();
  };
  await choose("a brand new password");
  await expect(page.getByText("Your password is changed.")).toBeVisible();
  await signIn(page, email, "a brand new password");
  await expect(page).toHaveURL("/graduate");

  await choose(PASSWORD);
  await expect(page.getByText("This link has expired or was already used.")).toBeVisible();
});

test("no page scrolls sideways", async ({ page }) => {
  for (const path of ["/", "/register", "/sign-in", "/check-email", "/forgot-password"]) {
    await page.goto(path);
    const extra = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(extra, path).toBe(0);
  }
});
