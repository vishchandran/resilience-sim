# RCA-014 — Resource measurement method failure

## Record details

- Date: December 23, 2026
- Originating activity: WBS-005.01
- Classification: Engineering test-method defect
- Status: Corrective action validated
- Related activity: WBS-005.03

## Problem statement

The initial idle resource benchmark terminated before
collecting valid samples because its measurement method
required shell utilities inside every target container.

## Impact

- Initial benchmark evidence was invalid.
- Resource baseline collection was temporarily interrupted.
- No application outage, container restart or OOM
  termination was observed.
- No business transaction impact was demonstrated.

## Investigation and evidence

The original measurement invoked docker exec with sh
inside the OpenTelemetry Collector container.

The command returned exit code 127.

Diagnostic testing established that both sh and cat were
available inside the reference application containers,
but neither executable was available inside the minimal
collector image.

The collector remained operational throughout the
investigation.

## Confirmed root cause

The benchmark incorrectly assumed that all runtime
images contained shell utilities.

This was a measurement-tool compatibility defect,
not an OpenTelemetry Collector runtime failure.

## Corrective action

Resource measurement was moved outside the containers
to the Docker Engine statistics API.

The corrected method collected:

- Raw memory usage and inactive file cache.
- Calculated memory working set.
- CPU usage and system CPU deltas.
- CPU scheduling periods and throttling counters.
- Container identity and continuity evidence.

No runtime image, security control or container
configuration was modified.

## Retest results

The corrected idle benchmark completed a 60-second
measurement window after a 15-second settling period.

- Three monitored containers.
- Thirteen memory samples per container.
- Twelve CPU intervals per container.
- Thirty-nine memory observations.
- Thirty-six CPU intervals.
- Nine raw evidence checksums verified.
- Runtime identity and continuity unchanged.

Aggregate working-set median: 129.019 MiB.

Aggregate sampled maximum: 142.301 MiB.

## Preventive actions

- Use external runtime statistics interfaces for
  heterogeneous container images.
- Verify measurement prerequisites before benchmarking.
- Do not introduce shell utilities into minimal images
  solely for resource measurement.
- Distinguish measurement failure from runtime failure.

## Residual limitations

The Docker statistics API did not provide a lifetime
memory peak for the monitored containers.

Sampled maxima must not be represented as absolute
instantaneous peaks.

Independent idle-window repeatability remains pending
under ISS-017.

## Evidence

See the consolidated WBS-005 evidence package,
including the original failure, diagnostic investigation,
corrected benchmark implementation and idle summary.

Formal repository publication remains subject to
publication assurance and hosted CI.
