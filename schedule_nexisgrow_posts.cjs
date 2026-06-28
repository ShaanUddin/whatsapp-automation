const fs = require('fs');
const path = require('path');
const { connectLinkedInBrowser } = require('./lib/schedule_helpers.cjs');
const { scheduleOnePost } = require('./lib/schedule_one_post.cjs');

const ROOT = __dirname;
const DEFAULT_SCHEDULE = path.join(ROOT, 'nexisgrow_schedule.json');
const SCHEDULE_PATH = process.argv.includes('--test')
  ? path.join(ROOT, 'nexisgrow_schedule_test.json')
  : DEFAULT_SCHEDULE;
const IS_TEST = process.argv.includes('--test');
const HISTORY_PATH = path.join(ROOT, 'scheduled_history.json');
const SCREENSHOT_DIR = path.join(ROOT, 'slack_downloads');

function loadHistory() {
  if (!fs.existsSync(HISTORY_PATH)) return [];
  try {
    return JSON.parse(fs.readFileSync(HISTORY_PATH, 'utf8'));
  } catch {
    return [];
  }
}

function saveHistory(history) {
  fs.writeFileSync(HISTORY_PATH, JSON.stringify(history, null, 2));
}

function markBatchScheduled(batchId) {
  if (!batchId) return;
  const history = loadHistory();
  if (!history.includes(batchId)) {
    history.push(batchId);
    saveHistory(history);
    console.log(`Marked batch ${batchId} as scheduled in scheduled_history.json`);
  }
}

(async () => {
  if (!fs.existsSync(SCHEDULE_PATH)) {
    console.error(`Error: ${SCHEDULE_PATH} not found. Run prepare_nexisgrow_schedule.py first.`);
    process.exit(1);
  }

  const schedule = JSON.parse(fs.readFileSync(SCHEDULE_PATH, 'utf8'));
  const allPosts = schedule.posts || [];
  let posts = allPosts;
  const fromArg = process.argv.find(a => a.startsWith('--from='));
  if (fromArg) {
    const fromId = parseInt(fromArg.split('=')[1], 10);
    posts = allPosts.filter(p => p.id >= fromId);
    console.log(`Resuming from post ${fromId} (${posts.length} remaining)`);
  }

  if (posts.length === 0) {
    console.error('No posts to schedule.');
    process.exit(1);
  }

  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

  let browser;
  let page;

  try {
    ({ browser, page } = await connectLinkedInBrowser());

    console.log(`\n${'='.repeat(60)}`);
    console.log(IS_TEST
      ? `TEST MODE: scheduling ${posts.length} post(s) on personal profile`
      : `SCHEDULING ${posts.length} NEXISGROW POSTS (2 per day, 5 days)`);
    console.log(`${'='.repeat(60)}\n`);

    for (const post of posts) {
      await scheduleOnePost(page, post, {
        screenshotDir: SCREENSHOT_DIR,
        totalPosts: allPosts.length,
      });
    }

    if (!IS_TEST) {
      markBatchScheduled(schedule.batch_id);
    } else {
      console.log('Test mode: not updating scheduled_history.json');
    }

    console.log(`\n${'='.repeat(60)}`);
    console.log(`ALL ${posts.length} POSTS HAVE BEEN SCHEDULED SUCCESSFULLY!`);
    console.log(`${'='.repeat(60)}`);
    console.log('\nSchedule Summary:');
    console.log('Day 1: Carousel 9AM + Hiring Radar 6PM');
    console.log('Day 2: Infographic 9AM + Resume Clinic 6PM');
    console.log('Day 3: Poll 9AM + Skill Sprint 6PM');
    console.log('Day 4: Interview Vault 9AM + Salary Decode 6PM');
    console.log('Day 5: Company Spotlight 9AM + Founder Note 6PM');
    process.exit(0);
  } catch (err) {
    console.error('Automator Exception:', err);
    try {
      if (page) {
        const errPath = path.join(SCREENSHOT_DIR, 'error_screenshot.png');
        await page.screenshot({ path: errPath });
        console.log(`Saved error screenshot: ${errPath}`);
      }
    } catch (screenErr) {
      console.error('Failed to capture error screenshot:', screenErr.message);
    }
    process.exit(1);
  }
})();
