-- WBS-006.01: service-owned initial schema
-- Service: wire
-- Applied by transactional migration runner.

CREATE TABLE payments (
    transaction_id UUID PRIMARY KEY,
    customer_id UUID NOT NULL,
    account_id UUID NOT NULL,
    idempotency_key TEXT NOT NULL CHECK (length(idempotency_key) > 0),
    request_hash VARCHAR(64) NOT NULL
        CHECK (request_hash ~ '^[a-f0-9]{64}$'),
    source_currency VARCHAR(3) NOT NULL
        CHECK (source_currency ~ '^[A-Z]{3}$'),
    destination_currency VARCHAR(3) NOT NULL
        CHECK (destination_currency ~ '^[A-Z]{3}$'),
    principal NUMERIC(20,4) NOT NULL CHECK (principal > 0),
    fee NUMERIC(20,4) NOT NULL DEFAULT 0 CHECK (fee >= 0),
    quote_id UUID,
    agreed_rate NUMERIC(20,10) CHECK (agreed_rate > 0),
    reservation_id UUID,
    ledger_operation_id UUID UNIQUE,
    state TEXT NOT NULL DEFAULT 'INITIATED' CHECK (
        state IN (
            'INITIATED', 'VALIDATING', 'SCREENING',
            'UNDER_REVIEW', 'FUNDS_RESERVED', 'ACCEPTED',
            'PROCESSING', 'PENDING', 'COMPLETED',
            'REJECTED', 'FAILED'
        )
    ),
    pending_reason TEXT,
    version BIGINT NOT NULL DEFAULT 0 CHECK (version >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (customer_id, idempotency_key),
    CHECK (
        (state = 'PENDING' AND pending_reason IS NOT NULL)
        OR
        (state <> 'PENDING' AND pending_reason IS NULL)
    )
);

CREATE TABLE payment_history (
    history_id UUID PRIMARY KEY,
    transaction_id UUID NOT NULL REFERENCES payments(transaction_id),
    previous_state TEXT,
    new_state TEXT NOT NULL,
    reason TEXT,
    operation_id UUID NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE submission_intents (
    instruction_id UUID PRIMARY KEY,
    transaction_id UUID NOT NULL UNIQUE
        REFERENCES payments(transaction_id),
    external_reference TEXT NOT NULL UNIQUE,
    instruction_payload JSONB NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (
        status IN (
            'PENDING', 'SUBMITTED', 'ACKNOWLEDGED',
            'UNKNOWN', 'SETTLED', 'REJECTED'
        )
    ),
    attempt_count INTEGER NOT NULL DEFAULT 0
        CHECK (attempt_count >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_payment_state
    ON payments(state, updated_at);

CREATE INDEX idx_payment_history_transaction
    ON payment_history(transaction_id, created_at);

CREATE TABLE settlement_records (
    settlement_id UUID PRIMARY KEY,
    instruction_id UUID NOT NULL
        REFERENCES submission_intents(instruction_id),
    external_event_id UUID NOT NULL UNIQUE,
    settlement_reference TEXT,
    eligible_window_at TIMESTAMPTZ,
    outcome TEXT NOT NULL CHECK (
        outcome IN ('PENDING', 'SETTLED', 'REJECTED', 'UNKNOWN')
    ),
    received_at TIMESTAMPTZ NOT NULL DEFAULT now()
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
