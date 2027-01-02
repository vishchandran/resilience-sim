-- WBS-008.03: immutable FX quote lifecycle.
-- Existing legacy quotations remain historical records.
-- No financial reservation or posting is performed.

ALTER TABLE public.quotes
    ADD COLUMN operation_id UUID,
    ADD COLUMN source_account_id UUID,
    ADD COLUMN source_currency VARCHAR(3),
    ADD COLUMN target_currency VARCHAR(3),
    ADD COLUMN exchange_rate NUMERIC(20,8),
    ADD COLUMN pricing_version TEXT,
    ADD COLUMN total_debit_amount NUMERIC(20,4),
    ADD COLUMN payment_details JSONB,
    ADD COLUMN request_fingerprint CHAR(64),
    ADD COLUMN previous_quote_id UUID
        REFERENCES public.quotes(quote_id);

ALTER TABLE public.quotes
    ADD CONSTRAINT ck_quote_lifecycle_fields
    CHECK (
        operation_id IS NOT NULL
        AND source_account_id IS NOT NULL
        AND source_currency IS NOT NULL
        AND source_currency ~ '^[A-Z]{3}$'
        AND target_currency IS NOT NULL
        AND target_currency ~ '^[A-Z]{3}$'
        AND exchange_rate IS NOT NULL
        AND exchange_rate > 0
        AND exchange_rate::TEXT NOT IN (
            'NaN', 'Infinity', '-Infinity'
        )
        AND pricing_version IS NOT NULL
        AND length(pricing_version) > 0
        AND total_debit_amount IS NOT NULL
        AND total_debit_amount = principal + fee
        AND principal::TEXT NOT IN (
            'NaN', 'Infinity', '-Infinity'
        )
        AND fee::TEXT NOT IN (
            'NaN', 'Infinity', '-Infinity'
        )
        AND destination_amount::TEXT NOT IN (
            'NaN', 'Infinity', '-Infinity'
        )
        AND payment_details IS NOT NULL
        AND jsonb_typeof(payment_details) = 'object'
        AND request_fingerprint IS NOT NULL
        AND request_fingerprint ~ '^[0-9a-f]{64}$'
        AND expires_at = created_at + INTERVAL '60 seconds'
        AND (
            previous_quote_id IS NULL
            OR previous_quote_id <> quote_id
        )
    ) NOT VALID;

CREATE UNIQUE INDEX uq_fx_quote_operation
    ON public.quotes(
        customer_id, product, operation_id
    )
    WHERE operation_id IS NOT NULL;

CREATE INDEX idx_fx_quote_previous
    ON public.quotes(previous_quote_id)
    WHERE previous_quote_id IS NOT NULL;

CREATE INDEX idx_fx_quote_customer
    ON public.quotes(
        customer_id, product, created_at
    );

CREATE TABLE public.quote_confirmations (
    confirmation_id UUID PRIMARY KEY,
    operation_id UUID NOT NULL,
    quote_id UUID NOT NULL UNIQUE
        REFERENCES public.quotes(quote_id),
    customer_id UUID NOT NULL,
    product TEXT NOT NULL
        CHECK (product IN ('GMT', 'WIRE')),
    transaction_id UUID NOT NULL,
    request_fingerprint CHAR(64) NOT NULL
        CHECK (request_fingerprint ~ '^[0-9a-f]{64}$'),
    confirmed_at TIMESTAMPTZ NOT NULL,
    UNIQUE (customer_id, product, operation_id)
);


CREATE INDEX idx_fx_confirmation_transaction
    ON public.quote_confirmations(
        product, transaction_id, confirmed_at DESC
    );

REVOKE ALL ON public.quote_confirmations FROM PUBLIC;

GRANT SELECT, INSERT
    ON public.quote_confirmations
    TO fx_pricing_app;
