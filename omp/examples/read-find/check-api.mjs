import assert from 'node:assert/strict';
import test from 'node:test';
import * as api from '@book/read-find';
import { clamp as implementation } from './src/mathutil.js';

test('the package exposes clamp from the implementation', () => {
  assert.deepEqual(Object.keys(api), ['clamp']);
  assert.equal(api.clamp, implementation);
  assert.equal(api.clamp(12, 0, 10), 10);
  assert.equal(api.clamp(-2, 0, 10), 0);
  assert.equal(api.clamp(5, 0, 10), 5);
});

test('index.js is a different local module, not the public entry', async () => {
  const legacy = await import('./index.js');
  assert.deepEqual(Object.keys(legacy), ['legacyOnly']);
  assert.equal(legacy.legacyOnly, true);
});

test('the package name cannot import an unexported subpath', async () => {
  await assert.rejects(import('@book/read-find/src/mathutil.js'), {
    code: 'ERR_PACKAGE_PATH_NOT_EXPORTED',
  });
});
