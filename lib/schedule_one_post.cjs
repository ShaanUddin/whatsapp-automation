const {
  waitForSelectorShadow,
  clickNativelyShadow,
  clickNativelyShadowRetry,
  getElementShadow,
  fillFieldShadow,
  fillTimeComboboxShadow,
  loadLinkedInUrl,
} = require('./schedule_helpers.cjs');

async function scheduleOnePost(page, post, { screenshotDir, totalPosts }) {
  console.log(`\n${'='.repeat(50)}`);
  console.log(`Scheduling Post ${post.id}/${totalPosts} (${post.type}): Date=${post.date}, Time=${post.time}`);
  console.log(`${'='.repeat(50)}`);
  const prefix = `${screenshotDir}/post_${post.id}_${post.type}`;

  const startUrl = loadLinkedInUrl();
  console.log(`Navigating to company page: ${startUrl}`);
  try {
    await page.goto(startUrl, { waitUntil: 'domcontentloaded', timeout: 30000 });
  } catch (err) {
    console.log('Navigation timeout/error, continuing:', err.message);
  }
  await new Promise(r => setTimeout(r, 4000));

  console.log('Hiding messaging overlays...');
  await page.evaluate(() => {
    const style = document.createElement('style');
    style.id = 'hide-msg-overlay-style-' + Date.now();
    style.innerHTML = `
      .msg-overlay-container,
      [class*="msg-overlay"],
      #msg-overlay {
        display: none !important;
      }
    `;
    document.head.appendChild(style);
  });

  console.log('Checking and closing any open composers first...');
  await page.evaluate(() => {
    function findDismissBtn(root) {
      if (!root) return null;
      const btn = Array.from(root.querySelectorAll('button')).find(
        b => {
          const label = b.getAttribute('aria-label') || '';
          const txt = b.innerText || '';
          const cls = b.className || '';
          return label.includes('Dismiss') ||
                 txt.includes('Dismiss') ||
                 label.toLowerCase() === 'close' ||
                 cls.includes('close-button');
        }
      );
      if (btn) return btn;
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
      let node;
      while (node = walker.nextNode()) {
        if (node.shadowRoot) {
          const found = findDismissBtn(node.shadowRoot);
          if (found) return found;
        }
      }
      return null;
    }
    const dismissBtn = findDismissBtn(document.body);
    if (dismissBtn) dismissBtn.click();
  });
  await new Promise(r => setTimeout(r, 2000));

  console.log("Clicking 'Start a post'...");
  const clickStartPost = await clickNativelyShadow(page, (root) => {
    return Array.from(root.querySelectorAll('button, a, [role="button"]')).find(
      el => {
        const label = (el.getAttribute('aria-label') || '').trim();
        const text = (el.innerText || '').trim();
        return label === 'Start a post' ||
               text === 'Start a post' ||
               text.includes('Start a post');
      }
    );
  });
  if (!clickStartPost) throw new Error("Could not find 'Start a post' button");

  const editorSelector = '.ql-editor, [contenteditable="true"]';
  await waitForSelectorShadow(page, editorSelector, 15000);
  await new Promise(r => setTimeout(r, 1000));

  if (post.type === 'poll') {
    console.log('Handling Poll attachment...');
    await clickNativelyShadow(page, (root) => {
      return Array.from(root.querySelectorAll('button')).find(
        b => (b.ariaLabel && b.ariaLabel.includes('More')) || (b.innerText && b.innerText.includes('More'))
      );
    });
    await new Promise(r => setTimeout(r, 1500));

    const clickedPoll = await clickNativelyShadow(page, (root) => {
      return Array.from(root.querySelectorAll('button')).find(
        b => (b.ariaLabel && b.ariaLabel.includes('Create a poll')) || (b.innerText && b.innerText.includes('Create a poll'))
      );
    });
    if (!clickedPoll) throw new Error("Could not find 'Create a poll' button");
    await new Promise(r => setTimeout(r, 2000));

    await waitForSelectorShadow(page, 'textarea.polls-detour__question-field, textarea[placeholder*="commute"], textarea[id*="question"]');
    const questionEl = await getElementShadow(page, 'textarea.polls-detour__question-field, textarea[placeholder*="commute"], textarea[id*="question"]');
    await questionEl.focus();
    await page.keyboard.type(post.title);
    await questionEl.dispose();
    console.log('Filled poll question.');

    const options = post.pollOptionsStr.split('|').map(o => o.trim());

    const getInputs = async () => {
      const inputsHandle = await page.evaluateHandle(() => {
        function findInputs(root) {
          let found = [];
          const els = root.querySelectorAll('input[id*="poll-option"]');
          for (const el of els) found.push(el);
          const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
          let node;
          while (node = walker.nextNode()) {
            if (node.shadowRoot) found = found.concat(findInputs(node.shadowRoot));
          }
          return found;
        }
        return findInputs(document.body);
      });
      const properties = await inputsHandle.getProperties();
      const currentInputs = [];
      for (const property of properties.values()) {
        const el = property.asElement();
        if (el) currentInputs.push(el);
      }
      return currentInputs;
    };

    let optionInputs = await getInputs();
    if (optionInputs.length < 2) throw new Error('Option inputs not found');

    await optionInputs[0].focus();
    await page.keyboard.type(options[0]);
    await new Promise(r => setTimeout(r, 300));

    await optionInputs[1].focus();
    await page.keyboard.type(options[1]);
    await new Promise(r => setTimeout(r, 300));

    if (options[2]) {
      console.log('Adding third option...');
      await clickNativelyShadow(page, (root) => {
        return Array.from(root.querySelectorAll('button')).find(b => b.innerText && b.innerText.includes('Add option'));
      });
      await new Promise(r => setTimeout(r, 1000));

      optionInputs = await getInputs();
      if (optionInputs.length < 3) throw new Error('Option 3 input not found');
      await optionInputs[2].focus();
      await page.keyboard.type(options[2]);
      await new Promise(r => setTimeout(r, 300));
    }

    if (options[3]) {
      console.log('Adding fourth option...');
      await clickNativelyShadow(page, (root) => {
        return Array.from(root.querySelectorAll('button')).find(b => b.innerText && b.innerText.includes('Add option'));
      });
      await new Promise(r => setTimeout(r, 1000));

      optionInputs = await getInputs();
      if (optionInputs.length < 4) throw new Error('Option 4 input not found');
      await optionInputs[3].focus();
      await page.keyboard.type(options[3]);
      await new Promise(r => setTimeout(r, 300));
    }

    console.log('Performing validation check on typed poll options...');
    const verifyVals = await page.evaluate(() => {
      function findInputs(root) {
        let found = [];
        const els = root.querySelectorAll('input[id*="poll-option"]');
        for (const el of els) found.push(el.value.trim());
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
        let node;
        while (node = walker.nextNode()) {
          if (node.shadowRoot) found = found.concat(findInputs(node.shadowRoot));
        }
        return found;
      }
      return findInputs(document.body);
    });
    console.log('Values found in inputs:', verifyVals);
    if (verifyVals.some(v => v === '')) {
      throw new Error('Validation Failed: Some poll option inputs are blank in React state/DOM!');
    }

    await page.screenshot({ path: `${prefix}_filled.png` });

    console.log('Clicking Done on Poll creator...');
    const clickedPollDone = await clickNativelyShadowRetry(page, (root) => {
      return Array.from(root.querySelectorAll('button')).find(b => {
        const txt = b.innerText ? b.innerText.trim() : '';
        const isVisible = b.offsetWidth > 0 || b.offsetHeight > 0 || window.getComputedStyle(b).display !== 'none';
        const isNotVideoJS = typeof b.className === 'string' && !b.className.includes('vjs-');
        const isDisabled = b.hasAttribute('disabled') || b.disabled || (typeof b.className === 'string' && b.className.includes('disabled'));
        return txt === 'Done' && isVisible && isNotVideoJS && !isDisabled;
      });
    });
    if (!clickedPollDone) throw new Error('Could not click Done on Poll creator');
    await new Promise(r => setTimeout(r, 2000));

  } else if (post.type === 'carousel') {
    console.log('Handling Carousel document upload...');
    let clickedDoc = await clickNativelyShadow(page, (root) => {
      const btns = Array.from(root.querySelectorAll('button'));
      return btns.find(b => b.ariaLabel && b.ariaLabel.includes('Add a document')) ||
             btns.find(b => b.innerText && b.innerText.includes('Add a document')) ||
             btns.find(b => b.innerText && b.innerText.includes('document'));
    });

    if (!clickedDoc) {
      await clickNativelyShadow(page, (root) => {
        return Array.from(root.querySelectorAll('button')).find(
          b => (b.ariaLabel && b.ariaLabel.includes('More')) || (b.innerText && b.innerText.includes('More'))
        );
      });
      await new Promise(r => setTimeout(r, 1500));
      clickedDoc = await clickNativelyShadow(page, (root) => {
        const btns = Array.from(root.querySelectorAll('button'));
        return btns.find(b => b.ariaLabel && b.ariaLabel.includes('Add a document')) ||
               btns.find(b => b.innerText && b.innerText.includes('Add a document')) ||
               btns.find(b => b.innerText && b.innerText.includes('document'));
      });
    }
    if (!clickedDoc) throw new Error("Could not find 'Add a document' button");
    await new Promise(r => setTimeout(r, 2000));

    const fileInputHandle = await page.evaluateHandle(() => {
      function findFileInput(root) {
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
        let node;
        while (node = walker.nextNode()) {
          if (node.tagName === 'INPUT' && node.type === 'file') return node;
          if (node.shadowRoot) {
            const found = findFileInput(node.shadowRoot);
            if (found) return found;
          }
        }
        return null;
      }
      return findFileInput(document.body);
    });
    if (!fileInputHandle) throw new Error('Could not find file input in shadow DOM');
    const fileInput = fileInputHandle.asElement();
    await fileInput.uploadFile(post.assetPath);
    console.log('Document uploaded. Waiting 4s for processing...');
    await new Promise(r => setTimeout(r, 4000));

    await waitForSelectorShadow(page, 'input.document-title-form__title-input, input[placeholder*="title to your document"]');
    const titleInput = await getElementShadow(page, 'input.document-title-form__title-input, input[placeholder*="title to your document"]');
    await titleInput.focus();
    await page.keyboard.type(post.title);
    await titleInput.dispose();
    console.log('Document title typed:', post.title);

    const titleVal = await page.evaluate(() => {
      function findTitleInput(root) {
        const el = root.querySelector('input.document-title-form__title-input, input[placeholder*="title to your document"]');
        if (el) return el.value.trim();
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
        let node;
        while (node = walker.nextNode()) {
          if (node.shadowRoot) {
            const val = findTitleInput(node.shadowRoot);
            if (val) return val;
          }
        }
        return null;
      }
      return findTitleInput(document.body);
    });
    console.log('Title value in DOM:', titleVal);
    if (!titleVal || titleVal === '') {
      throw new Error('Validation Failed: Document title input is blank!');
    }

    await page.screenshot({ path: `${prefix}_doc_uploaded.png` });

    const clickedDocDone = await clickNativelyShadowRetry(page, (root) => {
      return Array.from(root.querySelectorAll('button')).find(b => {
        const txt = b.innerText ? b.innerText.trim() : '';
        const isVisible = b.offsetWidth > 0 || b.offsetHeight > 0 || window.getComputedStyle(b).display !== 'none';
        const isNotVideoJS = typeof b.className === 'string' && !b.className.includes('vjs-');
        const isDisabled = b.hasAttribute('disabled') || b.disabled || (typeof b.className === 'string' && b.className.includes('disabled'));
        return txt === 'Done' && isVisible && isNotVideoJS && !isDisabled;
      });
    });
    if (!clickedDocDone) throw new Error('Could not click Done on Document uploader');
    await new Promise(r => setTimeout(r, 3000));

  } else if (post.type === 'infographic') {
    console.log('Handling Infographic image upload...');
    const clickedMedia = await clickNativelyShadow(page, (root) => {
      const btns = Array.from(root.querySelectorAll('button'));
      return btns.find(b => b.ariaLabel && b.ariaLabel.includes('Add media')) ||
             btns.find(b => b.innerText && b.innerText.includes('Add media')) ||
             btns.find(b => b.innerText && b.innerText.includes('Photo')) ||
             btns.find(b => b.ariaLabel && b.ariaLabel.includes('Photo'));
    });
    if (!clickedMedia) throw new Error('Could not find image upload button');
    await new Promise(r => setTimeout(r, 2000));

    const fileInputHandle = await page.evaluateHandle(() => {
      function findFileInput(root) {
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
        let node;
        while (node = walker.nextNode()) {
          if (node.tagName === 'INPUT' && node.type === 'file') return node;
          if (node.shadowRoot) {
            const found = findFileInput(node.shadowRoot);
            if (found) return found;
          }
        }
        return null;
      }
      return findFileInput(document.body);
    });
    if (!fileInputHandle) throw new Error('Could not find file input in shadow DOM');
    const fileInput = fileInputHandle.asElement();
    await fileInput.uploadFile(post.assetPath);
    console.log('Image uploaded. Waiting 4s for processing...');
    await new Promise(r => setTimeout(r, 4000));

    await page.screenshot({ path: `${prefix}_image_uploaded.png` });

    const clickedImageNext = await clickNativelyShadowRetry(page, (root) => {
      return Array.from(root.querySelectorAll('button')).find(b => {
        const txt = b.innerText ? b.innerText.trim() : '';
        const isMatch = txt === 'Next' || txt === 'Done';
        const isVisible = b.offsetWidth > 0 || b.offsetHeight > 0 || window.getComputedStyle(b).display !== 'none';
        const isNotVideoJS = typeof b.className === 'string' && !b.className.includes('vjs-');
        const isDisabled = b.hasAttribute('disabled') || b.disabled || (typeof b.className === 'string' && b.className.includes('disabled'));
        return isMatch && isVisible && isNotVideoJS && !isDisabled;
      });
    });
    if (!clickedImageNext) throw new Error('Could not click Next/Done in image editor');
    await new Promise(r => setTimeout(r, 3000));
  }

  console.log('Filling post caption text...');
  await waitForSelectorShadow(page, editorSelector, 15000);
  const editorEl = await getElementShadow(page, editorSelector);
  await editorEl.focus();

  await page.evaluate((el) => {
    el.focus();
    document.execCommand('selectAll', false, null);
    document.execCommand('delete', false, null);
  }, editorEl);
  await new Promise(r => setTimeout(r, 1000));

  const paragraphs = post.caption.split('\n');
  for (let i = 0; i < paragraphs.length; i++) {
    if (i > 0) {
      await page.keyboard.press('Enter');
      await new Promise(r => setTimeout(r, 150));
    }
    if (paragraphs[i]) {
      await page.keyboard.type(paragraphs[i]);
      await new Promise(r => setTimeout(r, 150));
    }
  }
  await new Promise(r => setTimeout(r, 2000));
  await editorEl.dispose();

  const editorText = await page.evaluate(() => {
    function findText(root) {
      const el = root.querySelector('.ql-editor');
      if (el) return el.innerText.trim();
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
      let node;
      while (node = walker.nextNode()) {
        if (node.shadowRoot) {
          const txt = findText(node.shadowRoot);
          if (txt) return txt;
        }
      }
      return null;
    }
    return findText(document.body);
  });
  console.log('Caption text in editor (length):', editorText ? editorText.length : 0);
  if (!editorText || editorText.length < 5) {
    throw new Error('Validation Failed: Post caption in editor is blank or too short!');
  }

  await page.screenshot({ path: `${prefix}_draft_composer.png` });

  console.log('Opening Schedule Settings...');
  const clickedScheduleIcon = await clickNativelyShadow(page, (root) => {
    const modal = root.querySelector('.share-box, .artdeco-modal, [role="dialog"]');
    const container = modal || root;
    const buttons = Array.from(container.querySelectorAll('button'));
    const postBtn = buttons.find(b => b.innerText && b.innerText.trim() === 'Post');
    if (postBtn && postBtn.previousElementSibling) {
      return postBtn.previousElementSibling;
    }
    return buttons.find(b => b.ariaLabel && b.ariaLabel.includes('Schedule'));
  });
  if (!clickedScheduleIcon) throw new Error('Could not find or click Schedule post clock icon');
  await new Promise(r => setTimeout(r, 3000));

  console.log(`Setting schedule: Date=${post.date}, Time=${post.time}`);
  await fillFieldShadow(page, 'input[placeholder*="Date"], input[aria-label*="date"], input[id*="date"]', post.date);

  let normalizedTime = post.time;
  if (normalizedTime.startsWith('0')) {
    normalizedTime = normalizedTime.substring(1);
  }
  await fillTimeComboboxShadow(page, 'input[placeholder*="Time"], input[aria-label*="time"], input[id*="time"], input[role="combobox"]', normalizedTime);

  await page.screenshot({ path: `${prefix}_schedule_settings.png` });

  console.log('Saving schedule settings (clicking Next)...');
  const clickedNext = await clickNativelyShadow(page, (root) => {
    return Array.from(root.querySelectorAll('button')).find(
      b => b.innerText && b.innerText.trim() === 'Next'
    );
  });
  if (!clickedNext) throw new Error('Could not click Next in schedule modal');
  await new Promise(r => setTimeout(r, 3000));

  await page.screenshot({ path: `${prefix}_final_draft.png` });

  console.log("Clicking final 'Schedule' button...");
  const clickedScheduleFinal = await clickNativelyShadow(page, (root) => {
    return Array.from(root.querySelectorAll('button')).find(
      b => b.innerText && b.innerText.trim() === 'Schedule'
    );
  });
  if (!clickedScheduleFinal) throw new Error("Could not find final 'Schedule' button in composer modal");

  console.log('Success! Waiting 6s for scheduling process to complete...');
  await new Promise(r => setTimeout(r, 6000));

  const scheduledOk = await page.evaluate(() => {
    const bodyText = document.body.innerText || '';
    if (/post scheduled/i.test(bodyText)) return true;

    function findEl(root, sel) {
      if (!root) return null;
      const el = root.querySelector(sel);
      if (el) return el;
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null, false);
      let node;
      while (node = walker.nextNode()) {
        if (node.shadowRoot) {
          const found = findEl(node.shadowRoot, sel);
          if (found) return found;
        }
      }
      return null;
    }
    return !findEl(document.body, '.ql-editor');
  });
  if (!scheduledOk) throw new Error('Could not confirm post was scheduled (no toast and composer still open).');

  console.log(`Successfully scheduled Post ${post.id}/${totalPosts}!`);
}

module.exports = { scheduleOnePost };
