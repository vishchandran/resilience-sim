-- WBS-006.01: service-owned application grants
-- Service: compliance
BEGIN;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM compliance_app;
GRANT USAGE ON SCHEMA public TO compliance_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, compliance_app;
REVOKE ALL ON SCHEMA migration_control FROM PUBLIC, compliance_app;
REVOKE ALL ON ALL TABLES IN SCHEMA migration_control FROM PUBLIC, compliance_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
GRANT SELECT ON public.screening_policies TO compliance_app;
GRANT SELECT, INSERT ON public.screening_decisions TO compliance_app;
GRANT SELECT, INSERT ON public.inbox_events TO compliance_app;
GRANT SELECT, INSERT ON public.outbox_events TO compliance_app;
GRANT UPDATE (published_at, attempt_count) ON public.outbox_events TO compliance_app;
COMMIT;
