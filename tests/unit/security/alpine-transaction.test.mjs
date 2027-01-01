import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {inventory,transaction,definition,verify,manifest} from '../../../scripts/engineering/security/alpine-transaction.mjs';

const sqlite = 'P:sqlite-libs\nV:1-r0\nA:aarch64\nC:Q1a';
const dependency = 'P:dependency\nV:2-r0\nA:noarch\nC:Q1b';
const after = inventory(sqlite+'\n\n'+dependency);
const files = ['sqlite-libs-1-r0.12345678.apk','dependency-2-r0.abcdefab.apk'];

test('capture new transitive packages and reject incomplete or surplus archives',()=>{
  assert.equal(transaction({},after,files).length,2);
  assert.throws(()=>transaction({},after,files.slice(0,1)));
  assert.throws(()=>transaction({},after,[...files,'other.apk']));
  assert.throws(()=>transaction({},after,[files[0],files[1].replace('2-r0','1-r0')]));
});

test('reject duplicate records, missing versions and architecture drift',()=>{
  assert.throws(()=>inventory(sqlite+'\n\n'+sqlite));
  assert.throws(()=>inventory(sqlite.replace('V:','X:')));
  assert.throws(()=>inventory(sqlite.replace('aarch64','x86_64')));
});

for (const name of ['python','python-runtime']) {
  test(name+' replays signed indexes and checks both complete inventories offline',()=>{
    const original = fs.readFileSync('infra/build/'+name+'/Dockerfile','utf8');
    const recipe = definition(original);
    assert.match(recipe,/apk verify .*apk --no-network --cache-dir .* upgrade/);
    for (const file of ['before','after'])
      assert.ok(recipe.includes('cmp /m/'+file+' /lib/apk/db/installed'));
    assert.doesNotMatch(recipe,/--index-url|--no-cache\s*\nRUN apk/);
    if (name === 'python') assert.equal(recipe.split('--no-index').length,3);
    assert.throws(()=>definition(original+'\nRUN apk upgrade --no-cache'));
  });
}

test('independent digest rejects lock substitution and material tampering',t=>{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(),'sec004-'));
  t.after(()=>fs.rmSync(dir,{recursive:true}));
  const m = dir+'/material';
  fs.mkdirSync(m+'/cache',{recursive:true});
  fs.writeFileSync(m+'/before',sqlite.replace('Q1a','Q1c'));
  fs.writeFileSync(m+'/after',sqlite+'\n\n'+dependency);
  const names = [...files,'APKINDEX.abcdef01.tar.gz','APKINDEX.abcdef02.tar.gz'];
  for (const file of names) fs.writeFileSync(m+'/cache/'+file,'bytes');
  fs.writeFileSync(m+'/signatures',names.map(f=>'/m/cache/'+f+': OK').join('\n'));
  fs.writeFileSync(m+'/repositories','main\ncommunity');
  const lock = manifest(dir);
  const digest = createHash('sha256').update(lock).digest('hex');
  fs.writeFileSync(dir+'/lock.json',lock);
  verify(dir,digest);
  assert.throws(()=>verify(dir,'0'.repeat(64)));
  for (const file of names) {
    fs.writeFileSync(m+'/cache/'+file,'changed');
    assert.throws(()=>verify(dir,digest));
    fs.writeFileSync(m+'/cache/'+file,'bytes');
  }
  fs.writeFileSync(m+'/signatures','');
  assert.throws(()=>verify(dir,digest));
});


import {checkScan} from '../../../scripts/engineering/security/local-scan-identity.mjs';

test('bind the exact ARM64 configuration through both OCI descriptors',()=>{
  const proof = {};
  function add(object) {
    const bytes = Buffer.from(JSON.stringify({schemaVersion:2,...object}));
    const id = 'sha256:'+createHash('sha256').update(bytes).digest('hex');
    proof[id] = bytes.toString('base64');
    return id;
  }
  const config = 'sha256:'+'1'.repeat(64);
  const digest = add({config:{digest:config}});
  const arm = {digest,platform:{os:'linux',architecture:'arm64'}};
  const root = add({manifests:[arm]});
  checkScan(root,config,proof);
  checkScan(digest,config,proof);
  assert.throws(()=>checkScan(root,'sha256:'+'2'.repeat(64),proof));
  assert.throws(()=>checkScan(add({manifests:[arm,arm]}),config,proof));
  proof[digest] = proof[root];
  assert.throws(()=>checkScan(root,config,proof));
});

test('qualified transaction includes every changed package and both signed indexes',()=>{
  const bytes = fs.readFileSync('config/security/sec004-alpine-transaction.json');
  assert.equal(createHash('sha256').update(bytes).digest('hex'),
    'd0dd9b7c6582533a74ffdeb8f835496f397be7446aff520e87a368652af1461e');
  const lock = JSON.parse(bytes);
  assert.equal(lock.indexes.length,2);
  assert.equal(Object.keys(lock.after).length,38);
  assert.equal(lock.packages.length,11);
  const files = Object.keys(lock.files).filter(f=>f.endsWith('.apk')).map(f=>path.basename(f));
  assert.deepEqual(transaction(lock.before,lock.after,files),
    lock.packages.map(({sha256,...pkg})=>pkg));
  for (const file of [...files,...lock.indexes]) {
    assert.match(lock.files['material/cache/'+file],/^[a-f0-9]{64}$/);
    assert.ok(lock.signatures.includes('/m/cache/'+file+': OK'));
  }
  for (const pkg of lock.packages)
    assert.equal(pkg.sha256,lock.files['material/cache/'+pkg.filename]);
  assert.equal(lock.after['sqlite-libs'].version,'3.54.1-r2');
});
