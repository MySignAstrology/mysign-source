// The AI notice: small, under the message box, there for the whole chat.
const { test, expect } = require('@playwright/test');
const { signIn, onboard, go } = require('./helpers');

test('the AI notice sits small under the message box, in the chat only', async ({ page }, ti) => {
  await signIn(page, 'ai-notice');
  await onboard(page);
  const note = page.locator('#aiNote');
  await go(page, 'me');
  await expect(note).toBeHidden();
  await go(page, 'chat');
  await expect(note).toBeVisible();
  await expect(note).toContainText('is an AI');
  await expect(note).toContainText('not a person');
  await expect(page.locator('#thread')).not.toContainText('is an AI');
  const box = await page.locator('#composer').boundingBox();
  const n = await note.boundingBox();
  const tabs = await page.locator('#tabbar').boundingBox();
  expect(n.y).toBeGreaterThanOrEqual(box.y + box.height);
  expect(n.y + n.height).toBeLessThanOrEqual(tabs.y + 1);
  expect(await note.evaluate(e => parseFloat(getComputedStyle(e).fontSize))).toBeLessThan(12);
  await page.waitForTimeout(800);
  await page.screenshot({ path: ti.outputPath('chat.png') });

  // Still there after a message.
  await page.fill('#input', 'How is my week looking?');
  await page.click('#send');
  await expect(page.locator('#thread .msg.user')).toHaveCount(1);
  await expect(note).toBeVisible();
});
