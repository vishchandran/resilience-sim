import { readFileSync } from 'node:fs';

export function loadPolicy() {
    return JSON.parse(
        readFileSync(
            new URL(
                '../../../config/validation/network-policy.json',
                import.meta.url
            ),
            'utf8'
        )
    );
}

export function classify(container) {
    const name = container.service;

    const serviceMatch = name.match(
        /^(ca|us)-([a-z0-9-]+)-(app|db)$/
    );

    if (serviceMatch) {
        return {
            ...container,
            region: serviceMatch[1],
            serviceIdentity: serviceMatch[2],
            role: serviceMatch[3] === 'app'
                ? 'application'
                : 'database'
        };
    }

    const regionalMatch = name.match(
        /^(ca|us)-(authorized|app|data)-probe$/
    );

    if (regionalMatch) {
        const roles = {
            authorized: 'authorized-regional-probe',
            app: 'unauthorized-regional-probe',
            data: 'regional-data-probe'
        };

        return {
            ...container,
            region: regionalMatch[1],
            role: roles[regionalMatch[2]]
        };
    }

    const knownRoles = {
        'dmz-probe': 'dmz-probe',
        'integration-probe': 'integration-probe',
        'global-router': 'global-router',
        'authorized-probe': 'storage-probe',
        'unauthorized-probe': 'storage-probe'
    };

    if (Object.hasOwn(knownRoles, name)) {
        return {
            ...container,
            role: knownRoles[name]
        };
    }

    if (/^(ca|us)-gateway-\d+$/.test(name)) {
        return {
            ...container,
            region: name.split('-')[0],
            role: 'gateway'
        };
    }

    if (/^(ca|us)-regional-lb$/.test(name)) {
        return {
            ...container,
            region: name.split('-')[0],
            role: 'regional-load-balancer'
        };
    }

    throw new Error(
        `Unclassified service: ${container.name}`
    );
}

export function evaluatePolicy(source, target, policy) {
    for (const rule of policy.rules) {
        if (rule.sourceRole !== source.role) continue;
        if (rule.targetRole !== target.role) continue;

        if (
            rule.sameEnvironment &&
            source.environment !== target.environment
        ) continue;

        if (
            rule.sameRegion &&
            (!source.region ||
             source.region !== target.region)
        ) continue;

        if (
            rule.sameService &&
            (!source.serviceIdentity ||
             source.serviceIdentity !== target.serviceIdentity)
        ) continue;

        return {
            decision: rule.decision,
            rule: rule.id
        };
    }

    return {
        decision: policy.defaultDecision,
        rule: 'DEFAULT-DENY'
    };
}
