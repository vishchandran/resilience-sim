import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';

import { discoverInfrastructure } from './discovery.mjs';

import {
    loadScenario,
    buildExpectedInventory,
    reconcileDeployment
} from './deployment.mjs';

import {
    classify,
    loadPolicy
} from './policy.mjs';

import {
    generateTests,
    executeTest
} from './connectivity.mjs';

import {
    validateDestinationReadiness
} from './readiness.mjs';

function dockerExec(args) {
    const result = spawnSync('docker', args, {
        encoding: 'utf8',
        timeout: 10000
    });

    return {
        code: result.status,
        error: result.error,
        output: [
            result.stdout,
            result.stderr
        ].filter(Boolean).join('\n')
    };
}

const report = {
    startedAt: new Date().toISOString(),
    status: 'FAIL',
    stages: {},
    results: []
};

try {
    console.log('=== FOUNDATION VALIDATION ENGINE ===');

    // 1. Infrastructure discovery
    const inventory = discoverInfrastructure();

    report.stages.discovery = {
        discovered: inventory.length,
        running: inventory.filter(c => c.running).length
    };

    console.log('Infrastructure discovery completed');

    // 2. Desired-state reconciliation
    const scenario = loadScenario();
    const expected = buildExpectedInventory(scenario);

    const reconciliation = reconcileDeployment(
        expected,
        inventory
    );

    report.scenario = scenario.name;
    report.stages.reconciliation = reconciliation;

    if (!reconciliation.passed) {
        throw new Error(
            reconciliation.issues.join('; ')
        );
    }

    console.log('PASS: Desired-state reconciliation');

    // 3. Policy evaluation
    const policy = loadPolicy();
    const classified = inventory.map(classify);
    const tests = generateTests(classified, policy);

    report.policyVersion = policy.version;

    report.stages.testGeneration = {
        generated: tests.length,
        expectedAllowed: tests.filter(
            t => t.expected === 'allow'
        ).length,
        expectedBlocked: tests.filter(
            t => t.expected === 'deny'
        ).length
    };

    // 4. Destination readiness
    report.stages.readinessBefore =
        validateDestinationReadiness(
            tests,
            dockerExec
        );

    // 5. Connectivity validation
    for (const test of tests) {
        const result = executeTest(test, dockerExec);

        report.results.push(result);

        console.log(
            `${result.status}: ${test.source}` +
            ` -> ${test.target}` +
            ` | Expected: ${test.expected}`
        );
    }

    report.stages.connectivity = {
        generated: tests.length,
        passed: report.results.filter(
            r => r.status === 'PASS'
        ).length,
        failed: report.results.filter(
            r => r.status === 'FAIL'
        ).length,
        errors: report.results.filter(
            r => r.status === 'ERROR'
        ).length
    };

    // 6. Reconfirm destination readiness
    report.stages.readinessAfter =
        validateDestinationReadiness(
            tests,
            dockerExec
        );

    if (
        report.stages.connectivity.passed !==
        tests.length
    ) {
        throw new Error(
            'Connectivity policy validation failed'
        );
    }

    report.status = 'PASS';

} catch (error) {
    report.error = error.message;
    console.error(error.message);

} finally {
    // 7. Persist evidence
    report.completedAt = new Date().toISOString();

    const directory = 'docs/03-execution/evidence';

    mkdirSync(directory, { recursive: true });

    const timestamp = report.startedAt.replace(
        /[:.]/g, '-'
    );

    const path =
        `${directory}/foundation-validation-${timestamp}.json`;

    writeFileSync(
        path,
        JSON.stringify(report, null, 2) + '\n'
    );

    console.log('\n=== FINAL VALIDATION SUMMARY ===');

    console.table({
        discovered: report.stages.discovery?.discovered ?? 0,
        generated: report.stages.testGeneration?.generated ?? 0,
        passed: report.stages.connectivity?.passed ?? 0,
        failed: report.stages.connectivity?.failed ?? 0,
        errors: report.stages.connectivity?.errors ?? 0
    });

    console.log(`Evidence: ${path}`);
    console.log(`RESULT: ${report.status}`);

    process.exitCode = report.status === 'PASS' ? 0 : 1;
}
