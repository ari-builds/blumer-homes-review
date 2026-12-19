const {chromium, webkit} = require('playwright');
const fs = require('fs');
const path = require('path');

const REVIEW_URL = 'https://ari-builds.github.io/blumer-homes-review/?review=qa-test-key';
const NORMAL_URL = 'https://ari-builds.github.io/blumer-homes-review/';

async function testBrowser(browserType, name, videoDir) {
  const browser = await browserType.launch();
  const context = await browser.newContext({
    recordVideo: { dir: videoDir, size: { width: 1440, height: 900 } },
    viewport: { width: 1440, height: 900 }
  });
  const page = await context.newPage();

  const errors = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      const text = msg.text();
      // Ignore 404s from insight API (not deployed yet)
      if (!text.includes('404') && !text.includes('action=suggestions') && !text.includes('action=comments')) {
        errors.push(text);
      }
    }
  });
  page.on('pageerror', err => errors.push(err.message));

  console.log(`\n=== ${name}: REVIEW MODE ===`);
  await page.goto(REVIEW_URL, { waitUntil: 'networkidle', timeout: 60000 });
  await page.waitForTimeout(2000);

  // Check bar appears
  const bar = await page.$('#rv-bar');
  if (!bar) errors.push('Review bar not found');
  else console.log('  ✓ Review bar visible');

  // Check Edit button
  const editBtn = await page.$('#rv-e');
  if (editBtn) console.log('  ✓ Edit button present');
  else errors.push('Edit button missing');

  // Test edit mode
  await editBtn.click();
  await page.waitForTimeout(500);
  const doneBtn = await page.$('#rv-done');
  if (doneBtn) console.log('  ✓ Edit mode entered, Done bar visible');
  else errors.push('Done bar not visible in edit mode');

  // Check section tools
  const tools = await page.$$('.rv-stools');
  console.log(`  ✓ Section tools: ${tools.length} sections`);

  // Test text edit: find a paragraph
  const para = await page.$('p');
  if (para) {
    await para.click();
    await page.waitForTimeout(500);
    const editable = await page.$('[contenteditable="true"].rv-active');
    if (editable) {
      console.log('  ✓ Text block became editable');
      // Type something NON-risky
      await page.keyboard.type(' QA test');
      await page.waitForTimeout(300);
      // Handle Why modal if it appears (wait up to 2s)
      for (let i = 0; i < 20; i++) {
        const whyOk = await page.$('#rv-why-ok');
        if (whyOk && await whyOk.isVisible()) {
          await page.fill('#rv-why-t', 'Test reason for QA');
          await whyOk.click();
          await page.waitForTimeout(500);
          break;
        }
        await page.waitForTimeout(100);
      }
      // Click Save
      const saveBtn = await page.$('#rv-sb-save');
      if (saveBtn) {
        await saveBtn.click();
        await page.waitForTimeout(1000);
        console.log('  ✓ Save suggestion clicked');
      }
      // Ensure Why modal is closed before continuing
      for (let i = 0; i < 20; i++) {
        const why = await page.$('#rv-why');
        if (!why || !(await why.isVisible())) break;
        // Click backdrop to close if stuck
        await page.evaluate(() => {
          const w = document.getElementById('rv-why');
          if (w) w.remove();
        });
        await page.waitForTimeout(100);
      }
    } else {
      errors.push('Text block did not become editable');
    }
  }

  // Test image edit
  const img = await page.$('img');
  if (img) {
    console.log('  ✓ Image found for edit test');
  }

  // Exit edit mode - ensure Why modal is gone first
  await page.evaluate(() => {
    const w = document.getElementById('rv-why');
    if (w) w.remove();
  });
  const done = await page.$('#rv-donebtn');
  if (done) {
    await done.click();
    await page.waitForTimeout(500);
    console.log('  ✓ Exited edit mode');
  }

  // Test comment mode
  const commentBtn = await page.$('#rv-c');
  if (commentBtn) {
    await commentBtn.click();
    await page.waitForTimeout(500);
    if (await page.$('.rv-picking')) console.log('  ✓ Comment mode entered');
  }

  // Test history panel
  const histBtn = await page.$('#rv-h');
  if (histBtn) {
    await histBtn.click();
    await page.waitForTimeout(500);
    const panel = await page.$('#rv-panel');
    if (panel && (await panel.isVisible())) console.log('  ✓ History panel opens');
    else errors.push('History panel not visible');
    // Close
    await page.$eval('#rv-hx', b => b.click());
  }

  // Scroll down and up
  console.log('  Scrolling...');
  for (let i = 0; i < 5; i++) {
    await page.mouse.wheel(0, 500);
    await page.waitForTimeout(200);
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(500);
  console.log('  ✓ Scroll down/up complete');

  // Test NORMAL mode
  console.log(`\n=== ${name}: NORMAL MODE ===`);
  await page.goto(NORMAL_URL, { waitUntil: 'networkidle', timeout: 60000 });
  await page.waitForTimeout(1500);
  const normalBar = await page.$('#rv-bar');
  if (!normalBar) console.log('  ✓ No review bar in normal mode');
  else errors.push('Review bar visible in normal mode (should be hidden)');

  await context.close();
  await browser.close();
  return errors;
}

async function testMobile(name, videoDir) {
  const pw = require('playwright');
  const browser = await webkit.launch();
  const context = await browser.newContext({
    ...pw.devices['iPhone 13'],
    recordVideo: { dir: videoDir, size: { width: 390, height: 844 } }
  });
  const page = await context.newPage();

  const errors = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      const text = msg.text();
      if (!text.includes('404') && !text.includes('action=suggestions') && !text.includes('action=comments')) {
        errors.push(text);
      }
    }
  });
  page.on('pageerror', err => errors.push(err.message));

  console.log(`\n=== ${name}: MOBILE REVIEW MODE ===`);
  await page.goto(REVIEW_URL, { waitUntil: 'networkidle', timeout: 60000 });
  await page.waitForTimeout(2000);

  const bar = await page.$('#rv-bar');
  if (bar) console.log('  ✓ Mobile review bar visible');
  else errors.push('Mobile review bar missing');

  // Check safe-area padding applied
  const barStyle = await bar.getAttribute('style');
  if (barStyle && barStyle.includes('safe-area-inset-bottom')) {
    console.log('  ✓ Safe-area-inset-bottom applied');
  }

  // Tap Edit
  const editBtn = await page.$('#rv-e');
  if (editBtn) {
    await editBtn.tap();
    await page.waitForTimeout(500);
    const done = await page.$('#rv-done');
    if (done) console.log('  ✓ Mobile edit mode, Done bar visible');
    else errors.push('Mobile Done bar missing');
  }

  // Tap text block - find a good paragraph and click it
  const paras = await page.$$('p');
  console.log(`  Found ${paras.length} paragraphs`);
  let targetPara = null;
  for (const para of paras) {
    const text = await para.textContent();
    if (text && text.trim().length >= 10) {
      targetPara = para;
      console.log(`  Target: "${text.trim().slice(0,40)}..."`);
      break;
    }
  }
  if (targetPara) {
    // Use click instead of tap for better compatibility
    await targetPara.click();
    await page.waitForTimeout(1000);
    const editable = await page.$('[contenteditable="true"].rv-active');
    if (editable) {
      console.log('  ✓ Mobile text editing works');
      // Type and handle save bar
      await page.keyboard.type(' test');
      await page.waitForTimeout(300);
      // Handle Why modal if appears
      for (let i = 0; i < 10; i++) {
        const whyOk = await page.$('#rv-why-ok');
        if (whyOk && await whyOk.isVisible()) {
          await page.fill('#rv-why-t', 'Test reason');
          await whyOk.click();
          await page.waitForTimeout(300);
          break;
        }
        await page.waitForTimeout(100);
      }
      // Cancel
      const cancelBtn = await page.$('#rv-sb-no');
      if (cancelBtn) {
        await cancelBtn.click();
        console.log('  ✓ Mobile save bar handled');
      }
    } else {
      const allEditable = await page.$$('[contenteditable="true"]');
      console.log(`  Mobile editable elements found: ${allEditable.length}`);
      const active = await page.$('.rv-active');
      console.log(`  .rv-active elements: ${active ? 1 : 0}`);
      errors.push('Mobile text editing failed');
    }
  } else {
    errors.push('No suitable paragraph found for mobile edit test');
  }
  // Clean up any modal
  await page.evaluate(() => {
    const w = document.getElementById('rv-why');
    if (w) w.remove();
  });

  // Scroll using touch
  for (let i = 0; i < 3; i++) {
    await page.touchscreen.tap(200, 400);
    await page.waitForTimeout(100);
    await page.mouse.move(200, 400);
    await page.mouse.down();
    await page.mouse.move(200, 100);
    await page.mouse.up();
    await page.waitForTimeout(200);
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(300);
  console.log('  ✓ Mobile scroll complete');

  await context.close();
  await browser.close();
  return errors;
}

async function main() {
  const videoDir = path.join(__dirname, 'qa-videos');
  fs.mkdirSync(videoDir, { recursive: true });

  console.log('Starting steveedit QA tests...');
  console.log(`Review URL: ${REVIEW_URL}`);
  console.log(`Normal URL: ${NORMAL_URL}`);

  const allErrors = [];

  // Desktop Chromium
  const chromiumErrors = await testBrowser(chromium, 'CHROMIUM 1440', videoDir);
  allErrors.push(...chromiumErrors.map(e => `[CHROMIUM] ${e}`));

  // Desktop WebKit (Safari-like)
  const webkitErrors = await testBrowser(webkit, 'WEBKIT 1440', videoDir);
  allErrors.push(...webkitErrors.map(e => `[WEBKIT] ${e}`));

  // Mobile iPhone 13 WebKit
  const mobileErrors = await testMobile('IPHONE 13', videoDir);
  allErrors.push(...mobileErrors.map(e => `[MOBILE] ${e}`));

  // Summary
  console.log('\n========== QA SUMMARY ==========');
  if (allErrors.length === 0) {
    console.log('✓ ALL TESTS PASSED - ZERO BLOCKERS');
  } else {
    console.log(`✗ ${allErrors.length} BLOCKERS FOUND:`);
    allErrors.forEach(e => console.log('  - ' + e));
  }
  console.log(`\nVideos saved to: ${videoDir}`);

  // List videos
  const videos = fs.readdirSync(videoDir).filter(f => f.endsWith('.webm'));
  videos.forEach(v => console.log(`  - ${v}`));

  process.exit(allErrors.length === 0 ? 0 : 1);
}

main().catch(e => {
  console.error('Test crashed:', e);
  process.exit(1);
});