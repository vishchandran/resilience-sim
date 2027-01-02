-- Preserve event identity independently of logical payment deduplication.

CREATE TABLE risk_event_receipts (
    event_id UUID PRIMARY KEY,
    customer_id UUID NOT NULL,
    transaction_id UUID NOT NULL,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    amount NUMERIC(20,4) NOT NULL CHECK (amount >= 0),
    currency VARCHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
    event_type TEXT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,
    normalized_exposure NUMERIC(20,4)
        CHECK (normalized_exposure >= 0)
);

INSERT INTO risk_event_receipts (
    event_id, customer_id, transaction_id,
    product, amount, currency, event_type,
    occurred_at, normalized_exposure
)
SELECT
    event_id, customer_id, transaction_id,
    product, amount, currency, event_type,
    occurred_at, normalized_exposure
FROM risk_events;

CREATE UNIQUE INDEX uq_risk_payment_attempt
    ON risk_events(product, transaction_id)
    WHERE event_type = 'PAYMENT_ATTEMPT';

REVOKE ALL ON risk_event_receipts FROM PUBLIC;

GRANT SELECT, INSERT ON risk_event_receipts
    TO fraud_risk_app;
