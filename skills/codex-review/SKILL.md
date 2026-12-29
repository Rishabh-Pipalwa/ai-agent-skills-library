---
name: codex-review
description: Send your Claude Code work to OpenAI Codex/GPT-4 for independent third-party code review. Use after completing tasks, before merging, or when you want a second opinion from a different AI.
---

# Codex Third-Party Review

Get an independent code review from OpenAI's GPT-4/Codex on any work Claude has done. This provides a genuinely independent perspective since Codex has no shared context with Claude.

**Core principle:** Two AI heads are better than one. Catch blind spots by getting a review from a completely different model.

## When to Use

**Mandatory:**
- Before merging major features to main
- After completing ML pipeline changes
- After refactoring critical code paths

**Optional but valuable:**
- When Claude's approach feels uncertain
- After fixing complex bugs (sanity check)
- Before deploying to production
- When you want a second opinion on architecture decisions

## How to Use

**1. Invoke the skill:**
```
/codex-review
```

**2. The skill will:**
- Scan the project directory for all relevant code files
- Bundle them with a review prompt
- Send to OpenAI GPT-4 via API
- Return a structured review report

**3. Review scope options:**

You can customize what gets reviewed by telling Claude:
- "Review the full project" - scans all code files
- "Review only the ML pipeline" - scans 03_ml_pipeline/
- "Review the data processing" - scans 02_processed_data/
- "Review file X" - reviews a specific file

## What Codex Reviews

The review covers:
1. **Code Quality** - readability, naming, structure
2. **Bug Risk** - potential bugs, edge cases, error handling
3. **Performance** - inefficiencies, memory issues, optimization opportunities
4. **Security** - vulnerabilities, data leaks, injection risks
5. **ML-Specific** - data leakage, overfitting risks, feature engineering issues
6. **Architecture** - design patterns, modularity, maintainability

## Review Output Format

The review returns a structured report with:
- **Severity ratings**: Critical / Important / Minor / Suggestion
- **File-by-file findings** with line references
- **Overall assessment**: Pass / Pass with issues / Needs revision
- **Actionable recommendations**

## Acting on Feedback

- Fix **Critical** issues immediately
- Fix **Important** issues before proceeding
- Note **Minor** issues for later
- Consider **Suggestions** as optional improvements
- If Codex and Claude disagree, use your judgment - you're the tiebreaker

## Configuration

API key is stored in: `C:/Users/Admin/.claude/skills/codex-review/.env`

To update your API key:
```bash
echo "OPENAI_API_KEY=sk-your-actual-key" > ~/.claude/skills/codex-review/.env
```

## Implementation

The review is executed by: `codex-review/codex_reviewer.py`
