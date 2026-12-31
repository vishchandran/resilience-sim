#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const repo = path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    "../../.."
);

const inputs = path.join(
    repo, "infra/build/self-managed/grafana"
);

const [mode, workspaceArg, selection = "all"] =
    process.argv.slice(2);

function requireCondition(condition, message) {
    if (!condition) throw new Error(message);
}

function run(command, args, options = {}) {
    const result = spawnSync(command, args, {
        stdio: "inherit",
        ...options
    });

    requireCondition(
        !result.error && result.status === 0,
        `Command failed: ${command}`
    );
}

function gitCapture(directory, args) {
    const result = spawnSync(
        "/usr/bin/arch",
        ["-arm64", "/usr/bin/git", "-C", directory, ...args],
        { encoding: "utf8" }
    );

    requireCondition(
        result.status === 0,
        `Git verification failed: ${directory}`
    );

    return result.stdout.trim();
}

function git(directory, args) {
    run("/usr/bin/arch", [
        "-arm64", "/usr/bin/git", "-C", directory, ...args
    ]);
}

function verifyBinary(file, expected, bytes) {
    const stat = fs.statSync(file);

    if (bytes !== undefined) {
        requireCondition(
            stat.size === bytes,
            `Binary size mismatch: ${file}`
        );
    }

    const result = spawnSync(
        "shasum", ["-a", "256", file],
        { encoding: "utf8" }
    );

    requireCondition(
        result.status === 0 &&
        result.stdout.split(/\s+/)[0] === expected,
        `Binary checksum mismatch: ${file}`
    );

    console.log(`Binary verified: ${path.basename(file)}`);
}

function verifyInputs() {
    for (const manifest of [
        "SHA256SUMS",
        "BUILD-INPUTS.sha256"
    ]) {
        run("shasum", ["-a", "256", "-c", manifest], {
            cwd: inputs
        });
    }

    const lock = JSON.parse(fs.readFileSync(
        path.join(inputs, "build-lock.json"), "utf8"
    ));

    requireCondition(
        lock.component === "grafana" &&
        lock.platform === "linux/arm64",
        "Unexpected component or platform"
    );

    requireCondition(
        lock.pluginBuilds.length === 14 &&
        new Set(lock.pluginBuilds.map(p => p.plugin)).size === 14,
        "Invalid plugin inventory"
    );

    requireCondition(
        lock.osBuild.packages.length === 6,
        "Invalid APK inventory"
    );

    requireCondition(
        /^.+@sha256:[a-f0-9]{64}$/.test(lock.builderImage),
        "Builder is not digest pinned"
    );

    for (const plugin of lock.pluginBuilds) {
        requireCondition(
            /^[a-f0-9]{40}$/.test(plugin.revision),
            `Invalid revision: ${plugin.plugin}`
        );

        requireCondition(
            /^[a-f0-9]{64}$/.test(plugin.expectedSHA256),
            `Invalid binary digest: ${plugin.plugin}`
        );

        requireCondition(
            /^[a-z0-9-]+$/.test(plugin.plugin),
            "Invalid plugin identifier"
        );

        requireCondition(
            Array.isArray(plugin.candidateBuildFlags) &&
            plugin.candidateBuildFlags.includes("-mod=readonly") &&
            plugin.candidateBuildFlags.includes("-trimpath") &&
            plugin.candidateBuildFlags.includes("-buildvcs=false"),
            `Incomplete compiler contract: ${plugin.plugin}`
        );

        const patch = path.resolve(inputs, plugin.patch);

        requireCondition(
            patch.startsWith(inputs + path.sep) &&
            fs.existsSync(patch),
            `Missing or invalid patch: ${plugin.plugin}`
        );

        requireCondition(
            (fs.statSync(patch).size > 0) === plugin.patchRequired,
            `Patch state mismatch: ${plugin.plugin}`
        );
    }

    console.log("Build inputs: PASS");
    return lock;
}

function compile(lock, workspace) {
    const modules = path.join(workspace, "go-modules");
    const cache = path.join(workspace, "go-cache");
    const output = path.join(workspace, "reusable-build-output");
    const sources = path.join(workspace, "reusable-build-sources");

    requireCondition(
        fs.existsSync(modules),
        "Prepared Go module cache required"
    );

    fs.mkdirSync(cache, { recursive: true });
    fs.mkdirSync(output, { recursive: true });
    fs.mkdirSync(sources, { recursive: true });

    const builds = lock.pluginBuilds.filter(
        plugin => selection === "all" ||
            selection === plugin.plugin
    );

    requireCondition(
        builds.length > 0 || selection === "core",
        "Unknown build selection"
    );

    function build(source, filename, flags, mainPackage, fips) {
        requireCondition(
            !fs.existsSync(path.join(output, filename)),
            `Output already exists: ${filename}`
        );

        run("docker", [
            "run", "--rm",
            "--platform", "linux/arm64",
            "--pull", "never",
            "--network", "none",
            "--memory", "2g",
            "--memory-swap", "2g",
            "--cpus", "1",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--mount", `type=bind,source=${source},target=/src,readonly`,
            "--mount", `type=bind,source=${modules},target=/go/pkg/mod,readonly`,
            "--mount", `type=bind,source=${cache},target=/cache`,
            "--mount", `type=bind,source=${output},target=/output`,
            "-w", "/src",
            "-e", "GOOS=linux",
            "-e", "GOARCH=arm64",
            "-e", "CGO_ENABLED=0",
            "-e", "GOPROXY=off",
            "-e", "GOSUMDB=off",
            "-e", "GOTOOLCHAIN=local",
            "-e", "GOMODCACHE=/go/pkg/mod",
            "-e", "GOCACHE=/cache",
            "-e", "GOMAXPROCS=1",
            "-e", "GOMEMLIMIT=1500MiB",
            "-e", `GOFIPS140=${fips}`,
            lock.builderImage,
            "go", "build",
            ...flags,
            "-o", `/output/${filename}`,
            mainPackage
        ]);
    }

    function prepare(name, origin, revision, patch, required) {
        const destination = path.join(sources, name);

        requireCondition(
            !fs.existsSync(destination),
            `Build source already exists: ${destination}`
        );

        requireCondition(
            gitCapture(origin, ["rev-parse", "HEAD"]) === revision,
            `Source revision mismatch: ${name}`
        );

        run("/usr/bin/arch", [
            "-arm64", "/usr/bin/git",
            "clone", "--local", "--no-hardlinks",
            "--no-checkout", origin, destination
        ]);

        git(destination, ["checkout", "--detach", revision]);

        if (required) {
            git(destination, ["apply", "--check", patch]);
            git(destination, ["apply", patch]);
        }

        return destination;
    }

    for (const plugin of builds) {
        console.log(`Compiling ${plugin.plugin}`);

        const origin = plugin.plugin === "grafana-tempo-datasource"
            ? path.join(workspace, "tempo-migration-candidate")
            : path.join(workspace, "plugin-sources", plugin.plugin);

        const source = prepare(
            plugin.plugin,
            origin,
            plugin.revision,
            path.join(inputs, plugin.patch),
            plugin.patchRequired
        );

        build(
            source,
            plugin.plugin,
            plugin.candidateBuildFlags,
            plugin.mainPackage,
            plugin.GOFIPS140
        );

        verifyBinary(
            path.join(output, plugin.plugin),
            plugin.expectedSHA256,
            plugin.expectedBytes
        );
    }

    if (selection === "core" || selection === "all") {
        const core = lock.coreBuild;

        const source = prepare(
            "grafana-core",
            path.join(workspace, "grafana-trust-candidate"),
            core.sourceCommit,
            path.join(inputs, "patches/grafana-restricted-trust.patch"),
            true
        );

        build(
            source,
            "grafana-core",
            [...core.flags, `-ldflags=${core.ldflags}`],
            core.package,
            core.environment.GOFIPS140
        );

        verifyBinary(
            path.join(output, "grafana-core"),
            lock.coreBinarySHA256
        );
    }

    console.log("Selected compilation and binary verification: PASS");
}

try {
    requireCondition(
        ["verify", "compile"].includes(mode),
        "Usage: build-self-managed-grafana.mjs verify|compile [workspace] [all|core|plugin]"
    );

    const lock = verifyInputs();

    if (mode === "compile") {
        requireCondition(workspaceArg, "Workspace required");
        compile(lock, path.resolve(workspaceArg));
    }

    console.log("No image publication or deployment performed.");
} catch (error) {
    console.error(error.message);
    process.exitCode = 1;
}
