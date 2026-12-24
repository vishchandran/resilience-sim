-- WBS-006.01: service-owned initial schema
-- Service: wire-network
-- Applied by transactional migration runner.

CREATE TABLE external_instructions (
    instruction_id UUID PRIMARY KEY,
    external_reference TEXT NOT NULL UNIQUE,
    transaction_id UUID NOT NULL UNIQUE,
    request_hash VARCHAR(64) NOT NULL
        CHECK (request_hash ~ '^[a-f0-9]{64}$'),
    amount NUMERIC(20,4) NOT NULL CHECK (amount > 0),
    currency VARCHAR(3) NOT NULL
        CHECK (currency ~ '^[A-Z]{3}$'),
    status TEXT NOT NULL CHECK (
        status IN ('RECEIVED', 'ACCEPTED', 'SETTLED', 'REJECTED')
    ),
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE instruction_outcomes (
    outcome_id UUID PRIMARY KEY,
    instruction_id UUID NOT NULL
        REFERENCES external_instructions(instruction_id),
    event_sequence BIGINT NOT NULL CHECK (event_sequence > 0),
    outcome TEXT NOT NULL CHECK (
        outcome IN ('ACCEPTED', 'SETTLED', 'REJECTED')
    ),
    outcome_reference TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (instruction_id, event_sequence)
);

CREATE INDEX idx_network_instruction_status
    ON external_instructions(status, updated_at);

CREATE TABLE settlement_windows (
    window_id UUID PRIMARY KEY,
    currency VARCHAR(3) NOT NULL
        CHECK (currency ~ '^[A-Z]{3}$'),
    opens_at TIMESTAMPTZ NOT NULL,
    closes_at TIMESTAMPTZ NOT NULL,
    CHECK (closes_at > opens_at),
    UNIQUE (currency, opens_at)
);

CREATE TABLE settlement_assignments (
    instruction_id UUID PRIMARY KEY
        REFERENCES external_instructions(instruction_id),
    window_id UUID NOT NULL REFERENCES settlement_windows(window_id),
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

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
