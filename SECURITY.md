# Security policy

MeLi holds personal data, so security reports are taken seriously.

## Reporting a vulnerability

Please **do not open a public issue**. Report it privately through
[GitHub security advisories](https://github.com/Ricardozm2020/MeLi/security/advisories/new).
Include what is affected, how to reproduce it, and the impact you see. You can expect a first reply within a few days.

## Preview boundaries

The core listens on loopback. Local programs can access the API. Only run it on a trusted single-user computer. Browser origins are restricted, but CORS does not authenticate local clients.

The personal database and journal are encrypted. The key is a separate file in the owner's data directory. Anyone with access to both can decrypt the records. The journal binds entries to their predecessors but cannot independently prove that its tail has never been removed.

Simulated results do not establish that work has been completed. No remote writes or cloud model requests are part of the personal preview.
