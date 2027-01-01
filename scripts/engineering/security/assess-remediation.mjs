import fs from 'node:fs';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';

const directory = 'security-reports';
const discovery = JSON.parse(
  fs.readFileSync(`${directory}/patch-discovery.json`)
);

assert.equal(discovery.schema_version, 1);
assert.equal(discovery.platform, 'linux/arm64');
assert.ok(discovery.results.length > 0);
assert.ok(discovery.results.every(
  item => item.status === 'CHECKED'
));

function execute(command, args) {
  const result = spawnSync(command, args, {
    encoding: 'utf8',
    timeout: 600000,
    maxBuffer: 20 * 1024 * 1024
  });

  if (result.error || result.status !== 0) {
    throw new Error(
      result.error?.message ||
      result.stderr?.trim() ||
      `${command} failed: ${result.status}`
    );
  }

  return result.stdout.trim();
}

function scan(image, name) {
  const report = `${directory}/${name}.json`;

  fs.rmSync(report, { force: true });

  const result = spawnSync('bash', [
    'scripts/engineering/security/release-gate.sh',
    image,
    report
  ], {
    encoding: 'utf8',
    timeout: 600000,
    maxBuffer: 20 * 1024 * 1024
  });

  if (result.error || result.signal) {
    throw new Error(`Scan execution failed: ${name}`);
  }

  fs.writeFileSync(
    `${directory}/${name}.txt`,
    (result.stdout || '') + (result.stderr || '')
  );

  const data = JSON.parse(
    fs.readFileSync(report, 'utf8')
  );

  assert.equal(data.SchemaVersion, 2);
  assert.equal(data.ArtifactType, 'container_image');
  assert.ok(Array.isArray(data.Results));
  assert.ok(data.Results.length > 0);

  const evaluation = spawnSync('node', [
    'scripts/engineering/security/evaluate-scan.mjs',
    'engineering',
    report
  ], { encoding: 'utf8' });

  assert.equal(evaluation.status, 0);

  const findings = data.Results.flatMap(
    target => (target.Vulnerabilities || []).map(
      item => ({
        target: target.Target,
        id: item.VulnerabilityID,
        package: item.PkgName,
        severity: item.Severity,
        installed: item.InstalledVersion,
        fixed: item.FixedVersion || null
      })
    )
  );

  const expectedExit = findings.length > 0 ? 1 : 0;
  assert.equal(result.status, expectedExit);

  return {
    findings,
    publicationGate:
      result.status === 0 ? 'PASS' : 'BLOCKED'
  };
}

function key(finding) {
  return `${finding.id}|${finding.package}`;
}

const assessments = [];

const officialOnly = process.argv[2] === "--official-only";
let affectedBases = null;

if (officialOnly) {
  assert.equal(process.argv.length, 4);

  const report = JSON.parse(fs.readFileSync(
    process.argv[3], "utf8"
  ));

  assert.equal(report.schema_version, 1);
  assert.equal(report.coverageComplete, true);

  affectedBases = new Set(
    report.plan.packageCandidates.map(item => item.baseId)
  );
}

for (const item of discovery.results) {
  if (officialOnly && !affectedBases.has(item.id)) {
    console.log(`Skipping unaffected base: ${item.id}`);
    continue;
  }
  console.log(`Assessing ${item.id}`);

  try {
    const tag = `resilience-remediation/${item.id}:assessment`;

    assert.match(
      item.upstreamDigest,
      /^sha256:[a-f0-9]{64}$/
    );

    const upstream =
      item.reference.split('@')[0] +
      '@' + item.upstreamDigest;

    const baseline = scan(
      item.reference,
      `${item.id}-baseline`
    );

    if (!item.imageUpdateAvailable &&
        item.packageUpdates.length === 0) {
      assessments.push({
        id: item.id,
        status: 'NO_UPDATE_DETECTED',
        baselineFindings: baseline.findings.length,
        publicationGate: baseline.publicationGate
      });

      console.log(
        `${item.id}: no update detected; baseline rescanned`
      );

      continue;
    }

    execute('docker', [
      'pull', '--platform', 'linux/arm64', upstream
    ]);

    const platform = execute('docker', [
      'image', 'inspect',
      '--format', '{{.Os}}/{{.Architecture}}',
      upstream
    ]);

    assert.equal(platform, 'linux/arm64');

    // Assess the official image before modifying packages.
    const officialIdentity = execute("docker", [
      "image", "inspect", "--format", "{{.Id}}", upstream
    ]);

    assert.match(officialIdentity, /^sha256:[a-f0-9]{64}$/);

    const official = scan(
      upstream,
      `${item.id}-official`
    );

    const officialAssessment = {
      reference: upstream,
      imageIdentity: officialIdentity,
      platform,
      findings: official.findings,
      findingCount: official.findings.length,
      publicationGate: official.publicationGate,
      packageModificationPerformed: false,
      runtimeQualificationRequired: true,
      materialInputsVerified: false,
      prAuthorized: false,
      publicationAuthorized: false
    };

    console.log(JSON.stringify({
      id: item.id,
      officialImageFindings: officialAssessment.findingCount,
      officialImageGate: officialAssessment.publicationGate
    }, null, 2));

    if (officialOnly) {
      assessments.push({
        id: item.id,
        status: "OFFICIAL_IMAGE_ASSESSED",
        upstream,
        officialAssessment,
        packageModificationPerformed: false,
        runtimeQualificationRequired: true,
        rebuildAuthorized: false,
        prAuthorized: false,
        publicationAuthorized: false
      });

      continue;
    }

    const dockerfile =
      `${directory}/${item.id}.assessment.Dockerfile`;

    const originalUser = execute('docker', [
      'image', 'inspect',
      '--format', '{{.Config.User}}',
      upstream
    ]) || '0:0';

    assert.match(originalUser, /^[a-zA-Z0-9_:-]+$/);

    fs.writeFileSync(
      dockerfile,
      `FROM ${upstream}\n` +
      'USER 0:0\n' +
      'RUN apk upgrade --no-cache\n' +
      `USER ${originalUser}\n`
    );

    execute('docker', [
      'build', '--platform', 'linux/arm64',
      '--no-cache',
      '-f', dockerfile,
      '-t', tag,
      directory
    ]);

    const candidate = scan(
      tag,
      `${item.id}-candidate`
    );

    const before = new Set(
      baseline.findings.map(key)
    );

    const after = new Set(
      candidate.findings.map(key)
    );

    const resolved = baseline.findings.filter(
      finding => !after.has(key(finding))
    );

    const remaining = candidate.findings.filter(
      finding => before.has(key(finding))
    );

    const introduced = candidate.findings.filter(
      finding => !before.has(key(finding))
    );

    const assessment = {
      id: item.id,
      status: 'ASSESSED',
      upstream,
      affectedIssues: item.affectedIssues,
      officialAssessment,
      candidateAssessmentType: "MUTABLE_PACKAGE_UPGRADE",
      baselineFindings: baseline.findings.length,
      candidateFindings: candidate.findings.length,
      resolved,
      remaining,
      introduced,
      publicationGate: candidate.publicationGate
    };

    assessments.push(assessment);

    console.log(JSON.stringify({
      id: item.id,
      baseline: assessment.baselineFindings,
      candidate: assessment.candidateFindings,
      resolved: resolved.length,
      remaining: remaining.length,
      introduced: introduced.length,
      publicationGate: assessment.publicationGate
    }, null, 2));

  } catch (error) {
    assessments.push({
      id: item.id,
      status: 'ASSESSMENT_FAILED',
      error: error.message
    });

    console.error(`FAILED: ${item.id}: ${error.message}`);
  }
}

fs.writeFileSync(
  `${directory}/${officialOnly
    ? "official-image-assessment.json"
    : "remediation-assessment.json"}`,
  JSON.stringify({
    schema_version: 1,
    assessed_at: new Date().toISOString(),
    assessmentMode: officialOnly ? "OFFICIAL_ONLY" : "LEGACY",
    assessments
  }, null, 2) + '\n'
);

const failures = assessments.filter(
  item => item.status === 'ASSESSMENT_FAILED'
);

console.log(`Assessment failures: ${failures.length}`);

if (failures.length > 0) {
  process.exitCode = 1;
}
