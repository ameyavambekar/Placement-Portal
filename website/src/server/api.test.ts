import { afterEach, expect, test, vi } from "vitest";
import { callApi } from "./api";

afterEach(() => vi.unstubAllGlobals());

test("passes the API's explanation of a mistake through", async () => {
  const error = {
    code: "invalid_input",
    message: "Some of the details need fixing.",
    fields: { email: "Enter a valid email address." },
  };
  vi.stubGlobal("fetch", async () => Response.json({ error }, { status: 422 }));
  expect(await callApi("/auth/register", { body: {} })).toEqual({
    ok: false,
    status: 422,
    ...error,
  });
});

test("says the portal is unavailable when the API cannot be reached", async () => {
  vi.stubGlobal("fetch", async () => {
    throw new TypeError("fetch failed");
  });
  const result = await callApi("/me");
  expect(result).toMatchObject({ ok: false, code: "unavailable" });
});
