CREATE TABLE IF NOT EXISTS identities (
    identity_id UUID PRIMARY KEY,
    identity_domain TEXT NOT NULL
        CHECK (identity_domain IN ('customer', 'workforce')),
    username TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    roles TEXT[] NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    lock_guard BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (identity_domain, username)
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id UUID PRIMARY KEY,
    identity_id UUID NOT NULL
        REFERENCES identities(identity_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    CHECK (expires_at > created_at)
);

CREATE TABLE IF NOT EXISTS refresh_credentials (
    token_digest CHAR(64) PRIMARY KEY,
    session_id UUID NOT NULL
        REFERENCES sessions(session_id),
    issued_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    consumed_at TIMESTAMPTZ,
    CHECK (expires_at > issued_at)
);

CREATE TABLE IF NOT EXISTS authentication_audit (
    event_id UUID PRIMARY KEY,
    identity_id UUID,
    session_id UUID,
    identity_domain TEXT NOT NULL
        CHECK (identity_domain IN ('customer', 'workforce')),
    event_type TEXT NOT NULL,
    outcome TEXT NOT NULL,
    event_time TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_sessions_identity
    ON sessions(identity_id);

CREATE INDEX IF NOT EXISTS idx_refresh_session
    ON refresh_credentials(session_id);

CREATE INDEX IF NOT EXISTS idx_audit_event_time
    ON authentication_audit(event_time);

CREATE UNIQUE INDEX IF NOT EXISTS idx_active_refresh
    ON refresh_credentials(session_id)
    WHERE consumed_at IS NULL;
