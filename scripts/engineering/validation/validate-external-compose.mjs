import fs from 'node:fs';
import { execFileSync } from 'node:child_process';

import {
  validateInventory,
  validateResolvedCompose
} from './external-runtime-images.mjs';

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

const environment = { ...process.env };

for (const image of images) {
  const variable = image.id
    .replaceAll('-', '_')
    .toUpperCase() + '_IMAGE';

  environment[variable] = image.reference;

  if (image.id === 'otel-collector') {
    environment.COLLECTOR_IMAGE = image.reference;
  }
}

const configurations = new Map();

for (const image of images) {
  if (!configurations.has(image.compose_file)) {
    const output = execFileSync(
      'docker',
      [
        'compose',
        '-f', image.compose_file,
        'config',
        '--format', 'json'
      ],
      {
        encoding: 'utf8',
        env: environment
      }
    );

    configurations.set(
      image.compose_file,
      JSON.parse(output)
    );
  }

  validateResolvedCompose(
    inventory,
    image,
    configurations.get(image.compose_file)
  );

  console.log(
    `PASS: Resolved runtime configuration — ${image.id}`
  );
}

console.log(
  `PASS: ${images.length} external runtime configurations validated`
);
