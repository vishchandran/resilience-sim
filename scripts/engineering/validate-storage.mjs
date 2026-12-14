import fs from 'node:fs';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';

const environments = ['dev', 'sit', 'preprod', 'prod'];
let passed = 0;

function docker(args) {
    return execFileSync('docker', args, {
        encoding: 'utf8'
    }).trim();
}

function check(condition, message) {
    assert(condition, message);
    passed++;
    console.log(`PASS: ${message}`);
}

for (const env of environments) {
    console.log(`\nEnvironment: ${env.toUpperCase()}`);

    const authorized =
        `resilience-sim-${env}-authorized-probe-1`;

    const unauthorized =
        `resilience-sim-${env}-unauthorized-probe-1`;

    const mounts = JSON.parse(
        docker(['inspect', authorized,
            '--format', '{{json .Mounts}}'])
    );

    const volume = mounts.find(
        m => m.Destination === '/data'
    );

    const secret = mounts.find(
        m => m.Destination === '/run/secrets/db_password'
    );

    check(
        volume?.Name ===
            `resilience-sim-${env}_foundation_data`,
        'Correct environment volume'
    );

    check(
        docker(['exec', authorized,
            'cat', '/data/transaction.txt']) ===
            `${env}-transaction-001`,
        'Original transaction data retained'
    );

    check(
        secret?.RW === false,
        'Secret mounted read-only'
    );

    const hostSecret = fs.readFileSync(
        `secrets/${env}/db-password.secret`, 'utf8'
    ).trim();

    const runtimeSecret = docker([
        'exec', authorized,
        'cat', '/run/secrets/db_password'
    ]);

    check(
        hostSecret === runtimeSecret,
        'Correct environment credential mounted'
    );

    docker(['exec', unauthorized,
        'test', '!', '-e', '/run/secrets/db_password']);

    check(true, 'Unauthorized container has no secret');

    docker(['exec', unauthorized,
        'test', '!', '-e', '/data/transaction.txt']);

    check(true, 'Unauthorized container has no transaction file');
}

console.log(`\nRESULT: PASS — ${passed}/24 checks passed`);
