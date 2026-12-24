-- WBS-006.02: controlled ledger initialization and postings.
-- Financial writes remain unavailable directly to ledger_app.

ALTER DEFAULT PRIVILEGES
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

CREATE FUNCTION public.create_account(
    p_account_id UUID,
    p_customer_id UUID,
    p_account_type TEXT,
    p_product TEXT,
    p_currency TEXT
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog, pg_temp
AS $function$
DECLARE
    v_account public.accounts%ROWTYPE;
BEGIN
    IF p_account_id IS NULL
       OR p_account_type IS NULL
       OR p_currency IS NULL
       OR p_currency !~ '^[A-Z]{3}$'
       OR p_account_type NOT IN (
           'CUSTOMER', 'CLEARING', 'SETTLEMENT',
           'FEE', 'FX_POSITION'
       )
    THEN
        RAISE EXCEPTION 'Invalid account attributes';
    END IF;

    IF p_account_type = 'CUSTOMER' THEN
        IF p_customer_id IS NULL OR p_product IS NOT NULL THEN
            RAISE EXCEPTION 'Invalid customer account ownership';
        END IF;
    ELSE
        IF p_customer_id IS NOT NULL
           OR p_product IS NULL
           OR p_product NOT IN ('GMT', 'WIRE')
        THEN
            RAISE EXCEPTION 'Invalid internal account ownership';
        END IF;
    END IF;

    INSERT INTO public.accounts (
        account_id, customer_id, account_type,
        product, currency
    )
    VALUES (
        p_account_id, p_customer_id, p_account_type,
        p_product, p_currency
    )
    ON CONFLICT (account_id) DO NOTHING;

    SELECT *
    INTO STRICT v_account
    FROM public.accounts
    WHERE account_id = p_account_id
    FOR UPDATE;

    IF v_account.customer_id IS DISTINCT FROM p_customer_id
       OR v_account.account_type IS DISTINCT FROM p_account_type
       OR v_account.product IS DISTINCT FROM p_product
       OR v_account.currency IS DISTINCT FROM p_currency
    THEN
        RAISE EXCEPTION 'Conflicting account identity';
    END IF;

    INSERT INTO public.account_balances (
        account_id, currency
    )
    VALUES (
        p_account_id, p_currency
    )
    ON CONFLICT (account_id) DO NOTHING;

    RETURN p_account_id;
END;
$function$;


CREATE FUNCTION public.post_opening_balance(
    p_operation_id UUID,
    p_journal_id UUID,
    p_transaction_id UUID,
    p_customer_account UUID,
    p_settlement_account UUID,
    p_product TEXT,
    p_currency TEXT,
    p_amount NUMERIC
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog, pg_temp
AS $function$
DECLARE
    v_existing public.journals%ROWTYPE;
    v_customer public.accounts%ROWTYPE;
    v_settlement public.accounts%ROWTYPE;
    v_count INTEGER;
BEGIN
    IF p_operation_id IS NULL
       OR p_journal_id IS NULL
       OR p_transaction_id IS NULL
       OR p_customer_account IS NULL
       OR p_settlement_account IS NULL
       OR p_customer_account = p_settlement_account
       OR p_product IS NULL
       OR p_product NOT IN ('GMT', 'WIRE')
       OR p_currency IS NULL
       OR p_currency !~ '^[A-Z]{3}$'
       OR p_amount IS NULL
       OR p_amount::TEXT IN ('NaN', 'Infinity', '-Infinity')
       OR p_amount <= 0
       OR p_amount <> round(p_amount, 4)
       OR p_amount >= 10000000000000000
    THEN
        RAISE EXCEPTION 'Invalid opening posting parameters';
    END IF;

    -- Serialize retries of the same financial operation.
    PERFORM pg_advisory_xact_lock(
        hashtextextended(p_operation_id::TEXT, 600602)
    );

    SELECT *
    INTO v_existing
    FROM public.journals
    WHERE operation_id = p_operation_id;

    IF FOUND THEN
        IF v_existing.journal_id IS DISTINCT FROM p_journal_id
           OR v_existing.transaction_id
               IS DISTINCT FROM p_transaction_id
           OR v_existing.product IS DISTINCT FROM p_product
           OR v_existing.posting_type <> 'OPENING'
        THEN
            RAISE EXCEPTION 'Conflicting posting operation';
        END IF;

        SELECT count(*)
        INTO v_count
        FROM public.journal_lines
        WHERE journal_id = v_existing.journal_id;

        IF v_count <> 2
           OR NOT EXISTS (
               SELECT 1
               FROM public.journal_lines
               WHERE journal_id = v_existing.journal_id
                 AND account_id = p_settlement_account
                 AND direction = 'DEBIT'
                 AND currency = p_currency
                 AND amount = p_amount
           )
           OR NOT EXISTS (
               SELECT 1
               FROM public.journal_lines
               WHERE journal_id = v_existing.journal_id
                 AND account_id = p_customer_account
                 AND direction = 'CREDIT'
                 AND currency = p_currency
                 AND amount = p_amount
           )
        THEN
            RAISE EXCEPTION 'Conflicting posting operation';
        END IF;

        RETURN v_existing.journal_id;
    END IF;

    -- Acquire account locks in deterministic order.
    PERFORM account_id
    FROM public.accounts
    WHERE account_id IN (
        p_customer_account, p_settlement_account
    )
    ORDER BY account_id
    FOR UPDATE;

    SELECT *
    INTO STRICT v_customer
    FROM public.accounts
    WHERE account_id = p_customer_account;

    SELECT *
    INTO STRICT v_settlement
    FROM public.accounts
    WHERE account_id = p_settlement_account;

    IF v_customer.account_type <> 'CUSTOMER'
       OR v_settlement.account_type <> 'SETTLEMENT'
       OR v_customer.status <> 'ACTIVE'
       OR v_settlement.status <> 'ACTIVE'
       OR v_customer.currency <> p_currency
       OR v_settlement.currency <> p_currency
       OR v_settlement.product IS DISTINCT FROM p_product
    THEN
        RAISE EXCEPTION 'Invalid posting accounts';
    END IF;

    -- Lock balances using the same deterministic ordering.
    PERFORM account_id
    FROM public.account_balances
    WHERE account_id IN (
        p_customer_account, p_settlement_account
    )
    ORDER BY account_id
    FOR UPDATE;

    GET DIAGNOSTICS v_count = ROW_COUNT;

    IF v_count <> 2 THEN
        RAISE EXCEPTION 'Missing account balance';
    END IF;

    -- Opening funding is permitted only once per customer account.
    IF EXISTS (
        SELECT 1
        FROM public.journal_lines AS line
        JOIN public.journals AS journal
          ON journal.journal_id = line.journal_id
        WHERE line.account_id = p_customer_account
          AND journal.posting_type = 'OPENING'
    )
    THEN
        RAISE EXCEPTION 'Customer opening balance already posted';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.account_balances
        WHERE account_id = p_customer_account
          AND (
              posted_balance <> 0
              OR reserved_balance <> 0
          )
    )
    THEN
        RAISE EXCEPTION 'Customer account is not uninitialized';
    END IF;

    INSERT INTO public.journals (
        journal_id, operation_id, transaction_id,
        product, posting_type
    )
    VALUES (
        p_journal_id, p_operation_id, p_transaction_id,
        p_product, 'OPENING'
    );

    INSERT INTO public.journal_lines (
        journal_id, line_number, account_id,
        currency, direction, amount
    )
    VALUES
        (
            p_journal_id, 1, p_settlement_account,
            p_currency, 'DEBIT', p_amount
        ),
        (
            p_journal_id, 2, p_customer_account,
            p_currency, 'CREDIT', p_amount
        );

    -- Asset debit and liability credit both increase
    -- their respective normal balances.
    UPDATE public.account_balances
    SET posted_balance = posted_balance + p_amount,
        version = version + 1,
        updated_at = now()
    WHERE account_id IN (
        p_customer_account, p_settlement_account
    );

    GET DIAGNOSTICS v_count = ROW_COUNT;

    IF v_count <> 2 THEN
        RAISE EXCEPTION 'Incomplete balance update';
    END IF;

    -- Verify the journal balances independently by currency.
    IF EXISTS (
        SELECT currency
        FROM public.journal_lines
        WHERE journal_id = p_journal_id
        GROUP BY currency
        HAVING sum(
            CASE direction
                WHEN 'DEBIT' THEN amount
                ELSE -amount
            END
        ) <> 0
    )
    THEN
        RAISE EXCEPTION 'Unbalanced financial journal';
    END IF;

    RETURN p_journal_id;
END;
$function$;


REVOKE ALL ON FUNCTION public.create_account(
    UUID, UUID, TEXT, TEXT, TEXT
) FROM PUBLIC, ledger_app;

REVOKE ALL ON FUNCTION public.post_opening_balance(
    UUID, UUID, UUID, UUID, UUID, TEXT, TEXT, NUMERIC
) FROM PUBLIC, ledger_app;
