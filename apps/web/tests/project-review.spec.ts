import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

test("reviewer can save evidence and approve a versioned request", async ({
  page,
}, testInfo) => {
  if (!process.env.SCOPE_TEST_WEB_URL)
    throw new Error("Set SCOPE_TEST_WEB_URL to a disposable workspace.");
  await page.goto("/");
  await page
    .getByRole("button", { name: "Create account", exact: true })
    .click();
  await page.getByLabel("First name", { exact: true }).fill("Test");
  await page.getByLabel("Last name", { exact: true }).fill("Reviewer");
  await page.getByLabel("Email address").fill(randomUUID() + "@example.test");
  await page
    .getByLabel("Password", { exact: true })
    .fill("disposable-test-password");
  await page
    .locator("form")
    .getByRole("button", { name: "Create account" })
    .click();
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByLabel("Project name").fill("Checkout pilot");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  const original = Buffer.from("%PDF-1.7\nscan\x00\xff\n%%EOF", "latin1");
  await page.getByLabel("Choose evidence file").setInputFiles({
    name: "Signed scan.pdf", mimeType: "application/pdf", buffer: original,
  });
  await page.getByRole("button", { name: "Upload file" }).click();
  await page.getByRole("button", { name: "Download Signed scan.pdf" }).waitFor();
  await page.reload();
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download Signed scan.pdf" }).click();
  const download = await downloaded;
  expect(download.suggestedFilename()).toBe("Signed scan.pdf");
  expect(await readFile((await download.path())!)).toEqual(original);
  await page.getByRole("button", { name: "Add source" }).click();
  await page.getByLabel("Document title").fill("Signed proposal");
  await page.getByLabel("Document ID").fill("scope");
  await page.getByLabel("Section or ticket reference").fill("Section 3");
  await page.getByLabel("Applicability").fill("Checkout pilot");
  await page
    .getByLabel("Exact source excerpt")
    .fill("Send an email receipt after checkout.");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Signed proposal" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Reviews", exact: true }).click();
  await page.getByRole("button", { name: "New request" }).click();
  await page.getByLabel("Request title").fill("Email receipt");
  await page.getByLabel("Client message").fill("Can we email a receipt?");
  await page.getByLabel("Proposed decision").selectOption("included");
  await page.getByRole("checkbox").check();
  await page
    .getByLabel("Reason or clarification question")
    .fill("The signed proposal covers receipts.");
  await page.getByRole("button", { name: "Save revision" }).click();
  await page.getByRole("button", { name: "Approve revision" }).click();
  await page.getByRole("button", { name: "Tasks", exact: true }).click();
  await expect(
    page.getByText("implementation task", { exact: false }),
  ).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: "Reviews", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Email receipt" }),
  ).toBeVisible();
  await page.getByText("Revision history and cited evidence").click();
  await page.screenshot({ path: testInfo.outputPath("review.png") });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
