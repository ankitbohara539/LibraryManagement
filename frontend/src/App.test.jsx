import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, test } from "vitest";
import { App } from "./App";

test("renders login page", () => {
  render(<MemoryRouter initialEntries={["/login"]}><App session={null} setSession={() => {}} /></MemoryRouter>);
  expect(screen.getByRole("heading", { name: "Log in" })).toBeInTheDocument();
});

test("guards admin route for user role", () => {
  const session = { token: "x", user: { role: "USER", name: "Reader" } };
  render(<MemoryRouter initialEntries={["/admin"]}><App session={session} setSession={() => {}} /></MemoryRouter>);
  expect(screen.queryByText("Admin Desk")).not.toBeInTheDocument();
});
