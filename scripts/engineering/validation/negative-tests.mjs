import assert from 'node:assert/strict';

import {
    discoverInfrastructure
} from './discovery.mjs';

import {
    loadScenario,
    buildExpectedInventory,
    reconcileDeployment
} from './deployment.mjs';

const expected = buildExpectedInventory(loadScenario());
const inventory = discoverInfrastructure();

assert.equal(
    reconcileDeployment(expected, inventory).passed,
    true,
    'Baseline deployment must be healthy'
);

const scenarios = [
    {
        id: 'NEG-01',
        name: 'Missing Wire database',
        inject: items => items.filter(
            c => !(c.environment === 'dev' &&
                   c.service === 'ca-wire-db')
        ),
        expectedIssue: 'dev/ca-wire-db:'
    },
    {
        id: 'NEG-02',
        name: 'Stopped Wire database',
        inject: items => items.map(c =>
            c.environment === 'dev' &&
            c.service === 'ca-wire-db'
                ? { ...c, running: false }
                : c
        ),
        expectedIssue: 'dev/ca-wire-db:'
    },
    {
        id: 'NEG-03',
        name: 'Unexpected container',
        inject: items => [
            ...items,
            {
                ...items[0],
                id: 'synthetic-unexpected',
                name: 'synthetic-unexpected',
                environment: 'dev',
                service: 'unknown-service'
            }
        ],
        expectedIssue: 'Unexpected container:'
    },
    {
        id: 'NEG-04',
        name: 'Missing GMT replica',
        inject: items => {
            const replica = items.find(
                c => c.environment === 'dev' &&
                     c.service === 'ca-gmt-app'
            );

            assert.ok(replica);

            return items.filter(c => c.id !== replica.id);
        },
        expectedIssue: 'dev/ca-gmt-app:'
    }
];

console.log('=== NEGATIVE DEPLOYMENT TESTS ===');

for (const scenario of scenarios) {
    const modified = scenario.inject(
        structuredClone(inventory)
    );

    const result = reconcileDeployment(
        expected,
        modified
    );

    assert.equal(result.passed, false);

    assert.ok(
        result.issues.some(
            issue => issue.includes(scenario.expectedIssue)
        )
    );

    console.log(`PASS: ${scenario.id} | ${scenario.name}`);

    for (const issue of result.issues) {
        console.log(`  Detected: ${issue}`);
    }
}

console.log(`Negative tests passed: ${scenarios.length}/4`);
console.log('RESULT: PASS');
