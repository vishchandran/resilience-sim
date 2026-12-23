import fs from 'node:fs';
import assert from 'node:assert/strict';

export function validateInventory(inventory, readFile) {
  assert.equal(inventory.schema_version, 1);
  assert.equal(inventory.platform, 'linux/arm64');
  assert.ok(Array.isArray(inventory.images));
  assert.ok(inventory.images.length > 0);

  const ids = new Set();
  const references = new Set();

  for (const image of inventory.images) {
    assert.match(image.id, /^[a-z0-9-]+$/);
    assert.ok(!ids.has(image.id), 'Duplicate image ID');
    ids.add(image.id);

    assert.match(
      image.reference,
      /^[a-z0-9][a-z0-9./:_-]*@sha256:[a-f0-9]{64}$/
    );

    assert.ok(
      !image.reference.startsWith(
        'ghcr.io/vishchandran/resilience-sim/'
      ),
      'Managed image belongs in release inventory'
    );

    assert.ok(
      !references.has(image.reference),
      'Duplicate image reference'
    );
    references.add(image.reference);

    assert.equal(image.monitoring, 'required');
    assert.equal(
      image.remediation,
      'upstream-image-upgrade'
    );

    assert.match(
      image.version,
      /^[0-9]+\.[0-9]+\.[0-9]+$/
    );

    assert.match(
      image.reference_file,
      /^infra\/observability\/[a-z0-9-]+\.txt$/
    );

    assert.match(
      image.compose_file,
      /^infra\/compose\/[a-z0-9-]+\.yaml$/
    );

    assert.match(
      image.compose_service,
      /^[a-z0-9-]+$/
    );

    assert.equal(
      readFile(image.reference_file).trim(),
      image.reference,
      `Runtime reference mismatch: ${image.id}`
    );

    assert.ok(
      readFile(image.compose_file).includes(
        `  ${image.compose_service}:`
      ),
      `Compose service missing: ${image.id}`
    );
  }

  return inventory.images;
}

export function validateResolvedCompose(
  inventory, image, compose
) {
  const service = compose.services?.[image.compose_service];

  assert.ok(
    service,
    `Resolved Compose service missing: ${image.id}`
  );

  assert.equal(
    service.image,
    image.reference,
    `Resolved image mismatch: ${image.id}`
  );

  assert.equal(
    service.platform,
    inventory.platform,
    `Resolved platform mismatch: ${image.id}`
  );

  return true;
}

if (process.argv[1] &&
    import.meta.url === new URL(
      `file://${process.argv[1]}`
    ).href) {
  const inventory = JSON.parse(
    fs.readFileSync(
      'config/security/external-runtime-images.json',
      'utf8'
    )
  );

  const images = validateInventory(
    inventory,
    path => fs.readFileSync(path, 'utf8')
  );

  for (const image of images) {
    console.log(`PASS: ${image.id} — ${image.reference}`);
  }

  console.log(
    `PASS: ${images.length} external runtime images validated`
  );
}
