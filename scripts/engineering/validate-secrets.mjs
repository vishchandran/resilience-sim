import fs from 'node:fs';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';

const environments = ['dev', 'sit', 'preprod', 'prod'];
const credentials = new Set();

for (const env of environments) {
    const path = `secrets/${env}/db-password.secret`;
    const info = fs.lstatSync(path);

    assert(info.isFile(), `${env}: Invalid secret file`);
    assert(!info.isSymbolicLink(), `${env}: Unexpected symlink`);

    const value = fs.readFileSync(path, 'utf8').trim();

    assert.equal(info.mode & 0o777, 0o600,
        `${env}: Invalid permissions`);

    assert(/^[0-9a-f]{64}$/.test(value),
        `${env}: Invalid credential format`);

    execFileSync('git', ['check-ignore', '-q', path]);

    assert(!credentials.has(value),
        `${env}: Duplicate credential`);

    credentials.add(value);

    console.log(
        `PASS: ${env.toUpperCase()} — format, permissions, uniqueness and Git exclusion`
    );
}

console.log('RESULT: PASS — All four credentials validated');
