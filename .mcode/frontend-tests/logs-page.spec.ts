/**
 * logs-page.spec.ts
 *
 * Tests the Email Logs page (/logs).
 * Selectors from QA report DOM snapshot.
 */
import { test, expect } from "@playwright/test";

test.describe("Logs page (/logs)", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/logs");
  });

  test("page title is correct", async ({ page }) => {
    await expect(page).toHaveTitle("SMTP Testing Tool - Email Logs");
  });

  test("Email Sending Logs card header is visible", async ({ page }) => {
    const header = page
      .locator(".card-header")
      .filter({ hasText: "Email Sending Logs" });
    await expect(header).toBeVisible();
  });

  test("card header h5 contains 'Email Sending Logs'", async ({ page }) => {
    await expect(page.locator(".card-header h5")).toContainText(
      "Email Sending Logs"
    );
  });

  test("card header has purple-to-blue gradient", async ({ page }) => {
    const gradient = await page.evaluate(() => {
      const el = document.querySelector(".card-header");
      return el ? getComputedStyle(el).backgroundImage : "";
    });
    expect(gradient).toContain("124, 58, 237");
    expect(gradient).toContain("59, 130, 246");
  });

  test("Clear Logs button is visible", async ({ page }) => {
    await expect(
      page.getByRole("button", { name: "Clear Logs" })
    ).toBeVisible();
  });

  test("navbar link to Logs navigates correctly", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("link", { name: "Logs" }).click();
    await expect(page).toHaveURL(/\/logs/);
    await expect(page.locator(".card-header h5")).toContainText(
      "Email Sending Logs"
    );
  });
});

const XSS_PAYLOAD = '<img src=x onerror="alert(1)">';

const TEST_LOG = {
  timestamp: "2025-01-01 12:00:00",
  profile: "TestProfile",
  sender: "sender@example.com",
  recipients: ["user@example.com", XSS_PAYLOAD],
  cc: [`cc${XSS_PAYLOAD}@example.com`],
  bcc: [],
  subject: "Modal Test Subject",
  status: "Success",
  attachments: [`file${XSS_PAYLOAD}.pdf`],
  server: "smtp.example.com:587",
  message_id: "<modal-test@example.com>",
  smtp_log: [],
  error: null,
  body: "Test body",
  body_type: "plain",
};

test.describe("Log detail modal XSS remediation", () => {
  test.beforeEach(async ({ page }) => {
    await page.route("**/logs", async (route) => {
      const response = await route.fetch();
      let body = await response.text();

      body = body.replace(
        /var logEntries = \[.*?\];/,
        `var logEntries = ${JSON.stringify([TEST_LOG])};`
      );

      body = body.replace(
        "</body>",
        `<button
          id="test-view-log-trigger"
          class="btn btn-sm btn-info view-log"
          data-log-index="0"
          style="position:fixed;bottom:0;left:0;z-index:9999;opacity:0.01"
        >trigger</button></body>`
      );

      await route.fulfill({ response, body });
    });

    await page.goto("/logs");
  });

  test("modal opens when view-log button is clicked", async ({ page }) => {
    await page.locator("#test-view-log-trigger").click();
    await expect(page.locator("#logDetailsModal")).toBeVisible();
  });

  test("recipients are rendered as plain text — XSS payload not injected as HTML", async ({
    page,
  }) => {
    await page.locator("#test-view-log-trigger").click();
    const modal = page.locator("#logDetailsModal");
    await expect(modal).toBeVisible();

    const recipients = modal.locator("#logRecipients");
    await expect(recipients).toContainText(XSS_PAYLOAD);
    await expect(recipients.locator("img")).toHaveCount(0);
  });

  test("CC addresses are rendered as plain text — XSS payload not injected as HTML", async ({
    page,
  }) => {
    await page.locator("#test-view-log-trigger").click();
    const modal = page.locator("#logDetailsModal");
    await expect(modal).toBeVisible();

    const cc = modal.locator("#logCc");
    await expect(cc).toContainText(`cc${XSS_PAYLOAD}@example.com`);
    await expect(cc.locator("img")).toHaveCount(0);
  });

  test("attachment filenames are rendered as plain text — XSS payload not injected as HTML", async ({
    page,
  }) => {
    await page.locator("#test-view-log-trigger").click();
    const modal = page.locator("#logDetailsModal");
    await expect(modal).toBeVisible();

    await modal.getByRole("tab", { name: "Attachments" }).click();

    const attachments = modal.locator("#logAttachments");
    await expect(attachments).toContainText(`file${XSS_PAYLOAD}.pdf`);
    await expect(attachments.locator("img")).toHaveCount(0);
  });

  test("modal displays correct basic log metadata", async ({ page }) => {
    await page.locator("#test-view-log-trigger").click();
    const modal = page.locator("#logDetailsModal");
    await expect(modal).toBeVisible();

    await expect(modal.locator("#logTimestamp")).toHaveText(TEST_LOG.timestamp);
    await expect(modal.locator("#logSender")).toHaveText(TEST_LOG.sender);
    await expect(modal.locator("#logSubject")).toHaveText(TEST_LOG.subject);
  });
});
