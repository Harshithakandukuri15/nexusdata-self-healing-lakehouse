import {
  test, expect, type Page
} from "@playwright/test";

const modules = [
  {
    nav: /overview|command center/i,
    heading: /overview|command center|welcome|intelligence you can trust/i
  },
  {
    nav: /business intelligence/i,
    heading: /business intelligence/i
  },
  {
    nav: /data quality/i,
    heading: /trust starts with quality/i
  },
  {
    nav: /^AI Intelligence$/i,
    heading: /discover the unexpected/i
  },
  {
    nav: /self.healing/i,
    heading: /recover with confidence/i
  },
  {
    nav: /cloud operations/i,
    heading: /cloud execution intelligence/i
  },
  {
    nav: /performance/i,
    heading: /measure what matters/i
  },
  {
    nav: /system reports|reports/i,
    heading: /evidence, not assumptions/i
  }
];

async function navigate(page: Page, name: RegExp) {
  const sidebar = page.locator(".sidebar");

  const item = sidebar
    .locator("button, a, [role=button]")
    .filter({ hasText: name })
    .first();

  await expect(item).toBeVisible();

  if (name.test("AI Intelligence")) {
    const responsePromise = page.waitForResponse(
      response =>
        response.url().includes("/api/v1/anomalies") &&
        response.request().method() === "GET" &&
        response.status() === 200,
      { timeout: 30000 }
    );

    await item.click();
    await responsePromise;

    await expect(
      page.getByLabel("Filter anomalies")
    ).toBeVisible({ timeout: 30000 });

  } else {
    await item.click();
  }
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".sidebar")).toBeVisible();
});

test("all eight modules render without runtime errors", async ({ page }) => {
  const errors: string[] = [];

  page.on("pageerror", error => {
    errors.push(error.message);
  });

  for (const module of modules) {
    await navigate(page, module.nav);

    await expect(
      page.getByRole("heading", {
        name: module.heading
      }).first()
    ).toBeVisible();

    await expect(
      page.getByText("Unable to load module", {
        exact: true
      })
    ).toHaveCount(0);
  }

  expect(errors).toEqual([]);
});

test("business metrics and country filtering", async ({ page }) => {
  await navigate(page, /business intelligence/i);

  await expect(
    page.getByText("Gross revenue", { exact: true })
  ).toBeVisible();

  await expect(
    page.getByText(/201,022\.28/)
  ).toBeVisible();

  const country = page.getByLabel("Select country");

  await expect(country).toBeVisible();

  const options = await country.locator("option").allTextContents();

  expect(options.length).toBeGreaterThan(1);

  await country.selectOption({ label: options[1] });

  await expect(country).not.toHaveValue("all");
});

test("product search returns empty results for unknown product", async ({ page }) => {
  await navigate(page, /business intelligence/i);

  const search = page.getByPlaceholder(
    "Search product ID or description..."
  );

  await search.fill("NEXUSDATA-NONEXISTENT-PRODUCT");

  await expect(
    page.getByText("No matching records.", { exact: true })
  ).toBeVisible();

  await search.clear();

  await expect(page.locator(".data-table").first()).toBeVisible();
});

test("quality validation checks are displayed", async ({ page }) => {
  await navigate(page, /data quality/i);

  await expect(
    page.getByRole("heading", {
      name: "Validation integrity"
    })
  ).toBeVisible();

  expect(
    await page.locator(".check-item").count()
  ).toBeGreaterThan(0);
});

test("anomaly explorer supports detector filtering", async ({ page }) => {
  await navigate(page, /^AI Intelligence$/i);

  const filter = page.getByLabel("Filter anomalies");

  await expect(filter).toBeVisible();

  await filter.selectOption("flagged");

  await expect(filter).toHaveValue("flagged");

  await filter.selectOption("normal");

  await expect(filter).toHaveValue("normal");

  await filter.selectOption("all");

  await expect(filter).toHaveValue("all");

  await expect(
    page.getByRole("heading", {
      name: "Model evaluation"
    })
  ).toBeVisible();
});

test("historical recovery replay restores the baseline", async ({ page }) => {
  await navigate(page, /self.healing/i);

  const display = page.locator(".replay-display");

  await expect(display).toContainText("10,000");

  await page.locator(".recovery-stage").nth(1).click();

  await expect(display).toContainText("9,900");

  await page.locator(".recovery-stage").nth(2).click();

  await expect(display).toContainText("10,000");

  await page.getByRole("button", {
    name: "Reset",
    exact: true
  }).click();

  await expect(display).toContainText("Baseline");

  await expect(
    page.getByText(/Historical replay only/)
  ).toBeVisible();
});

test("cloud workflow evidence is displayed", async ({ page }) => {
  await navigate(page, /cloud operations/i);

  await expect(
    page.getByRole("heading", {
      name: "Automated workflow"
    })
  ).toBeVisible();

  expect(
    await page.locator(".cloud-task").count()
  ).toBeGreaterThan(0);
});

test("performance benchmark page renders", async ({ page }) => {
  await navigate(page, /performance/i);

  await expect(
    page.getByRole("heading", {
      name: "Benchmark results",
      exact: true
    })
  ).toBeVisible();

  await expect(
    page.locator(".data-table").first()
  ).toBeVisible();
});

test("report search and inspection work", async ({ page }) => {
  await navigate(page, /system reports|reports/i);

  await expect(page.locator(".report-item")).toHaveCount(9);

  const search = page.getByPlaceholder("Search reports...");

  await search.fill("recovery");

  const filtered = await page.locator(".report-item").count();

  expect(filtered).toBeGreaterThan(0);
  expect(filtered).toBeLessThan(9);

  await page.locator(".report-row").first().click();

  await expect(
    page.locator(".report-details")
  ).toBeVisible();

  await expect(
    page.locator(".report-details .json-viewer")
  ).toBeVisible();
});

test("report inventory JSON download works", async ({ page }) => {
  await navigate(page, /system reports|reports/i);

  const downloadPromise = page.waitForEvent("download");

  await page.getByRole("button", {
    name: "Export JSON",
    exact: true
  }).first().click();

  const download = await downloadPromise;

  expect(download.suggestedFilename()).toBe(
    "report-inventory.json"
  );

  expect(await download.failure()).toBeNull();
});

test("desktop layout avoids horizontal page overflow", async ({ page }) => {
  await navigate(page, /business intelligence/i);

  await expect(
    page.getByRole("heading", {
      name: "Business intelligence",
      exact: true
    })
  ).toBeVisible();

  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth >
    window.innerWidth + 5
  );

  expect(overflow).toBe(false);
});

test("tablet and mobile layouts remain within viewport", async ({ page }) => {
  await navigate(page, /business intelligence/i);

  await expect(
    page.getByRole("heading", {
      name: "Business intelligence",
      exact: true
    })
  ).toBeVisible();

  for (const width of [1024, 768, 390]) {
    await page.setViewportSize({
      width,
      height: 844
    });

    await page.waitForTimeout(300);

    const overflow = await page.evaluate(() =>
      document.documentElement.scrollWidth >
      window.innerWidth + 5
    );

    expect(overflow, `Viewport width: ${width}`).toBe(false);
  }
});
