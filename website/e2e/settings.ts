import path from "node:path";

export const API_PORT = 8100;
export const WEBSITE_PORT = 3100;

/** Holds the test database and the emails it "sent". Emptied at the start of each run. */
export const DATA_DIR = path.join(import.meta.dirname, "..", ".e2e");
export const OUTBOX_DIR = path.join(DATA_DIR, "outbox");

export const ADMIN = { email: "admin@example.com", password: "test admin password" };
