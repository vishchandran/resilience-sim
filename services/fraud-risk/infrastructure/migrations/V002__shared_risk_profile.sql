-- WBS-008.02: shared cross-product fraud profile.
-- Preserve the original service-owned schema.

ALTER TABLE risk_profiles
    ADD COLUMN elevated_until TIMESTAMPTZ;

-- Preserve original transaction currency and amount.
-- Normalized exposure is supplied by a trusted internal
-- normalization process, never directly by the customer.
ALTER TABLE risk_events
    ADD COLUMN normalized_exposure NUMERIC(20,4)
        CHECK (normalized_exposure >= 0);

-- Support transaction-level historical risk lookups.
CREATE INDEX idx_risk_transaction
    ON risk_events(product, transaction_id);
