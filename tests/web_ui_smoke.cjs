/* Optional browser checks. Install Playwright separately; the web app itself
 * needs only Python. Run against ./course web --no-browser (read-only checks).
 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.BLOCKSMITH_WEB_URL || 'http://127.0.0.1:8040';
const output = process.env.BLOCKSMITH_WEB_SCREENSHOTS;

(async () => {
  const browser = await chromium.launch({ headless: true,
    ...(process.env.PLAYWRIGHT_EXECUTABLE ? { executablePath: process.env.PLAYWRIGHT_EXECUTABLE } : {}) });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce' });
    page.setDefaultTimeout(30000);
    const errors = [], externalRequests = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => { if (!request.url().startsWith(base)) externalRequests.push(request.url()); });
    const screenshot = async name => { if (output) { fs.mkdirSync(output, { recursive: true }); await page.screenshot({ path: path.join(output, name + '.png'), fullPage: true }); } };
    await page.goto(base + '/#/stage/01/lesson');
    await page.locator('#tab-lesson').waitFor();
    assert.equal(await page.locator('#stage-tree [data-stage]').count(), 80);
    assert.equal(await page.locator('.article-reading h1').count(), 0, 'duplicate stage heading');
    assert.ok(!(await page.locator('.article-reading').innerText()).includes('BLOCKSMITH_SOURCE_SYNC'));
    assert.ok(!(await page.locator('.article-reading').innerText()).includes('State: authoring'));
    await screenshot('desktop');
    await page.keyboard.press('/');
    await page.locator('#global-search').fill('07a');
    await page.keyboard.press('Enter');
    await page.waitForURL('**/#/stage/07a/readings');
    await page.locator('#tab-exercises').click();
    await page.locator('.source-task').first().waitFor({ state: 'attached' });
    assert.equal(await page.locator('.source-task').count(), 265, 'all stage source pages loaded');
    assert.ok(await page.locator('.review-prompt').count() > 0);
    await page.locator('#exercise-filter').fill('unsigned');
    assert.ok(await page.locator('.source-task:visible').count() > 0);
    await page.locator('#tab-hints').click();
    assert.equal(await page.locator('.hint-content:visible').count(), 0);
    for (const level of [1, 2, 3]) {
      await page.locator(`[data-reveal-hint="${level}"]`).click();
      assert.ok(await page.locator(`#hint-content-${level}`).isVisible());
    }
    await page.locator('#tab-hints').focus();
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.locator('#tab-checks').getAttribute('aria-selected'), 'true');
    console.log('Stages, hints and keyboard navigation passed');
    await page.locator('#audit-link').click();
    await page.waitForFunction(() => document.querySelector('#audit-index-state')?.textContent.includes('2127 unique source objectives indexed'), { timeout: 30000 });
    assert.ok((await page.locator('#audit-page-label').innerText()).endsWith('of 949'));
    await page.locator('[data-audit-source="riptutorial"]').click();
    assert.ok((await page.locator('#audit-page-label').innerText()).endsWith('of 1178'));
    await page.locator('#audit-next').click();
    assert.ok((await page.locator('#audit-page-label').innerText()).startsWith('41'));
    console.log('All source objectives loaded');
    await page.goto(base + '/#/document/docs%2FARCHITECTURE.md');
    await page.locator('#document-body .mermaid svg').waitFor({ timeout: 20000 });
    assert.ok(await page.locator('#document-body .mermaid svg text').count() >= 5, 'diagram labels must survive sanitization');
    assert.ok((await page.locator('#document-body .mermaid svg').textContent()).includes('Network owner'));
    await screenshot('architecture');
    for (const width of [768, 390, 320]) {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(base + '/#/stage/14a/lesson');
      await page.locator('#tab-lesson').waitFor();
      const size = await page.evaluate(() => ({ full: document.documentElement.scrollWidth, viewport: innerWidth }));
      assert.ok(size.full <= size.viewport + 1, `horizontal page overflow at ${width}: ${JSON.stringify(size)}`);
      if (width <= 390) {
        await page.locator('#mobile-menu-button').click();
        assert.equal(await page.locator('#mobile-menu-button').getAttribute('aria-expanded'), 'true');
        await page.keyboard.press('Escape');
        assert.equal(await page.locator('#mobile-menu-button').getAttribute('aria-expanded'), 'false');
      }
      await screenshot(`width-${width}`);
    }
    // Mock only this browser's job traffic: no actual command or progress write.
    // A cumulative result must expose cases after the first page and escape output.
    const jobId = 'a'.repeat(32);
    await page.route('**/api/jobs', route => route.fulfill({ status: 202, contentType: 'application/json', body: JSON.stringify({ job_id: jobId }) }));
    await page.route(`**/api/jobs/${jobId}`, route => route.fulfill({ contentType: 'application/json', body: JSON.stringify({
      job_id: jobId, action: 'test', stage: '01', status: 'failed', exit_code: 1,
      stdout: 'A bounded console preview', stdout_truncated: true,
      result: { data: [{ stage: '01', lab: { status: 'failed', cases: Array.from({ length: 95 }, (_, index) => ({
        name: `case-${index + 1}`, status: 'failed', expected: 'valid packet', actual: '<img onerror="window.caseExecuted=true">',
      })) } }] },
    }) }));
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.goto(base + '/#/stage/01/lesson');
    await page.locator('#run-stage').click();
    await page.locator('.more-cases').waitFor();
    assert.equal(await page.locator('.job-case').count(), 80);
    await page.locator('.more-cases').click();
    assert.equal(await page.locator('.job-case').count(), 96);
    assert.ok((await page.locator('.job-case').last().innerText()).includes('case-95'));
    assert.ok((await page.locator('#job-console').innerText()).includes('preview truncated'));
    assert.equal(await page.evaluate(() => window.caseExecuted), undefined);
    assert.deepEqual(errors, [], 'browser JavaScript exceptions');
    assert.deepEqual(externalRequests, [], 'course UI assets require network');
    console.log('Browser checks passed: 80 stages, all 2127 objectives, hints, keyboard navigation, diagrams, 768/390/320px, offline assets.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
