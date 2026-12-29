# AI-Agent Skills Library

A shared library of **14 reusable skills** for AI coding assistants (Claude Code and compatible agents) — 10 general workflow/engineering-quality skills and 4 ML/trading-model review skills, built for day-to-day use by an ML engineering team.

## What this repo does

Each folder under [`skills/`](skills/) is a self-contained **skill**: a `SKILL.md` describing *when* an AI agent should use it and *what steps* to follow, sometimes backed by scripts or reference docs. Instead of every engineer re-explaining the same process to their AI assistant — "write a plan before you touch code," "don't claim it works until you've run it," "check this ML pipeline for leakage" — the process is written once, as a skill, and the agent picks it up automatically whenever the situation matches.

This repo is the **source of truth** for that shared set of skills, so they can be versioned, reviewed, and rolled out consistently across machines and teammates instead of living as one-off local config.

## Why it's helpful

- **Consistency** — every engineer's AI assistant follows the same plan-first, test-first, verify-before-claiming-done discipline, instead of each person (or each agent session) reinventing its own process.
- **Quality gates that don't rely on memory** — skills like `test-driven-development`, `verification-before-completion`, and `requesting-code-review` encode checkpoints an agent would otherwise skip under time pressure.
- **A second opinion by default** — `codex-review` sends the agent's own completed work to an independent LLM (OpenAI) for review, catching mistakes a single model is blind to.
- **Domain-specific guardrails for ML/trading** — `ml-prerun-validation`, `ml-code-review`, `ml-output-evaluation`, and `algo-trading-model-scorer` encode the checks that matter specifically for ML pipelines and systematic-trading models (leakage, drift, regime mismatch, pre-run data validation) so they're enforced every time, not only when someone remembers to ask.
- **Portable** — drop a skill folder into `.claude/skills/<name>/` on any machine (or package the repo as a plugin) and it's immediately available to that agent, no re-explaining required.

## Skills

### Workflow & engineering quality

| Skill | What it does |
|---|---|
| [`brainstorming`](skills/brainstorming) | Explores user intent, requirements, and design before any creative/implementation work starts. |
| [`writing-plans`](skills/writing-plans) | Breaks a spec or requirement into a step-by-step plan before any code is touched. |
| [`executing-plans`](skills/executing-plans) | Executes a written plan in a separate session, with review checkpoints along the way. |
| [`test-driven-development`](skills/test-driven-development) | Enforces a RED → GREEN → REFACTOR cycle before implementation code is written. |
| [`systematic-debugging`](skills/systematic-debugging) | Runs a 4-phase root-cause analysis before proposing a fix for a bug or test failure. |
| [`requesting-code-review`](skills/requesting-code-review) | Dispatches a severity-graded code review when a task is complete, before merging. |
| [`code-review-reporter`](skills/code-review-reporter) | Turns a code review run into a downloadable, severity-graded Markdown report. |
| [`codex-review`](skills/codex-review) | Sends completed work to an independent LLM (OpenAI GPT-4) for a genuine second opinion. |
| [`verification-before-completion`](skills/verification-before-completion) | A 5-step evidence gate — run it, confirm the output, then claim "done." Blocks premature success claims. |
| [`grillme`](skills/grillme) | Adversarially interviews the user about a plan/design until every weak branch has been resolved. |

### ML & trading-model review

| Skill | What it does |
|---|---|
| [`ml-prerun-validation`](skills/ml-prerun-validation) | Validates data, features, splits, and parameters *before* a training run — 45 checks across 6 dimensions. |
| [`ml-code-review`](skills/ml-code-review) | Reviews ML pipelines, training scripts, inference services, and data-processing code for ML-specific failure modes. |
| [`ml-output-evaluation`](skills/ml-output-evaluation) | A 4-layer model-output evaluation framework (statistical performance, error analysis, robustness/edge cases, and a composite verdict) for any ML model type, including trading models. |
| [`algo-trading-model-scorer`](skills/algo-trading-model-scorer) | End-to-end health scoring for algorithmic-trading models (alpha/signal + execution): feature decay, regime mismatch, a composite 0–100 health score, and a deploy / retrain / retire recommendation. |

## How to use

Drop any skill folder into your agent's skills directory, e.g. for Claude Code:

```powershell
Copy-Item -Recurse skills\test-driven-development $env:USERPROFILE\.claude\skills\test-driven-development
```

The agent reads each `SKILL.md`'s description and trigger conditions automatically — no further setup needed. Project-scoped skills can instead be copied into a repo's own `.claude/skills/`.

## Note on secrets

`codex-review` expects an `OPENAI_API_KEY` in its own `.env` (git-ignored) or in the environment — never commit a real key here.
