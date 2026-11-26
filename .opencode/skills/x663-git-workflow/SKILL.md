---
name: X663 Git Workflow
description: Apply atomic commits, required explanations, source cleanliness, and safe push gates to the X663 project
---

# X663 Git Workflow

Use this skill for every edit, validation, commit, review, and push decision.

## Atomic Change Rule

- Finish one independently meaningful change.
- Validate that change.
- Stage only its files.
- Commit immediately.
- Do not combine unrelated fixes, documentation, formatting, or generated files.
- Do not leave a completed change uncommitted while starting another.

If one logical change necessarily spans multiple files, commit them together only when they cannot work independently.

## Commit Subject

Use a concise technical subject:

```text
Add boot size validation
Fix recovery fstab vendor mount
Update TWRP resource staging path
```

Do not use vague subjects such as `updates`, `fixes`, or `changes`.

## Commit Body

```text
Change:
Purpose:
Configuration/flag explanation:
Original error, if applicable:
Root cause, if applicable:
Fix:
Validation:
```

For every changed flag, property, variable, or configuration value, state what changed and why. For a fix, quote the original error, explain why it happened, identify the actual root cause, describe the fix, and record the validation.

## Source Cleanliness

Do not commit comments or documentation blocks in:

- `BoardConfig.mk`
- `device.mk`
- Product makefiles
- `AndroidProducts.mk`
- Device-specific implementation files

Do not add README or verbose design documents inside the device-tree source directory. Use `docs/`.

Do not commit:

- Stock firmware or personal dumps
- Credentials or tokens
- Build outputs, caches, or temporary logs
- Unrelated generated files

## Pre-Commit Checks

1. Inspect `git status` and the staged diff.
2. Confirm no secret or firmware path is staged.
3. Run the narrowest relevant syntax or static validation.
4. Confirm the commit contains one logical change.
5. Confirm the body explains every configuration value.
6. Commit with the repository-local identity.

## Push Gate

Push only when all are true:

- The target remote and branch are known and verified.
- Authentication is confirmed without exposing credentials.
- The working tree contains no unintended changes.
- Relevant local validation passed.
- The commit is reviewed and not a force-push.
- The user authorized the push.

Never force-push or rewrite shared history without explicit authorization. Never claim a pushed build is hardware-validated.

## Review Handoff

Ask `git-change-reviewer` to inspect atomicity, source cleanliness, and explanations before a significant push. Treat reviewer findings as blockers until resolved or explicitly accepted.
