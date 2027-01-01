// Engineering only. Run from the repository root with SEC004_OPERATIONAL_MODE=qualify.
// acquire DIR, then build DIR EXPECTED_LOCK_SHA256 RUN_ID. Preserve DIR/material.
import {verifyTargets} from './verify-qualification-targets.mjs';
import {extractRuntimeFindings} from './plan-operational-remediation.mjs';
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const platform = 'linux/arm64';
const components = {
  'python-runtime': 'infra/build/python-runtime/Dockerfile',
  'reference-service': 'infra/build/python/Dockerfile'
};
const bootstrap = 'infra/build/python/dependencies/requirements.txt';
const requirements = 'services/reference-service/requirements.txt';
const service = 'services/reference-service/';
const sources = ['main.py','infrastructure/__init__.py','infrastructure/middleware.py',
  'infrastructure/telemetry.py'].map(name => service+'application/'+name);
const inputs = [...Object.values(components), bootstrap, requirements, ...sources];
const read = file => fs.readFileSync(file, 'utf8');
const hash = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const write = (file,data) => fs.writeFileSync(file,data,{flag:'wx',mode:0o444});
const docker = (...args) => execFileSync('docker',args,{encoding:'utf8',stdio:['ignore','pipe','inherit']});
const base = read(components['python-runtime']).split('\n')[0].slice(5);

export function inventory(raw) {
  const packages = {};
  for (const block of raw.trim().split(/\n\n+/)) {
    const field = key => {
      const lines = block.split('\n').filter(line => line.startsWith(key+':'));
      assert.equal(lines.length,1,key);
      return lines[0].slice(2);
    };
    const name = field('P'), version = field('V'), architecture = field('A');
    assert.ok(name && version && !Object.hasOwn(packages,name));
    assert.ok(['aarch64','noarch'].includes(architecture));
    packages[name] = {version,architecture,checksum:field('C')};
  }
  return packages;
}

export function transaction(before,after,files) {
  const unused = new Set(files);
  const result = [];
  for (const [name,item] of Object.entries(after)) {
    if (before[name]?.checksum === item.checksum) continue;
    const matches = files.filter(f => f.startsWith(name+'-'+item.version+'.') &&
      /^[a-f0-9]{8}\.apk$/.test(f.slice(name.length+item.version.length+2)));
    assert.equal(matches.length,1,name);
    unused.delete(matches[0]);
    result.push({name,...item,filename:matches[0],previous:before[name]?.version ?? null});
  }
  assert.equal(unused.size,0);
  assert.ok(result.some(p => p.name === 'sqlite-libs'));
  return result;
}

export function manifest(dir) {
  const files = {};
  function visit(relative) {
    const file = dir+'/'+relative;
    const stat = fs.lstatSync(file);
    if (stat.isDirectory()) {
      for (const child of fs.readdirSync(file).sort()) visit(relative+'/'+child);
    } else {
      assert.ok(stat.isFile() && stat.size && /^[\w+./-]+$/.test(relative));
      files[relative] = hash(file);
    }
  }
  visit('material');
  const cache = fs.readdirSync(dir+'/material/cache').sort();
  const indexes = cache.filter(f => /^APKINDEX\.[a-f0-9]{8}\.tar\.gz$/.test(f));
  assert.equal(indexes.length,2);
  const before = inventory(read(dir+'/material/before'));
  const after = inventory(read(dir+'/material/after'));
  const packages = transaction(before,after,cache.filter(f => !indexes.includes(f)));
  const signatures = read(dir+'/material/signatures').trim().split('\n');
  assert.deepEqual(signatures.sort(),cache.map(f => '/m/cache/'+f+': OK').sort());
  return JSON.stringify({schema_version:2,platform,base,indexes,signatures,
    repositories:read(dir+'/material/repositories').trim().split('\n'),
    sources:Object.fromEntries(inputs.map(f => [f,hash(f)])),files,
    packages:packages.map(p => ({...p,sha256:files['material/cache/'+p.filename]})),
    before,after},null,2)+'\n';
}

function acquire(dir) {
  fs.mkdirSync(dir,{mode:0o700});
  const m = dir+'/material';
  fs.mkdirSync(m);
  docker('pull','--platform',platform,base);
  const run = script => docker('run','--rm','--platform',platform,
    '-v',m+':/m','-v',path.resolve(bootstrap)+':/bootstrap.txt:ro',
    '-v',path.resolve(requirements)+':/service.txt:ro',base,'sh','-ec',script);
  write(dir+'/solve.log',run([
    'mkdir /m/cache /m/wheels',
    'cp /lib/apk/db/installed /m/before',
    'apk --cache-dir /m/cache update',
    'apk --cache-dir /m/cache upgrade',
    'cp /lib/apk/db/installed /m/after',
    'for f in /bootstrap.txt /service.txt; do python -m pip --isolated download --require-hashes --only-binary=:all: -d /m/wheels -r "$f"; done'
  ].join('\n')));
  seal(dir);
}

function seal(dir) {
  docker('run','--rm','--network','none','-v',dir+'/material:/m',base,'sh','-ec',
    'cmp /m/before /lib/apk/db/installed; cp /etc/apk/repositories /m/repositories; apk verify /m/cache/* > /m/signatures');
  write(dir+'/lock.json',manifest(dir));
  console.log(hash(dir+'/lock.json'));
}

export function definition(original) {
  const marker = 'RUN apk upgrade --no-cache';
  assert.equal(original.split(marker).length,2);
  assert.ok(original.startsWith('FROM '+base+'\n'));
  const offline = original.replace(marker,[
    'RUN --mount=type=bind,source=material,target=/m cmp /m/before /lib/apk/db/installed',
    'cp -r /m/cache /tmp/locked',
    'apk verify /tmp/locked/*',
    'apk --no-network --cache-dir /tmp/locked upgrade',
    'cmp /m/after /lib/apk/db/installed',
    'rm -r /tmp/locked'
  ].join(' && '))
    .replace('COPY --from=bootstrap requirements.txt','COPY bootstrap.txt')
    .replace('RUN python -m pip --isolated','RUN --mount=type=bind,source=material/wheels,target=/wheels python -m pip --isolated')
    .replaceAll('--index-url https://pypi.org/simple','--no-index --find-links=/wheels');
  assert.doesNotMatch(offline,/https:|--from=|apk upgrade --no-cache/);
  return offline;
}

export function verify(dir,digest) {
  assert.match(digest,/^[a-f0-9]{64}$/);
  assert.equal(hash(dir+'/lock.json'),digest);
  assert.equal(read(dir+'/lock.json'),manifest(dir));
}

function build(dir,digest,runId) {
  assert.match(runId,/^\d{8}T\d{6}Z-\d+$/);
  verify(dir,digest);
  assert.equal(docker('image','inspect',base,'--format','{{.Os}}/{{.Architecture}}').trim(),platform);
  const out = dir+'/'+runId;
  fs.mkdirSync(out);
  const context = out+'/context';
  fs.mkdirSync(context);
  fs.cpSync(dir+'/material',context+'/material',{recursive:true});
  fs.copyFileSync(dir+'/lock.json',context+'/lock.json');
  verify(context,digest);
  fs.mkdirSync(context+'/application/infrastructure',{recursive:true});
  for (const [file,dest] of [...sources.map(f => [f,f.slice(service.length)]),[requirements,'requirements.txt'],[bootstrap,'bootstrap.txt']])
    fs.copyFileSync(file,context+'/'+dest);
  const images = [];
  for (const [component,file] of Object.entries(components)) {
    const tag = 'resilience-sim/'+component+':'+runId+'-candidate';
    assert.equal(docker('image','ls','-q',tag).trim(),'');
    const recipe = out+'/'+component+'.Dockerfile';
    write(recipe,definition(read(file)));
    const log = fs.openSync(out+'/'+component+'-build.log','wx');
    try {
      execFileSync('docker',['buildx','build','--load','--pull=false','--no-cache',
        '--network=none','--platform',platform,'-f',recipe,'-t',tag,context],{stdio:['ignore',log,log]});
    } finally { fs.closeSync(log); }
    const identity = docker('image','inspect',tag,'--format','{{.Id}}').trim();
    const run = (...args) => docker('run','--rm','--network','none','--read-only','--cap-drop','ALL',identity,...args);
    const installed = run('cat','/lib/apk/db/installed');
    write(out+'/'+component+'.installed',installed);
    assert.equal(installed,read(context+'/material/after'));
    write(out+'/'+component+'.smoke',component === 'reference-service'
      ? execFileSync('bash',['scripts/engineering/validate-image.sh',tag])
      : run('python','-c','import platform; assert platform.machine()=="aarch64"; print(platform.python_version())'));
    images.push({component,tag,identity,platform,identityType:'local-image-id',
      build:'PASS',installedPackageValidation:'PASS',runtimeSmokeValidation:'PASS'});
  }
  verify(context,digest);
  write(out+'/build-execution.json',JSON.stringify({schema_version:1,platform,images,runId,
    mode:'ENGINEERING_QUALIFICATION',buildExecution:'PASS',lockSha256:digest,
    repositorySnapshotVerified:true,prAuthorized:false,mergeAuthorized:false,
    publicationAuthorized:false,deploymentAuthorized:false,issueClosureAuthorized:false},null,2)+'\n');
}

// Project only the targeted package into the existing single-target verifier.
// All packages remain bound by the independent transaction digest.
function targets(dir,digest,runId) {
  assert.match(runId,/^\d{8}T\d{6}Z-\d+$/);
  verify(dir,digest);
  const out = dir+'/'+runId;
  const json = file => JSON.parse(read(out+'/'+file+'.json'));
  const build = json('build-execution');
  assert.equal(build.lockSha256,digest);
  const pkg = JSON.parse(read(dir+'/lock.json')).packages.find(p => p.name === 'sqlite-libs');
  const affectedComponents = Object.keys(components);
  const scans = {};
  const ids = new Set();
  const affectedImageIdentities = [];
  for (const component of affectedComponents) {
    assert.equal(read(out+'/'+component+'.installed'),read(dir+'/material/after'));
    const baseline = json('scans/'+component+'-baseline');
    scans[component] = {baseline,candidate:json('scans/'+component+'-candidate')};
    affectedImageIdentities.push(baseline.Metadata.ImageID);
    const releases = fs.readdirSync('config/releases').filter(f => f.endsWith('.json'))
      .map(f => JSON.parse(read('config/releases/'+f))).filter(r => r.service === component);
    assert.equal(releases.length,1);
    const reference = releases[0].image;
    assert.match(reference,/^ghcr\.io\/vishchandran\/resilience-sim\/[\w-]+@sha256:[a-f0-9]{64}$/);
    const published = docker('run','--rm','--pull=never','--network','none','--read-only',
      '--cap-drop','ALL','--entrypoint','cat',reference,'/lib/apk/db/installed');
    fs.writeFileSync(out+'/'+component+'.published',published);
    const previous = inventory(published)[pkg.name].version;
    for (const finding of extractRuntimeFindings(component,baseline)) {
      assert.equal(finding.packageName,pkg.name);
      assert.equal(finding.fixedVersion,pkg.version);
      assert.equal(finding.installedVersion,previous);
      ids.add(finding.vulnerabilityId);
    }
  }
  const scope = {schema_version:1,platform,affectedComponents};
  const plan = {...scope,unresolved:[],packageCandidates:[{
    packageName:pkg.name,packageVersion:pkg.version,baseReference:base,
    components:affectedComponents,vulnerabilities:[...ids],affectedImageIdentities
  }]};
  const target = verifyTargets({coverageComplete:true,plan},{
    ...scope,baseImage:base,strategy:'PACKAGE_REBUILD',packages:[pkg],
    packageBytesVerified:true,prAuthorized:false,publicationAuthorized:false,
    deploymentAuthorized:false,issueClosureAuthorized:false
  },build,scans,json('scans/security-qualification'));
  write(out+'/target-verification.json',JSON.stringify(target,null,2)+'\n');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  assert.equal(process.env.SEC004_OPERATIONAL_MODE,'qualify');
  assert.match(base,/^python:3\.12-alpine@sha256:[a-f0-9]{64}$/);
  const [command,directory,...args] = process.argv.slice(2);
  const dir = path.resolve(directory);
  if (command === 'acquire') acquire(dir);
  else if (command === 'build') build(dir,...args);
  else if (command === 'targets') targets(dir,...args);
  else throw Error('Expected acquire, build or targets');
}
