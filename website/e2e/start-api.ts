/** Starts the API on a new, empty test database. Playwright runs this. */
import { spawn, spawnSync } from "node:child_process";
import { existsSync, rmSync } from "node:fs";
import path from "node:path";
import { ADMIN, API_PORT, DATA_DIR, OUTBOX_DIR, WEBSITE_PORT } from "./settings.ts";

const api = path.join(import.meta.dirname, "..", "..", "api");
const installed = [".venv/bin/python", ".venv/Scripts/python.exe"]
  .map((file) => path.join(api, file))
  .find((file) => existsSync(file));
const python = process.env.API_PYTHON ?? installed ?? "python";

rmSync(DATA_DIR, { recursive: true, force: true });

const env = {
  ...process.env,
  APP_ENV: "test", // The API refuses to use TursoDB in this mode.
  TURSO_DATABASE_URL: path.join(DATA_DIR, "portal.db"),
  WEBSITE_URL: `http://localhost:${WEBSITE_PORT}`,
  EMAIL_BACKEND: "outbox",
  OUTBOX_DIR,
};

const admin = spawnSync(python, ["-m", "app.create_admin", ADMIN.email], {
  cwd: api,
  env,
  input: `${ADMIN.password}\n`,
  stdio: ["pipe", "inherit", "inherit"],
});
if (admin.status !== 0) process.exit(1);

spawn(
  python,
  ["-m", "uvicorn", "app.main:create_app", "--factory", "--port", String(API_PORT)],
  { cwd: api, env, stdio: "inherit" },
).on("exit", (code) => process.exit(code ?? 1));
