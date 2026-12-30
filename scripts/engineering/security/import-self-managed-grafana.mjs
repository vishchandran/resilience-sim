#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { isDeepStrictEqual } from "node:util";
import { fileURLToPath } from "node:url";

const repo = path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    "../../.."
);

const inputs = path.join(
    repo, "infra/build/self-managed/grafana"
);

const [mode, archive] = process.argv.slice(2);

const referenceTag =
    "resilience-sim/grafana:13.4.1-sec004.1-clean-local";

const candidateTag =
    "resilience-sim/grafana:sec004-assembly-replay-local";

const expectedLayer =
    "sha256:36047a9454e4afc39cd195724d5c11ff1a5bfab2c4edba89846f53dbeee66c32";

function check(condition, message) {
    if (!condition) throw new Error(message);
}

function capture(command, args) {
    const result = spawnSync(command, args, {
        encoding: "utf8",
        maxBuffer: 8 * 1024 * 1024
    });

    check(
        !result.error && result.status === 0,
        `Command failed: ${command} ${args[0]}`
    );

    return result.stdout.trim();
}

function inspect(tag) {
    return JSON.parse(
        capture("docker", ["image", "inspect", tag])
    )[0];
}

function run(command, args, options = {}) {
    const result = spawnSync(command, args, {
        stdio: "inherit",
        ...options
    });

    check(
        !result.error && result.status === 0,
        `Command failed: ${command}`
    );
}

try {
    check(
        ["verify", "import"].includes(mode),
        "Usage: import-self-managed-grafana.mjs verify|import [rootfs.tar]"
    );

    run("shasum", ["-a", "256", "-c", "BUILD-INPUTS.sha256"], {
        cwd: inputs
    });

    run("shasum", ["-a", "256", "-c", "SHA256SUMS"], {
        cwd: inputs
    });

    const lock = JSON.parse(fs.readFileSync(
        path.join(inputs, "build-lock.json"), "utf8"
    ));

    const reference = inspect(referenceTag);

    check(
        reference.Id === lock.qualifiedLocalImage.id,
        "Reference image identity mismatch"
    );

    check(
        isDeepStrictEqual(reference.RootFS.Layers, [expectedLayer]),
        "Reference layer identity mismatch"
    );

    check(
        reference.Architecture === "arm64" &&
        reference.Os === "linux",
        "Reference platform mismatch"
    );

    console.log("Reference image identity: PASS");
    console.log("Reference layer identity: PASS");

    const config = reference.Config;

    const supported = new Set([
        "User", "Entrypoint", "Cmd", "Env",
        "WorkingDir", "ExposedPorts", "Volumes",
        "Healthcheck", "StopSignal", "Labels",
        "OnBuild", "Shell"
    ]);

    const changes = [];

    if (config.User)
        changes.push(`USER ${config.User}`);

    if (config.WorkingDir)
        changes.push(`WORKDIR ${config.WorkingDir}`);

    if (config.Entrypoint)
        changes.push(`ENTRYPOINT ${JSON.stringify(config.Entrypoint)}`);

    if (config.Cmd)
        changes.push(`CMD ${JSON.stringify(config.Cmd)}`);

    for (const env of config.Env || []) {
        const separator = env.indexOf("=");
        check(separator > 0, "Invalid environment declaration");

        const key = env.slice(0, separator);
        const value = env.slice(separator + 1);

        check(/^[A-Za-z_][A-Za-z0-9_]*$/.test(key),
            "Invalid environment name");

        changes.push(`ENV ${key}=${JSON.stringify(value)}`);
    }

    for (const port of Object.keys(config.ExposedPorts || {}))
        changes.push(`EXPOSE ${port}`);

    for (const [key, value] of Object.entries(config.Labels || {})) {
        check(/^[A-Za-z0-9_.-]+$/.test(key),
            "Unsupported label name");

        changes.push(`LABEL ${key}=${JSON.stringify(value)}`);
    }

    if (config.Volumes)
        changes.push(`VOLUME ${JSON.stringify(Object.keys(config.Volumes))}`);

    if (config.StopSignal)
        changes.push(`STOPSIGNAL ${config.StopSignal}`);

    check(!config.Healthcheck, "Healthcheck requires explicit import support");
    check(!config.Shell, "Shell requires explicit import support");
    check(!config.OnBuild?.length, "OnBuild requires explicit import support");

    const runtimeFields = [
        "User", "Entrypoint", "Cmd", "Env", "WorkingDir",
        "ExposedPorts", "Volumes", "Healthcheck",
        "StopSignal", "Labels", "OnBuild", "Shell",
        "StopTimeout", "ArgsEscaped", "NetworkDisabled",
        "AttachStdin", "AttachStdout", "AttachStderr",
        "OpenStdin", "StdinOnce", "Tty"
    ];

    console.log("Runtime configuration contract: 21 attributes");

    if (mode === "import") {
        check(archive && fs.statSync(archive).isFile(),
            "Verified rootfs archive required");

        const digest = capture(
            "shasum", ["-a", "256", archive]
        ).split(/\s+/)[0];

        check(
            `sha256:${digest}` === expectedLayer,
            "Rootfs archive digest mismatch"
        );

        console.log("Rootfs digest: EXACT MATCH");

        const existing = spawnSync(
            "docker", ["image", "inspect", candidateTag],
            { stdio: "ignore" }
        );

        check(existing.status !== 0,
            "Replay image tag already exists");

        const args = [
            "import",
            "--platform", "linux/arm64",
            "--message", "SEC-004 Grafana assembly replay"
        ];

        for (const change of changes)
            args.push("--change", change);

        args.push(archive, candidateTag);

        run("docker", args);

        const candidate = inspect(candidateTag);

        check(
            isDeepStrictEqual(candidate.RootFS.Layers, [expectedLayer]),
            "Imported layer mismatch"
        );

        check(
            candidate.Architecture === "arm64" &&
            candidate.Os === "linux",
            "Imported platform mismatch"
        );

        for (const field of runtimeFields) {
            check(
                isDeepStrictEqual(
                    reference.Config[field],
                    candidate.Config[field]
                ),
                `Runtime configuration mismatch: ${field}`
            );
        }

        check(
            inspect(referenceTag).Id === lock.qualifiedLocalImage.id,
            "Reference image changed"
        );

        console.log("Imported filesystem layer: EXACT MATCH");
        console.log("Runtime configuration: 21/21 PASS");
        console.log("Replay image ID:", candidate.Id);
        console.log("Qualified reference image: UNCHANGED");
    }

    console.log("Image import controls: PASS");
    console.log("Publication / deployment: NONE");

} catch (error) {
    console.error(error.message);
    process.exitCode = 1;
}
