---
name: bash-standards
description: Shell script conventions — strict mode, quoting, lint and format with shellcheck and shfmt. Use before writing or editing shell scripts.
whenToUse: Load when the task touches *.sh or *.bash, or an extensionless script with a shebang.
---

# Bash

Every script starts with `set -euo pipefail`.

Lint and format before committing:

```bash
shellcheck script.sh && shfmt -d script.sh
```

`shfmt -i 2 -w script.sh` writes the formatting fix in place.

Quote every expansion (`"$var"`, `"$@"`). Prefer `[[ ]]` over `[ ]`. Check that a variable is set before using it in a path — an unset variable in `rm -rf "$dir/$sub"` is how scripts delete the wrong tree, and `set -u` only catches it if you never assign a default.

## Extensionless scripts

The `whenToUse` match is on file extension, so git hooks and `bin/` tools with no extension do not trigger this skill automatically. Load it explicitly when you touch one.
