#!/usr/bin/env python3
"""Zero-dependency public repository sanitization gate for GitHub Actions."""

from __future__ import annotations

import argparse
import ipaddress
import os
import pathlib
import re
import subprocess
import sys

SKIP_DIRS = frozenset(
    {
        ".git",
        ".sanitize-gate-tool",
        "node_modules",
        "target",
        "dist",
        "build",
        ".next",
        ".venv",
        "venv",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "vendor",
    }
)
SKIP_EXTS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".svg",
        ".woff",
        ".woff2",
        ".ttf",
        ".eot",
        ".pdf",
        ".zip",
        ".gz",
        ".tar",
        ".tgz",
        ".wasm",
        ".bin",
        ".exe",
        ".so",
        ".dylib",
        ".a",
        ".pyc",
        ".lock",
    }
)
SKIP_FILENAMES = frozenset(
    {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "Cargo.lock", "uv.lock"}
)

ALLOW_COMMENT_RE = re.compile(r"public-sanitize:\s*allow\(([A-Z0-9_]+)\)")

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "SECRET_GH_TOKEN",
        re.compile(
            r"\b(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}\b"
        ),
    ),
    ("SECRET_AWS_KEY", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    (
        "SECRET_API_KEY",
        re.compile(
            r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{24,}|bv_(?:live|sk)_[A-Za-z0-9]{16,})\b"
        ),
    ),
    (
        "SECRET_PRIVATE_KEY",
        re.compile("-----BEGIN (?:RSA |EC |OPENSSH |DSA |)?PRIVATE " + "KEY-----"),
    ),
    (
        "SECRET_WEBHOOK_URL",
        re.compile(
            r"https://(?:open\.feishu\.cn/open-apis/bot/v2/hook/[A-Za-z0-9_-]+|"
            r"hooks\.slack\.com/services/[A-Za-z0-9/_-]+|"
            r"discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]+)"
        ),
    ),
    ("SECRET_CHAT_TOKEN", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    (
        "SECRET_DB_URI",
        re.compile(
            r"\b(?:postgres(?:ql)?|clickhouse|mysql|redis)://[^:\s/@]+:([^@\s/]{6,})@[^\s\"'`]+",
            re.IGNORECASE,
        ),
    ),
)

DB_PLACEHOLDER_PW = frozenset(
    {
        "password",
        "passwd",
        "secret",
        "changeme",
        "example",
        "postgres",
        "admin123",
        "your_password",
        "replace_me",
        "testpassword",
        "dummy",
    }
)

WEAK_TLS_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "WEAK_TLS_MIN_VERSION",
        re.compile(r'MinVersion:\s*tls\.VersionTLS1[0-2]\b|min_tls_version\s*=\s*"1\.[0-2]"'),
    ),
    (
        "WEAK_TLS_PROTOCOL",
        re.compile(r"ssl\.PROTOCOL_(?:SSLv[23]|TLSv1(?:_1)?)\b|--tlsv1\.[01]\b"),
    ),
    (
        "TLS_VERIFY_DISABLED",
        re.compile(
            r"InsecureSkipVerify:\s*true|verify\s*=\s*False\b|CERT_NON[E]|curl\s.*\s(?:-k|--insecure)\b"
        ),
    ),
)

IPV4_RE = re.compile(r"(?<![A-Za-z0-9_.\-])((?:\d{1,3}\.){3}\d{1,3})(?![A-Za-z0-9_.\-])")
VERSION_CTX_RE = re.compile(
    r"(?:version|ver|tag|image|release|v\d|:[0-9]+\.|@|tdengine|docker|helm|chart|pkg|sdk)",
    re.IGNORECASE,
)
SAFE_PUBLIC_IPS = frozenset({"1.1.1.1", "1.0.0.1", "8.8.8.8", "8.8.4.4", "9.9.9.9", "0.0.0.0"})
DOC_NETS = (
    ipaddress.ip_network(".".join(("127", "0", "0", "0")) + "/8"),
    ipaddress.ip_network(".".join(("192", "0", "2", "0")) + "/24"),
    ipaddress.ip_network(".".join(("198", "51", "100", "0")) + "/24"),
    ipaddress.ip_network(".".join(("203", "0", "113", "0")) + "/24"),
    ipaddress.ip_network(".".join(("198", "18", "0", "0")) + "/15"),
)

LOCAL_PATH_RE = re.compile(r"(?:/Users/|/home/|C:\\Users\\)([A-Za-z0-9._<>-]+)")
PATH_PLACEHOLDER_USERS = frozenset(
    {
        "me",
        "user",
        "alice",
        "bob",
        "runner",
        "ubuntu",
        "vscode",
        "example",
        "yourname",
        "username",
        "dev",
        "test",
        "ci",
        "app",
        "node",
        "python",
        "demo",
        "someone",
        "you",
    }
)

PERSONAL_EMAIL_RE = re.compile(
    r"\b([A-Za-z0-9._%+-]+)@(gmail|qq|163|126|outlook|hotmail|icloud|me|yahoo)\.com\b",
    re.IGNORECASE,
)
EMAIL_PLACEHOLDER_LOCAL = frozenset(
    {"user", "example", "test", "alice", "bob", "you", "your", "name", "demo", "noreply", "foo", "bar"}
)

AI_ATTRIBUTION_RE = re.compile(
    r"(?:^|\n)\s*(?:"
    + "Co-Authored-"
    + r"By:.*\b(?:claude|anthropic|openai|chatgpt|copilot|cursor|gemini|antigravity|gpt-)\b"
    r"|"
    + "Generated "
    + r"with\s+\[?(?:Claude|ChatGPT|Copilot|Cursor|Gemini|Antigravity))",
    re.IGNORECASE,
)
THIRD_PARTY_AUTHOR_RE = re.compile(r"^\s*\*?\s*@author\b", re.IGNORECASE)
TEST_DUMMY_IPS = frozenset({".".join(("1", "2", "3", "4")), ".".join(("5", "6", "7", "8"))})


def _is_test_path(rel: str) -> bool:
    low = rel.lower()
    parts = low.split("/")
    name = parts[-1]
    return (
        "test" in parts
        or "tests" in parts
        or "__tests__" in parts
        or "fixtures" in parts
        or name.startswith("test_")
        or ".test." in name
        or ".spec." in name
    )


def _list_repo_files(repo: pathlib.Path) -> list[pathlib.Path]:
    p = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z"],
        capture_output=True,
    )
    out: list[pathlib.Path] = []
    if p.returncode == 0 and p.stdout:
        for raw in p.stdout.split(b"\x00"):
            if not raw:
                continue
            rel = raw.decode("utf-8", errors="ignore")
            fp = repo / rel
            if fp.is_file():
                out.append(fp)
        return sorted(out)
    for fp in sorted(repo.rglob("*")):
        if fp.is_file() and not any(part in SKIP_DIRS for part in fp.parts):
            out.append(fp)
    return out


def _check_ipv4(ip_str: str, line: str, is_test: bool) -> bool:
    if ip_str in SAFE_PUBLIC_IPS:
        return False
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    if any(ip in net for net in DOC_NETS):
        return False
    if VERSION_CTX_RE.search(line):
        return False
    if is_test and (ip.is_private or ip_str in TEST_DUMMY_IPS):
        return False
    return True


def scan_files(repo: pathlib.Path, extra_rx: re.Pattern[str] | None) -> tuple[int, list[str]]:
    findings: list[str] = []
    files = _list_repo_files(repo)
    scanned = 0
    for fp in files:
        rel = fp.relative_to(repo).as_posix()
        if any(part in SKIP_DIRS for part in fp.relative_to(repo).parts):
            continue
        if fp.suffix.lower() in SKIP_EXTS or fp.name in SKIP_FILENAMES:
            continue
        if rel in {
            "scripts/public-sanitize-check.py",
            ".github/workflows/public-sanitize-gate.yml",
            ".github/workflows/crypto-baseline.yml",
        }:
            continue
        try:
            if fp.stat().st_size > 2 * 1024 * 1024:
                continue
            text = fp.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        scanned += 1
        is_test = _is_test_path(rel)
        for lineno, line in enumerate(text.splitlines(), 1):
            allowed = set(ALLOW_COMMENT_RE.findall(line))

            for rid, rx in SECRET_PATTERNS:
                if rid in allowed:
                    continue
                m = rx.search(line)
                if not m:
                    continue
                if rid == "SECRET_DB_URI" and m.group(1).lower() in DB_PLACEHOLDER_PW:
                    continue
                findings.append(f"[{rid}] {rel}:{lineno}")

            if not is_test:
                for rid, rx in WEAK_TLS_PATTERNS:
                    if rid not in allowed and rx.search(line):
                        findings.append(f"[{rid}] {rel}:{lineno}")

            if "HARDCODED_IPV4" not in allowed:
                for m in IPV4_RE.finditer(line):
                    if _check_ipv4(m.group(1), line, is_test):
                        findings.append(f"[HARDCODED_IPV4] {rel}:{lineno}")
                        break

            if "LOCAL_HOST_PATH" not in allowed:
                for m in LOCAL_PATH_RE.finditer(line):
                    uname = m.group(1).strip("<>").lower()
                    if (
                        not uname
                        or uname in PATH_PLACEHOLDER_USERS
                        or (is_test and len(uname) <= 1)
                        or m.group(1).startswith("<")
                        or "${{" in line
                    ):
                        continue
                    findings.append(f"[LOCAL_HOST_PATH] {rel}:{lineno}")
                    break

            if "PERSONAL_EMAIL" not in allowed and not is_test and not THIRD_PARTY_AUTHOR_RE.search(line):
                for m in PERSONAL_EMAIL_RE.finditer(line):
                    if m.group(1).lower() not in EMAIL_PLACEHOLDER_LOCAL:
                        findings.append(f"[PERSONAL_EMAIL] {rel}:{lineno}")
                        break

            if extra_rx is not None and "EXTRA_DENY" not in allowed and extra_rx.search(line):
                findings.append(f"[EXTRA_DENY] {rel}:{lineno}")

    return scanned, findings


def scan_commits(repo: pathlib.Path, commit_range: str) -> tuple[int, list[str]]:
    if not commit_range:
        return 0, []
    p = subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "log",
            "--format=%H%x1f%ae%x1f%ce%x1f%B%x1e",
            commit_range,
        ],
        capture_output=True,
        text=True,
    )
    if p.returncode != 0:
        return 0, []
    findings: list[str] = []
    commits_checked = 0
    for rec in p.stdout.split("\x1e"):
        rec = rec.strip()
        if not rec:
            continue
        parts = rec.split("\x1f", 3)
        if len(parts) < 4:
            continue
        sha, a_email, c_email, body = parts
        short = sha[:7]
        commits_checked += 1
        if AI_ATTRIBUTION_RE.search(body):
            findings.append(f"[AI_ATTRIBUTION] commit:{short}")
        for em in (a_email, c_email):
            m = PERSONAL_EMAIL_RE.search(em)
            if m and m.group(1).lower() not in EMAIL_PLACEHOLDER_LOCAL:
                findings.append(f"[GIT_COMMIT_EMAIL_PII] commit:{short}")
                break
    return commits_checked, findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Public repository sanitization gate")
    parser.add_argument("--repo", default=".", help="Repository path to scan")
    parser.add_argument(
        "--commit-range",
        default="",
        help="Optional git revision range (e.g. base..head) for commit metadata checks",
    )
    args = parser.parse_args()
    repo = pathlib.Path(args.repo).resolve()

    extra_pattern = os.environ.get("SANITIZE_EXTRA_DENY_REGEX", "").strip()
    extra_rx = re.compile(extra_pattern) if extra_pattern else None

    files_scanned, file_findings = scan_files(repo, extra_rx)
    commits_scanned, commit_findings = scan_commits(repo, args.commit_range.strip())
    all_findings = file_findings + commit_findings

    if all_findings:
        print(
            f"[FAIL] public-sanitize-gate: {len(all_findings)} finding(s) "
            f"(files_scanned={files_scanned}, commits_scanned={commits_scanned})"
        )
        for item in all_findings:
            print(item)
        return 1

    print(
        f"[PASS] public-sanitize-gate: 0 findings "
        f"(files_scanned={files_scanned}, commits_scanned={commits_scanned})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
