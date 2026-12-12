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

## Local execution and disclosure

Treat objectives and acceptance criteria as shareable. Use private notes for personal context. The broker filters known sensitive patterns. A pattern filter cannot identify every secret. Select only files you intend to share with the displayed local role. Approval covers the displayed version and action only.

The source preview uses macOS sandbox-exec with an isolated standalone Python interpreter, an empty credential environment, a read-only flat snapshot, dedicated temporary output, network denial and CPU, time, descriptor and file-size limits. The interpreter reads system resources and its own installation. The OS profile depends on macOS support. The process has no independent memory quota. Test code can affect its own unittest output. Use trusted, small samples. A receipt describes the observed command and does not prove arbitrary code safe. Frozen builds and unsupported hosts report execution unavailable.

Background mode is opt-in. Watch only trusted directories. A configured public GitHub PR permits anonymous reads of that PR and its reviews only. Auto checks rotate at most once per 15 minutes across the workspace. Requests and outcomes enter the local encrypted journal. GitHub can observe the target, IP address and request timing. Review bodies do not enter the workspace. Removing the source stops future checks and retains local history.

The CLI communicates with the running owner over a private Unix socket. Workspace files, CLI output, command history and screen contents can expose private information to the same OS user. Protect the whole account. See the [runtime description](docs/runtime.md) for limits on recovery and event freshness.
