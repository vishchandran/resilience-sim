import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';

const REPO = 'vishchandran/resilience-sim';

const BRANCH =
  /^automation\/sec004-(registration|remediation)-[a-f0-9]{16,64}$/;

const SHA = /^[a-f0-9]{40}$/;

export function findConflicts(pullRequests, proposal) {
  assert.ok(Array.isArray(pullRequests));
  assert.ok(Array.isArray(proposal.files));

  return pullRequests
    .filter(pr => pr.headRefName !== proposal.branch)
    .map(pr => {
      assert.ok(Array.isArray(pr.files));

      return {
        number: pr.number,
        files: pr.files
          .map(file => file.path)
          .filter(file => proposal.files.includes(file))
      };
    })
    .filter(pr => pr.files.length > 0);
}

export function createPRAdapter({
  request,
  git,
  verifyContext,
  writesEnabled = false
}) {
  assert.equal(typeof request, 'function');
  assert.equal(typeof git, 'function');
  assert.equal(typeof verifyContext, 'function');

  function validateProposal(proposal) {
    assert.match(proposal.branch, BRANCH);
    assert.match(proposal.sourceCommit, SHA);
    assert.match(proposal.candidateTree, SHA);
    assert.equal(proposal.validation, 'PASS');
    assert.equal(proposal.humanApprovalRequired, true);

    for (const key of [
      'mergeAuthorized',
      'publicationAuthorized',
      'deploymentAuthorized',
      'issueClosureAuthorized'
    ]) {
      assert.equal(proposal[key], false);
    }
  }

  async function openPRs() {
    const pages = await request([
      'api', '--paginate', '--slurp',
      `repos/${REPO}/pulls?state=open&per_page=100`
    ]);

    assert.ok(Array.isArray(pages));
    assert.ok(pages.every(Array.isArray));

    return pages.flat();
  }

  async function checkConflicts(proposal) {
    const pulls = await openPRs();
    const inspected = [];

    for (const pr of pulls) {
      if (
        pr.head.ref === proposal.branch &&
        pr.head.repo?.full_name === REPO
      ) {
        continue;
      }

      const pages = await request([
        'api', '--paginate', '--slurp',
        `repos/${REPO}/pulls/${pr.number}/files?per_page=100`
      ]);

      assert.ok(Array.isArray(pages));
      assert.ok(pages.every(Array.isArray));

      const files = pages.flat();

      assert.equal(
        files.length,
        pr.changed_files ?? files.length
      );

      inspected.push({
        number: pr.number,
        headRefName: `pr-${pr.number}`,
        files: files.flatMap(file => [
          { path: file.filename },
          ...(file.previous_filename
            ? [{ path: file.previous_filename }]
            : [])
        ])
      });
    }

    const conflicts = findConflicts(
      inspected,
      proposal
    );

    assert.equal(
      conflicts.length,
      0,
      `Overlapping open PRs: ${
        JSON.stringify(conflicts)
      }`
    );
  }

  async function verifyCommit(commit, proposal) {
    assert.match(commit, SHA);

    const result = await request([
      'api',
      `repos/${REPO}/git/commits/${commit}`
    ]);

    assert.equal(result.sha, commit);

    assert.equal(
      result.tree.sha,
      proposal.candidateTree
    );

    assert.equal(result.parents.length, 1);

    assert.equal(
      result.parents[0].sha,
      proposal.sourceCommit
    );
  }

  async function branchHead(branch) {
    assert.match(branch, BRANCH);

    const result = git([
      'ls-remote',
      '--heads',
      'origin',
      `refs/heads/${branch}`
    ]).trim();

    if (!result) return null;

    const lines = result.split('\n');

    assert.equal(lines.length, 1);

    const [commit, ref] = lines[0].split('\t');

    assert.match(commit, SHA);
    assert.equal(ref, `refs/heads/${branch}`);

    return commit;
  }

  return {
    verifyContext,

    async findOpenPR(branch) {
      assert.match(branch, BRANCH);

      const matches = (await openPRs()).filter(pr =>
        pr.head.ref === branch &&
        pr.head.repo?.full_name === REPO
      );

      assert.ok(
        matches.length <= 1,
        'Duplicate automation PRs'
      );

      return matches[0] || null;
    },

    async ensureCandidateBranch(proposal) {
      assert.equal(writesEnabled, true);
      validateProposal(proposal);

      await verifyContext();
      await checkConflicts(proposal);

      const existing = await branchHead(
        proposal.branch
      );

      if (existing) {
        await verifyCommit(existing, proposal);
        return existing;
      }

      const actualFiles = git([
        'diff-tree',
        '--no-commit-id',
        '--name-only',
        '-r',
        proposal.sourceCommit,
        proposal.candidateTree
      ]).trim().split('\n').filter(Boolean).sort();

      assert.deepEqual(
        actualFiles,
        [...proposal.files].sort()
      );

      const commit = git([
        '-c', 'user.name=SEC-004 Automation',
        '-c', 'user.email=sec004@users.noreply.github.com',
        'commit-tree',
        proposal.candidateTree,
        '-p', proposal.sourceCommit,
        '-m', 'SEC-004: validated security proposal'
      ]).trim();

      assert.match(commit, SHA);

      await verifyContext();

      // An empty lease requires the branch not to exist.
      // Existing branches are never overwritten.
      git([
        'push',
        `--force-with-lease=refs/heads/${proposal.branch}:`,
        'origin',
        `${commit}:refs/heads/${proposal.branch}`
      ]);

      const remote = await branchHead(
        proposal.branch
      );

      assert.equal(remote, commit);

      await verifyCommit(remote, proposal);

      return remote;
    },

    async createPR(proposal) {
      assert.equal(writesEnabled, true);
      validateProposal(proposal);

      await verifyContext();
      await checkConflicts(proposal);

      const commit = await branchHead(
        proposal.branch
      );

      assert.ok(commit);

      await verifyCommit(commit, proposal);

      const registration =
        proposal.branch.startsWith(
          'automation/sec004-registration-'
        );

      return request([
        'api',
        '--method', 'POST',
        `repos/${REPO}/pulls`,
        '--input', '-'
      ], {
        title: registration
          ? 'SEC-004: Register security engineering issues'
          : 'SEC-004: Validated security remediation',
        head: proposal.branch,
        base: 'main',
        body: [
          'Automated SEC-004 proposal.',
          '',
          `Source: ${proposal.sourceCommit}`,
          `Candidate tree: ${proposal.candidateTree}`,
          '',
          'Human review and merge approval required.',
          '',
          'No image publication, deployment or issue closure',
          'is authorized by this pull request.'
        ].join('\n')
      });
    },

    async verifyPR(pr, proposal) {
      validateProposal(proposal);

      assert.ok(Number.isInteger(pr.number));
      assert.ok(pr.number > 0);

      const current = await request([
        'api',
        `repos/${REPO}/pulls/${pr.number}`
      ]);

      assert.equal(current.state, 'open');
      assert.equal(current.merged, false);
      assert.equal(current.base.ref, 'main');
      assert.equal(current.base.repo.full_name, REPO);
      assert.equal(current.head.repo.full_name, REPO);
      assert.equal(current.head.ref, proposal.branch);

      await verifyCommit(
        current.head.sha,
        proposal
      );

      const pages = await request([
        'api', '--paginate', '--slurp',
        `repos/${REPO}/pulls/${pr.number}/files?per_page=100`
      ]);

      assert.ok(Array.isArray(pages));
      assert.ok(pages.every(Array.isArray));

      const files = pages.flat();

      assert.ok(files.every(file =>
        file.status === 'modified'
      ));

      assert.deepEqual(
        files.map(file => file.filename).sort(),
        [...proposal.files].sort()
      );

      return true;
    }
  };
}

export function createLivePRAdapter({
  verifyContext,
  writesEnabled = false
}) {
  const token = process.env.GH_TOKEN;

  assert.ok(token);

  assert.equal(
    process.env.SEC004_APP_PRIVATE_KEY,
    undefined
  );

  const env = {
    ...process.env,
    GH_TOKEN: token,
    GIT_TERMINAL_PROMPT: '0'
  };

  function execute(command, args, payload) {
    try {
      return execFileSync(command, args, {
        env,
        encoding: 'utf8',
        timeout: 120000,
        maxBuffer: 20 * 1024 * 1024,
        input: payload === undefined
          ? undefined
          : JSON.stringify(payload),
        stdio: ['pipe', 'pipe', 'pipe']
      });
    } catch {
      throw new Error(
        'Restricted GitHub operation failed'
      );
    }
  }

  const origin = execute(
    'git',
    ['remote', 'get-url', 'origin']
  ).trim();

  assert.ok([
    `https://github.com/${REPO}`,
    `https://github.com/${REPO}.git`
  ].includes(origin));

  return createPRAdapter({
    verifyContext,
    writesEnabled,

    request(args, payload) {
      return JSON.parse(
        execute('gh', args, payload)
      );
    },

    git(args) {
      return execute('git', [
        '-c', 'credential.helper=',
        '-c',
        'credential.helper=!gh auth git-credential',
        ...args
      ]);
    }
  });
}
