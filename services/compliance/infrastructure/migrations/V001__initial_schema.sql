-- WBS-006.01: service-owned initial schema
-- Service: compliance
-- Applied by transactional migration runner.

CREATE TABLE screening_policies (
    policy_id UUID PRIMARY KEY,
    policy_version TEXT NOT NULL UNIQUE,
    policy_definition JSONB NOT NULL,
    effective_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE screening_decisions (
    decision_id UUID PRIMARY KEY,
    operation_id UUID NOT NULL UNIQUE,
    transaction_id UUID NOT NULL,
    customer_id UUID NOT NULL,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    policy_id UUID NOT NULL REFERENCES screening_policies(policy_id),
    decision TEXT NOT NULL CHECK (
        decision IN ('PASS', 'REJECT', 'REVIEW', 'UNAVAILABLE')
    ),
    reason_code TEXT NOT NULL,
    evidence JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_compliance_transaction
    ON screening_decisions(product, transaction_id);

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
