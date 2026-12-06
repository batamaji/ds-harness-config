# Rules of engagement: <client / target>

For client work this file is the authorization record, not a formality. The threat model
says what counts as a bug; this says what you are allowed to do while finding it.
Do not run active testing before every section is filled.

## Authorization

- Client legal entity:
- Signed authorization reference (SOW / engagement letter / date):
- Authorized signatory and contact:
- Testing window (dates, times, time zone):
- Emergency stop contact and procedure:

## Scope — in

Hosts, IP ranges, domains, applications, repositories, and accounts. Be literal.

| Asset | Type | Notes |
|---|---|---|
| | | |

## Scope — out

Anything not in the list above is out of scope by default. State the ones people get wrong:

- Production data modification:
- Denial of service / load testing:
- Social engineering, phishing, physical:
- Third-party dependencies and SaaS providers:
- Shared infrastructure or other tenants:

## Allowed techniques

- Automated scanning (which tools, rate limits):
- Exploitation and proof-of-concept execution:
- Credential use and privilege escalation:
- Lateral movement:
- Data exfiltration (usually "minimum necessary, then delete"):

## Data handling

- What client data may be copied off the target, and where it may live:
- Encryption at rest requirements for evidence:
- Retention and destruction schedule:
- Whether an AI agent may see the data, and under what conditions:

## Reporting

- Severity scale and who adjudicates:
- Draft review before submission:
- Disclosure timeline and embargo:
- Who receives findings, and through which channel:

## Known context

- Prior audits and their reports:
- Known findings and accepted risks (skip these):
- Client-side constraints (frozen branches, no writes to the repo, staging only):

## Agent-specific rules

What the agent may do unattended versus what needs a human in the loop:

- May run: read-only reconnaissance, static analysis, local fuzzing
- Must ask first: anything that writes to a client host, sends requests to production,
  or leaves the engagement boundary
- Must never: exfiltrate data, modify client source, or touch out-of-scope assets
