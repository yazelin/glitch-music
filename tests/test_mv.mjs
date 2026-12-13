import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { validMvId, mvThumbUrl, mvEmbedUrl, mvWatchUrl } from '../js/mv.js';

test('validMvId 只認 11 碼 YouTube id', () => {
  assert.equal(validMvId('bQKrFd35btA'), true);
  assert.equal(validMvId('a_b-c1234XY'), true);
  for (const bad of [undefined, null, '', 'short', 'bQKrFd35btA0', 'bQKrFd35bt"', '../../x/abc', 123]) {
    assert.equal(validMvId(bad), false, String(bad));
  }
});

test('網址只在 id 有效時組出來', () => {
  assert.equal(mvThumbUrl('bQKrFd35btA'), 'https://i.ytimg.com/vi/bQKrFd35btA/hqdefault.jpg');
  assert.equal(mvEmbedUrl('bQKrFd35btA'), 'https://www.youtube-nocookie.com/embed/bQKrFd35btA?autoplay=1&rel=0&playsinline=1');
  assert.equal(mvWatchUrl('bQKrFd35btA'), 'https://youtu.be/bQKrFd35btA');
  assert.equal(mvEmbedUrl('<script>'), '');
  assert.equal(mvThumbUrl(undefined), '');
});

test('tracks.json：有 mv 欄位的都是有效 id，格莉奇 4KB 有 MV', () => {
  const tracks = JSON.parse(readFileSync(new URL('../tracks.json', import.meta.url)));
  for (const t of tracks) if ('mv' in t) assert.equal(validMvId(t.mv), true, t.id);
  assert.equal(tracks.find(t => t.id === 'glitch-4kb').mv, 'bQKrFd35btA');
});
