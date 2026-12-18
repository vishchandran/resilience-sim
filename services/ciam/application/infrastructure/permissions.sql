REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON DATABASE ciam FROM PUBLIC;

GRANT CONNECT ON DATABASE ciam TO ciam_app;
GRANT USAGE ON SCHEMA public TO ciam_app;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM ciam_app;

GRANT SELECT ON identities TO ciam_app;
GRANT UPDATE (lock_guard) ON identities TO ciam_app;

GRANT SELECT, INSERT ON sessions TO ciam_app;
GRANT UPDATE (revoked_at) ON sessions TO ciam_app;

GRANT SELECT, INSERT ON refresh_credentials TO ciam_app;
GRANT UPDATE (consumed_at)
    ON refresh_credentials TO ciam_app;

GRANT INSERT ON authentication_audit TO ciam_app;
