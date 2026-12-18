import test from 'node:test';
import assert from 'node:assert/strict';

import {
  verifyHashes,
  validateSource,
  validateAge
} from '../../../scripts/engineering/security/evidence-integrity.mjs';

test('Unchanged evidence accepted', () => {
  assert.equal(
    verifyHashes({ report: 'abc' }, { report: 'abc' }),
    true
  );
});

test('Modified evidence rejected', () => {
  assert.throws(() =>
    verifyHashes({ report: 'abc' }, { report: 'xyz' })
  );
});

test('Missing evidence rejected', () => {
  assert.throws(() =>
    verifyHashes({ report: 'abc' }, {})
  );
});

test('Unexpected evidence rejected', () => {
  assert.throws(() =>
    verifyHashes(
      { report: 'abc' },
      { report: 'abc', extra: 'xyz' }
    )
  );
});

test('Unchanged source accepted', () => {
  const source = {
    commit: 'abc',
    releaseInventory: 'def',
    securityConfiguration: 'ghi'
  };

  assert.equal(validateSource(source, source), true);
});

test('Different source commit rejected', () => {
  assert.throws(() =>
    validateSource(
      { commit: 'abc' },
      { commit: 'xyz' }
    )
  );
});

test('Changed release inventory rejected', () => {
  assert.throws(() =>
    validateSource(
      { commit: 'abc', releaseInventory: 'def' },
      { commit: 'abc', releaseInventory: 'xyz' }
    )
  );
});

test('Changed security configuration rejected', () => {
  assert.throws(() =>
    validateSource(
      { securityConfiguration: 'abc' },
      { securityConfiguration: 'xyz' }
    )
  );
});

test('Recent evidence accepted', () => {
  assert.equal(
    validateAge(new Date().toISOString()),
    true
  );
});

test('Expired evidence rejected', () => {
  assert.throws(() =>
    validateAge(
      new Date(Date.now() - 7200000).toISOString()
    )
  );
});

test('Future evidence rejected', () => {
  assert.throws(() =>
    validateAge(
      new Date(Date.now() + 600000).toISOString()
    )
  );
});

test('Invalid evidence timestamp rejected', () => {
  assert.throws(() => validateAge('invalid'));
});
