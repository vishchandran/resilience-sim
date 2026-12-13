# Security Interaction Reference

**Parent artifact:** PLN-003 Architecture & Design

**Scope:** Detailed security interaction sequences, validation responsibilities and failure handling.

[Return to PLN-003 Security Architecture](../../../PLN-003-architecture-and-design.md#29-security-architecture)

This reference is governed by PLN-003 and does not constitute an independent architecture baseline.

## Interaction index

- [SEC-01 — Customer authentication](#sec-01)
- [SEC-02 — Workforce authentication](#sec-02)
- [SEC-03 — Refresh-token rotation](#sec-03)
- [SEC-04 — Session logout and revocation](#sec-04)
- [SEC-05 — Banking access-token validation](#sec-05)
- [SEC-06 — JWKS distribution and key rotation](#sec-06)
- [SEC-07 — Customer resource ownership](#sec-07)
- [SEC-08 — Privileged operational authorization](#sec-08)
- [SEC-09 — Identity-service outage isolation](#sec-09)
- [SEC-10 — Customer HTTPS connection](#sec-10)
- [SEC-11 — Internal mutual TLS](#sec-11)
- [SEC-12 — Internal certificate issuance](#sec-12)
- [SEC-13 — Certificate rotation and readiness](#sec-13)
- [SEC-14 — External payment network communication](#sec-14)
- [SEC-15 — Secret provisioning and runtime access](#sec-15)
- [SEC-16 — Service-owned database authorization](#sec-16)
- [SEC-17 — Persistent data protection](#sec-17)
- [SEC-18 — Protected backup and restore](#sec-18)
- [SEC-19 — Controlled service credential rotation](#sec-19)
- [SEC-20 — Security event detection](#sec-20)
- [SEC-21 — Security alert escalation and investigation](#sec-21)
- [SEC-22 — Privileged action and durable audit](#sec-22)

---

## SEC-01

### SEC-01 — Customer authentication

![SEC-01 — Customer authentication](SEC-01-customer-login.svg)

1. **Customer UI → CIAM:** The customer UI submits credentials directly to the secured CIAM endpoint. CIAM owns authentication.
2. **CIAM → Identity DB:** CIAM retrieves the customer identity, account status and stored Argon2id credential hash using scoped database access.
3. **Identity DB → CIAM:** The identity database returns the authoritative credential record.
4. **CIAM → CIAM:** CIAM verifies the supplied password against the stored hash and evaluates applicable authentication restrictions.
5. **CIAM → Identity DB:** CIAM persists the refresh-session identity and protected refresh-token verifier before issuing the session.
6. **Identity DB → CIAM:** The database confirms that the refresh session has been durably recorded.
7. **CIAM → Customer UI:** CIAM issues a signed customer-audience JWT and a protected refresh cookie. The UI keeps the access token in memory.

**Failure handling:** Invalid credentials, disabled accounts or unavailable required identity persistence prevent session issuance. Repeated failures generate security signals without exposing credential details.

---

## SEC-02

### SEC-02 — Workforce authentication

![SEC-02 — Workforce authentication](SEC-02-workforce-login.svg)

1. **Command Centre UI → CIAM:** The Command Centre initiates authentication through the secured workforce CIAM endpoint.
2. **CIAM → Identity DB:** CIAM retrieves the workforce identity, assigned roles and account restrictions.
3. **Identity DB → CIAM:** The identity database returns the authoritative workforce identity record.
4. **CIAM → CIAM:** CIAM validates credentials and verifies that the identity belongs to the workforce domain.
5. **CIAM → Identity DB:** CIAM records the refresh session with its workforce identity and audience.
6. **Identity DB → CIAM:** The identity database confirms durable session persistence.
7. **CIAM → Command Centre UI:** CIAM issues a signed workforce token containing the permitted identity and role claims.

**Failure handling:** Customer identities, invalid credentials and unauthorized workforce accounts cannot establish workforce sessions.

---

## SEC-03

### SEC-03 — Refresh-token rotation

![SEC-03 — Refresh-token rotation](SEC-03-token-renewal.svg)

1. **Browser → CIAM:** The browser sends the refresh cookie to the secured renewal endpoint. CIAM applies the applicable origin and CSRF protections.
2. **CIAM → Identity DB:** CIAM retrieves the protected refresh-token verifier and session status.
3. **Identity DB → CIAM:** The database returns expiry, revocation and token-rotation information.
4. **CIAM → CIAM:** CIAM validates the token verifier, expiry, revocation state and applicable identity restrictions.
5. **CIAM → Identity DB:** CIAM invalidates the previous refresh token and persists the replacement verifier using an atomic operation.
6. **Identity DB → CIAM:** The database confirms successful refresh-token rotation.
7. **CIAM → Browser:** CIAM issues a new access token and replacement protected refresh cookie.

**Failure handling:** Expired, revoked or reused refresh tokens are rejected. Suspected token reuse triggers applicable session revocation and security investigation.

---

## SEC-04

### SEC-04 — Session logout and revocation

**Current cybersecurity extension:** CIAM revokes session and refresh credentials; durable revocation reaches every eligible gateway. New gateways synchronize before serving; stale state restricts affected authenticated operations. See CY-03.

![SEC-04 — Session logout and revocation](SEC-04-logout.svg)

1. **Browser → CIAM:** The browser submits the authenticated logout request to CIAM.
2. **CIAM → Identity DB:** CIAM invalidates the authoritative refresh session.
3. **Identity DB → CIAM:** The database confirms that the refresh session cannot be renewed.
4. **CIAM → Browser:** CIAM returns a cookie-expiration response.
5. **Browser → Browser:** The browser removes its in-memory access token and clears the authenticated user interface.

**Failure handling:** If server-side revocation fails, local logout still removes browser credentials but the revocation failure must not be reported as confirmed. Previously issued JWTs may remain valid until expiry unless an additional revocation control applies.

---

## SEC-05

### SEC-05 — Banking access-token validation

**Current cybersecurity extension:** Local JWT/JWKS validation also checks current local revocation state. See CY-03.

![SEC-05 — Banking access-token validation](SEC-05-jwt-validation.svg)

1. **Customer UI → API Gateway:** The customer submits the banking request with the signed access token.
2. **API Gateway → API Gateway:** The Gateway validates the signature using trusted cached keys, permitted algorithms, issuer, audience, expiry and applicable claims.
3. **API Gateway → API Gateway:** The Gateway evaluates coarse authorization and applicable admission controls.
4. **API Gateway → Banking Service:** The Gateway forwards the request through the authenticated internal service boundary.
5. **Banking Service → Banking Service:** The banking service independently validates the applicable identity context and operation-level authorization.
6. **Banking Service → API Gateway:** The service returns the result only after applicable business and security checks.
7. **API Gateway → Customer UI:** The Gateway returns the authorized response to the customer.

**Failure handling:** Invalid or expired tokens receive an authentication failure. Authenticated identities lacking operation authority receive an authorization failure. Neither condition permits financial execution.

---

## SEC-06

### SEC-06 — JWKS distribution and key rotation

![SEC-06 — JWKS distribution and key rotation](SEC-06-jwks-distribution.svg)

1. **CIAM → CIAM:** CIAM maintains protected private signing material and assigns the corresponding public key identifier.
2. **Gateway → CIAM:** The Gateway retrieves the public signing-key set from the configured trusted CIAM endpoint.
3. **CIAM → Gateway:** CIAM exposes public verification keys only. Private signing keys are never distributed.
4. **Banking Service → CIAM:** The banking service independently obtains the applicable trusted verification keys.
5. **CIAM → Banking Service:** CIAM returns the public key set to the banking service.
6. **Gateway → Gateway:** The Gateway maintains a bounded trusted-key cache and refresh policy.
7. **Banking Service → Banking Service:** The banking service applies equivalent key-trust and freshness controls.

**Failure handling:** An unknown key ID may trigger a bounded refresh. If a trusted verification key cannot be established, the token is rejected. Exact key overlap, rotation and emergency revocation policies remain validation items.

---

## SEC-07

### SEC-07 — Customer resource ownership

![SEC-07 — Customer resource ownership](SEC-07-customer-resource-authorization.svg)

1. **Customer UI → Gateway:** The customer requests a resource using an authenticated customer identity.
2. **Gateway → Banking Service:** The Gateway forwards the request after applicable authentication and coarse authorization.
3. **Banking Service → Authoritative Data:** The banking service retrieves authoritative ownership information through its permitted data boundary.
4. **Authoritative Data → Banking Service:** The authoritative data boundary returns the resource owner or authorized relationship.
5. **Banking Service → Banking Service:** The service verifies that the authenticated customer may perform the requested operation.
6. **Banking Service → Gateway:** Only authorized resource information or operation results are returned.
7. **Gateway → Customer UI:** The Gateway returns the authorized result without exposing unrelated customer data.

**Failure handling:** A valid JWT does not establish ownership of an arbitrary account or payment. Unauthorized resource access is blocked and recorded without unnecessary resource disclosure.

---

## SEC-08

### SEC-08 — Privileged operational authorization

**Current cybersecurity extension:** Disruptive containment requires scoped, expiring authorization; OCS independently validates and executes allowlisted actions. See CY-07.

![SEC-08 — Privileged operational authorization](SEC-08-workforce-rbac.svg)

1. **Workforce UI → Command Centre API:** The workforce user submits an action with authenticated identity, target and justification.
2. **Command Centre API → Command Centre API:** The Command Centre Backend verifies the workforce token and required action permission.
3. **Command Centre API → Operational Control:** The backend forwards the request through the authenticated operational interface.
4. **Operational Control → Operational Control:** Operational Control independently checks authorization, readiness, concurrency and action eligibility.
5. **Operational Control → Owning Service:** Operational Control invokes the restricted owning-service operation only after required checks pass.
6. **Owning Service → Owning Service:** The owning service verifies the caller identity and permitted operation before execution.
7. **Owning Service → Operational Control:** The owning service returns the operation result for durable audit and verification.
8. **Operational Control → Command Centre API:** Operational Control returns the current action status without equating acceptance with completion.

**Failure handling:** Unauthorized actions are rejected at the applicable boundary and recorded. Administrative access does not automatically grant operational execution authority.

---

## SEC-09

### SEC-09 — Identity-service outage isolation

![SEC-09 — Identity-service outage isolation](SEC-09-ciam-outage.svg)

1. **Existing Customer → Gateway:** An existing customer submits a previously issued access token.
2. **Gateway → Gateway:** The Gateway validates the token without requiring a synchronous CIAM call.
3. **Gateway → Banking Service:** The Gateway forwards the request only if local validation and applicable security policies pass.
4. **Banking Service → Banking Service:** The service validates the identity and requested operation using available trusted evidence.
5. **Banking Service → Gateway:** Eligible existing sessions may continue normal banking operations.
6. **Existing Customer → CIAM:** New authentication and token renewal require the identity service.
7. **Existing Customer → Existing Customer:** The client handles the bounded authentication failure and does not fabricate a renewed session.

**Failure handling:** Expired tokens and tokens without sufficient trusted verification evidence are rejected. Existing-session continuity remains subject to key freshness and applicable revocation requirements.

---

## SEC-10

### SEC-10 — Customer HTTPS connection

![SEC-10 — Customer HTTPS connection](SEC-10-customer-tls.svg)

1. **Customer Browser → Secured Ingress:** The browser initiates a TLS connection to the configured banking or identity endpoint.
2. **Secured Ingress → Customer Browser:** The ingress presents its certificate and required certificate-chain information.
3. **Customer Browser → Customer Browser:** The browser verifies the trusted issuer, hostname, validity and applicable certificate constraints.
4. **Customer Browser → Secured Ingress:** The endpoints establish protected session keys through the TLS protocol.
5. **Customer Browser → Secured Ingress:** Application credentials and banking requests are transmitted only through the established protected connection.

**Failure handling:** Untrusted, expired or hostname-mismatched certificates prevent the connection. Customer browsers do not normally require client certificates. This diagram abstracts the TLS handshake rather than depicting every protocol message.

---

## SEC-11

### SEC-11 — Internal mutual TLS

**Current cybersecurity extension:** Unique certificate and private key per instance; service authorization remains independent of mTLS. See CY-04.

![SEC-11 — Internal mutual TLS](SEC-11-internal-mtls.svg)

1. **Calling Service → Receiving Service:** The calling service initiates a protected connection to the receiving service.
2. **Receiving Service → Calling Service:** The receiving service presents its trusted service certificate and requests client authentication.
3. **Calling Service → Calling Service:** The caller verifies certificate trust, validity and expected service identity.
4. **Calling Service → Receiving Service:** The calling service presents its certificate and proves possession of the corresponding private key.
5. **Receiving Service → Receiving Service:** The receiving service verifies the certificate chain, identity and applicable client-certificate constraints.
6. **Calling Service → Receiving Service:** After successful TLS negotiation, the caller sends the encrypted application request.
7. **Receiving Service → Receiving Service:** The receiving service maps the authenticated service identity to permitted application operations.

**Failure handling:** Untrusted, expired or unauthorized service identities are rejected. Successful mTLS does not replace application-level authorization.

---

## SEC-12

### SEC-12 — Internal certificate issuance

![SEC-12 — Internal certificate issuance](SEC-12-certificate-authority.svg)

1. **Authorized Administrator → Service Identity:** The administrator initiates certificate preparation for an approved service identity.
2. **Service Identity → Service Identity:** The service provisioning process generates protected private key material and a certificate signing request.
3. **Service Identity → Internal CA:** The provisioning process submits the CSR without transferring the service private key.
4. **Internal CA → Internal CA:** The internal CA validates the approved service identity and certificate constraints.
5. **Internal CA → Service Identity:** The CA returns the signed certificate and applicable public trust-chain information.
6. **Service Identity → Service Identity:** The service provisioning process installs the certificate and protected private key through restricted configuration.

**Failure handling:** Unauthorized identities or invalid certificate requests are rejected. The CA private key is protected separately and must never be committed to GitHub.

---

## SEC-13

### SEC-13 — Certificate rotation and readiness

![SEC-13 — Certificate rotation and readiness](SEC-13-certificate-rotation.svg)

1. **Administrator → Internal CA:** The administrator initiates rotation for an authorized service identity using the applicable issuance process.
2. **Internal CA → Administrator:** The CA returns the approved signed certificate.
3. **Administrator → Service Runtime:** The administrator stages protected certificate material without exposing private keys in logs or source control.
4. **Service Runtime → Service Runtime:** The runtime validates the certificate, private-key pairing, trust chain and service identity.
5. **Service Runtime → Operational Control:** The runtime reports whether the replacement can be activated safely.
6. **Operational Control → Service Runtime:** The authorized change mechanism activates the replacement using applicable rollout and readiness controls.
7. **Service Runtime → Operational Control:** The runtime reports successful authenticated connectivity or the applicable failure.

**Failure handling:** Failed certificate validation blocks activation. Rollback is permitted only to still-valid, trusted and uncompromised material. Expired or compromised credentials must not be restored.

---

## SEC-14

### SEC-14 — External payment network communication

![SEC-14 — External payment network communication](SEC-14-external-network-security.svg)

1. **Payment Adapter → Controlled Egress:** The payment adapter requests connectivity to the configured GMT or Wire network endpoint.
2. **Controlled Egress → Controlled Egress:** The egress boundary permits only authorized destinations and applicable network paths.
3. **Controlled Egress → External Network:** The egress boundary establishes the approved network path without granting general external access.
4. **Payment Adapter → External Network:** The payment adapter and external network authenticate the applicable service identities through the controlled path.
5. **Payment Adapter → External Network:** The adapter transmits the identified payment instruction through the protected session.
6. **External Network → External Network:** The network verifies the caller authority and applicable instruction identity before accepting processing.
7. **External Network → Payment Adapter:** The network returns the applicable acknowledgement or operation outcome.

**Failure handling:** Invalid destination, certificate or caller authority blocks the operation. A lost response is treated according to the uncertain-outcome recovery policy. External simulators receive no direct banking database access.

---

## SEC-15

### SEC-15 — Secret provisioning and runtime access

![SEC-15 — Secret provisioning and runtime access](SEC-15-secret-provisioning.svg)

1. **Administrator → Protected Host Storage:** The administrator places generated secrets in restricted local storage outside the tracked repository.
2. **Administrator → Compose Runtime:** The deployment configuration references the secret without embedding its value in tracked configuration.
3. **Compose Runtime → Protected Host Storage:** The Compose runtime resolves the configured local secret source.
4. **Protected Host Storage → Compose Runtime:** The host supplies the secret through the permitted local access boundary.
5. **Compose Runtime → Authorized Service:** The runtime exposes the secret only to the authorized service.
6. **Authorized Service → Authorized Service:** The service reads the required secret and prevents its exposure through logs or diagnostics.

**Failure handling:** Missing or invalid required secrets prevent the affected service from becoming ready. Host file permissions and encryption require independent validation.

---

## SEC-16

### SEC-16 — Service-owned database authorization

![SEC-16 — Service-owned database authorization](SEC-16-database-access.svg)

1. **Banking Service → Owned PostgreSQL DB:** The service connects to its owned database through the restricted network and configured TLS interface.
2. **Banking Service → Banking Service:** The client validates the trusted database certificate and expected identity.
3. **Banking Service → Owned PostgreSQL DB:** The service supplies its dedicated database credentials through the protected connection.
4. **Owned PostgreSQL DB → Owned PostgreSQL DB:** PostgreSQL verifies the identity and applicable database privileges.
5. **Banking Service → Owned PostgreSQL DB:** The service executes the authorized query or transaction using its assigned privileges.
6. **Owned PostgreSQL DB → Banking Service:** The database returns only the permitted operation result.

**Failure handling:** Invalid credentials or unauthorized privileges block database access. Services must not query another service's authoritative database directly.

---

## SEC-17

### SEC-17 — Persistent data protection

![SEC-17 — Persistent data protection](SEC-17-data-at-rest.svg)

1. **Owning Service → PostgreSQL:** The owning service submits an authorized financial or operational transaction.
2. **PostgreSQL → PostgreSQL:** PostgreSQL applies transaction, integrity and applicable durability controls.
3. **PostgreSQL → Protected Host Storage:** PostgreSQL persists data through the configured storage boundary.
4. **Protected Host Storage → Protected Host Storage:** The host storage layer provides the configured encryption-at-rest and access restrictions.
5. **Protected Host Storage → PostgreSQL:** The storage layer returns the result of the applicable persistence operation.
6. **PostgreSQL → Owning Service:** PostgreSQL returns success only after the required database durability conditions are satisfied.

**Failure handling:** Storage protection does not replace replication or financial durability. Actual host-volume encryption must be verified. The design does not claim native PostgreSQL transparent data encryption.

---

## SEC-18

### SEC-18 — Protected backup and restore

**Current cybersecurity extension:** Restore a verified trusted recovery point in isolation; reconstruct acknowledged transactions and reconcile before writes. Block if verification fails. See CY-12.

![SEC-18 — Protected backup and restore](SEC-18-encrypted-backup.svg)

1. **Authorized Administrator → Backup Process:** The administrator initiates a scoped backup using the approved procedure.
2. **Backup Process → Owned Database:** The backup process uses dedicated permissions to obtain a consistent database backup.
3. **Owned Database → Backup Process:** The database supplies the required backup records.
4. **Backup Process → Backup Process:** The backup process encrypts the artifact and records applicable integrity information.
5. **Backup Process → Protected Backup Storage:** The process stores the encrypted backup in restricted storage.
6. **Protected Backup Storage → Backup Process:** The storage boundary confirms the backup operation.
7. **Backup Process → Authorized Administrator:** The backup process reports the artifact identity and applicable verification outcome.

**Failure handling:** Unverified or failed backups are not treated as recoverable evidence. Restore requires authorization, integrity verification and reconciliation. A backup restore must not silently discard acknowledged financial records.

---

## SEC-19

### SEC-19 — Controlled service credential rotation

**Current cybersecurity extension:** Targeted revocation includes termination of existing affected connections and independent verification. See CY-08.

![SEC-19 — Controlled service credential rotation](SEC-19-credential-rotation.svg)

1. **Administrator → Credential Authority:** The administrator creates a replacement credential with the minimum required permissions.
2. **Credential Authority → Administrator:** The credential authority confirms successful provisioning through the protected administrative boundary.
3. **Administrator → Service Runtime:** The replacement secret is provisioned through the restricted runtime secret mechanism.
4. **Service Runtime → Credential Authority:** The service verifies connectivity and authorized operations using the replacement credential.
5. **Credential Authority → Service Runtime:** The credential authority confirms or rejects the replacement authentication.
6. **Service Runtime → Administrator:** The service reports readiness after the replacement is verified.
7. **Administrator → Credential Authority:** The administrator revokes the previous credential after the applicable transition conditions are met.

**Failure handling:** Failed replacement validation blocks the transition. Compromised credentials require immediate containment rather than an unrestricted overlap period.

---

## SEC-20

### SEC-20 — Security event detection

**Current cybersecurity extension:** Direct and correlated security detection, independent critical alerts and Unknown stale evidence. See CY-05 and CY-06.

![SEC-20 — Security event detection](SEC-20-security-event-detection.svg)

1. **Security Boundary → Security Boundary:** The relevant authentication, authorization or service boundary identifies the prohibited condition.
2. **Security Boundary → Security Boundary:** The owning boundary blocks the prohibited operation or applies the configured security restriction.
3. **Security Boundary → Durable Audit:** The owning boundary records the required security event through its protected audit persistence mechanism.
4. **Durable Audit → Security Boundary:** The audit boundary reports whether the required evidence has been recorded.
5. **Security Boundary → Observability:** The security boundary asynchronously emits a redacted operational signal for detection and investigation.
6. **Observability → Observability:** Observability associates the signal with applicable incidents and evaluates severity.

**Failure handling:** Telemetry failure must not permit a prohibited operation. Required durable audit failures are handled according to the applicable operation safety policy. The audit participant represents logical persistence, not an additional approved standalone service.

---

## SEC-21

### SEC-21 — Security alert escalation and investigation

![SEC-21 — Security alert escalation and investigation](SEC-21-security-escalation.svg)

1. **Observability → Observability:** The alert pipeline evaluates the security event against configured severity and correlation rules.
2. **Observability → Command Centre:** Observability publishes the sanitized alert and applicable correlation references.
3. **Command Centre → Authorized Operator:** The Command Centre delivers the alert through the authorized workforce interface.
4. **Authorized Operator → Command Centre:** The authorized user requests relevant logs, traces and protected audit references.
5. **Command Centre → Command Centre:** The backend checks the user's role and permitted evidence scope.
6. **Command Centre → Owning Service:** The backend retrieves authorized security evidence through the owning service interface.
7. **Owning Service → Command Centre:** The owning service returns only permitted and appropriately protected evidence.
8. **Command Centre → Authorized Operator:** The Command Centre presents the authorized investigation information and available operational actions.

**Failure handling:** Unauthorized evidence access is rejected and audited. Missing telemetry is marked as incomplete rather than interpreted as absence of a security incident.

---

## SEC-22

### SEC-22 — Privileged action and durable audit

![SEC-22 — Privileged action and durable audit](SEC-22-durable-audit.svg)

1. **Authorized Actor → Owning Service:** The actor submits an operation with authenticated identity, target and applicable justification.
2. **Owning Service → Owning Service:** The owning service validates the action against security and business policy.
3. **Owning Service → Authoritative Persistence:** The service records the identified action and required audit evidence before executing an eligible privileged operation.
4. **Authoritative Persistence → Owning Service:** The authoritative persistence boundary confirms the required action record.
5. **Owning Service → Owning Service:** The service executes the authorized operation using its applicable idempotency and integrity controls.
6. **Owning Service → Authoritative Persistence:** The service records the outcome and required audit evidence using the applicable transactional or recovery mechanism.
7. **Authoritative Persistence → Owning Service:** The authoritative persistence boundary confirms the recorded result.
8. **Owning Service → Observability:** The service publishes a non-authoritative operational signal without exposing sensitive audit content.

**Failure handling:** Missing required durable intent prevents privileged execution. If execution succeeds but outcome recording is interrupted, recovery verifies the original action identity rather than blindly repeating the operation.

---
