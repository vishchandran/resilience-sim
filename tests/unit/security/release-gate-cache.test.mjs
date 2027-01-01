import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
for (const failure of [false,true]) test(`online scanner cache and failure propagation ${failure}`,()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sec004-cache-'));
 try {
  fs.mkdirSync(dir+'/scripts/engineering/security',{recursive:true});
  for(const f of ['release-gate.sh','evaluate-scan.mjs']) fs.copyFileSync('scripts/engineering/security/'+f,dir+'/scripts/engineering/security/'+f);
  fs.mkdirSync(dir+'/config/security',{recursive:true});
  fs.copyFileSync('config/security/vulnerability-policy.json',dir+'/config/security/vulnerability-policy.json');
  fs.mkdirSync(dir+'/bin');
  fs.writeFileSync(dir+'/bin/docker',`#!/bin/sh
if [ "$1" = save ]; then exit 0; fi
printf '%s\\n' "$@" > "$ARGS"
${failure?'exit 17':`printf '%s' '{"SchemaVersion":2,"ArtifactType":"container_image","Results":[{"Class":"os-pkgs","Type":"alpine","Vulnerabilities":[]}]}'`}
`,{mode:0o755});
  const env={...process.env,PATH:dir+'/bin:'+process.env.PATH,ARGS:dir+'/args'};
  delete env.SECURITY_SCAN_DB;
  const result=spawnSync('bash',[dir+'/scripts/engineering/security/release-gate.sh','test-image',dir+'/report.json'],{env,encoding:'utf8'});
  const args=fs.readFileSync(dir+'/args','utf8');
  assert.match(args,/--user\n[^\n]+\n/);
  assert.match(args,/--tmpfs\n\/cache:rw,nosuid,nodev,mode=1777/);
  assert.match(args,/--cache-dir\n\/cache/);
  assert.equal(result.status,failure?2:0,result.stdout+result.stderr);
  assert.equal(fs.existsSync(dir+'/report.json'),!failure);
 } finally {fs.rmSync(dir,{recursive:true,force:true});}
});
