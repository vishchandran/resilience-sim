INSERT INTO public.screening_policies (
    policy_id,
    policy_version,
    policy_definition,
    effective_at
)
VALUES (
    '80000000-0000-4000-8000-000000000001',
    'synthetic-aml-v1',
    '{
        "synthetic": true,
        "sanctions_hit": "REJECT",
        "high_risk_country": "REVIEW",
        "enhanced_review_required": "REVIEW",
        "unavailable": "UNAVAILABLE",
        "review_disposition": "HOLD",
        "maximum_attempts": 3
    }'::jsonb,
    CURRENT_TIMESTAMP
);
