const fs = require('fs');
const os = require('os');
const path = require('path');

let puppeteer;
try {
  puppeteer = require('../carousel-routine/node_modules/puppeteer-core');
} catch (e) {
  puppeteer = require('puppeteer-core');
}

async function getElementShadow(page, selector) {
  const handle = await page.evaluateHandle((sel) => {
    function findEl(root) {
      if (!root) return null;
      const el = root.querySelector(sel);
      if (el) return el;
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
      let node;
      while (node = walker.nextNode()) {
        if (node.shadowRoot) {
          const found = findEl(node.shadowRoot);
          if (found) return found;
        }
      }
      return null;
    }
    return findEl(document.body);
  }, selector);
  return handle.asElement();
}

async function waitForSelectorShadow(page, selector, timeout = 15000) {
  const startTime = Date.now();
  while (Date.now() - startTime < timeout) {
    const el = await getElementShadow(page, selector);
    if (el) {
      await el.dispose();
      return true;
    }
    await new Promise(r => setTimeout(r, 500));
  }
  throw new Error(`Timeout waiting for shadow selector: ${selector}`);
}

async function clickNativelyShadow(page, finderFn) {
  try {
    await page.evaluate(() => {
      document.querySelectorAll('.msg-overlay-container, [class*="msg-overlay"], #msg-overlay').forEach(el => el.remove());
    });

    const handle = await page.evaluateHandle((finder) => {
      const fn = new Function('return ' + finder)();
      function findInShadow(root) {
        if (!root) return null;
        const res = fn(root);
        if (res) return res;
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
        let node;
        while (node = walker.nextNode()) {
          if (node.shadowRoot) {
            const found = findInShadow(node.shadowRoot);
            if (found) return found;
          }
        }
        return null;
      }
      return findInShadow(document.body);
    }, finderFn.toString());

    const el = handle.asElement();
    if (el) {
      try {
        await page.evaluate(e => {
          e.focus();
          e.scrollIntoView({ block: 'center', inline: 'center' });
        }, el);
        await new Promise(r => setTimeout(r, 200));
        await el.click();
      } catch (clickErr) {
        await page.evaluate(e => {
          const rect = e.getBoundingClientRect();
          const x = rect.left + rect.width / 2;
          const y = rect.top + rect.height / 2;
          const opts = { bubbles: true, cancelable: true, view: window, screenX: x, screenY: y, clientX: x, clientY: y };
          e.dispatchEvent(new PointerEvent('pointerdown', opts));
          e.dispatchEvent(new MouseEvent('mousedown', opts));
          e.focus();
          e.dispatchEvent(new PointerEvent('pointerup', opts));
          e.dispatchEvent(new MouseEvent('mouseup', opts));
          e.dispatchEvent(new MouseEvent('click', opts));
        }, el);
      }
      await el.dispose();
      return true;
    }
    return false;
  } catch (err) {
    console.error('clickNativelyShadow error:', err.message);
    return false;
  }
}

async function clickNativelyShadowRetry(page, finderFn, timeout = 15000) {
  const startTime = Date.now();
  while (Date.now() - startTime < timeout) {
    const clicked = await clickNativelyShadow(page, finderFn);
    if (clicked) return true;
    await new Promise(r => setTimeout(r, 1000));
  }
  return false;
}

async function fillFieldShadow(page, selector, value) {
  const el = await getElementShadow(page, selector);
  if (!el) throw new Error(`Could not find element to fill: ${selector}`);
  await page.evaluate((input) => { input.focus(); input.select(); }, el);
  await new Promise(r => setTimeout(r, 500));
  await page.keyboard.press('Backspace');
  await new Promise(r => setTimeout(r, 500));
  await page.keyboard.type(value);
  await page.keyboard.press('Enter');
  await new Promise(r => setTimeout(r, 200));
  await page.keyboard.press('Escape');
  await new Promise(r => setTimeout(r, 200));
  await page.keyboard.press('Tab');
  await el.dispose();
  await new Promise(r => setTimeout(r, 1000));
}

async function fillTimeComboboxShadow(page, selector, value) {
  const el = await getElementShadow(page, selector);
  if (!el) throw new Error(`Could not find combobox element to fill: ${selector}`);
  await page.evaluate((input) => { input.focus(); input.select(); }, el);
  await new Promise(r => setTimeout(r, 500));
  await page.keyboard.press('Backspace');
  await new Promise(r => setTimeout(r, 500));
  await page.keyboard.type(value);
  await new Promise(r => setTimeout(r, 1500));
  await page.keyboard.press('ArrowDown');
  await new Promise(r => setTimeout(r, 500));
  await page.keyboard.press('Enter');
  await el.dispose();
  await new Promise(r => setTimeout(r, 1000));
}

function loadLinkedInUrl() {
  const envPath = path.join(__dirname, '..', '.env');
  let url = 'https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true';
  if (fs.existsSync(envPath)) {
    const lines = fs.readFileSync(envPath, 'utf8').split('\n');
    for (const line of lines) {
      if (line.startsWith('LINKEDIN_SCHEDULE_URL=')) {
        let val = line.substring('LINKEDIN_SCHEDULE_URL='.length).trim();
        if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
          val = val.slice(1, -1);
        }
        url = val;
        break;
      }
    }
  }
  return url;
}

async function connectLinkedInBrowser() {
  const debugPort = process.env.LINKEDIN_DEBUG_PORT || '9222';

  // Prefer puppeteer-launched browser on fixed debug port
  try {
    console.log(`Connecting to Chrome on port ${debugPort}...`);
    const browser = await puppeteer.connect({ browserURL: `http://127.0.0.1:${debugPort}` });
    const pages = await browser.pages();
    let page = pages.find(p => p.url().includes('linkedin.com'));
    if (!page) {
      page = await browser.newPage();
      const feedUrl = loadLinkedInUrl();
      console.log(`Opening LinkedIn: ${feedUrl}`);
      await page.goto(feedUrl, { waitUntil: 'domcontentloaded', timeout: 30000 });
    }
    await page.bringToFront();
    await page.setViewport({ width: 1280, height: 1200 });
    return { browser, page };
  } catch (portErr) {
    console.log(`Port ${debugPort} unavailable (${portErr.message}), trying agent-browser...`);
  }

  const tmpDir = os.tmpdir();
  const dirs = fs.readdirSync(tmpDir).filter(name => name.startsWith('agent-browser-chrome-'));
  if (dirs.length === 0) {
    throw new Error(
      'No browser session found. Run first:\n' +
      '  set LINKEDIN_EMAIL=... && set LINKEDIN_PASSWORD=... && node login_linkedin.cjs\n' +
      '  (in another terminal) node schedule_nexisgrow_posts.cjs'
    );
  }
  const latestDir = dirs.map(name => {
    const fullPath = path.join(tmpDir, name);
    return { path: fullPath, mtime: fs.statSync(fullPath).mtimeMs };
  }).sort((a, b) => b.mtime - a.mtime)[0].path;
  const portFile = path.join(latestDir, 'DevToolsActivePort');
  const content = fs.readFileSync(portFile, 'utf8');
  const port = content.split('\n')[0].trim();
  console.log(`Connecting to agent-browser on port ${port}...`);
  const browser = await puppeteer.connect({ browserURL: `http://127.0.0.1:${port}` });
  const pages = await browser.pages();
  let page = pages.find(p => p.url().includes('linkedin.com'));
  if (!page) {
    page = await browser.newPage();
    const feedUrl = loadLinkedInUrl();
    console.log(`Opening LinkedIn: ${feedUrl}`);
    await page.goto(feedUrl, { waitUntil: 'domcontentloaded', timeout: 30000 });
  }
  await page.bringToFront();
  await page.setViewport({ width: 1280, height: 1200 });
  return { browser, page };
}

module.exports = {
  puppeteer,
  getElementShadow,
  waitForSelectorShadow,
  clickNativelyShadow,
  clickNativelyShadowRetry,
  fillFieldShadow,
  fillTimeComboboxShadow,
  loadLinkedInUrl,
  connectLinkedInBrowser,
};
