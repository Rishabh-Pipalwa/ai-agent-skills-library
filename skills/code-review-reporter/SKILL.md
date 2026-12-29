---
name: code-review-reporter
description: Generates a downloadable severity-graded code review report as a markdown file after every review run
---

# Code Review Reporter

Wraps the code review process and produces a **persistent, downloadable report** saved to `coding-toolkit/code-reviews/`. Every review generates a report — no exceptions.

## When This Skill Activates

- After any code review (manual or via `requesting-code-review`)
- When user says: "review and report", "generate review report", "code review with report"
- At the end of the coding workflow, before final user approval

## Process

### Step 1: Identify Scope

Determine what to review:
- If git is available: use `git diff` for changed files
- If no git: compare files listed in the current task/plan against their state
- If user specifies files: review only those files

### Step 2: Execute Review

For each file in scope, evaluate against these severity levels:

**Critical** — Must fix before proceeding
- Bugs that will cause runtime failures
- Security vulnerabilities (injection, auth bypass, exposed secrets)
- Data corruption or loss risks
- Broken core functionality

**Logic** — Should fix before proceeding
- Incorrect business logic or algorithm errors
- Missing edge case handling that will cause failures
- Race conditions or concurrency issues
- Wrong assumptions about input/output

**Performance** — Fix if impactful
- O(n^2) or worse where O(n) is possible
- Unnecessary I/O, network calls, or memory allocation
- Missing caching for repeated expensive operations
- Blocking calls where async is appropriate

**Style** — Note for consistency
- Naming convention violations
- Dead code or unused imports
- Missing type annotations on public interfaces
- Inconsistent patterns within the same file

### Step 3: Determine Verdict

| Condition | Verdict |
|-----------|---------|
| Zero Critical + Zero Logic | **PASS** |
| Zero Critical + any Logic | **PASS_WITH_WARNINGS** |
| Any Critical | **FAIL** |

### Step 4: Generate Report

Write the report to: `coding-toolkit/code-reviews/YYYY-MM-DD-HH-MM-<feature-slug>.md`

Use this exact template:

```markdown
# Code Review Report

| Field | Value |
|-------|-------|
| Date | YYYY-MM-DD HH:MM |
| Reviewer | Claude (automated) |
| Feature/Task | <name from plan or user request> |
| Files Reviewed | <count> |
| Review Duration | <time taken> |

---

## Summary

| Severity | Count |
|----------|-------|
| Critical | N |
| Logic | N |
| Performance | N |
| Style | N |
| **Total** | **N** |

**Verdict: PASS / PASS_WITH_WARNINGS / FAIL**

---

## Findings

### Critical
> None found.

_OR for each finding:_

#### [C-1] <Title>
- **File:** `path/to/file.py:42`
- **Issue:** <What is wrong>
- **Impact:** <Why it matters — what breaks>
- **Fix:** <Specific recommendation>

### Logic
#### [L-1] <Title>
- **File:** `path/to/file.py:78`
- **Issue:** <What is wrong>
- **Impact:** <What goes wrong in which scenario>
- **Fix:** <Specific recommendation>

### Performance
#### [P-1] <Title>
- **File:** `path/to/file.py:120`
- **Issue:** <What is slow/wasteful>
- **Impact:** <Quantified if possible — "O(n^2) on N=10K rows">
- **Fix:** <Specific recommendation>

### Style
#### [S-1] <Title>
- **File:** `path/to/file.py:15`
- **Issue:** <What violates convention>
- **Fix:** <Specific recommendation>

---

## Strengths
- <What is well-done — be specific with file:line references>

---

## Recommendations
- <Improvements that don't fit a severity category>

---

## Evidence
<Paste relevant test output, command results, or error logs that support findings>
```

### Step 5: Notify User

After writing the report:
1. Print the report path
2. Print the summary table (severity counts + verdict)
3. If FAIL: list Critical findings inline so user sees them immediately
4. If PASS_WITH_WARNINGS: list Logic findings inline
5. If PASS: confirm clean and print path only

## Rules

- **Every review produces a report file.** No exceptions.
- **Never inflate severity.** Style issues are not Critical. Be honest.
- **File:line references are mandatory** for every finding. No vague "improve error handling."
- **Evidence section must contain actual output** — test results, error messages, or command output. Not claims.
- Reports accumulate in `coding-toolkit/code-reviews/` — never overwrite previous reports.
- Feature slug in filename: lowercase, hyphens, max 40 chars (e.g., `add-rsi-indicator`, `fix-data-loader`).
