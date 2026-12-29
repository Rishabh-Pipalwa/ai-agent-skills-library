"""
Codex Third-Party Code Reviewer
Sends project code to OpenAI GPT-4 for independent review of Claude's work.
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# Load API key from .env
ENV_PATH = Path(__file__).parent / ".env"

def load_api_key():
    """Load OpenAI API key from .env file."""
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().strip().splitlines():
            if line.startswith("OPENAI_API_KEY="):
                return line.split("=", 1)[1].strip()
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        return key
    print("ERROR: No OpenAI API key found.")
    print(f"Set it in: {ENV_PATH}")
    print("Or set the OPENAI_API_KEY environment variable.")
    sys.exit(1)


# File extensions to include in review
CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".sql", ".r", ".R",
    ".yaml", ".yml", ".json", ".toml", ".cfg", ".ini",
    ".sh", ".bash", ".ps1", ".bat",
    ".ipynb",
}

# Directories to skip
SKIP_DIRS = {
    "__pycache__", ".git", ".venv", "venv", "node_modules",
    ".claude", ".ipynb_checkpoints", "env", ".env",
    "dist", "build", ".tox", ".mypy_cache", ".pytest_cache",
}

# Max file size to include (100KB)
MAX_FILE_SIZE = 100_000

# Max total chars to send to API (approx 80K tokens)
MAX_TOTAL_CHARS = 300_000


def collect_files(scan_path: Path, extensions: set = None) -> list[dict]:
    """Collect all reviewable files from the scan path."""
    if extensions is None:
        extensions = CODE_EXTENSIONS

    files = []
    for filepath in sorted(scan_path.rglob("*")):
        # Skip directories in blocklist
        if any(part in SKIP_DIRS for part in filepath.parts):
            continue
        if not filepath.is_file():
            continue
        if filepath.suffix not in extensions:
            continue
        if filepath.stat().st_size > MAX_FILE_SIZE:
            continue
        if filepath.stat().st_size == 0:
            continue

        try:
            content = filepath.read_text(encoding="utf-8", errors="replace")
            files.append({
                "path": str(filepath.relative_to(scan_path)),
                "content": content,
                "size": len(content),
            })
        except Exception:
            continue

    return files


def build_review_prompt(files: list[dict], context: str = "") -> str:
    """Build the review prompt with all file contents."""
    prompt_parts = [
        "You are an expert code reviewer providing an independent third-party review.",
        "Another AI (Claude) wrote or modified this code. Your job is to catch issues",
        "that the original author might have missed - blind spots, bugs, anti-patterns,",
        "security issues, and ML-specific problems.",
        "",
        "Review the following codebase thoroughly and provide a structured report.",
        "",
        "## Review Criteria",
        "1. **Code Quality** - readability, naming conventions, structure, DRY principle",
        "2. **Bug Risk** - potential bugs, edge cases, off-by-one errors, null handling",
        "3. **Performance** - inefficiencies, memory leaks, unnecessary computation",
        "4. **Security** - injection risks, data exposure, hardcoded secrets, OWASP top 10",
        "5. **ML-Specific** - data leakage, train/test contamination, overfitting risk,",
        "   feature engineering issues, improper scaling, target leakage",
        "6. **Architecture** - design patterns, modularity, separation of concerns",
        "7. **Error Handling** - missing try/except, silent failures, poor error messages",
        "",
        "## Output Format",
        "Return a structured review with:",
        "",
        "### Summary",
        "Overall assessment: PASS / PASS WITH ISSUES / NEEDS REVISION",
        "Brief 2-3 sentence summary.",
        "",
        "### Findings",
        "For each finding:",
        "- **[CRITICAL/IMPORTANT/MINOR/SUGGESTION]** `filename:line` - Description",
        "  - Why it matters",
        "  - Recommended fix",
        "",
        "### Strengths",
        "What the code does well (2-3 points).",
        "",
        "### Recommendations",
        "Top 3-5 actionable improvements prioritized by impact.",
        "",
    ]

    if context:
        prompt_parts.extend([
            "## Additional Context",
            context,
            "",
        ])

    prompt_parts.append("## Files to Review")
    prompt_parts.append("")

    total_chars = sum(len(p) for p in prompt_parts)
    included_files = []

    for f in files:
        file_block = f"\n### File: {f['path']}\n```\n{f['content']}\n```\n"
        if total_chars + len(file_block) > MAX_TOTAL_CHARS:
            prompt_parts.append(f"\n### File: {f['path']}\n[TRUNCATED - file too large to include in remaining budget]\n")
            continue
        prompt_parts.append(file_block)
        total_chars += len(file_block)
        included_files.append(f['path'])

    prompt_parts.append(f"\n---\nTotal files reviewed: {len(included_files)}")

    return "\n".join(prompt_parts), included_files


def call_openai(api_key: str, prompt: str, model: str = "gpt-4o") -> str:
    """Send review request to OpenAI API."""
    from openai import OpenAI

    client = OpenAI(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a senior code reviewer. Be thorough, specific, and actionable. "
                    "Reference exact file names and line numbers. Focus on issues that matter - "
                    "not style nitpicks. You are reviewing code written by another AI (Claude) "
                    "so look especially for AI-typical mistakes: over-engineering, hallucinated "
                    "imports, inconsistent patterns, and missing edge cases."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=4096,
    )

    return response.choices[0].message.content


def save_report(report: str, scan_path: Path, included_files: list[str]) -> Path:
    """Save the review report to a file."""
    reports_dir = scan_path / "04_reports" / "codex-reviews"
    if not reports_dir.exists():
        # Fall back to skill directory
        reports_dir = Path(__file__).parent / "reports"

    reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = reports_dir / f"codex_review_{timestamp}.md"

    full_report = [
        f"# Codex Third-Party Code Review",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Scan Path:** {scan_path}",
        f"**Files Reviewed:** {len(included_files)}",
        "",
        "## Files Included",
        *[f"- {f}" for f in included_files],
        "",
        "---",
        "",
        report,
    ]

    report_path.write_text("\n".join(full_report), encoding="utf-8")
    return report_path


def main():
    parser = argparse.ArgumentParser(description="Codex Third-Party Code Reviewer")
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to scan for code files (default: current directory)",
    )
    parser.add_argument(
        "--context",
        default="",
        help="Additional context about what was changed or what to focus on",
    )
    parser.add_argument(
        "--model",
        default="gpt-4o",
        help="OpenAI model to use (default: gpt-4o)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Collect files and show what would be sent without calling API",
    )
    args = parser.parse_args()

    scan_path = Path(args.path).resolve()
    print(f"Scanning: {scan_path}")

    # Collect files
    files = collect_files(scan_path)
    if not files:
        print("No reviewable code files found.")
        sys.exit(1)

    print(f"Found {len(files)} files ({sum(f['size'] for f in files):,} chars total)")

    # Build prompt
    prompt, included_files = build_review_prompt(files, context=args.context)
    print(f"Including {len(included_files)} files in review")

    if args.dry_run:
        print("\n--- DRY RUN ---")
        print("Files that would be reviewed:")
        for f in included_files:
            print(f"  - {f}")
        print(f"\nPrompt size: {len(prompt):,} chars")
        return

    # Call OpenAI
    api_key = load_api_key()
    print(f"Sending to OpenAI ({args.model})...")

    try:
        report = call_openai(api_key, prompt, model=args.model)
    except Exception as e:
        print(f"ERROR calling OpenAI API: {e}")
        sys.exit(1)

    # Save report
    report_path = save_report(report, scan_path, included_files)
    print(f"\nReview saved to: {report_path}")

    # Print report to stdout
    print("\n" + "=" * 60)
    print("CODEX THIRD-PARTY REVIEW")
    print("=" * 60 + "\n")
    print(report)


if __name__ == "__main__":
    main()
