/** Wait for logged-in LinkedIn session, verify admin page, then run full schedule. */
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const puppeteer = require('./carousel-routine/node_modules/puppeteer-core');

const ROOT = __dirname;
const ADMIN_URL = 'https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true';
const DEBUG_PORT = 9222;
const MAX_WAIT_MS = 10 * 60 * 1000;

function loadEnv() {
  const env = {};
  for (const line of fs.readFileSync(path.join(ROOT, '.env'), 'utf8').split(/\r?\n/)) {
    const idx = line.indexOf('=');
    if (idx > 0 && !line.startsWith('#')) {
      env[line.slice(0, idx).trim()] = line.slice(idx + 1).trim();
    }
  }
  return env;
}

async function sessionReady(page, adminUrl) {
  await page.goto(adminUrl, { waitUntil: 'domcontentloaded', timeout: 30000 }).catch(() => {});
  await new Promise(r => setTimeout(r, 2000));
  const url = page.url();
  return !url.includes('/login') && !url.includes('authwall') && !url.includes('unavailable');
}

(async () => {
  const env = loadEnv();
  const adminUrl = env.LINKEDIN_SCHEDULE_URL || ADMIN_URL;
  console.log('Waiting for LinkedIn login on port', DEBUG_PORT);
  console.log('If needed, complete sign-in manually in the Chrome window.');

  const start = Date.now();
  let browser;
  let page;

  while (Date.now() - start < MAX_WAIT_MS) {
    try {
      browser = await puppeteer.connect({ browserURL: `http://127.0.0.1:${DEBUG_PORT}` });
      const pages = await browser.pages();
      page = pages.find(p => p.url().includes('linkedin.com')) || pages[0];
      if (page && await sessionReady(page, adminUrl)) {
        console.log('Session ready:', page.url());
        break;
      }
    } catch {
      // browser not up yet
    }
    await new Promise(r => setTimeout(r, 5000));
    process.stdout.write('.');
  }

  if (!page || !(await sessionReady(page, adminUrl))) {
    console.error('\nTimed out waiting for NexisGrow admin access. Log in manually and retry.');
    process.exit(1);
  }

  console.log('\nStarting full schedule...');
  const child = spawn('node', ['schedule_nexisgrow_posts.cjs'], {
    cwd: ROOT,
    stdio: 'inherit',
    shell: true,
  });

  child.on('exit', code => process.exit(code ?? 1));
})().catch(err => {
  console.error(err);
  process.exit(1);
});
