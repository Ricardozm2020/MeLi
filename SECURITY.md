# Security policy

MeLi holds personal data, so security reports are taken seriously.

## Reporting a vulnerability

Please **do not open a public issue**. Report it privately through
[GitHub security advisories](https://github.com/Ricardozm2020/MeLi/security/advisories/new).
Include what is affected, how to reproduce it, and the impact you see. You can expect a first reply within a few days.

## Scope

Especially interesting:

- Ways for context to reach another agent without passing the context gateway (bypassing approval, sensitivity levels or redaction)
- Reading memory, audit or approval data without the data key
- Tampering with the audit log without `GET /v1/audit/verify` noticing
- An ACP agent escaping the session directory through MeLi's file handlers
- The core being reachable from outside the machine with default settings

## Current limitations (known, not vulnerabilities)

- Matrix rooms are not end-to-end encrypted yet; they are as private as the homeserver
- Agents that run their own tools (for example Claude Code) can read local files directly; MeLi only controls what it puts in the prompt and what it serves over ACP
- MeLi is pre-release and has not been audited
