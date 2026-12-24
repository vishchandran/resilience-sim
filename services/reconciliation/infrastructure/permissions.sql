-- WBS-006.01: service-owned application grants
-- Service: reconciliation
BEGIN;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM reconciliation_app;
GRANT USAGE ON SCHEMA public TO reconciliation_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, reconciliation_app;
REVOKE ALL ON SCHEMA migration_control FROM PUBLIC, reconciliation_app;
REVOKE ALL ON ALL TABLES IN SCHEMA migration_control FROM PUBLIC, reconciliation_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
GRANT SELECT, INSERT ON public.reconciliation_evidence TO reconciliation_app;
GRANT SELECT, INSERT ON public.recovery_actions TO reconciliation_app;
GRANT SELECT, INSERT ON public.inbox_events TO reconciliation_app;
GRANT SELECT, INSERT, UPDATE ON public.reconciliation_cases TO reconciliation_app;
GRANT SELECT, INSERT ON public.outbox_events TO reconciliation_app;
GRANT UPDATE (published_at, attempt_count) ON public.outbox_events TO reconciliation_app;
COMMIT;
