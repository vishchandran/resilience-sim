import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';

export function loadScenario() {
    return JSON.parse(
        readFileSync(
            new URL(
                '../../../config/validation/deployment-scenario.json',
                import.meta.url
            ),
            'utf8'
        )
    );
}

export function buildExpectedInventory(scenario) {
    const expected = [];

    for (const [environment, config] of
        Object.entries(scenario.environments)) {

        const args = [
            'compose',
            '--env-file',
            `config/environments/${environment}.env`
        ];

        for (const file of config.composeFiles) {
            args.push('-f', file);
        }

        args.push('config', '--format', 'json');

        const compose = JSON.parse(
            execFileSync('docker', args, {
                encoding: 'utf8',
                maxBuffer: 16 * 1024 * 1024
            })
        );

        const services = config.services === 'all'
            ? Object.keys(compose.services)
            : config.services;

        for (const service of
            Object.keys(config.scaleOverrides || {})) {
            if (!services.includes(service)) {
                throw new Error(
                    `Invalid scale override: ${environment}/${service}`
                );
            }
        }

        for (const service of services) {
            const definition = compose.services[service];

            if (!definition) {
                throw new Error(
                    `Undefined service: ${environment}/${service}`
                );
            }

            const replicas =
                config.scaleOverrides?.[service] ??
                definition.scale ??
                definition.deploy?.replicas ??
                1;

            if (!Number.isInteger(replicas) || replicas < 0) {
                throw new Error(
                    `Invalid replica count: ${environment}/${service}`
                );
            }

            expected.push({
                environment,
                service,
                replicas
            });
        }
    }

    return expected;
}

export function reconcileDeployment(expected, inventory) {
    const issues = [];
    const rows = [];

    for (const item of expected) {
        const actual = inventory.filter(
            container =>
                container.environment === item.environment &&
                container.service === item.service
        );

        const running = actual.filter(c => c.running).length;

        const compliant =
            actual.length === item.replicas &&
            running === item.replicas;

        rows.push({
            environment: item.environment,
            service: item.service,
            expected: item.replicas,
            discovered: actual.length,
            running,
            status: compliant ? 'PASS' : 'FAIL'
        });

        if (!compliant) {
            issues.push(
                `${item.environment}/${item.service}: ` +
                `expected=${item.replicas}, ` +
                `discovered=${actual.length}, running=${running}`
            );
        }
    }

    for (const container of inventory) {
        const declared = expected.some(
            item =>
                item.environment === container.environment &&
                item.service === container.service
        );

        if (!declared) {
            issues.push(
                `Unexpected container: ${container.name}`
            );
        }
    }

    return {
        rows,
        issues,
        passed: issues.length === 0
    };
}
