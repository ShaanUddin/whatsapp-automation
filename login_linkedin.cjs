/**
 * Launch headed Chrome, log into LinkedIn if needed, keep browser open for scheduling.
 * Credentials via env: LINKEDIN_EMAIL, LINKEDIN_PASSWORD
 */
const fs = require('fs');
const path = require('path');
const puppeteer = require('./carousel-routine/node_modules/puppeteer');

const ROOT = __dirname;
const PROFILE_DIR = path.join(ROOT, '.linkedin-profile');
const DEBUG_PORT = 9222;
const LOGIN_URL = 'https://www.linkedin.com/login';
const TARGET_URL = process.env.LINKEDIN_SCHEDULE_URL ||
  'https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true';

function loadEnv() {
  const envPath = path.join(ROOT, '.env');
  const env = { ...process.env };
  if (fs.existsSync(envPath)) {
    for (const line of fs.readFileSync(envPath, 'utf8').split('\n')) {
      const idx = line.indexOf('=');
      if (idx > 0 && !line.startsWith('#')) {
        const key = line.slice(0, idx).trim();
        let val = line.slice(idx + 1).trim();
        if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
          val = val.slice(1, -1);
        }
        env[key] = val;
      }
    }
  }
  return env;
}

async function isLoggedIn(page) {
  const url = page.url();
  if (url.includes('/checkpoint') || url.includes('/challenge')) return false;

  const hasLoginForm = await page.$(
    '#username, input[name="session_key"], input[autocomplete="username"], input[type="email"][name="session_key"]'
  );
  if (hasLoginForm) return false;

  if (url.includes('/feed') || url.includes('/mynetwork') || url.includes('/company/')) {
    return true;
  }

  const nav = await page.$('.global-nav, nav.global-nav, [data-global-nav-item-name]');
  return !!nav;
}

async function doLogin(page, email, password) {
  console.log('Logging into LinkedIn...');
  await page.goto(LOGIN_URL, { waitUntil: 'networkidle2', timeout: 90000 }).catch(async () => {
    await page.goto(LOGIN_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  });
  await new Promise(r => setTimeout(r, 3000));

  if (await isLoggedIn(page)) {
    console.log('Redirected to feed — already authenticated.');
    return;
  }

  const userSel = [
    'input[name="session_key"]',
    '#username',
    'input[autocomplete="username"]',
    'input[aria-label*="Email"]',
    'input[placeholder*="Email"]',
    'input[type="email"]',
  ].join(', ');

  const passSel = [
    'input[name="session_password"]',
    '#password',
    'input[autocomplete="current-password"]',
    'input[type="password"]',
  ].join(', ');

  let userHandle = null;
  let passHandle = null;
  const start = Date.now();
  while (Date.now() - start < 30000) {
    userHandle = await page.$(userSel) || await page.$('input[type="text"], input[type="email"]');
    passHandle = await page.$('input[type="password"]');
    if (userHandle && passHandle) break;
    await new Promise(r => setTimeout(r, 500));
  }

  if (!userHandle || !passHandle) {
    const shot = path.join(ROOT, 'slack_downloads', 'login_error.png');
    fs.mkdirSync(path.dirname(shot), { recursive: true });
    await page.screenshot({ path: shot, fullPage: true });
    console.error(`Login form not found. Screenshot: ${shot}`);
    throw new Error('Login inputs not found after 30s');
  }

  await page.evaluate((email, password) => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    const inputs = Array.from(document.querySelectorAll('input'));
    const textInput = inputs.find(i => i.type === 'text' || i.type === 'email' || i.name === 'session_key' || i.id === 'username');
    const passInput = inputs.find(i => i.type === 'password');
    if (!textInput || !passInput) throw new Error('inputs missing');
    setter.call(textInput, email);
    textInput.dispatchEvent(new Event('input', { bubbles: true }));
    setter.call(passInput, password);
    passInput.dispatchEvent(new Event('input', { bubbles: true }));
  }, email, password);
  await new Promise(r => setTimeout(r, 500));

  const submit = await page.$('button[type="submit"], button.btn__primary--large, button[data-litms-control-urn*="login"]');
  if (submit) {
    await page.evaluate(() => {
      const btn = Array.from(document.querySelectorAll('button')).find(b => {
        const t = (b.innerText || '').trim();
        return t === 'Sign in' || t === 'Sign In';
      }) || document.querySelector('button[type="submit"]');
      if (btn) btn.click();
    });
  } else {
    await page.keyboard.press('Enter');
  }

  await page.waitForNavigation({ waitUntil: 'domcontentloaded', timeout: 90000 }).catch(() => {});
  await new Promise(r => setTimeout(r, 5000));

  const url = page.url();
  if (url.includes('/checkpoint') || url.includes('/challenge')) {
    console.log('LinkedIn security checkpoint detected. Complete verification in the browser window.');
    console.log('Waiting up to 3 minutes for manual verification...');
    for (let i = 0; i < 36; i++) {
      await new Promise(r => setTimeout(r, 5000));
      const current = page.url();
      if (!current.includes('/checkpoint') && !current.includes('/challenge') && !current.includes('/login')) {
        break;
      }
    }
  }
}

(async () => {
  const env = loadEnv();
  const email = env.LINKEDIN_EMAIL || process.env.LINKEDIN_EMAIL;
  const password = env.LINKEDIN_PASSWORD || process.env.LINKEDIN_PASSWORD;

  if (!email || !password) {
    console.error('Set LINKEDIN_EMAIL and LINKEDIN_PASSWORD env vars.');
    process.exit(1);
  }

  fs.mkdirSync(PROFILE_DIR, { recursive: true });

  const launchOpts = {
    headless: false,
    userDataDir: PROFILE_DIR,
    args: [
      `--remote-debugging-port=${DEBUG_PORT}`,
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--window-size=1280,1200',
    ],
    defaultViewport: { width: 1280, height: 1200 },
  };

  if (env.CHROME_PATH) {
    launchOpts.executablePath = env.CHROME_PATH;
  }

  console.log(`Launching Chrome (profile: ${PROFILE_DIR}, port: ${DEBUG_PORT})...`);
  const browser = await puppeteer.launch(launchOpts);
  const pages = await browser.pages();
  const page = pages[0] || await browser.newPage();

  await page.goto(LOGIN_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await new Promise(r => setTimeout(r, 3000));

  if (!(await isLoggedIn(page))) {
    await doLogin(page, email, password);
  } else {
    console.log('Already logged in.');
  }

  console.log(`Navigating to feed to verify session...`);
  await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 60000 });
  await new Promise(r => setTimeout(r, 4000));

  const feedUrl = page.url();
  console.log(`Feed URL: ${feedUrl}`);
  if (feedUrl.includes('/login') || feedUrl.includes('/authwall') || feedUrl.includes('/checkpoint')) {
    console.error('Login did not complete. Complete sign-in in the browser window.');
    console.error('Waiting up to 5 minutes for manual login...');
    for (let i = 0; i < 60; i++) {
      await new Promise(r => setTimeout(r, 5000));
      await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 30000 }).catch(() => {});
      const current = page.url();
      if (current.includes('/feed') && !current.includes('/authwall')) break;
    }
  }

  console.log(`Navigating to: ${TARGET_URL}`);
  await page.goto(TARGET_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await new Promise(r => setTimeout(r, 3000));

  const finalUrl = page.url();
  console.log(`Current URL: ${finalUrl}`);
  if (finalUrl.includes('unavailable') || finalUrl.includes('/login') || finalUrl.includes('/authwall')) {
    console.error('Could not access company admin page. Check account permissions or finish login in browser.');
    console.error('Browser left open for manual fix. Press Ctrl+C when done.');
  } else {
    console.log('Login ready. Browser staying open on port', DEBUG_PORT);
    console.log('Run: node schedule_nexisgrow_posts.cjs');
  }

  // Keep process alive
  await new Promise(() => {});
})().catch(err => {
  console.error(err);
  process.exit(1);
});
