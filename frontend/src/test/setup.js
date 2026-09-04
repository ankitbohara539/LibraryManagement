import "@testing-library/jest-dom/vitest";
import { vi } from "vitest";

global.fetch = vi.fn(async (url) => {
  const body = String(url).includes("/books")
    ? { total: 0, items: [] }
    : {};
  return { ok: true, status: 200, json: async () => body };
});
