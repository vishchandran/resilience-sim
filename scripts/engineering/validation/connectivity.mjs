import { evaluatePolicy } from './policy.mjs';

export function generateTests(inventory, policy) {
    const regionalSourceRoles = new Set([
        'authorized-regional-probe',
        'unauthorized-regional-probe',
        'dmz-probe',
        'integration-probe'
    ]);

    const tests = [];

    for (const source of inventory) {
        for (const target of inventory) {
            if (source.id === target.id) continue;

            const serviceTest =
                source.role === 'application' &&
                target.role === 'database';

            const regionalTest =
                regionalSourceRoles.has(source.role) &&
                target.role === 'regional-data-probe';

            if (!serviceTest && !regionalTest) continue;

            const expected = evaluatePolicy(
                source, target, policy
            );

            tests.push({
                source: source.name,
                sourceId: source.id,
                target: target.name,
                targetId: target.id,
                targetIPs: target.networks
                    .map(network => network.ip)
                    .filter(Boolean),
                port: 8080,
                expected: expected.decision,
                rule: expected.rule,
                category: regionalTest
                    ? 'regional-isolation'
                    : source.environment !== target.environment
                        ? 'environment-isolation'
                        : 'service-isolation'
            });
        }
    }

    if (tests.length === 0) {
        throw new Error('No applicable tests generated');
    }

    return tests;
}

export function executeTest(test, dockerExec) {
    if (test.targetIPs.length === 0) {
        return {
            ...test,
            status: 'ERROR',
            reason: 'No destination IP discovered'
        };
    }

    const observations = [];

    for (const ip of test.targetIPs) {
        const result = dockerExec([
            'exec',
            test.sourceId,
            'nc', '-z', '-w', '2',
            ip,
            String(test.port)
        ]);

        const diagnostic = result.output || '';

        if (
            result.error ||
            /executable file not found|not running|permission denied|not found|OCI runtime/i.test(diagnostic) ||
            ![0, 1].includes(result.code)
        ) {
            return {
                ...test,
                status: 'ERROR',
                reason: diagnostic || 'Probe execution failed'
            };
        }

        observations.push({
            ip,
            actual: result.code === 0 ? 'allow' : 'deny'
        });
    }

    const compliant = observations.every(
        observation => observation.actual === test.expected
    );

    return {
        ...test,
        observations,
        status: compliant ? 'PASS' : 'FAIL'
    };
}
