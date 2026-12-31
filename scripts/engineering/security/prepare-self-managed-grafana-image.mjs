#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const repo = path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    "../../.."
);

const inputs = path.join(
    repo, "infra/build/self-managed/grafana"
);

const [mode, workspaceArg] = process.argv.slice(2);

function check(condition, message) {
    if (!condition) throw new Error(message);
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

function hash(file) {
    const result = spawnSync(
        "shasum", ["-a", "256", file],
        { encoding: "utf8" }
    );

    check(result.status === 0, `Cannot hash ${file}`);

    return result.stdout.split(/\s+/)[0];
}

function verify(file, expected, bytes) {
    check(fs.statSync(file).isFile(), `Invalid file: ${file}`);

    if (bytes !== undefined) {
        check(
            fs.statSync(file).size === bytes,
            `Size mismatch: ${file}`
        );
    }

    check(hash(file) === expected, `Checksum mismatch: ${file}`);
}

try {
    check(
        ["verify", "prepare"].includes(mode),
        "Usage: prepare-self-managed-grafana-image.mjs verify|prepare [workspace]"
    );

    run(process.execPath, [
        path.join(
            repo,
            "scripts/engineering/security/build-self-managed-grafana.mjs"
        ),
        "verify"
    ]);

    const lock = JSON.parse(fs.readFileSync(
        path.join(inputs, "build-lock.json"), "utf8"
    ));

    const replacements = [];

    for (const plugin of lock.pluginBuilds) {
        const destination = plugin.imageBinaryPath;

        check(
            destination.startsWith(
                "/usr/share/grafana/data/plugins-bundled/"
            ) &&
            path.posix.normalize(destination) === destination,
            `Invalid plugin destination: ${destination}`
        );

        const directory = path.posix.dirname(destination);
        const id = path.posix.basename(directory);
        const manifest = path.join(
            inputs, "signatures", `${id}.manifest`
        );

        check(
            fs.statSync(manifest).size > 0,
            `Missing signed manifest: ${id}`
        );

        replacements.push({
            kind: "plugin-binary",
            source: plugin.plugin,
            destination,
            sha256: plugin.expectedSHA256,
            bytes: plugin.expectedBytes
        });

        replacements.push({
            kind: "signed-manifest",
            source: `signatures/${id}.manifest`,
            destination: `${directory}/MANIFEST.txt`,
            sha256: hash(manifest)
        });
    }

    replacements.push({
        kind: "core-binary",
        source: "grafana-core",
        destination: "/usr/share/grafana/bin/grafana",
        sha256: lock.coreBinarySHA256
    });

    check(replacements.length === 29, "Expected 29 replacements");

    check(
        new Set(replacements.map(r => r.destination)).size === 29,
        "Duplicate replacement destinations"
    );

    console.log("Replacement inventory: 29/29");
    console.log("Plugin manifests: 14/14");
    console.log("Destination uniqueness: PASS");

    if (mode === "prepare") {
        check(workspaceArg, "Workspace required");

        const workspace = path.resolve(workspaceArg);
        const binaries = path.join(
            workspace, "reusable-build-output"
        );

        const apks = path.join(
            workspace, "os-build-context/apks"
        );

        const output = path.join(
            workspace, "reusable-image-assembly"
        );

        check(!fs.existsSync(output), "Assembly workspace already exists");

        for (const replacement of replacements) {
            const source = path.join(
                replacement.kind === "signed-manifest"
                    ? inputs : binaries,
                replacement.source
            );

            verify(
                source,
                replacement.sha256,
                replacement.bytes
            );
        }

        console.log("Replacement checksums: 29/29 PASS");

        for (const apk of lock.osBuild.packages) {
            check(
                path.basename(apk.filename) === apk.filename,
                "Invalid APK filename"
            );

            verify(
                path.join(apks, apk.filename),
                apk.sha256
            );
        }

        console.log("APK checksums: 6/6 PASS");

        fs.mkdirSync(output);
        fs.mkdirSync(path.join(output, "apks"));

        fs.copyFileSync(
            path.join(inputs, "Dockerfile.os"),
            path.join(output, "Dockerfile")
        );

        for (const apk of lock.osBuild.packages) {
            fs.copyFileSync(
                path.join(apks, apk.filename),
                path.join(output, "apks", apk.filename)
            );
        }

        const imageTag =
            "resilience-sim/grafana:sec004-reusable-os-local";

        const existing = spawnSync(
            "docker", ["image", "inspect", imageTag],
            { stdio: "ignore" }
        );

        check(existing.status !== 0, "OS candidate tag already exists");

        run("docker", [
            "image", "inspect", lock.upstreamImage
        ], { stdio: "ignore" });

        run("docker", [
            "buildx", "build",
            "--platform", "linux/arm64",
            "--network", "none",
            "--pull=false",
            "--load",
            "--tag", imageTag,
            output
        ]);

        fs.writeFileSync(
            path.join(output, "replacement-inventory.json"),
            JSON.stringify(replacements, null, 2) + "\n"
        );

        console.log("Patched OS candidate: PREPARED");
    }

    console.log("Assembly preparation: PASS");
    console.log("Final filesystem assembly: NOT PERFORMED");
    console.log("Publication / deployment: NONE");

} catch (error) {
    console.error(error.message);
    process.exitCode = 1;
}
