-- WBS-006.01: service-owned application grants
-- Service: ledger
BEGIN;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM ledger_app;
GRANT USAGE ON SCHEMA public TO ledger_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, ledger_app;
REVOKE ALL ON SCHEMA migration_control FROM PUBLIC, ledger_app;
REVOKE ALL ON ALL TABLES IN SCHEMA migration_control FROM PUBLIC, ledger_app;
ALTER DEFAULT PRIVILEGES REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
GRANT SELECT ON public.accounts TO ledger_app;
GRANT SELECT ON public.account_balances TO ledger_app;
GRANT SELECT ON public.reservations TO ledger_app;
GRANT SELECT ON public.journals TO ledger_app;
GRANT SELECT ON public.journal_lines TO ledger_app;
GRANT SELECT ON public.outbox_events TO ledger_app;
GRANT SELECT ON public.outbox_events TO ledger_app;
GRANT UPDATE (published_at, attempt_count) ON public.outbox_events TO ledger_app;
REVOKE ALL ON FUNCTION public.create_account(
    UUID, UUID, TEXT, TEXT, TEXT
) FROM PUBLIC, ledger_app;

REVOKE ALL ON FUNCTION public.post_opening_balance(
    UUID, UUID, UUID, UUID, UUID, TEXT, TEXT, NUMERIC
) FROM PUBLIC, ledger_app;


REVOKE ALL ON FUNCTION public.reserve_funds(
    UUID, UUID, UUID, TEXT, UUID, TEXT, NUMERIC
) FROM PUBLIC, ledger_app;

REVOKE ALL ON FUNCTION public.release_reservation(
    UUID, UUID, TEXT, UUID
) FROM PUBLIC, ledger_app;


-- WBS-006.04: owner-only financial commitment.
REVOKE ALL ON FUNCTION public.commit_reserved_funds(
    UUID, UUID, UUID, UUID, UUID, TEXT, UUID, UUID, TEXT
) FROM PUBLIC, ledger_app;

COMMIT;
