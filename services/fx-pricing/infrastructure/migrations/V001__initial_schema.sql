-- WBS-006.01: service-owned initial schema
-- Service: fx-pricing
-- Applied by transactional migration runner.

CREATE TABLE exchange_rates (
    rate_id UUID PRIMARY KEY,
    source_currency VARCHAR(3) NOT NULL
        CHECK (source_currency ~ '^[A-Z]{3}$'),
    destination_currency VARCHAR(3) NOT NULL
        CHECK (destination_currency ~ '^[A-Z]{3}$'),
    exchange_rate NUMERIC(20,10) NOT NULL CHECK (exchange_rate > 0),
    effective_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    CHECK (expires_at > effective_at)
);

CREATE TABLE pricing_rules (
    pricing_rule_id UUID PRIMARY KEY,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    pricing_version TEXT NOT NULL,
    rule_definition JSONB NOT NULL,
    effective_at TIMESTAMPTZ NOT NULL,
    UNIQUE (product, pricing_version)
);

CREATE TABLE quotes (
    quote_id UUID PRIMARY KEY,
    customer_id UUID NOT NULL,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    rate_id UUID NOT NULL REFERENCES exchange_rates(rate_id),
    pricing_rule_id UUID NOT NULL
        REFERENCES pricing_rules(pricing_rule_id),
    principal NUMERIC(20,4) NOT NULL CHECK (principal > 0),
    fee NUMERIC(20,4) NOT NULL CHECK (fee >= 0),
    destination_amount NUMERIC(20,4) NOT NULL
        CHECK (destination_amount > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    CHECK (expires_at > created_at)
);

CREATE INDEX idx_fx_currency_pair
    ON exchange_rates(
        source_currency, destination_currency, effective_at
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
