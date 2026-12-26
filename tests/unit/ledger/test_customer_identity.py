from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

import pytest

from application.api.customer_identity import (
    CustomerIdentity,
)
from application.domain.identity import (
    AuthenticationRejected,
    AuthorizationRejected,
    IdentityDomain,
    VerificationUnavailable,
)

CUSTOMER = UUID(int=1)


@pytest.fixture
def authentication():
    service = Mock()

    service.authenticate.return_value = SimpleNamespace(
        subject=str(CUSTOMER),
        domain=IdentityDomain.CUSTOMER,
    )

    return service


@pytest.fixture
def adapter(authentication):
    return CustomerIdentity(authentication)


def test_verified_customer_identity(
    adapter, authentication
):
    assert adapter.resolve(
        ["Bearer signed-token"]
    ) == CUSTOMER

    authentication.authenticate.assert_called_once_with(
        "signed-token",
        IdentityDomain.CUSTOMER,
        required_roles=("customer",),
    )


@pytest.mark.parametrize(
    "scheme",
    ["Bearer", "bearer", "BEARER"],
)
def test_case_insensitive_bearer(adapter, scheme):
    assert adapter.resolve(
        [f"{scheme} signed-token"]
    ) == CUSTOMER


@pytest.mark.parametrize(
    "headers",
    [
        None,
        "Bearer token",
        {},
        [],
        [None],
        [1],
        [""],
        ["Bearer"],
        ["Bearer "],
        ["Bearer  token"],
        ["Bearer token "],
        ["Basic token"],
        ["Bearer token extra"],
        ["Bearer token\n"],
        ["Bearer token\t"],
        ["Bearer token", "Bearer token"],
        ["Bearer token", "Basic other"],
        ["Bearer " + "x" * 8193],
    ],
)
def test_invalid_authorization_headers(
    adapter, authentication, headers
):
    with pytest.raises(AuthenticationRejected):
        adapter.resolve(headers)

    authentication.authenticate.assert_not_called()


@pytest.mark.parametrize(
    "subject",
    [
        None,
        "",
        "not-a-uuid",
        str(UUID(int=0)),
        UUID(int=1),
        "00000000000000000000000000000001",
        "AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA",
        "{00000000-0000-0000-0000-000000000001}",
    ],
)
def test_invalid_verified_subject(
    adapter, authentication, subject
):
    authentication.authenticate.return_value.subject = (
        subject
    )

    with pytest.raises(AuthenticationRejected):
        adapter.resolve(["Bearer token"])


def test_workforce_principal_rejected(
    adapter, authentication
):
    authentication.authenticate.return_value.domain = (
        IdentityDomain.WORKFORCE
    )

    with pytest.raises(AuthenticationRejected):
        adapter.resolve(["Bearer token"])


@pytest.mark.parametrize(
    "failure",
    [
        AuthenticationRejected,
        AuthorizationRejected,
        VerificationUnavailable,
    ],
)
def test_authentication_failures_propagated(
    adapter, authentication, failure
):
    authentication.authenticate.side_effect = failure()

    with pytest.raises(failure):
        adapter.resolve(["Bearer token"])


def test_identity_changes_only_with_verified_subject(
    adapter, authentication
):
    other = UUID(int=2)

    authentication.authenticate.return_value.subject = (
        str(other)
    )

    assert adapter.resolve(
        ["Bearer token"]
    ) == other
