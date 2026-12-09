/* Optional browser checks. Start the local workspace and install Playwright
 * separately. Job and evidence POSTs are mocked so the smoke run is read-only. */
const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.BLOCKSMITH_WEB_URL || 'http://127.0.0.1:8040';

(async () => {
  const browser = await chromium.launch({ headless: true,
    ...(process.env.PLAYWRIGHT_EXECUTABLE ? { executablePath: process.env.PLAYWRIGHT_EXECUTABLE } : {}) });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce', colorScheme: 'dark' });
    const errors = [];
    const externalRequests = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => {
      if (!request.url().startsWith(base) && !request.url().startsWith('data:')) externalRequests.push(request.url());
    });

    await page.goto(base + '/');
    await page.getByRole('heading', { name: 'Build your own Minecraft server' }).waitFor();
    assert.equal(await page.locator('#stage-tree [data-milestone]').count(), 22);
    assert.match(await page.locator('#view').innerText(), /640 of 640 concepts and 2127 of 2127 source objectives/);
    assert.equal(await page.getByRole('link', { name: 'C++ practice' }).count(), 0);
    await page.locator('#stage-tree [data-milestone="01"]').click();
    await page.getByRole('heading', { name: 'Start with a predictable server' }).waitFor();
    assert.equal(await page.locator('#view details').count(), 3);
    await page.getByRole('link', { name: 'Split declarations from definitions' }).click();
    await page.waitForURL('**/#/project/01/lab/02');
    await page.getByRole('heading', { name: 'Split declarations from definitions' }).waitFor();
    assert.ok(await page.locator('.project-lab-tasks .objective').count() > 100);
    assert.ok(await page.getByRole('link', { name: 'RIP Tutorial', exact: true }).count());
    assert.ok(await page.getByRole('link', { name: 'LearnCpp', exact: true }).count());

    let evidence;
    await page.route('**/api/evidence', route => {
      evidence = route.request().postDataJSON();
      return route.fulfill({ status: 201, json: { status: 'self-reported' } });
    });
    await page.getByLabel('Implementation and evidence').fill('I built two translation units and observed the single definition link successfully.');
    await page.getByRole('button', { name: 'Save lab evidence' }).click();
    await page.getByText('Evidence saved as a learner report.').waitFor();
    assert.equal(evidence.category, 'project-lab');
    assert.equal(evidence.stage, '02');

    // While inside a lab, the run bar checks the containing server milestone.
    let job;
    const jobId = 'a'.repeat(32);
    await page.route('**/api/jobs', route => {
      job = route.request().postDataJSON();
      return route.fulfill({ status: 202, json: { job_id: jobId } });
    });
    await page.route(`**/api/jobs/${jobId}`, route => route.fulfill({ json: {
      job_id: jobId, action: 'project-test', stage: '01', status: 'failed', exit_code: 1,
      result: { data: { milestones: [{ stage: '01', status: 'failed', checks: [{ name: 'offline', status: 'failed',
        cases: Array.from({ length: 95 }, (_, index) => ({ name: `case-${index + 1}`, status: 'failed',
          expected: 'valid packet', actual: '<img onerror="window.caseExecuted=true">' })) }] }] } },
    } }));
    await page.keyboard.press('Control+Enter');
    await page.locator('.more-cases').waitFor();
    assert.equal(job.action, 'project-test');
    assert.equal(job.stage, '01');
    assert.equal(job.through, true);
    assert.equal(await page.locator('.job-case').count(), 80);
    await page.locator('.more-cases').click();
    assert.equal(await page.locator('.job-case').count(), 95);
    assert.equal(await page.evaluate(() => window.caseExecuted), undefined);

    await page.goto(base + '/#/stage/39/learn');
    await page.waitForURL('**/#/project/24/lab/39');
    await page.getByRole('heading', { name: 'Prove section indices at compile time' }).waitFor();
    await page.keyboard.press('/');
    await page.locator('#palette-input').fill('Split declarations from definitions');
    await page.keyboard.press('Enter');
    await page.waitForURL('**/#/project/01/lab/02');

    await page.goto(base + '/#/document/docs%2FARCHITECTURE.md');
    await page.locator('#document-body .mermaid svg').waitFor();
    await page.goto(base + '/#/audit/learncpp');
    await page.locator('#audit-results a[href^="#/project/"]').first().waitFor();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(base + '/#/project/01/lab/02');
    await page.getByRole('heading', { name: 'Split declarations from definitions' }).waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    assert.deepEqual(errors, []);
    assert.deepEqual(externalRequests, []);
    console.log('Project milestones, integrated labs, evidence, search, audit, and responsive layout passed.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
