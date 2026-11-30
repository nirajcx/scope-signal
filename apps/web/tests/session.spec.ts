import { expect, test } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("session renewal and a failed note send preserve the workspace", async ({
  page,
  context,
}) => {
  if (!process.env.SCOPE_TEST_WEB_URL)
    throw new Error("Set SCOPE_TEST_WEB_URL to a disposable workspace.");
  await page.goto("/");
  await page.request.post("/api/auth/signup", {
    data: {
      email: randomUUID() + "@example.test",
      password: "disposable-test-password",
      first_name: "Demo",
      last_name: "PM",
      age: 30,
      gender: "prefer_not_to_say",
    },
  });
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Project reviews" }),
  ).toBeVisible();
  await context.clearCookies({ name: "scope_access" });
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Project reviews" }),
  ).toBeVisible();
  const menu = page.getByRole("button", { name: "Workspace menu" });
  if (await menu.isVisible()) await menu.click();
  await page.getByRole("button", { name: "New Chat", exact: true }).click();
  await page.getByLabel("Project note").fill("Check the signed amendment.");
  await page.route("**/api/chats/*/messages", (route) =>
    route.fulfill({ status: 503, json: { detail: "Please retry" } }),
  );
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByRole("main").getByRole("alert")).toHaveText(
    "Please retry",
  );
  await expect(page.getByLabel("Project note")).toHaveValue(
    "Check the signed amendment.",
  );
  await page.unroute("**/api/chats/*/messages");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByLabel("Project note")).toHaveValue("");
  await expect(
    page.getByText("Check the signed amendment.", { exact: true }).last(),
  ).toBeVisible();
});
