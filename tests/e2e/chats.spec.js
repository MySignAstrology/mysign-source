// Chats (Dec 2026): separate conversations beside the daily one, about her
// alone or her and up to three of her people. One planet per person in each.
const { test, expect } = require('@playwright/test');
const { signIn, onboard } = require('./helpers');

async function addPerson(page, name, date) {
  const r = await page.request.post('/api/connections', { data: { name, date, relation: 'friend' } });
  expect(r.ok()).toBeTruthy();
}

test('start a chat with two people, talk, and find it in the list', async ({ page }) => {
  await signIn(page, 'chats');
  await onboard(page);
  await addPerson(page, 'Leo', '1996-08-05');
  await addPerson(page, 'Sam', '1998-05-02');

  await page.click('#tabChat');
  await page.click('#chatStrip');
  await expect(page.locator('#vChats')).toHaveClass(/on/);
  await expect(page.locator('#chatList .chatrow')).toHaveCount(2);          // Lune and the daily chat

  // One tap: Leo's planet opens a chat with Leo.
  await page.locator('#chatsQuickRow .qchat', { hasText: 'Leo' }).click();
  await expect(page.locator('#chatHeadTitle')).toHaveText('You & Leo');
  await expect(page.locator('#thread .chathero .ch-asks button')).toHaveCount(4);
  await page.click('#chatBack');
  // Tapping Leo again reopens the same chat, never a second one.
  await page.locator('#chatsQuickRow .qchat', { hasText: 'Leo' }).click();
  await page.click('#chatBack');
  await expect(page.locator('#chatList .chatrow')).toHaveCount(3);

  await page.click('#chatNew');
  await expect(page.locator('#newChatGo')).toHaveText('Start a chat about just me');
  await page.locator('#newChatPeople button', { hasText: 'Leo' }).click();
  await page.locator('#newChatPeople button', { hasText: 'Sam' }).click();
  await expect(page.locator('#newChatGo')).toHaveText('Start a chat with these 2');
  await page.click('#newChatGo');

  await expect(page.locator('#vMain')).toHaveClass(/chatmode/);
  await expect(page.locator('#chatHeadTitle')).toHaveText('You & Leo & Sam');
  await expect(page.locator('#chatHeadStack .ms-planet')).toHaveCount(3);     // you + two
  await expect(page.locator('#checkin')).toBeHidden();                        // nothing of the daily page

  await page.fill('#input', 'how do we all get along');
  await page.click('#send');
  await expect(page.locator('#thread .msg.user')).toHaveText('how do we all get along');
  await expect(page.locator('#thread .msg.bot').last()).not.toBeEmpty({ timeout: 15_000 });

  await page.click('#chatBack');
  await expect(page.locator('#chatList .chatrow')).toHaveCount(4);
  await expect(page.locator('#chatList .chatrow').nth(2)).toContainText('You + 2 people');

  // The daily conversation never shows the chat's words.
  await page.click('#chatsBack');
  await expect(page.locator('#vMain')).not.toHaveClass(/chatmode/);
  await expect(page.locator('#thread')).not.toContainText('how do we all get along');
});

test('a chat can be deleted', async ({ page }) => {
  await signIn(page, 'chatsdel');
  await onboard(page);
  await page.click('#tabChat');
  // Straight from the Oracle: "Just me" is one tap.
  await page.locator('#chatQuickRow .qchat', { hasText: 'Just me' }).click();
  await expect(page.locator('#chatHeadTitle')).toHaveText('Just you');
  await page.click('#chatDel');
  await page.click('#sheetOk');
  await expect(page.locator('#vChats')).toHaveClass(/on/);
  await expect(page.locator('#chatList .chatrow')).toHaveCount(2);
});
