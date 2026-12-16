import {
    readFileSync,
    writeFileSync,
    mkdtempSync,
    rmSync
} from 'node:fs';

import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { execFileSync } from 'node:child_process';

const environments = {
    dev: 0,
    sit: 32,
    preprod: 64,
    prod: 96
};

const names = [
    'customer_dmz',
    'ca_private',
    'ca_data',
    'us_private',
    'us_data',
    'integration_dmz',
    'ca_gmt_data',
    'ca_wire_data',
    'ca_ledger_data',
    'us_gmt_data',
    'us_wire_data',
    'us_ledger_data',
    'ca_ciam_data',
    'ca_compliance_data',
    'us_compliance_data',
    'ca_fraud_data',
    'us_fraud_data',
    'ca_fx_data',
    'ca_reconciliation_data',
    'external_gmt_data',
    'external_wire_data',
    'external_gmt_replica_data',
    'external_wire_replica_data'
];

const source = readFileSync('compose.yaml', 'utf8');
const section = source.split(/^networks:\s*$/m)[1] || '';

const declared = [...section.matchAll(
    /^  ([a-z0-9_]+):\s*$/gm
)].map(match => match[1]);

if (
    declared.length !== names.length ||
    names.some(name => !declared.includes(name))
) {
    throw new Error('Declared network inventory differs from approved policy');
}

const directory = mkdtempSync(
    join(tmpdir(), 'resilience-ipam-')
);

const overlay = join(directory, 'validation.json');
const seen = new Set();
let passed = 0;

try {
    writeFileSync(overlay, JSON.stringify({
        services: {
            'ipam-validation': {
                image: 'scratch',
                networks: names
            }
        }
    }));

    for (const [environment, base] of
        Object.entries(environments)) {

        const config = JSON.parse(execFileSync('docker', [
            'compose',
            '--env-file',
            `config/environments/${environment}.env`,
            '-f', 'compose.yaml',
            '-f', overlay,
            'config', '--format', 'json'
        ], {
            encoding: 'utf8',
            timeout: 30000
        }));

        if (Object.keys(config.networks || {}).length !== names.length) {
            throw new Error(`${environment}: Incorrect network count`);
        }

        for (const [index, name] of names.entries()) {
            const network = config.networks[name];
            const expected = `10.240.${base + index}.0/24`;
            const allocations = network?.ipam?.config || [];
            const actual = allocations[0]?.subnet;

            const internal = ![
                'customer_dmz',
                'integration_dmz'
            ].includes(name);

            if (
                allocations.length !== 1 ||
                actual !== expected ||
                seen.has(actual) ||
                network.driver !== 'bridge' ||
                Boolean(network.internal) !== internal
            ) {
                throw new Error(
                    `${environment}/${name}: Network policy mismatch. ` +
                    `Expected subnet=${expected}, actual=${actual}`
                );
            }

            seen.add(actual);
            passed++;
        }

        console.log(
            `PASS: ${environment.toUpperCase()} — 23/23 networks`
        );
    }

    console.log(`PASS: ${passed}/92 resolved network definitions`);

} finally {
    rmSync(directory, {
        recursive: true,
        force: true
    });
}
