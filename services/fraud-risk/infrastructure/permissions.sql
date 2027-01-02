-- WBS-006.01: service-owned application grants
-- Service: fraud-risk
BEGIN;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM fraud_risk_app;
GRANT USAGE ON SCHEMA public TO fraud_risk_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, fraud_risk_app;
REVOKE ALL ON SCHEMA migration_control FROM PUBLIC, fraud_risk_app;
REVOKE ALL ON ALL TABLES IN SCHEMA migration_control FROM PUBLIC, fraud_risk_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
GRANT SELECT, INSERT ON public.risk_events TO fraud_risk_app;
GRANT SELECT, INSERT ON public.risk_decisions TO fraud_risk_app;
GRANT SELECT, INSERT ON public.inbox_events TO fraud_risk_app;
GRANT SELECT, INSERT, UPDATE ON public.risk_profiles TO fraud_risk_app;
GRANT SELECT, INSERT ON public.outbox_events TO fraud_risk_app;
GRANT UPDATE (published_at, attempt_count) ON public.outbox_events TO fraud_risk_app;
GRANT SELECT, INSERT ON TABLE compliance_evidence TO fraud_risk_app;

GRANT SELECT, INSERT ON TABLE risk_event_receipts TO fraud_risk_app;

COMMIT;
