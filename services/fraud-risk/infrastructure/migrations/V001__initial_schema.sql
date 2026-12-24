-- WBS-006.01: service-owned initial schema
-- Service: fraud-risk
-- Applied by transactional migration runner.

CREATE TABLE risk_profiles (
    customer_id UUID PRIMARY KEY,
    risk_level TEXT NOT NULL CHECK (
        risk_level IN ('LOW', 'MEDIUM', 'HIGH', 'UNKNOWN')
    ),
    profile_version BIGINT NOT NULL CHECK (profile_version >= 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE risk_events (
    event_id UUID PRIMARY KEY,
    customer_id UUID NOT NULL,
    transaction_id UUID NOT NULL,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    amount NUMERIC(20,4) NOT NULL CHECK (amount >= 0),
    currency VARCHAR(3) NOT NULL
        CHECK (currency ~ '^[A-Z]{3}$'),
    event_type TEXT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE risk_decisions (
    decision_id UUID PRIMARY KEY,
    operation_id UUID NOT NULL UNIQUE,
    customer_id UUID NOT NULL,
    transaction_id UUID NOT NULL,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    screening_type TEXT NOT NULL
        CHECK (screening_type IN ('BASELINE', 'ENHANCED')),
    policy_version TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (
        decision IN ('PASS', 'REJECT', 'REVIEW', 'UNAVAILABLE')
    ),
    evidence JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_risk_customer_velocity
    ON risk_events(customer_id, occurred_at);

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
