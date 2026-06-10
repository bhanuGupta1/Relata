---
description: Adversarial cross-review of the current diff using Codex CLI + the adversarial-reviewer agent, then reconcile findings
allowed-tools: Bash(git diff:*), Bash(git status:*), Bash(codex exec:*), Read, Grep, Glob, Agent
---

Run an adversarial review of the current changes from two independent reviewers, then reconcile.

1. Collect the diff: run `git diff` (and `git diff --staged` if staged changes exist). If both are empty, review the most recent commit via `git diff HEAD~1`.

2. **Codex review** — run:
   `codex exec "You are a hostile code reviewer. Review this diff for security flaws, correctness bugs, and violations of these rules: nothing AI-generated reaches a person without human approval; confidence scores must be computed not model-invented; all model inputs pass injection screening and PII redaction; free-tier-only dependencies. Output numbered findings with severity BLOCKER/MAJOR/MINOR and file:line. Diff follows:\n$(git diff HEAD)"`
   If `codex` is not installed or not logged in, note that and continue with step 3 only.

3. **Claude review** — invoke the `adversarial-reviewer` agent on the same diff.

4. **Reconcile**: merge both findings lists, de-duplicate, and present a single table sorted by severity. For each finding state: agree/disagree and the minimal fix. Findings only one reviewer caught get a ⚠ flag. End with a combined verdict: APPROVE or REQUEST_CHANGES.

Do not fix anything yet — report first, fix only after the user (or the calling task) confirms.
