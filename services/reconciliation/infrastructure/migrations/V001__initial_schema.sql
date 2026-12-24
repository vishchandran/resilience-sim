-- WBS-006.01: service-owned initial schema
-- Service: reconciliation
-- Applied by transactional migration runner.

CREATE TABLE reconciliation_cases (
    case_id UUID PRIMARY KEY,
    transaction_id UUID NOT NULL,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    discrepancy_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (
        status IN ('OPEN', 'INVESTIGATING', 'RECOVERY', 'RESOLVED')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ,
    CHECK (
        (status = 'RESOLVED' AND resolved_at IS NOT NULL)
        OR
        (status <> 'RESOLVED' AND resolved_at IS NULL)
    )
);

CREATE TABLE reconciliation_evidence (
    evidence_id UUID PRIMARY KEY,
    case_id UUID NOT NULL REFERENCES reconciliation_cases(case_id),
    source_service TEXT NOT NULL,
    evidence JSONB NOT NULL,
    observed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE recovery_actions (
    action_id UUID PRIMARY KEY,
    case_id UUID NOT NULL REFERENCES reconciliation_cases(case_id),
    operation_id UUID NOT NULL UNIQUE,
    authorized_by UUID NOT NULL,
    justification TEXT NOT NULL,
    action_type TEXT NOT NULL,
    outcome TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_reconciliation_open_cases
    ON reconciliation_cases(product, status, created_at);

CREATE TABLE outbox_events (
    event_id UUID PRIMARY KEY,
    aggregate_id UUID NOT NULL,
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ,
    attempt_count INTEGER NOT NULL DEFAULT 0
        CHECK (attempt_count >= 0)
);

CREATE INDEX idx_outbox_unpublished
    ON outbox_events(created_at)
    WHERE published_at IS NULL;

CREATE TABLE inbox_events (
    consumer_name TEXT NOT NULL,
    event_id UUID NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (consumer_name, event_id)
);
