const fs = require('fs');
const path = require('path');
const puppeteer = require('./carousel-routine/node_modules/puppeteer-core');

const ROOT = __dirname;

function loadEnv() {
  const env = {};
  for (const line of fs.readFileSync(path.join(ROOT, '.env'), 'utf8').split('\n')) {
    const idx = line.indexOf('=');
    if (idx > 0 && !line.startsWith('#')) {
      let val = line.slice(idx + 1).trim();
      if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
        val = val.slice(1, -1);
      }
      env[line.slice(0, idx).trim()] = val;
    }
  }
  return env;
}

(async () => {
  const env = loadEnv();
  const email = env.LINKEDIN_EMAIL;
  const password = env.LINKEDIN_PASSWORD;
  if (!email || !password) {
    console.error('LINKEDIN_EMAIL and LINKEDIN_PASSWORD required in .env');
    process.exit(1);
  }

  const browser = await puppeteer.connect({ browserURL: 'http://127.0.0.1:9222' });
  const pages = await browser.pages();
  const page = pages.find(p => p.url().includes('linkedin.com')) || await browser.newPage();

  await page.goto('https://www.linkedin.com/login', { waitUntil: 'domcontentloaded', timeout: 60000 });
  await new Promise(r => setTimeout(r, 3000));

  const userSel = 'input[name="session_key"], #username, input[autocomplete="username"], input[type="text"]';
  const passSel = 'input[name="session_password"], #password, input[type="password"]';
  await page.waitForSelector(userSel, { timeout: 30000 });
  const userEl = await page.$(userSel);
  const passEl = await page.$(passSel);
  if (!userEl || !passEl) throw new Error('login inputs not found');

  await userEl.click({ clickCount: 3 });
  await userEl.type(email, { delay: 35 });
  await passEl.type(password, { delay: 35 });

  await page.evaluate(() => {
    const btn = [...document.querySelectorAll('button')].find(b => (b.innerText || '').trim() === 'Sign in')
      || document.querySelector('button[type="submit"]');
    if (btn) btn.click();
  });

  await new Promise(r => setTimeout(r, 12000));
  const url = page.url();
  console.log('After login URL:', url);

  if (url.includes('/login') || url.includes('/checkpoint') || url.includes('/challenge')) {
    console.error('Login not complete — check browser for 2FA/captcha or wrong credentials.');
    process.exit(1);
  }

  const adminUrl = env.LINKEDIN_SCHEDULE_URL || 'https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true';
  await page.goto(adminUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await new Promise(r => setTimeout(r, 4000));
  console.log('Admin URL:', page.url());

  if (page.url().includes('unavailable') || page.url().includes('/login') || page.url().includes('authwall')) {
    console.error('Cannot access NexisGrow company admin page with this account.');
    process.exit(1);
  }

  console.log('Login OK — ready to schedule.');
  process.exit(0);
})().catch(err => {
  console.error(err.message);
  process.exit(1);
});
