-- WBS-006.01: service-owned application grants
-- Service: gmt
BEGIN;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM gmt_app;
GRANT USAGE ON SCHEMA public TO gmt_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, gmt_app;
REVOKE ALL ON SCHEMA migration_control FROM PUBLIC, gmt_app;
REVOKE ALL ON ALL TABLES IN SCHEMA migration_control FROM PUBLIC, gmt_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
GRANT SELECT, INSERT ON public.payment_history TO gmt_app;
GRANT SELECT, INSERT ON public.inbox_events TO gmt_app;
GRANT SELECT, INSERT, UPDATE ON public.payments TO gmt_app;
GRANT SELECT, INSERT, UPDATE ON public.submission_intents TO gmt_app;
GRANT SELECT, INSERT ON public.outbox_events TO gmt_app;
GRANT UPDATE (published_at, attempt_count) ON public.outbox_events TO gmt_app;
COMMIT;
