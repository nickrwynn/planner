import { expect, test, type Page } from "@playwright/test";

const WEB = process.env.E2E_WEB_BASE_URL ?? "http://localhost:3000";

type SessionUser = {
  id: string;
  email: string;
  name?: string | null;
};

type CourseRow = {
  id: string;
  name: string;
};

function uniqueSuffix(): string {
  return `${Date.now()}-${Math.random().toString(16).slice(2, 10)}`;
}

function syntheticPassword(suffix: string): string {
  return `BearerHarness-${suffix}`;
}

async function expectLoginWall(page: Page) {
  await expect(page.getByRole("heading", { name: "StudyFlows" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Create account" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Today" })).toHaveCount(0);
}

async function registerThroughUi(page: Page, email: string, password: string, name: string) {
  await page.goto("/");
  await expectLoginWall(page);
  await page.locator('input[name="reg_name"]').fill(name);
  await page.locator('input[name="reg_email"]').fill(email);
  await page.locator('input[name="reg_password"]').fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Today" })).toBeVisible();
}

async function loginThroughUi(page: Page, email: string, password: string) {
  await page.goto("/");
  await expectLoginWall(page);
  await page.locator('input[name="login_email"]').fill(email);
  await page.locator('input[name="login_password"]').fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

async function sessionJson<T>(page: Page, path: string): Promise<{ status: number; body: T | null }> {
  return page.evaluate(async (requestPath) => {
    const refresh = await fetch("/backend/auth/refresh", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: "{}",
      cache: "no-store",
    });
    const headers: Record<string, string> = {};
    if (refresh.ok) {
      const body = (await refresh.json()) as { access_token?: string };
      if (body.access_token) headers.Authorization = `Bearer ${body.access_token}`;
    }
    const res = await fetch(`/backend${requestPath}`, { headers, credentials: "include", cache: "no-store" });
    let body: unknown = null;
    try {
      body = await res.json();
    } catch {
      body = null;
    }
    return { status: res.status, body: body as T | null };
  }, path);
}

async function createCourseThroughUi(page: Page, courseName: string) {
  await page.goto("/courses");
  await expect(page.getByRole("heading", { name: "Courses" })).toBeVisible();
  const addCourse = page.getByRole("button", { name: "Add course" });
  if (await addCourse.isVisible()) {
    await addCourse.click();
  }
  await page.getByPlaceholder("Course name (e.g. MATH Probability)").fill(courseName);
  await page.getByRole("button", { name: "Create course" }).click();
  await expect(page.getByRole("link", { name: courseName })).toBeVisible();
}

test.describe("production-equivalent bearer auth", () => {
  test("UI register establishes a session and /auth/me returns that user", async ({ page }) => {
    const suffix = uniqueSuffix();
    const email = `bearer-a-${suffix}@example.test`;
    const password = syntheticPassword(suffix);
    const courseName = `Bearer Course A ${suffix}`;

    await registerThroughUi(page, email, password, "Bearer User A");
    await createCourseThroughUi(page, courseName);

    const me = await sessionJson<SessionUser>(page, "/auth/me");
    expect(me.status).toBe(200);
    expect(me.body?.email).toBe(email);
    expect(me.body?.id).toBeTruthy();

    const courses = await sessionJson<CourseRow[]>(page, "/courses");
    expect(courses.status).toBe(200);
    expect(courses.body?.some((course) => course.name === courseName)).toBeTruthy();
  });

  test("UI login after a fresh context restores the same user", async ({ page, browser }) => {
    const suffix = uniqueSuffix();
    const email = `bearer-login-${suffix}@example.test`;
    const password = syntheticPassword(suffix);

    await registerThroughUi(page, email, password, "Bearer Login User");
    const registered = await sessionJson<SessionUser>(page, "/auth/me");
    expect(registered.status).toBe(200);
    expect(registered.body?.email).toBe(email);

    await page.getByRole("button", { name: "Sign out" }).click();
    await expectLoginWall(page);

    const fresh = await browser.newContext();
    const freshPage = await fresh.newPage();
    try {
      await freshPage.goto(`${WEB}/`);
      await expectLoginWall(freshPage);
      await loginThroughUi(freshPage, email, password);
      await expect(freshPage.getByRole("heading", { name: "Today" })).toBeVisible();

      const me = await sessionJson<SessionUser>(freshPage, "/auth/me");
      expect(me.status).toBe(200);
      expect(me.body?.email).toBe(email);
      expect(me.body?.id).toBe(registered.body?.id);
    } finally {
      await fresh.close();
    }
  });

  test("missing and invalid tokens are rejected", async ({ request }) => {
    const missing = await request.get(`${WEB}/backend/courses`);
    expect(missing.status()).toBe(401);

    const invalid = await request.get(`${WEB}/backend/auth/me`, {
      headers: { Authorization: "Bearer invalid-token" }
    });
    expect(invalid.status()).toBe(401);

    const missingMe = await request.get(`${WEB}/backend/auth/me`);
    expect(missingMe.status()).toBe(401);
  });

  test("wrong password is rejected by the login UI", async ({ page }) => {
    const suffix = uniqueSuffix();
    const email = `bearer-wrong-${suffix}@example.test`;
    const password = syntheticPassword(suffix);

    await registerThroughUi(page, email, password, "Bearer Wrong Password");
    await page.getByRole("button", { name: "Sign out" }).click();
    await expectLoginWall(page);

    await loginThroughUi(page, email, `${password}-wrong`);
    await expect(page.getByText("Incorrect password")).toBeVisible();
    await expectLoginWall(page);
  });

  test("no session shows the login wall", async ({ page }) => {
    await page.goto("/");
    await expectLoginWall(page);
    await page.goto("/courses");
    await expectLoginWall(page);
  });

  test("two users cannot read each other's courses", async ({ browser }) => {
    const suffix = uniqueSuffix();
    const passwordA = syntheticPassword(`a-${suffix}`);
    const passwordB = syntheticPassword(`b-${suffix}`);
    const emailA = `bearer-iso-a-${suffix}@example.test`;
    const emailB = `bearer-iso-b-${suffix}@example.test`;
    const courseA = `Isolation Course A ${suffix}`;
    const courseB = `Isolation Course B ${suffix}`;

    const contextA = await browser.newContext();
    const contextB = await browser.newContext();
    const pageA = await contextA.newPage();
    const pageB = await contextB.newPage();

    try {
      await registerThroughUi(pageA, emailA, passwordA, "Isolation User A");
      await createCourseThroughUi(pageA, courseA);
      const coursesA = await sessionJson<CourseRow[]>(pageA, "/courses");
      expect(coursesA.status).toBe(200);
      const ownedA = coursesA.body?.find((course) => course.name === courseA);
      expect(ownedA?.id).toBeTruthy();

      await registerThroughUi(pageB, emailB, passwordB, "Isolation User B");
      await createCourseThroughUi(pageB, courseB);
      const coursesB = await sessionJson<CourseRow[]>(pageB, "/courses");
      expect(coursesB.status).toBe(200);
      const ownedB = coursesB.body?.find((course) => course.name === courseB);
      expect(ownedB?.id).toBeTruthy();

      expect(coursesA.body?.some((course) => course.name === courseB)).toBeFalsy();
      expect(coursesB.body?.some((course) => course.name === courseA)).toBeFalsy();

      const aReadsB = await sessionJson<{ detail?: string }>(pageA, `/courses/${ownedB!.id}`);
      expect(aReadsB.status).toBe(404);
      const bReadsA = await sessionJson<{ detail?: string }>(pageB, `/courses/${ownedA!.id}`);
      expect(bReadsA.status).toBe(404);

      await pageA.goto(`/courses/${ownedB!.id}`);
      await expect(pageA.getByText(courseB)).toHaveCount(0);
      await pageB.goto(`/courses/${ownedA!.id}`);
      await expect(pageB.getByText(courseA)).toHaveCount(0);
    } finally {
      await contextA.close();
      await contextB.close();
    }
  });
});
