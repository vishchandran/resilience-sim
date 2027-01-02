CREATE TABLE compliance_evidence (
    decision_id UUID PRIMARY KEY,
    operation_id UUID NOT NULL UNIQUE,
    transaction_id UUID NOT NULL,
    customer_id UUID NOT NULL,
    correlation_id UUID NOT NULL,
    product TEXT NOT NULL
        CHECK (product IN ('GMT', 'WIRE')),
    decision TEXT NOT NULL
        CHECK (
            decision IN (
                'PASS', 'REJECT', 'REVIEW', 'UNAVAILABLE'
            )
        ),
    policy_version TEXT NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_compliance_evidence_transaction
    ON compliance_evidence (
        product, transaction_id, customer_id
    );

GRANT SELECT, INSERT ON compliance_evidence
    TO fraud_risk_app;

REVOKE ALL ON compliance_evidence FROM PUBLIC;
