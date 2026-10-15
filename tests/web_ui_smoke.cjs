/* Optional browser checks. Install Playwright separately; the web app itself
 * needs only Python. Run against `python3 -m blocksmith --no-browser`
 * (read-only checks: job traffic is mocked, no progress is written).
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
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce', colorScheme: 'dark' });
    const page = await context.newPage();
    page.setDefaultTimeout(30000);
    const errors = [], externalRequests = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => { if (!request.url().startsWith(base) && !request.url().startsWith('data:')) externalRequests.push(request.url()); });
    const screenshot = async name => { if (output) { fs.mkdirSync(output, { recursive: true }); await page.screenshot({ path: path.join(output, name + '.png') }); } };
    const noOverflow = async label => {
      const size = await page.evaluate(() => ({ full: document.documentElement.scrollWidth, viewport: innerWidth }));
      assert.ok(size.full <= size.viewport + 1, `horizontal page overflow ${label}: ${JSON.stringify(size)}`);
    };

    // Shell, stage rail, lesson reading
    await page.goto(base + '/#/stage/01/lesson');
    await page.locator('#stage-tab-learn').waitFor();
    assert.equal(await page.locator('#stage-tree [data-stage]').count(), 80);
    assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'dark');
    assert.equal(await page.locator('.article-reading h1').count(), 0, 'duplicate stage heading');
    const lesson = await page.locator('.article-reading').innerText();
    assert.ok(!lesson.includes('BLOCKSMITH_SOURCE_SYNC') && !lesson.includes('State: authoring'));
    assert.equal(await page.locator('#stage-tab-learn').getAttribute('aria-selected'), 'true');
    await screenshot('desktop-learn');

    // Palette, tabs (legacy tab names still route), keyboard roving
    await page.keyboard.press('/');
    await page.locator('#palette-input').fill('07a');
    await page.keyboard.press('Enter');
    await page.waitForURL('**/#/stage/07a/learn');
    await page.goto(base + '/#/stage/07a/exercises');
    await page.locator('#stage-tab-build[aria-selected="true"]').waitFor();
    await page.locator('.source-task').first().waitFor({ state: 'attached' });
    assert.ok(await page.locator('.source-task').count() > 0, 'source objectives rendered');
    await page.locator('#exercise-filter').fill('zzzz-no-such-objective');
    assert.equal(await page.locator('.source-task:visible').count(), 0);
    await page.locator('#exercise-filter').fill('');
    await page.locator('#stage-tab-build').focus();
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.locator('#stage-tab-check').getAttribute('aria-selected'), 'true');
    await page.locator('#stage-tab-reflect').click();
    assert.ok(await page.locator('.evidence-form').count() === 2, 'review and client evidence forms');
    await page.locator('#evidence-review-text').fill('too short');
    await page.locator('.evidence-form[data-category="review"] button[type=submit]').click();
    assert.ok((await page.locator('.evidence-form[data-category="review"] .form-message').innerText()).includes('40 characters'));

    // Progressive hints (learn tab)
    await page.goto(base + '/#/stage/07a/learn');
    await page.locator('[data-reveal-hint="1"]').waitFor({ state: 'attached' });
    // At this width the tool column is a collapsed strip above the lesson: one click reaches status, files and hints.
    const toggle = page.locator('.tools-toggle');
    if (await toggle.isVisible()) { await toggle.click(); assert.equal(await toggle.getAttribute('aria-expanded'), 'true'); }
    await page.locator('[data-reveal-hint="1"]').waitFor();
    let hintPosts = 0;
    await page.route('**/api/hints', route => { hintPosts += 1; route.fulfill({ status: 200, contentType: 'application/json', body: '{"ok":true}' }); });
    assert.equal(await page.locator('.hint-body:visible').count(), 0);
    for (const level of [1, 2, 3]) {
      await page.locator(`[data-reveal-hint="${level}"]`).click();
      assert.ok(await page.locator(`#hint-content-${level}`).isVisible());
    }
    assert.equal(hintPosts, 3, 'each hint reveal is recorded');
    await page.unroute('**/api/hints');
    console.log('Stages, palette, tabs, hints and evidence validation passed');

    // Overview, documents, audit
    await page.goto(base + '/#/overview');
    await page.locator('.overview').waitFor();
    await page.locator('.bs-actbar, .bs-empty').first().waitFor();
    const stats = await page.evaluate(() => fetch('/api/stats').then(r => r.json()));
    assert.equal(stats.activity.length, 14);
    const bars = await page.locator('.bs-actbar').count();
    assert.ok(bars === 14 || stats.activity.every(d => !d.runs), 'activity bars match the stats feed');
    assert.ok((await page.locator('.overview').innerText()).includes('Active time excludes gaps over 30 minutes') || Object.keys(stats.active_seconds_by_stage).length === 0);
    assert.ok(await page.evaluate(() => document.fonts.check('500 14px Geist') && document.fonts.check('14px "Geist Mono"')), 'vendored Geist fonts load');
    assert.ok((await page.evaluate(() => performance.getEntriesByType('resource').map(r => r.name))).some(n => n.includes('/vendor/fonts/Geist')), 'font files come from /vendor/fonts');
    await page.goto(base + '/#/documents');
    assert.ok(await page.locator('#document-list li').count() > 0);
    await page.goto(base + '/#/audit/learncpp');
    await page.waitForFunction(() => document.querySelector('#audit-index-state')?.textContent.includes('unique source objectives indexed'), null, { timeout: 60000 });
    const learnTotal = Number((await page.locator('#audit-page-label').innerText()).match(/of (\d+)$/)[1]);
    assert.ok(learnTotal > 100);
    await page.getByRole('radio', { name: 'RIP Tutorial' }).click();
    assert.ok(Number((await page.locator('#audit-page-label').innerText()).match(/of (\d+)$/)[1]) > 100);
    await page.locator('#audit-next').click();
    assert.ok((await page.locator('#audit-page-label').innerText()).startsWith('41'));
    console.log('Overview, documents and source audit passed');

    // Document reader with a sanitized diagram
    await page.goto(base + '/#/document/docs%2FARCHITECTURE.md');
    await page.locator('#document-body .mermaid svg').waitFor({ timeout: 20000 });
    assert.ok(await page.locator('#document-body .mermaid svg text').count() >= 5, 'diagram labels must survive sanitization');
    await screenshot('architecture');

    // Responsive widths and both color schemes: no horizontal page overflow
    for (const scheme of ['dark', 'light']) {
      await page.emulateMedia({ colorScheme: scheme });
      await page.evaluate(() => localStorage.removeItem('blocksmith:theme'));
      for (const width of [1440, 1100, 768, 390, 360, 320]) {
        await page.setViewportSize({ width, height: 900 });
        await page.goto(base + '/#/stage/14a/learn');
        await page.reload();
        await page.locator('#stage-tab-learn').waitFor();
        assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), scheme);
        await noOverflow(`${scheme} ${width}px`);
        if (width <= 899) {
          await page.locator('#menu-button').click();
          assert.equal(await page.locator('#menu-button').getAttribute('aria-expanded'), 'true');
          await page.locator('#stage-search').waitFor({ state: 'visible' });
          await page.keyboard.press('Escape');
          assert.equal(await page.locator('#menu-button').getAttribute('aria-expanded'), 'false');
        }
        if (width === 390 || width === 1440) await screenshot(`${scheme}-${width}`);
      }
    }
    // Theme toggle persists
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.goto(base + '/#/stage/01/learn');
    await page.locator('#theme-toggle').click();
    assert.equal(await page.evaluate(() => localStorage.getItem('blocksmith:theme')), 'dark');
    console.log('Responsive and color-scheme checks passed');

    // Mock only this browser's job traffic: no command or progress write.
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
    await page.goto(base + '/#/stage/01/check');
    assert.ok((await page.locator('#run-stage').innerText()).includes('↵'), 'run shortcut hint is shown');
    await page.keyboard.press('Control+Enter');
    await page.locator('.more-cases').waitFor();
    assert.equal(await page.locator('.job-case').count(), 80);
    await page.locator('.more-cases').click();
    assert.equal(await page.locator('.job-case').count(), 95);
    assert.ok((await page.locator('.job-case').last().innerText()).includes('case-95'));
    await page.locator('.bs-disc-head', { hasText: 'Console output' }).click();
    assert.ok((await page.locator('#job-console').innerText()).includes('preview truncated'));
    assert.ok((await page.locator('#job-status').innerText()).toLowerCase().includes('failed'));
    assert.equal(await page.evaluate(() => window.caseExecuted), undefined);
    await screenshot('results');
    assert.deepEqual(errors, [], 'browser JavaScript exceptions');
    assert.deepEqual(externalRequests, [], 'course UI assets require network');
    console.log('Browser checks passed: 80 stages, palette, tabs, hints, evidence form, audit, diagrams, 1440-320px in both color schemes, job results, offline assets.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
