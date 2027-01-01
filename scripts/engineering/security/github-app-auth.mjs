import assert from 'node:assert/strict';
import crypto from 'node:crypto';

const REPO = 'vishchandran/resilience-sim';
const API = 'https://api.github.com';

export function createAppJWT(appId, privateKey) {
  assert.match(String(appId), /^[0-9]+$/);

  const now = Math.floor(Date.now() / 1000);

  const encode = value =>
    Buffer.from(JSON.stringify(value))
      .toString('base64url');

  const header = encode({
    alg: 'RS256',
    typ: 'JWT'
  });

  const payload = encode({
    iat: now - 60,
    exp: now + 480,
    iss: String(appId)
  });

  const message = `${header}.${payload}`;

  const signature = crypto.sign(
    'RSA-SHA256',
    Buffer.from(message),
    privateKey
  ).toString('base64url');

  return `${message}.${signature}`;
}

export function tokenPermissions(profile = 'controlled') {
  assert.ok(
    ['controlled', 'attempt-registration'].includes(profile),
    'Unsupported token profile'
  );

  if (profile === 'attempt-registration') {
    return { issues: 'write' };
  }

  return {
    contents: 'write',
    issues: 'write',
    pull_requests: 'write'
  };
}

export function validatePermissions(
  permissions,
  profile = 'controlled'
) {
  const expected = {
    ...tokenPermissions(profile),
    metadata: 'read'
  };

  for (const [key, value] of Object.entries(expected)) {
    assert.equal(
      permissions[key],
      value,
      `Unexpected permission: ${key}`
    );
  }

  for (const key of Object.keys(permissions)) {
    assert.ok(
      Object.hasOwn(expected, key),
      `Excess permission: ${key}`
    );
  }

  return true;
}

async function request(endpoint, token, options = {}) {
  const response = await fetch(`${API}${endpoint}`, {
    method: options.method || 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28',
      'Content-Type': 'application/json'
    },
    body: options.body
      ? JSON.stringify(options.body)
      : undefined,
    signal: AbortSignal.timeout(30000)
  });

  if (!response.ok) {
    throw new Error(
      `GitHub API ${response.status}: ${endpoint}`
    );
  }

  return response.status === 204
    ? null
    : response.json();
}

export async function createInstallationToken(
  profile = 'controlled'
) {
  const requestedPermissions = tokenPermissions(profile);
  const appId = process.env.SEC004_APP_ID;
  const privateKey = process.env.SEC004_APP_PRIVATE_KEY;

  assert.ok(appId, 'App ID missing');
  assert.ok(privateKey, 'Private key missing');

  const jwt = createAppJWT(appId, privateKey);

  const app = await request('/app', jwt);

  assert.equal(String(app.id), String(appId));
  assert.equal(
    app.slug,
    'resilience-sim-security-automation'
  );

  const installation = await request(
    `/repos/${REPO}/installation`,
    jwt
  );

  assert.equal(
    String(installation.app_id),
    String(appId)
  );

  assert.equal(installation.suspended_at, null);
  assert.equal(
    installation.repository_selection,
    'selected'
  );

  validatePermissions(installation.permissions);

  if (profile === 'attempt-registration') {
    assert.equal(
      installation.id,
      194606053,
      'Unexpected SEC-004 installation'
    );
  }

  const credentials = await request(
    `/app/installations/${installation.id}/access_tokens`,
    jwt,
    {
      method: 'POST',
      body: {
        repositories: ['resilience-sim'],
        permissions: requestedPermissions
      }
    }
  );

  assert.ok(credentials.token);

  try {
    validatePermissions(credentials.permissions, profile);

    const repositories = await request(
      '/installation/repositories?per_page=100',
      credentials.token
    );

    assert.equal(repositories.total_count, 1);
    assert.equal(repositories.repositories.length, 1);
    assert.equal(
      repositories.repositories[0].full_name,
      REPO
    );

    const expiry = Date.parse(credentials.expires_at);

    assert.ok(Number.isFinite(expiry));
    assert.ok(expiry > Date.now());
    assert.ok(expiry - Date.now() <= 3660000);

    return {
      token: credentials.token,
      installationId: installation.id,
      expiresAt: credentials.expires_at,
      repository: REPO,
      permissions: credentials.permissions,
      profile
    };

  } catch (error) {
    await revokeInstallationToken(credentials.token);
    throw error;
  }
}

export async function revokeInstallationToken(token) {
  await request('/installation/token', token, {
    method: 'DELETE'
  });
}
