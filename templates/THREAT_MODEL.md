# Threat model: <target>

Fill every section before writing a goal. The goal references this file instead of
carrying scope inline, so this is the artifact that decides whether a run converges.
Every "not a finding" you write here is a false positive you will not have to triage later.

## Target

- Repository and version / commit:
- Language(s) and build system:
- What it is, in one paragraph:
- Who runs it, and in what deployment:

## Assets

What an attacker would gain. Rank them.

1.
2.

## Attacker powers — IN SCOPE

What the attacker controls. Be concrete about the entry point.

- Network position:
- Inputs controlled (protocol, file formats, API responses, objects fetched):
- Authentication level required:
- Concurrency or timing:

## Explicitly OUT OF SCOPE

The classic source of false positives. A finding that needs any of these is rejected.

- Local config files, CLI flags, environment variables:
- Installed plugins or extensions:
- Source code access or a malicious dependency:
- Credentials, tokens, or prior access:
- Admin or privileged cluster/tenant access:
- Prior code execution on the host:

## Trust boundaries

Where data crosses from less trusted to more trusted. Name the functions or modules
where that crossing happens; those are the places to look first.

| Boundary | From | To |
|---|---|---|
| | | |

## Severity baseline

- What counts as critical / high for this engagement:
- What the maintainers would accept as a security bug rather than a bug:
- Memory-safety expectations, if relevant (safe language, unsafe blocks, FFI):

## Known and duplicate findings

Search these before reporting anything. A duplicate is worse than a miss.

- Known-findings files in the repo:
- Open and recently closed issues / PRs:
- Published CVEs and advisories:
- Prior audit reports:

## Not a finding

Explicitly enumerate the classes that do not count here, so a run stops generating them.

-
-
