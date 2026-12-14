export function validateDestinationReadiness(
    tests,
    dockerExec
) {
    const destinations = new Map();

    for (const test of tests) {
        destinations.set(
            `${test.targetId}:${test.port}`,
            test
        );
    }

    const results = [];

    for (const target of destinations.values()) {
        if (target.targetIPs.length === 0) {
            throw new Error(
                `No destination IP: ${target.target}`
            );
        }

        for (const ip of target.targetIPs) {
            const result = dockerExec([
                'exec',
                target.targetId,
                'nc', '-z', '-w', '2',
                ip,
                String(target.port)
            ]);

            const ready =
                !result.error && result.code === 0;

            console.log(
                `${ready ? 'PASS' : 'FAIL'}: ` +
                `${target.target} | ${ip}:${target.port}`
            );

            results.push({
                target: target.target,
                ip,
                port: target.port,
                ready
            });
        }
    }

    if (results.some(result => !result.ready)) {
        throw new Error(
            'Destination readiness failed. ' +
            'Connectivity validation cannot proceed.'
        );
    }

    return results;
}
