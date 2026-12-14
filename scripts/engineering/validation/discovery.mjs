import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

function docker(args) {
    return execFileSync('docker', args, {
        encoding: 'utf8',
        maxBuffer: 16 * 1024 * 1024
    }).trim();
}

export function discoverInfrastructure(prefix = 'resilience-sim-') {
    const ids = docker([
        'ps', '-aq',
        '--filter', 'label=com.docker.compose.project'
    ]).split('\n').filter(Boolean);

    if (ids.length === 0) {
        throw new Error('No Compose containers discovered');
    }

    const containers = JSON.parse(
        docker(['inspect', ...ids])
    );

    const inventory = containers
        .filter(container =>
            container.Config.Labels[
                'com.docker.compose.project'
            ]?.startsWith(prefix)
        )
        .map(container => {
            const labels = container.Config.Labels;
            const project = labels[
                'com.docker.compose.project'
            ];

            return {
                id: container.Id,
                name: container.Name.replace(/^\//, ''),
                project,
                environment: project.slice(prefix.length),
                service: labels[
                    'com.docker.compose.service'
                ],
                instance: labels[
                    'com.docker.compose.container-number'
                ],
                running: container.State.Running,
                image: container.Config.Image,
                networks: Object.entries(
                    container.NetworkSettings.Networks || {}
                ).map(([name, network]) => ({
                    name,
                    ip: network.IPAddress
                }))
            };
        });

    if (inventory.length === 0) {
        throw new Error(
            `No infrastructure found for prefix: ${prefix}`
        );
    }

    return inventory.sort((a, b) =>
        a.name.localeCompare(b.name)
    );
}

if (
    process.argv[1] &&
    import.meta.url === pathToFileURL(process.argv[1]).href
) {
    const inventory = discoverInfrastructure(
        process.argv[2] || 'resilience-sim-'
    );

    console.log('=== DYNAMIC INFRASTRUCTURE DISCOVERY ===');
    console.log(new Date().toISOString());

    console.table(inventory.map(container => ({
        environment: container.environment,
        service: container.service,
        instance: container.instance,
        status: container.running ? 'Running' : 'Stopped',
        networks: container.networks.length
    })));

    const environments = {};

    for (const container of inventory) {
        environments[container.environment] =
            (environments[container.environment] || 0) + 1;
    }

    console.log('\n=== ENVIRONMENT SUMMARY ===');
    console.table(environments);

    console.log(`Containers discovered: ${inventory.length}`);
    console.log(
        `Running: ${inventory.filter(c => c.running).length}`
    );
    console.log(
        `Stopped: ${inventory.filter(c => !c.running).length}`
    );
}
