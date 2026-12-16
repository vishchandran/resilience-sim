import { execFileSync } from 'node:child_process';
import { loadScenario } from './validation/deployment.mjs';

function execute(command, args) {
    execFileSync(command, args, {
        stdio: 'inherit',
        timeout: 600000
    });
}

try {
    const scenario = loadScenario();

    console.log('Running mandatory deployment preflight');

    execute(process.execPath, [
        'scripts/engineering/validation/preflight.mjs'
    ]);

    console.log('Preflight passed. Deployment authorized.');

    for (const [environment, definition] of
        Object.entries(scenario.environments)) {

        const args = [
            'compose',
            '--env-file',
            `config/environments/${environment}.env`
        ];

        for (const file of definition.composeFiles) {
            args.push('-f', file);
        }

        args.push('up', '-d');

        for (const [service, replicas] of
            Object.entries(definition.scaleOverrides || {})) {
            args.push('--scale', `${service}=${replicas}`);
        }

        if (definition.services !== 'all') {
            args.push(...definition.services);
        }

        console.log(`Deploying ${environment.toUpperCase()}`);

        execute('docker', args);

        console.log(`PASS: ${environment} deployment`);
    }

    console.log('PASS: Foundation deployment completed');

} catch (error) {
    console.error(`DEPLOYMENT HALTED: ${error.message}`);
    process.exitCode = 1;
}
