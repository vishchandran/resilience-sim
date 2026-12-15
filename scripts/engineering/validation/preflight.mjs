import { execFileSync } from 'node:child_process';
import { isIPv4, createServer } from 'node:net';
import { loadScenario } from './deployment.mjs';

function execute(command, args) {
    return execFileSync(command, args, {
        encoding: 'utf8',
        timeout: 30000,
        maxBuffer: 16 * 1024 * 1024
    }).trim();
}

function range(cidr) {
    const [address, prefix] = cidr.split('/');
    const bits = Number(prefix);

    if (
        !isIPv4(address) ||
        prefix === undefined ||
        !Number.isInteger(bits) ||
        bits < 0 || bits > 32
    ) {
        throw new Error(`Invalid IPv4 subnet: ${cidr}`);
    }

    const value = address.split('.').reduce(
        (total, octet) => total * 256 + Number(octet), 0
    );

    const size = 2 ** (32 - bits);
    const start = Math.floor(value / size) * size;

    return { start, end: start + size - 1 };
}

function overlaps(a, b) {
    const x = range(a);
    const y = range(b);

    return x.start <= y.end && y.start <= x.end;
}

const context = execute('docker', ['context', 'show']);

if (context !== 'desktop-linux') {
    throw new Error(`Unexpected Docker context: ${context}`);
}

execute('node', [
    'scripts/engineering/validation/ipam.mjs'
]);

const scenario = loadScenario();
const planned = [];
const publishedPorts = [];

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

    const config = JSON.parse(execute('docker', [
        ...args, 'config', '--format', 'json'
    ]));

    const project = `resilience-sim-${environment}`;

    if (config.name !== project) {
        throw new Error(`Unexpected project: ${config.name}`);
    }

    const selected = definition.services === 'all'
        ? Object.keys(config.services)
        : [...definition.services];

    const activeServices = new Set();

    function includeService(name) {
        if (activeServices.has(name)) return;

        const service = config.services[name];

        if (!service) {
            throw new Error(`Unknown service: ${project}/${name}`);
        }

        activeServices.add(name);

        for (const dependency of
            Object.keys(service.depends_on || {})) {
            includeService(dependency);
        }
    }

    selected.forEach(includeService);

    for (const name of activeServices) {
        for (const port of config.services[name].ports || []) {
            publishedPorts.push({
                project,
                service: name,
                host: port.host_ip,
                port: Number(port.published),
                protocol: port.protocol
            });
        }
    }


    const activeNetworks = new Set();

    for (const name of activeServices) {
        for (const network of
            Object.keys(config.services[name].networks || {})) {
            activeNetworks.add(network);
        }
    }

    console.log(
        `SCOPE: ${project}: ${activeServices.size} services, ` +
        `${activeNetworks.size} networks`
    );

    for (const [name, network] of
        Object.entries(config.networks || {})) {

        if (!activeNetworks.has(name)) continue;

        for (const allocation of network.ipam?.config || []) {
            planned.push({
                project,
                name,
                dockerName: network.name,
                subnet: allocation.subnet,
                driver: network.driver,
                internal: Boolean(network.internal)
            });
        }
    }
}

const ids = execute('docker', ['network', 'ls', '-q'])
    .split(/\s+/).filter(Boolean);

const existing = ids.length
    ? JSON.parse(execute('docker', ['network', 'inspect', ...ids]))
    : [];

for (const target of planned) {
    for (const network of existing) {

        const owned =
            network.Name === target.dockerName &&
            network.Labels?.['com.docker.compose.project'] ===
                target.project &&
            network.Labels?.['com.docker.compose.network'] ===
                target.name;

        const allocations = network.IPAM?.Config || [];

        if (network.Name === target.dockerName) {
            if (
                !owned ||
                allocations.length !== 1 ||
                allocations[0].Subnet !== target.subnet ||
                network.Driver !== target.driver ||
                network.Internal !== target.internal
            ) {
                throw new Error(
                    `Existing network mismatch: ${network.Name}`
                );
            }
        }

        for (const allocation of allocations) {
            const subnet = allocation.Subnet;

            if (!subnet || subnet.includes(':')) continue;

            if (overlaps(target.subnet, subnet) && !owned) {
                throw new Error(
                    `Subnet conflict: ${target.dockerName} ` +
                    `${target.subnet} overlaps ` +
                    `${network.Name} ${subnet}`
                );
            }
        }
    }

    console.log(`PASS: ${target.dockerName} — ${target.subnet}`);
}

console.log(
    `PASS: ${planned.length} planned network allocations`
);
console.log('PASS: Docker network conflict assessment');

const routes = execute('netstat', ['-rn', '-f', 'inet'])
    .split('\n');

let checkedRoutes = 0;

for (const line of routes) {
    const destination = line.trim().split(/\s+/)[0];

    if (!destination || destination === 'default') continue;
    if (!/^\d/.test(destination)) continue;

    const [address, prefix] = destination.split('/');
    const octets = address.split('.');

    const bits = prefix === undefined
        ? octets.length * 8
        : Number(prefix);

    while (octets.length < 4) octets.push('0');

    const cidr = `${octets.join('.')}/${bits}`;

    range(cidr);
    checkedRoutes++;

    for (const target of planned) {
        if (overlaps(target.subnet, cidr)) {
            throw new Error(
                `Host route conflict: ${target.dockerName} ` +
                `${target.subnet} overlaps ${cidr}`
            );
        }
    }
}

if (checkedRoutes === 0) {
    throw new Error('No IPv4 host routes could be validated');
}

console.log(`PASS: ${checkedRoutes} IPv4 host routes assessed`);
console.log('PASS: Host route conflict assessment');

const bindings = new Set();

for (const binding of publishedPorts) {
    const { project, service, host, port, protocol } = binding;

    if (
        host !== '127.0.0.1' ||
        protocol !== 'tcp' ||
        !Number.isInteger(port) ||
        port < 1 || port > 65535
    ) {
        throw new Error(
            `Unsupported port configuration: ${project}/${service}`
        );
    }

    const key = `${host}:${port}/${protocol}`;

    if (bindings.has(key)) {
        throw new Error(`Duplicate planned port binding: ${key}`);
    }

    bindings.add(key);

    await new Promise((resolve, reject) => {
        const server = createServer();

        server.once('error', error => reject(new Error(
            `Host port unavailable: ${key} — ${error.code}`
        )));

        server.listen({ host, port, exclusive: true }, () => {
            server.close(error => error ? reject(error) : resolve());
        });
    });

    console.log(`PASS: ${project}/${service} — ${key}`);
}

console.log(`PASS: ${bindings.size} host-port bindings assessed`);
console.log('PASS: Deployment preflight completed');
