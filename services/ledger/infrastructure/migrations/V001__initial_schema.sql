-- WBS-006.01: service-owned initial schema
-- Service: ledger
-- Applied by transactional migration runner.

CREATE TABLE accounts (
    account_id UUID PRIMARY KEY,
    customer_id UUID,
    account_type TEXT NOT NULL CHECK (
        account_type IN (
            'CUSTOMER', 'CLEARING', 'SETTLEMENT',
            'FEE', 'FX_POSITION'
        )
    ),
    product TEXT CHECK (product IN ('GMT', 'WIRE')),
    currency VARCHAR(3) NOT NULL
        CHECK (currency ~ '^[A-Z]{3}$'),
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'BLOCKED', 'CLOSED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (account_id, currency),
    CHECK (
        account_type <> 'CUSTOMER'
        OR customer_id IS NOT NULL
    )
);

CREATE TABLE account_balances (
    account_id UUID PRIMARY KEY,
    currency VARCHAR(3) NOT NULL,
    posted_balance NUMERIC(20,4) NOT NULL DEFAULT 0,
    reserved_balance NUMERIC(20,4) NOT NULL DEFAULT 0
        CHECK (reserved_balance >= 0),
    version BIGINT NOT NULL DEFAULT 0 CHECK (version >= 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (account_id, currency)
        REFERENCES accounts(account_id, currency)
);

CREATE TABLE reservations (
    reservation_id UUID PRIMARY KEY,
    operation_id UUID NOT NULL UNIQUE,
    transaction_id UUID NOT NULL,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    account_id UUID NOT NULL,
    currency VARCHAR(3) NOT NULL,
    amount NUMERIC(20,4) NOT NULL CHECK (amount > 0),
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'RELEASED', 'CONSUMED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ,
    UNIQUE (product, transaction_id),
    FOREIGN KEY (account_id, currency)
        REFERENCES accounts(account_id, currency),
    CHECK (
        (status = 'ACTIVE' AND resolved_at IS NULL)
        OR
        (status <> 'ACTIVE' AND resolved_at IS NOT NULL)
    )
);

CREATE TABLE journals (
    journal_id UUID PRIMARY KEY,
    operation_id UUID NOT NULL UNIQUE,
    transaction_id UUID NOT NULL,
    product TEXT NOT NULL CHECK (product IN ('GMT', 'WIRE')),
    posting_type TEXT NOT NULL CHECK (
        posting_type IN (
            'OPENING', 'DEBIT_COMMITMENT',
            'SETTLEMENT', 'COMPENSATION', 'FEE', 'FX'
        )
    ),
    original_journal_id UUID REFERENCES journals(journal_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (
        posting_type <> 'COMPENSATION'
        OR original_journal_id IS NOT NULL
    )
);

CREATE TABLE journal_lines (
    journal_id UUID NOT NULL REFERENCES journals(journal_id),
    line_number INTEGER NOT NULL CHECK (line_number > 0),
    account_id UUID NOT NULL,
    currency VARCHAR(3) NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('DEBIT', 'CREDIT')),
    amount NUMERIC(20,4) NOT NULL CHECK (amount > 0),
    PRIMARY KEY (journal_id, line_number),
    FOREIGN KEY (account_id, currency)
        REFERENCES accounts(account_id, currency)
);

CREATE INDEX idx_ledger_reservation_account
    ON reservations(account_id, status);

CREATE INDEX idx_ledger_journal_transaction
    ON journals(product, transaction_id);

CREATE INDEX idx_ledger_journal_line_account
    ON journal_lines(account_id);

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
