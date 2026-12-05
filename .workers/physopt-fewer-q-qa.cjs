const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const vm = require('node:vm');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '..');
function loadData(file, name, baseline = false) {
  const source = baseline
    ? execFileSync('git', ['show', '961dc90:' + file], { cwd: root, encoding: 'utf8', maxBuffer: 32e6 })
    : readFileSync(path.join(root, file), 'utf8');
  const context = { window: {} };
  vm.runInNewContext(source, context);
  return context.window[name];
}

function verifyData() {
  const bank = loadData('data/bank.js', 'QB');
  const oldBank = loadData('data/bank.js', 'QB', true);
  delete bank.built;
  delete oldBank.built;
  assert.equal(JSON.stringify(bank), JSON.stringify(oldBank));
  const learn = loadData('data/learn.js', 'LEARN');
  const oldLearn = loadData('data/learn.js', 'LEARN', true);
  const units = learn.packs.filter(pack => pack.subject === 'physopt');
  assert.deepEqual(Array.from(units, pack => Number(pack.id.match(/-u(\d+)-/)[1])).sort((a, b) => a - b),
    Array.from({ length: 12 }, (_, i) => i + 1));
  let configured = 0, reviews = 0;
  for (const pack of units) {
    const unit = Number(pack.id.match(/-u(\d+)-/)[1]);
    assert.equal(pack.practiceLimit, unit >= 6 ? 8 : undefined);
    if (unit >= 6) configured++;
    delete pack.practiceLimit;
    for (const lesson of pack.lessons) {
      const review = lesson.title.startsWith('國考重點總複習');
      assert.equal(lesson.practiceLimit, unit >= 6 && review ? 15 : undefined);
      if (review) reviews++;
      delete lesson.practiceLimit;
    }
  }
  assert.equal(reviews, 7);
  assert.equal(JSON.stringify(learn.packs), JSON.stringify(oldLearn.packs));
  return { questions: bank.questions.length, packs: learn.packs.length, configured, reviews };
}

const url = pathToFileURL(path.join(root, 'index.html')).href;
async function enter(page, target, fixture) {
  const position = await page.evaluate(({ target, fixture }) => {
    const pack = LEARN_UI.packs.find(pack => pack.id === target.pack);
    const lesson = pack.lessons.find(lesson => lesson.id === target.lesson);
    const index = pack.lessons.indexOf(lesson);
    if (fixture) {
      const i = lesson.steps.findIndex(step => step.type === 'practice');
      const key = SKEY('learn');
      const state = JSON.parse(localStorage.getItem(key) || '{}');
      state.les ??= {};
      state.les[pack.id + '/' + lesson.id] = { i, run: {
        ok: 0, n: 0, sub: fixture.sub || 0, pk: fixture.ids ? { [i]: { items: fixture.ids.map(q => ({ q })) } } : {},
        t0: Date.now()
      } };
      localStorage.setItem(key, JSON.stringify(state));
    }
    return index;
  }, { target, fixture });
  if (fixture) await page.reload();
  await page.locator('#screen .panel').first().waitFor();
  await page.evaluate(pack => { VOL.set('muted', true); App.go('learn', { pack }); }, target.pack);
  await page.locator(`[data-play="${position}"]`).click();
}

const next = page => page.locator('#lpNext').click();
const state = (page, target) => page.evaluate(target => JSON.parse(localStorage.getItem(SKEY('learn'))).les[target.pack + '/' + target.lesson], target);

async function answerCheck(page, check) {
  if (check.kind === 'fill') {
    await page.locator('#lpBody .lc-in').fill(String(check.answer[0]));
    await page.locator('#lpBody .lc-in').press('Enter');
    return;
  }
  const answers = check.kind === 'tf' ? [check.answer ? 0 : 1] : [check.answer].flat();
  for (const index of answers) await page.locator(`#lpBody .lc-opt[data-i="${index}"]`).click();
  if (check.kind === 'multi') await page.locator('#lpBody .lc-confirm').click();
}

async function answerBank(page, question) {
  if (question.type === 'single' || question.type === 'multi') {
    for (const label of question.key) await page.locator(`#lpBody .opt[data-l="${label}"]`).click();
    const confirm = page.locator('#lpBody button.confirm');
    if (await confirm.count()) await confirm.click();
  } else if (question.accept) {
    const parts = page.locator('#lpBody .fill-in');
    if (await parts.count() === 2) {
      const [zh, en] = question.accept[0].split('/').map(text => text.trim());
      await parts.nth(0).fill(zh);
      await parts.nth(1).fill(en);
      await parts.nth(1).press('Enter');
    } else {
      await parts.fill(question.accept[0]);
      await parts.press('Enter');
    }
  } else {
    await page.locator('#lpBody button.gold').click();
    await page.locator('#lpBody button.green').click();
  }
}

async function complete(page, target) {
  const practiceIds = [], segments = new Map();
  let counted = 0, bossAnswers = 0;
  for (let pageNo = 0; pageNo < 100 && !await page.locator('.lp-done').count(); pageNo++) {
    const current = await page.evaluate(target => {
      const lesson = LEARN_UI.packs.find(pack => pack.id === target.pack).lessons.find(lesson => lesson.id === target.lesson);
      const data = JSON.parse(localStorage.getItem(SKEY('learn'))).les[target.pack + '/' + target.lesson];
      const step = lesson.steps[data.i];
      const item = data.run.pk[data.i]?.items[data.run.sub];
      const boss = document.querySelector('#lpBody.t-boss .lc') && lesson.steps
        .flatMap(step => step.type === 'check' ? [step] : step.checks || [])
        .find(check => check.q === LEARN_UI.pageCtx().query);
      return { i: data.i, sub: data.run.sub, kind: step?.type, check: step?.type === 'check' ? step :
        item?.c != null ? step.checks[item.c] : null, boss, q: item?.q && Store.Q[item.q],
        segmentTotal: data.run.pk[data.i]?.items.length };
    }, target);
    const { kind, check, q, boss } = current;
    if (boss) {
      await answerCheck(page, boss);
      bossAnswers++;
    } else if (kind === 'check') {
      await answerCheck(page, check);
      counted++;
    } else if (kind === 'example') {
      await page.locator('#exAll').click();
    } else if (kind === 'practice' && current.segmentTotal) {
      const counter = await page.locator('#lpBody .tag').first().innerText();
      assert.equal(counter, `第 ${current.sub + 1} / ${current.segmentTotal} 題`);
      segments.set(current.i, current.segmentTotal);
      if (current.sub === 0) assert.equal((await state(page, target)).run.bt.mon.max, current.segmentTotal * 10);
      if (q) {
        await answerBank(page, q);
        practiceIds.push(q.id);
      } else {
        await answerCheck(page, check);
        practiceIds.push(check.id);
      }
      counted++;
    }
    if (counted && (kind === 'check' || (kind === 'practice' && current.segmentTotal)) && !boss) {
      const run = (await state(page, target)).run;
      assert.equal(run.n, counted);
      assert.equal(run.ok, counted);
      if (kind === 'practice') assert.equal(run.bt.segUsed, current.sub + 1);
    }
    await next(page);
  }
  assert.equal(await page.locator('.lp-done').count(), 1);
  assert.equal(await page.locator('.lp-stars .on').count(), 3);
  assert.equal(await page.locator('.lp-rank b').innerText(), 'S');
  assert.match(await page.locator('.lp-done').innerText(), new RegExp(`/ ${counted} 題（100%`));
  assert.equal(new Set(practiceIds).size, practiceIds.length);
  return { practiceIds, segments: [...segments.values()], counted, bossAnswers };
}

(async () => {
  const data = verifyData();
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const context = await browser.newContext({ viewport: { width: 1100, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on('pageerror', err => errors.push(String(err)));
  try {
    await page.goto(url);
    await page.locator('#screen .panel').first().waitFor();
    const backup = await page.evaluate(() => Object.entries(localStorage));
    try {
      const u5 = { pack: 'physopt-u5-matrix', lesson: 'l1' };
      const mainStep = loadData('data/learn.js', 'LEARN', true).packs.find(pack => pack.id === u5.pack)
        .lessons.find(lesson => lesson.id === u5.lesson).steps.find(step => step.type === 'practice');
      const mainCount = (mainStep.qids?.length || 0) + mainStep.checks.length + mainStep.pick.n;
      assert.equal(mainCount, 3);
      await enter(page, u5, {});
      const u5Items = Object.values((await state(page, u5)).run.pk)[0].items;
      assert.equal(u5Items.length, mainCount);
      assert.equal(u5Items.filter(item => item.q).length, mainStep.pick.n);
      assert.equal(await page.locator('#lpBody .tag').first().innerText(), `第 1 / ${mainCount} 題`);

      const ordinary = { pack: 'physopt-u8-refraction', lesson: 'l1' };
      const review = { pack: 'physopt-u12-quality', lesson: 'l9' };
      await enter(page, ordinary);
      const ordinaryResult = await complete(page, ordinary);
      assert.equal(ordinaryResult.practiceIds.length, 8);
      await enter(page, review);
      const reviewResult = await complete(page, review);
      assert.equal(reviewResult.practiceIds.length, 15);

      await enter(page, ordinary, {});
      const first = (await state(page, ordinary)).run;
      await page.reload();
      await enter(page, ordinary);
      assert.deepEqual((await state(page, ordinary)).run.pk, first.pk);
      const repeated = Object.values(first.pk).flatMap(pk => pk.items.map(item => item.q));
      const redraws = [repeated];
      for (let i = 0; i < 6; i++) {
        await enter(page, ordinary, {});
        redraws.push(Object.values((await state(page, ordinary)).run.pk).flatMap(pk => pk.items.map(item => item.q)));
      }
      assert.ok(redraws.some(ids => JSON.stringify(ids) !== JSON.stringify(ordinaryResult.practiceIds)));
      assert.ok(redraws.every(ids => ids.length === 8));

      const split = { pack: 'physopt-u6-wave', lesson: 'l5' };
      await enter(page, split, {});
      const splitCounts = Object.values((await state(page, split)).run.pk).map(pk => pk.items.length);
      assert.equal(splitCounts.length, 2);
      assert.equal(splitCounts.reduce((sum, n) => sum + n, 0), 8);

      const short = { pack: 'physopt-u7-eye', lesson: 'l1' };
      await enter(page, short, {});
      const shortPool = Object.values((await state(page, short)).run.pk)[0].items;
      assert.equal(shortPool.length, 4);
      assert.equal(shortPool.filter(item => item.q).length, 3);

      const other = { pack: 'retina-histo-physio', lesson: 'l4' };
      const otherIds = await page.evaluate(target => LEARN_UI.packs.find(pack => pack.id === target.pack)
        .lessons.find(lesson => lesson.id === target.lesson).steps.find(step => step.type === 'practice').qids, other);
      await enter(page, other, {});
      const otherItems = Object.values((await state(page, other)).run.pk)[0].items;
      assert.equal(otherIds.length, 31);
      assert.deepEqual(otherItems.map(item => item.q), otherIds);

      const oldOptions = await page.evaluate(target => LEARN_UI.packs.find(pack => pack.id === target.pack)
        .lessons.find(lesson => lesson.id === target.lesson).steps.find(step => step.type === 'practice').qids, ordinary);
      await enter(page, ordinary, { ids: oldOptions, sub: 4 });
      assert.match(await page.locator('#lpBody .tag').first().innerText(), /5 \/ 10/);
      assert.deepEqual(Object.values((await state(page, ordinary)).run.pk)[0].items.map(item => item.q), oldOptions);
      assert.deepEqual(errors, []);
      console.log(JSON.stringify({ data, u5: { main: mainCount, actual: u5Items.length },
        ordinaryResult, reviewResult, splitCounts, redraws: redraws.length,
        resumedDrawUnchanged: true, legacyPosition: '5/10', shortPool: shortPool.length,
        other: { pack: other.pack, lesson: other.lesson, questions: otherItems.length }, pageErrors: errors }, null, 2));
    } finally {
      await page.evaluate(entries => { localStorage.clear(); for (const [key, value] of entries) localStorage.setItem(key, value); }, backup);
    }
  } finally {
    await context.close();
    await browser.close();
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
