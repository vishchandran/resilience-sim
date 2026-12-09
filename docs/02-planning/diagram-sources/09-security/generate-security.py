from pathlib import Path
import sys

src = Path(sys.argv[1])
sections = []

def heading(value):
    sections.append(value + "\n\n")

def prose(value):
    sections.append(value.strip() + "\n\n")

def table(headers, rows):
    sections.append(
        "| " + " | ".join(headers) + " |\n"
        + "| " + " | ".join(["---"] * len(headers)) + " |\n"
        + "".join("| " + " | ".join(row) + " |\n" for row in rows)
        + "\n"
    )

def flow(code, title, participants, steps, failure):
    name = code + ".mmd"
    aliases = dict(participants)

    lines = ["sequenceDiagram"]

    for alias, label in participants:
        lines.append(f"    participant {alias} as {label}")

    for number, step in enumerate(steps, 1):
        sender, receiver, arrow, message, explanation = step
        message = message.replace(";", ",")
        lines.append(
            f"    {sender}{arrow}{receiver}: {number}. {message}"
        )

    (src / name).write_text("\n".join(lines) + "\n")

    heading("##### " + title)

    sections.append(
        f"![{title}](assets/architecture/09-security/{code}.svg)\n\n"
    )

    for number, step in enumerate(steps, 1):
        sender, receiver, arrow, message, explanation = step

        sections.append(
            f"{number}. **{aliases[sender]} → "
            f"{aliases[receiver]}:** {explanation}\n"
        )

    sections.append(
        "\n**Failure handling:** " + failure + "\n\n"
    )

heading("### 2.9 Security Architecture")

prose("""
Security controls protect customer identities, financial
operations, service communication, authoritative data
and privileged operational actions.

The architecture uses lightweight, independently
enforced security controls suitable for the local
simulation environment.

Security is not dependent solely on the API Gateway,
frontend controls or centralized observability.
""")

heading("#### 2.9.1 Identity, authentication and authorization")

table(
    ["Security boundary", "Approved design"],
    [
        ("Customer identity", "Synthetic customer identities"),
        ("Workforce identity", "Separate workforce identity domain"),
        ("Identity service", "Shared lightweight CIAM implementation"),
        ("Authentication", "Direct secured CIAM endpoint"),
        ("Access tokens", "Signed JWT with 15-minute lifetime"),
        ("Refresh tokens", "Rotating and revocable"),
        ("Password storage", "Argon2id password hashing"),
        ("Browser access token", "In-memory storage"),
        ("Browser refresh token", "Secure HttpOnly cookie"),
        ("Token verification", "Local JWT and cached JWKS validation"),
        ("Authorization", "Gateway and service-level enforcement"),
        ("Service identity", "Independent scoped service credentials"),
    ]
)

prose("""
Customer and workforce identities use distinct token
audiences and authorization policies.

A customer access token must not authorize workforce
operations.

A workforce identity does not automatically receive
customer payment authority.
""")

flow(
    "SEC-01-customer-login",
    "SEC-01 — Customer authentication",
    [
        ("U", "Customer UI"),
        ("I", "CIAM"),
        ("D", "Identity DB")
    ],
    [
        ("U","I","->>","Submit credentials over HTTPS",
         "The customer UI submits credentials directly to the secured CIAM endpoint. CIAM owns authentication."),
        ("I","D","->>","Retrieve identity and credential hash",
         "CIAM retrieves the customer identity, account status and stored Argon2id credential hash using scoped database access."),
        ("D","I","-->>","Return identity record",
         "The identity database returns the authoritative credential record."),
        ("I","I","->>","Validate credentials and account status",
         "CIAM verifies the supplied password against the stored hash and evaluates applicable authentication restrictions."),
        ("I","D","->>","Persist refresh session",
         "CIAM persists the refresh-session identity and protected refresh-token verifier before issuing the session."),
        ("D","I","-->>","Confirm session persistence",
         "The database confirms that the refresh session has been durably recorded."),
        ("I","U","-->>","Issue access and refresh tokens",
         "CIAM issues a signed customer-audience JWT and a protected refresh cookie. The UI keeps the access token in memory.")
    ],
    "Invalid credentials, disabled accounts or unavailable "
    "required identity persistence prevent session issuance. "
    "Repeated failures generate security signals without "
    "exposing credential details."
)

flow(
    "SEC-02-workforce-login",
    "SEC-02 — Workforce authentication",
    [
        ("U","Command Centre UI"),
        ("I","CIAM"),
        ("D","Identity DB")
    ],
    [
        ("U","I","->>","Submit workforce credentials",
         "The Command Centre initiates authentication through the secured workforce CIAM endpoint."),
        ("I","D","->>","Retrieve workforce identity and roles",
         "CIAM retrieves the workforce identity, assigned roles and account restrictions."),
        ("D","I","-->>","Return workforce identity",
         "The identity database returns the authoritative workforce identity record."),
        ("I","I","->>","Validate credentials and workforce policy",
         "CIAM validates credentials and verifies that the identity belongs to the workforce domain."),
        ("I","D","->>","Persist workforce refresh session",
         "CIAM records the refresh session with its workforce identity and audience."),
        ("D","I","-->>","Confirm persistence",
         "The identity database confirms durable session persistence."),
        ("I","U","-->>","Issue workforce-audience token",
         "CIAM issues a signed workforce token containing the permitted identity and role claims.")
    ],
    "Customer identities, invalid credentials and unauthorized "
    "workforce accounts cannot establish workforce sessions."
)

flow(
    "SEC-03-token-renewal",
    "SEC-03 — Refresh-token rotation",
    [
        ("U","Browser"),
        ("I","CIAM"),
        ("D","Identity DB")
    ],
    [
        ("U","I","->>","Submit protected refresh cookie",
         "The browser sends the refresh cookie to the secured renewal endpoint. CIAM applies the applicable origin and CSRF protections."),
        ("I","D","->>","Retrieve refresh-session state",
         "CIAM retrieves the protected refresh-token verifier and session status."),
        ("D","I","-->>","Return session state",
         "The database returns expiry, revocation and token-rotation information."),
        ("I","I","->>","Validate refresh token and session",
         "CIAM validates the token verifier, expiry, revocation state and applicable identity restrictions."),
        ("I","D","->>","Atomically rotate refresh token",
         "CIAM invalidates the previous refresh token and persists the replacement verifier using an atomic operation."),
        ("D","I","-->>","Confirm rotation",
         "The database confirms successful refresh-token rotation."),
        ("I","U","-->>","Return renewed access token",
         "CIAM issues a new access token and replacement protected refresh cookie.")
    ],
    "Expired, revoked or reused refresh tokens are rejected. "
    "Suspected token reuse triggers applicable session "
    "revocation and security investigation."
)

flow(
    "SEC-04-logout",
    "SEC-04 — Session logout and revocation",
    [
        ("U","Browser"),
        ("I","CIAM"),
        ("D","Identity DB")
    ],
    [
        ("U","I","->>","Request logout",
         "The browser submits the authenticated logout request to CIAM."),
        ("I","D","->>","Revoke refresh session",
         "CIAM invalidates the authoritative refresh session."),
        ("D","I","-->>","Confirm revocation",
         "The database confirms that the refresh session cannot be renewed."),
        ("I","U","-->>","Clear refresh cookie",
         "CIAM returns a cookie-expiration response."),
        ("U","U","->>","Remove local access token",
         "The browser removes its in-memory access token and clears the authenticated user interface.")
    ],
    "If server-side revocation fails, local logout still "
    "removes browser credentials but the revocation failure "
    "must not be reported as confirmed. Previously issued "
    "JWTs may remain valid until expiry unless an additional "
    "revocation control applies."
)

flow(
    "SEC-05-jwt-validation",
    "SEC-05 — Banking access-token validation",
    [
        ("U","Customer UI"),
        ("G","API Gateway"),
        ("P","Banking Service")
    ],
    [
        ("U","G","->>","Banking request with JWT",
         "The customer submits the banking request with the signed access token."),
        ("G","G","->>","Validate signature and token claims",
         "The Gateway validates the signature using trusted cached keys, permitted algorithms, issuer, audience, expiry and applicable claims."),
        ("G","G","->>","Apply gateway access policy",
         "The Gateway evaluates coarse authorization and applicable admission controls."),
        ("G","P","->>","Forward authorized request",
         "The Gateway forwards the request through the authenticated internal service boundary."),
        ("P","P","->>","Validate identity and operation authority",
         "The banking service independently validates the applicable identity context and operation-level authorization."),
        ("P","G","-->>","Return authorized operation result",
         "The service returns the result only after applicable business and security checks."),
        ("G","U","-->>","Return banking response",
         "The Gateway returns the authorized response to the customer.")
    ],
    "Invalid or expired tokens receive an authentication "
    "failure. Authenticated identities lacking operation "
    "authority receive an authorization failure. Neither "
    "condition permits financial execution."
)

flow(
    "SEC-06-jwks-distribution",
    "SEC-06 — JWKS distribution and key rotation",
    [
        ("I","CIAM"),
        ("G","Gateway"),
        ("P","Banking Service")
    ],
    [
        ("I","I","->>","Prepare signing key and key ID",
         "CIAM maintains protected private signing material and assigns the corresponding public key identifier."),
        ("G","I","->>","Retrieve trusted JWKS",
         "The Gateway retrieves the public signing-key set from the configured trusted CIAM endpoint."),
        ("I","G","-->>","Return public signing keys",
         "CIAM exposes public verification keys only. Private signing keys are never distributed."),
        ("P","I","->>","Retrieve trusted JWKS",
         "The banking service independently obtains the applicable trusted verification keys."),
        ("I","P","-->>","Return public signing keys",
         "CIAM returns the public key set to the banking service."),
        ("G","G","->>","Cache and validate key freshness",
         "The Gateway maintains a bounded trusted-key cache and refresh policy."),
        ("P","P","->>","Cache and validate key freshness",
         "The banking service applies equivalent key-trust and freshness controls.")
    ],
    "An unknown key ID may trigger a bounded refresh. "
    "If a trusted verification key cannot be established, "
    "the token is rejected. Exact key overlap, rotation "
    "and emergency revocation policies remain validation items."
)

flow(
    "SEC-07-customer-resource-authorization",
    "SEC-07 — Customer resource ownership",
    [
        ("U","Customer UI"),
        ("G","Gateway"),
        ("P","Banking Service"),
        ("D","Authoritative Data")
    ],
    [
        ("U","G","->>","Request account or payment resource",
         "The customer requests a resource using an authenticated customer identity."),
        ("G","P","->>","Forward validated identity and request",
         "The Gateway forwards the request after applicable authentication and coarse authorization."),
        ("P","D","->>","Resolve resource ownership",
         "The banking service retrieves authoritative ownership information through its permitted data boundary."),
        ("D","P","-->>","Return ownership evidence",
         "The authoritative data boundary returns the resource owner or authorized relationship."),
        ("P","P","->>","Compare identity and resource authority",
         "The service verifies that the authenticated customer may perform the requested operation."),
        ("P","G","-->>","Return permitted resource result",
         "Only authorized resource information or operation results are returned."),
        ("G","U","-->>","Return customer response",
         "The Gateway returns the authorized result without exposing unrelated customer data.")
    ],
    "A valid JWT does not establish ownership of an arbitrary "
    "account or payment. Unauthorized resource access is "
    "blocked and recorded without unnecessary resource disclosure."
)

flow(
    "SEC-08-workforce-rbac",
    "SEC-08 — Privileged operational authorization",
    [
        ("U","Workforce UI"),
        ("C","Command Centre API"),
        ("O","Operational Control"),
        ("S","Owning Service")
    ],
    [
        ("U","C","->>","Request operational action",
         "The workforce user submits an action with authenticated identity, target and justification."),
        ("C","C","->>","Validate workforce audience and role",
         "The Command Centre Backend verifies the workforce token and required action permission."),
        ("C","O","->>","Forward authorized action request",
         "The backend forwards the request through the authenticated operational interface."),
        ("O","O","->>","Validate action policy and safety",
         "Operational Control independently checks authorization, readiness, concurrency and action eligibility."),
        ("O","S","->>","Invoke permitted recovery operation",
         "Operational Control invokes the restricted owning-service operation only after required checks pass."),
        ("S","S","->>","Enforce service-level authorization",
         "The owning service verifies the caller identity and permitted operation before execution."),
        ("S","O","-->>","Return authoritative outcome",
         "The owning service returns the operation result for durable audit and verification."),
        ("O","C","-->>","Return action status",
         "Operational Control returns the current action status without equating acceptance with completion.")
    ],
    "Unauthorized actions are rejected at the applicable "
    "boundary and recorded. Administrative access does "
    "not automatically grant operational execution authority."
)

table(
    ["Role", "Permitted scope", "Explicit restrictions"],
    [
        ("Customer", "Own accounts and payments", "No workforce or infrastructure access"),
        ("Observer", "Authorized operational viewing and investigation", "No operational execution"),
        ("Operator", "Authorized traffic, experiments, scaling and recovery", "No direct balance modification"),
        ("Administrator", "Authorized configuration and access administration", "Not automatically an Operator"),
    ]
)

flow(
    "SEC-09-ciam-outage",
    "SEC-09 — Identity-service outage isolation",
    [
        ("U","Existing Customer"),
        ("G","Gateway"),
        ("P","Banking Service"),
        ("I","CIAM")
    ],
    [
        ("U","G","->>","Request with existing access token",
         "An existing customer submits a previously issued access token."),
        ("G","G","->>","Validate locally using trusted keys",
         "The Gateway validates the token without requiring a synchronous CIAM call."),
        ("G","P","->>","Forward eligible banking request",
         "The Gateway forwards the request only if local validation and applicable security policies pass."),
        ("P","P","->>","Enforce service authorization",
         "The service validates the identity and requested operation using available trusted evidence."),
        ("P","G","-->>","Return operation result",
         "Eligible existing sessions may continue normal banking operations."),
        ("U","I","->>","Attempt new login or renewal",
         "New authentication and token renewal require the identity service."),
        ("U","U","->>","Handle unavailable identity endpoint",
         "The client handles the bounded authentication failure and does not fabricate a renewed session.")
    ],
    "Expired tokens and tokens without sufficient trusted "
    "verification evidence are rejected. Existing-session "
    "continuity remains subject to key freshness and applicable "
    "revocation requirements."
)

heading("#### 2.9.2 Network security and service communication")

prose("""
Docker network segmentation represents logical enterprise
security zones.

Customer ingress, private banking services, restricted
data resources, external payment integration and
operational management have distinct access boundaries.

The simulation does not claim implementation of physical
enterprise firewalls or carrier-grade DDoS protection.
""")

table(
    ["Boundary", "Security control"],
    [
        ("Customer ingress", "HTTPS, ingress validation and simulated edge controls"),
        ("Customer authentication", "Direct secured CIAM endpoint"),
        ("Internal services", "mTLS and scoped service authorization"),
        ("Data services", "TLS, dedicated credentials and restricted networks"),
        ("External integration", "Controlled egress and authenticated endpoints"),
        ("Operational management", "Restricted interfaces and workforce authorization"),
    ]
)

flow(
    "SEC-10-customer-tls",
    "SEC-10 — Customer HTTPS connection",
    [
        ("U","Customer Browser"),
        ("E","Secured Ingress")
    ],
    [
        ("U","E","->>","Initiate TLS connection",
         "The browser initiates a TLS connection to the configured banking or identity endpoint."),
        ("E","U","-->>","Present server certificate",
         "The ingress presents its certificate and required certificate-chain information."),
        ("U","U","->>","Validate trust and server identity",
         "The browser verifies the trusted issuer, hostname, validity and applicable certificate constraints."),
        ("U","E","->>","Complete TLS negotiation",
         "The endpoints establish protected session keys through the TLS protocol."),
        ("U","E","->>","Send encrypted HTTPS request",
         "Application credentials and banking requests are transmitted only through the established protected connection.")
    ],
    "Untrusted, expired or hostname-mismatched certificates "
    "prevent the connection. Customer browsers do not normally "
    "require client certificates. This diagram abstracts "
    "the TLS handshake rather than depicting every protocol message."
)

flow(
    "SEC-11-internal-mtls",
    "SEC-11 — Internal mutual TLS",
    [
        ("A","Calling Service"),
        ("B","Receiving Service")
    ],
    [
        ("A","B","->>","Initiate mutually authenticated TLS",
         "The calling service initiates a protected connection to the receiving service."),
        ("B","A","-->>","Present server certificate",
         "The receiving service presents its trusted service certificate and requests client authentication."),
        ("A","A","->>","Validate receiving service identity",
         "The caller verifies certificate trust, validity and expected service identity."),
        ("A","B","->>","Present client certificate proof",
         "The calling service presents its certificate and proves possession of the corresponding private key."),
        ("B","B","->>","Validate calling service identity",
         "The receiving service verifies the certificate chain, identity and applicable client-certificate constraints."),
        ("A","B","->>","Send protected service request",
         "After successful TLS negotiation, the caller sends the encrypted application request."),
        ("B","B","->>","Authorize requested operation",
         "The receiving service maps the authenticated service identity to permitted application operations.")
    ],
    "Untrusted, expired or unauthorized service identities "
    "are rejected. Successful mTLS does not replace "
    "application-level authorization."
)

flow(
    "SEC-12-certificate-authority",
    "SEC-12 — Internal certificate issuance",
    [
        ("A","Authorized Administrator"),
        ("S","Service Identity"),
        ("C","Internal CA")
    ],
    [
        ("A","S","->>","Authorize service certificate preparation",
         "The administrator initiates certificate preparation for an approved service identity."),
        ("S","S","->>","Generate private key and CSR",
         "The service provisioning process generates protected private key material and a certificate signing request."),
        ("S","C","->>","Submit CSR for approved identity",
         "The provisioning process submits the CSR without transferring the service private key."),
        ("C","C","->>","Validate issuance policy",
         "The internal CA validates the approved service identity and certificate constraints."),
        ("C","S","-->>","Return signed certificate",
         "The CA returns the signed certificate and applicable public trust-chain information."),
        ("S","S","->>","Install protected identity material",
         "The service provisioning process installs the certificate and protected private key through restricted configuration.")
    ],
    "Unauthorized identities or invalid certificate requests "
    "are rejected. The CA private key is protected separately "
    "and must never be committed to GitHub."
)

flow(
    "SEC-13-certificate-rotation",
    "SEC-13 — Certificate rotation and readiness",
    [
        ("A","Administrator"),
        ("C","Internal CA"),
        ("S","Service Runtime"),
        ("O","Operational Control")
    ],
    [
        ("A","C","->>","Request approved replacement certificate",
         "The administrator initiates rotation for an authorized service identity using the applicable issuance process."),
        ("C","A","-->>","Return replacement certificate",
         "The CA returns the approved signed certificate."),
        ("A","S","->>","Stage replacement identity material",
         "The administrator stages protected certificate material without exposing private keys in logs or source control."),
        ("S","S","->>","Validate certificate and key pairing",
         "The runtime validates the certificate, private-key pairing, trust chain and service identity."),
        ("S","O","-->>","Report replacement readiness",
         "The runtime reports whether the replacement can be activated safely."),
        ("O","S","->>","Activate through controlled change",
         "The authorized change mechanism activates the replacement using applicable rollout and readiness controls."),
        ("S","O","-->>","Return post-change health evidence",
         "The runtime reports successful authenticated connectivity or the applicable failure.")
    ],
    "Failed certificate validation blocks activation. "
    "Rollback is permitted only to still-valid, trusted "
    "and uncompromised material. Expired or compromised "
    "credentials must not be restored."
)

flow(
    "SEC-14-external-network-security",
    "SEC-14 — External payment network communication",
    [
        ("P","Payment Adapter"),
        ("E","Controlled Egress"),
        ("N","External Network")
    ],
    [
        ("P","E","->>","Request approved external destination",
         "The payment adapter requests connectivity to the configured GMT or Wire network endpoint."),
        ("E","E","->>","Validate egress destination policy",
         "The egress boundary permits only authorized destinations and applicable network paths."),
        ("E","N","->>","Establish permitted connection",
         "The egress boundary establishes the approved network path without granting general external access."),
        ("P","N","->>","Establish authenticated TLS session",
         "The payment adapter and external network authenticate the applicable service identities through the controlled path."),
        ("P","N","->>","Submit authorized payment instruction",
         "The adapter transmits the identified payment instruction through the protected session."),
        ("N","N","->>","Validate caller and instruction identity",
         "The network verifies the caller authority and applicable instruction identity before accepting processing."),
        ("N","P","-->>","Return authenticated network outcome",
         "The network returns the applicable acknowledgement or operation outcome.")
    ],
    "Invalid destination, certificate or caller authority "
    "blocks the operation. A lost response is treated "
    "according to the uncertain-outcome recovery policy. "
    "External simulators receive no direct banking database access."
)

heading("#### 2.9.3 Secrets, data protection and credential management")

prose("""
The approved architecture uses simplified local secret
management rather than a dedicated Vault, KMS or HSM.

Docker Compose secrets, restricted host storage, scoped
credentials, protected certificate material and encrypted
backups provide the applicable simulation controls.

Docker Compose secrets alone do not establish encrypted
host storage or enterprise-grade secret management.
""")

flow(
    "SEC-15-secret-provisioning",
    "SEC-15 — Secret provisioning and runtime access",
    [
        ("A","Administrator"),
        ("H","Protected Host Storage"),
        ("C","Compose Runtime"),
        ("S","Authorized Service")
    ],
    [
        ("A","H","->>","Provision protected secret material",
         "The administrator places generated secrets in restricted local storage outside the tracked repository."),
        ("A","C","->>","Configure service secret reference",
         "The deployment configuration references the secret without embedding its value in tracked configuration."),
        ("C","H","->>","Resolve permitted secret source",
         "The Compose runtime resolves the configured local secret source."),
        ("H","C","-->>","Provide protected secret material",
         "The host supplies the secret through the permitted local access boundary."),
        ("C","S","->>","Mount service-scoped secret",
         "The runtime exposes the secret only to the authorized service."),
        ("S","S","->>","Read secret without logging value",
         "The service reads the required secret and prevents its exposure through logs or diagnostics.")
    ],
    "Missing or invalid required secrets prevent the affected "
    "service from becoming ready. Host file permissions "
    "and encryption require independent validation."
)

flow(
    "SEC-16-database-access",
    "SEC-16 — Service-owned database authorization",
    [
        ("S","Banking Service"),
        ("D","Owned PostgreSQL DB")
    ],
    [
        ("S","D","->>","Establish protected database connection",
         "The service connects to its owned database through the restricted network and configured TLS interface."),
        ("S","S","->>","Validate database server identity",
         "The client validates the trusted database certificate and expected identity."),
        ("S","D","->>","Authenticate scoped database identity",
         "The service supplies its dedicated database credentials through the protected connection."),
        ("D","D","->>","Validate credentials and privileges",
         "PostgreSQL verifies the identity and applicable database privileges."),
        ("S","D","->>","Execute permitted data operation",
         "The service executes the authorized query or transaction using its assigned privileges."),
        ("D","S","-->>","Return authorized result",
         "The database returns only the permitted operation result.")
    ],
    "Invalid credentials or unauthorized privileges block "
    "database access. Services must not query another "
    "service's authoritative database directly."
)

flow(
    "SEC-17-data-at-rest",
    "SEC-17 — Persistent data protection",
    [
        ("S","Owning Service"),
        ("D","PostgreSQL"),
        ("V","Protected Host Storage")
    ],
    [
        ("S","D","->>","Submit authorized durable transaction",
         "The owning service submits an authorized financial or operational transaction."),
        ("D","D","->>","Validate constraints and commit policy",
         "PostgreSQL applies transaction, integrity and applicable durability controls."),
        ("D","V","->>","Persist database and WAL records",
         "PostgreSQL persists data through the configured storage boundary."),
        ("V","V","->>","Apply configured storage protection",
         "The host storage layer provides the configured encryption-at-rest and access restrictions."),
        ("V","D","-->>","Return storage operation result",
         "The storage layer returns the result of the applicable persistence operation."),
        ("D","S","-->>","Return eligible commit result",
         "PostgreSQL returns success only after the required database durability conditions are satisfied.")
    ],
    "Storage protection does not replace replication or "
    "financial durability. Actual host-volume encryption "
    "must be verified. The design does not claim native "
    "PostgreSQL transparent data encryption."
)

flow(
    "SEC-18-encrypted-backup",
    "SEC-18 — Protected backup and restore",
    [
        ("A","Authorized Administrator"),
        ("D","Owned Database"),
        ("B","Backup Process"),
        ("V","Protected Backup Storage")
    ],
    [
        ("A","B","->>","Authorize backup operation",
         "The administrator initiates a scoped backup using the approved procedure."),
        ("B","D","->>","Read consistent backup data",
         "The backup process uses dedicated permissions to obtain a consistent database backup."),
        ("D","B","-->>","Return backup data",
         "The database supplies the required backup records."),
        ("B","B","->>","Encrypt and verify backup",
         "The backup process encrypts the artifact and records applicable integrity information."),
        ("B","V","->>","Persist encrypted backup",
         "The process stores the encrypted backup in restricted storage."),
        ("V","B","-->>","Confirm backup persistence",
         "The storage boundary confirms the backup operation."),
        ("B","A","-->>","Return backup verification evidence",
         "The backup process reports the artifact identity and applicable verification outcome.")
    ],
    "Unverified or failed backups are not treated as "
    "recoverable evidence. Restore requires authorization, "
    "integrity verification and reconciliation. A backup "
    "restore must not silently discard acknowledged financial records."
)

flow(
    "SEC-19-credential-rotation",
    "SEC-19 — Controlled service credential rotation",
    [
        ("A","Administrator"),
        ("D","Credential Authority"),
        ("S","Service Runtime")
    ],
    [
        ("A","D","->>","Provision replacement scoped credential",
         "The administrator creates a replacement credential with the minimum required permissions."),
        ("D","A","-->>","Confirm replacement identity",
         "The credential authority confirms successful provisioning through the protected administrative boundary."),
        ("A","S","->>","Stage replacement secret reference",
         "The replacement secret is provisioned through the restricted runtime secret mechanism."),
        ("S","D","->>","Validate replacement authentication",
         "The service verifies connectivity and authorized operations using the replacement credential."),
        ("D","S","-->>","Return validation result",
         "The credential authority confirms or rejects the replacement authentication."),
        ("S","A","-->>","Report successful transition",
         "The service reports readiness after the replacement is verified."),
        ("A","D","->>","Revoke superseded credential",
         "The administrator revokes the previous credential after the applicable transition conditions are met.")
    ],
    "Failed replacement validation blocks the transition. "
    "Compromised credentials require immediate containment "
    "rather than an unrestricted overlap period."
)

table(
    ["Protection area", "Required treatment"],
    [
        ("Passwords", "Argon2id hashing"),
        ("Refresh tokens", "Protected verifier and rotation"),
        ("Private signing keys", "Restricted local secret storage"),
        ("Service private keys", "Scoped protected access"),
        ("Database credentials", "Dedicated identities and least privilege"),
        ("Messaging", "TLS and scoped queue permissions"),
        ("Persistent data", "Verified host storage protection"),
        ("Backups", "Encryption and integrity verification"),
        ("Telemetry", "Redaction and authorized access"),
        ("Financial records", "Append-only financial posting history"),
        ("GitHub", "Secret scanning and exclusion controls"),
    ]
)

prose("""
Private keys, passwords, access tokens, refresh tokens,
runtime databases and secret-bearing configuration must
not be committed to GitHub.

Configuration templates, synthetic data generators and
approved non-secret provisioning scripts may be retained
in source control.
""")

heading("#### 2.9.4 Security monitoring, investigation and audit")

flow(
    "SEC-20-security-event-detection",
    "SEC-20 — Security event detection",
    [
        ("S","Security Boundary"),
        ("A","Durable Audit"),
        ("O","Observability")
    ],
    [
        ("S","S","->>","Detect security policy violation",
         "The relevant authentication, authorization or service boundary identifies the prohibited condition."),
        ("S","S","->>","Enforce security decision",
         "The owning boundary blocks the prohibited operation or applies the configured security restriction."),
        ("S","A","->>","Persist required audit evidence",
         "The owning boundary records the required security event through its protected audit persistence mechanism."),
        ("A","S","-->>","Return audit persistence result",
         "The audit boundary reports whether the required evidence has been recorded."),
        ("S","O","-)","Publish sanitized security signal",
         "The security boundary asynchronously emits a redacted operational signal for detection and investigation."),
        ("O","O","->>","Correlate and classify event",
         "Observability associates the signal with applicable incidents and evaluates severity.")
    ],
    "Telemetry failure must not permit a prohibited "
    "operation. Required durable audit failures are handled "
    "according to the applicable operation safety policy. "
    "The audit participant represents logical persistence, "
    "not an additional approved standalone service."
)

flow(
    "SEC-21-security-escalation",
    "SEC-21 — Security alert escalation and investigation",
    [
        ("O","Observability"),
        ("C","Command Centre"),
        ("U","Authorized Operator"),
        ("S","Owning Service")
    ],
    [
        ("O","O","->>","Evaluate security severity and scope",
         "The alert pipeline evaluates the security event against configured severity and correlation rules."),
        ("O","C","-)","Publish classified security alert",
         "Observability publishes the sanitized alert and applicable correlation references."),
        ("C","U","-)","Push security alert",
         "The Command Centre delivers the alert through the authorized workforce interface."),
        ("U","C","->>","Request investigation evidence",
         "The authorized user requests relevant logs, traces and protected audit references."),
        ("C","C","->>","Validate investigation permissions",
         "The backend checks the user's role and permitted evidence scope."),
        ("C","S","->>","Retrieve permitted authoritative evidence",
         "The backend retrieves authorized security evidence through the owning service interface."),
        ("S","C","-->>","Return restricted evidence",
         "The owning service returns only permitted and appropriately protected evidence."),
        ("C","U","-->>","Present investigation context",
         "The Command Centre presents the authorized investigation information and available operational actions.")
    ],
    "Unauthorized evidence access is rejected and audited. "
    "Missing telemetry is marked as incomplete rather than "
    "interpreted as absence of a security incident."
)

flow(
    "SEC-22-durable-audit",
    "SEC-22 — Privileged action and durable audit",
    [
        ("U","Authorized Actor"),
        ("S","Owning Service"),
        ("D","Authoritative Persistence"),
        ("O","Observability")
    ],
    [
        ("U","S","->>","Submit identified privileged operation",
         "The actor submits an operation with authenticated identity, target and applicable justification."),
        ("S","S","->>","Validate authorization and safety",
         "The owning service validates the action against security and business policy."),
        ("S","D","->>","Persist action intent and required audit",
         "The service records the identified action and required audit evidence before executing an eligible privileged operation."),
        ("D","S","-->>","Confirm durable intent",
         "The authoritative persistence boundary confirms the required action record."),
        ("S","S","->>","Execute permitted operation",
         "The service executes the authorized operation using its applicable idempotency and integrity controls."),
        ("S","D","->>","Persist authoritative outcome",
         "The service records the outcome and required audit evidence using the applicable transactional or recovery mechanism."),
        ("D","S","-->>","Confirm outcome persistence",
         "The authoritative persistence boundary confirms the recorded result."),
        ("S","O","-)","Publish sanitized operational signal",
         "The service publishes a non-authoritative operational signal without exposing sensitive audit content.")
    ],
    "Missing required durable intent prevents privileged "
    "execution. If execution succeeds but outcome recording "
    "is interrupted, recovery verifies the original action "
    "identity rather than blindly repeating the operation."
)

heading("##### Security severity model")

table(
    ["Event", "Initial priority", "Treatment"],
    [
        ("Financial integrity violation", "P0", "Immediate containment and investigation"),
        ("Mandatory screening bypass", "P0", "Immediate containment"),
        ("Repeated authentication failures", "P1", "Correlate and investigate"),
        ("Unauthorized customer resource access", "P1", "Block and investigate"),
        ("Unauthorized privileged operation", "P1", "Block and investigate"),
        ("Expired service certificate", "P1", "Reject connection and assess impact"),
        ("Certificate approaching expiry", "P2", "Initiate controlled rotation"),
        ("Individual invalid JWT", "P3", "Reject and record"),
    ]
)

prose("""
Severity may escalate according to observed volume,
affected scope, financial exposure and integrity risk.

The approved observability architecture provides
security signal collection and alerting.

No separate enterprise SIEM platform is introduced.
""")

heading("##### Durable audit coverage")

table(
    ["Audit domain", "Required coverage"],
    [
        ("Identity", "Authentication, renewal, logout and access administration"),
        ("Authorization", "Prohibited resource and privileged operations"),
        ("Screening", "Compliance, fraud and enhanced-risk decisions"),
        ("Financial operations", "Reservations, debits, settlement and compensation"),
        ("Recovery", "Retries, reconciliation and controlled replay"),
        ("Infrastructure", "Scaling, database promotion, failover and failback"),
        ("Experiments", "Authorization, injection, termination and evidence"),
        ("Configuration", "Versioned changes and operational overrides"),
        ("Assurance", "Investigation, recovery validation and incident closure"),
    ]
)

table(
    ["Audit field", "Purpose"],
    [
        ("Actor or policy identity", "Identify the initiating authority"),
        ("Action identity", "Correlate and deduplicate operations"),
        ("Action and target", "Establish what was requested"),
        ("Timestamp", "Establish event chronology"),
        ("Authorization decision", "Establish applicable permission"),
        ("Justification", "Record operational reason where required"),
        ("Outcome", "Record authoritative execution result"),
        ("Correlation references", "Connect supporting transaction and incident evidence"),
    ]
)

prose("""
Required audit records are durable, append-only and
restricted through the applicable service-owned
persistence boundary.

Routine telemetry retention must not delete required
security, financial or operational audit evidence.

Audit durability and authorized retrieval remain
independent of ordinary log availability.

The exact persistent storage allocation and replication
mechanism for operational audit records must be
resolved against the approved recovery-point requirements.
""")

heading("##### Security architecture validation register")

table(
    ["Reference", "Outstanding validation"],
    [
        ("SEC-V01", "Customer and workforce identity separation"),
        ("SEC-V02", "Credential validation and protected password storage"),
        ("SEC-V03", "Refresh rotation, replay detection and logout"),
        ("SEC-V04", "JWT verification and JWKS freshness"),
        ("SEC-V05", "Signing-key rotation and emergency revocation"),
        ("SEC-V06", "Customer resource ownership and isolation"),
        ("SEC-V07", "Workforce role and privileged action enforcement"),
        ("SEC-V08", "CIAM outage and existing-session continuity"),
        ("SEC-V09", "Customer TLS and internal mutual TLS"),
        ("SEC-V10", "Certificate issuance, rotation and readiness"),
        ("SEC-V11", "External integration and network segmentation"),
        ("SEC-V12", "Scoped secret provisioning and host permissions"),
        ("SEC-V13", "Database and messaging authorization"),
        ("SEC-V14", "Host encryption and protected backups"),
        ("SEC-V15", "Credential rotation and revocation"),
        ("SEC-V16", "Security monitoring and alert escalation"),
        ("SEC-V17", "Durable audit and evidence preservation"),
        ("SEC-V18", "Secret scanning and repository exclusion"),
        ("SEC-V19", "Browser cookie, origin and CSRF controls"),
        ("SEC-V20", "Security overhead under target workload"),
    ]
)

prose("""
Critical security and financial-integrity requirements
cannot be waived to achieve performance or delivery
targets.

All security flows are design-level interaction
specifications. They are not evidence of implemented
or tested security controls.

---
""")

output = src / "section-2.9.md"
output.write_text("".join(sections))

files = list(src.glob("SEC-*.mmd"))
assert len(files) == 22, f"Expected 22 sources, found {len(files)}"

print("Generated 22 security diagram sources.")
print("Generated matching numbered security explanations.")
