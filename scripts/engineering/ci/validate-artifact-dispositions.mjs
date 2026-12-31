import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";

const MANIFEST_SHA256 =
    "133c47d9881c7224fb1476bf499a19c4a82689871e00d166852fdf6f1f3ccc18";

const [mode, repoArg, manifestFile, reportFile, statusArg] =
    process.argv.slice(2);

function requireCondition(condition, message) {
    if (!condition) throw new Error(message);
}

function sha256(content) {
    return crypto.createHash("sha256")
        .update(content).digest("hex");
}

function normalize(file) {
    const result = String(file).replace(/^\/repo\//, "");

    requireCondition(
        result &&
        !path.isAbsolute(result) &&
        !result.split("/").includes(".."),
        "Invalid repository path"
    );

    return result;
}

const repo = path.resolve(repoArg);

function git(args) {
    const macArm = process.platform === "darwin";

    return execFileSync(
        macArm ? "/usr/bin/arch" : "git",
        macArm
            ? ["-arm64", "/usr/bin/git", "-C", repo, ...args]
            : ["-C", repo, ...args],
        {
            maxBuffer: 64 * 1024 * 1024,
            stdio: ["ignore", "pipe", "pipe"]
        }
    );
}

function committedDigest(commit, file) {
    requireCondition(
        /^[0-9a-f]{40}$/.test(commit),
        "Invalid historical commit"
    );

    return sha256(git(["show", `${commit}:${file}`]));
}

function currentDigest(file) {
    const target = path.join(repo, file);

    requireCondition(
        fs.lstatSync(target).isFile(),
        "Approved artifact is not a regular file"
    );

    requireCondition(
        fs.realpathSync(target) === target,
        "Approved artifact resolves through a symbolic link"
    );

    return sha256(fs.readFileSync(target));
}

function main() {
    requireCondition(
        ["history", "directory", "whitespace"].includes(mode),
        "Unsupported validation mode"
    );

    const manifestBytes = fs.readFileSync(manifestFile);

    requireCondition(
        sha256(manifestBytes) === MANIFEST_SHA256,
        "Disposition manifest digest mismatch"
    );

    const manifest = JSON.parse(manifestBytes);

    requireCondition(
        manifest.schemaVersion === 1,
        "Unsupported disposition schema"
    );

    const artifacts = new Map(
        manifest.artifacts.map(a => [a.path, a])
    );

    requireCondition(
        artifacts.size === manifest.artifacts.length,
        "Duplicate artifact dispositions"
    );

    const status = Number(statusArg);
    const digestCache = new Map();

    function verifyArtifact(file, expected, commit = null) {
        const key = `${commit || "current"}:${file}`;

        if (!digestCache.has(key)) {
            digestCache.set(
                key,
                commit
                    ? committedDigest(commit, file)
                    : currentDigest(file)
            );
        }

        requireCondition(
            digestCache.get(key) === expected,
            `Approved artifact changed: ${file}`
        );
    }

    // An approved artifact must remain unchanged even if a
    // modified version no longer produces scanner findings.
    if (mode !== "history") {
        for (const artifact of artifacts.values()) {
            verifyArtifact(artifact.path, artifact.sha256);
        }
    }

    let accepted = 0;
    let rejected = 0;

    if (mode === "whitespace") {
        requireCondition(
            status === 0 || status === 2,
            "Whitespace command failed unexpectedly"
        );

        const report = fs.readFileSync(reportFile, "utf8");

        for (const line of report.split("\n")) {
            if (!line || line.startsWith("+")) continue;

            const match = line.match(/^(.+):(\d+): (.+)$/);

            if (!match) {
                rejected++;
                console.error("Unrecognized whitespace diagnostic");
                continue;
            }

            const [, rawFile, lineNumber, reason] = match;
            const file = normalize(rawFile);
            const artifact = artifacts.get(file);

            const permitted = artifact &&
                file.endsWith(".patch") &&
                artifact.whitespaceFindings.some(f =>
                    f.line === Number(lineNumber) &&
                    f.reason === reason
                );

            if (!permitted) {
                rejected++;
                console.error(
                    `Unapproved whitespace: ${file}:${lineNumber}`
                );
                continue;
            }

            verifyArtifact(file, artifact.sha256);
            accepted++;
        }

        requireCondition(
            (status === 0) === (accepted + rejected === 0),
            "Whitespace status/report mismatch"
        );
    } else {
        requireCondition(
            status === 0 || status === 42,
            "Secret scanner execution failed"
        );

        const findings = JSON.parse(
            fs.readFileSync(reportFile, "utf8")
        );

        requireCondition(
            Array.isArray(findings),
            "Invalid secret scanner report"
        );

        requireCondition(
            (status === 0) === (findings.length === 0),
            "Secret scanner status/report mismatch"
        );

        for (const finding of findings) {
            const file = normalize(finding.File);
            const line = Number(finding.StartLine);
            const rule = finding.RuleID;

            const singleLine =
                line === Number(finding.EndLine);

            let disposition;

            if (mode === "history" && singleLine) {
                disposition = manifest.historyFindings.find(f =>
                    f.commit === finding.Commit &&
                    f.path === file &&
                    f.rule === rule &&
                    f.line === line &&
                    f.fingerprint === finding.Fingerprint
                );

                if (disposition) {
                    verifyArtifact(
                        file,
                        disposition.artifactSha256,
                        disposition.commit
                    );
                }
            }

            if (mode === "directory" && singleLine) {
                const artifact = artifacts.get(file);

                disposition = artifact?.secretFindings.find(f =>
                    f.rule === rule &&
                    f.line === line &&
                    f.fingerprint === normalize(finding.Fingerprint)
                );

                if (disposition) {
                    verifyArtifact(file, artifact.sha256);
                }
            }

            if (disposition) {
                accepted++;
            } else {
                rejected++;
                console.error(
                    `Unapproved secret finding: ${file}:${line}`
                );
            }
        }
    }

    console.log(JSON.stringify({
        mode,
        accepted,
        rejected,
        result: rejected === 0 ? "PASS" : "FAIL"
    }));

    if (rejected !== 0) process.exitCode = 1;
}

try {
    main();
} catch (error) {
    console.error("Disposition validation failed:", error.message);
    process.exitCode = 1;
}
