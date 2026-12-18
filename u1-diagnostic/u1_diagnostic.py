"""U1 read-only diagnostic (TASK-011 Phase 3). NOT RUN. Needs separate owner authorization.

GET requests only (standard library; no method other than GET is constructed). Reports, for each endpoint, the HTTP
status, the permissions GitHub says it accepts (X-Accepted-GitHub-Permissions) and which fields were present. It
prints no token, no reviewer identity and no variable value.

    GITHUB_TOKEN=<token> python U1-diagnostic-011.py --repo OWNER/REPO --env uat-deploy [--env ...] [--branch main]

It answers: which permission each read needs (R4), whether Get Environment exposes can_admins_bypass (R3), how
`GITHUB_TOKEN` fares on classic branch protection versus rulesets (R2), and the response shapes the release
provenance check (R1) relies on: workflow runs, artifacts with their digest, and the app behind check runs.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"


def get(path: str, token: str):
    request = urllib.request.Request(  # default method: GET
        API + path,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:
            return reply.status, reply.headers, json.loads(reply.read() or b"null")
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read() or b"null")
        except ValueError:
            body = None
        return exc.code, exc.headers, body


def report(label: str, path: str, token: str) -> object:
    status, headers, body = get(path, token)
    accepted = headers.get("X-Accepted-GitHub-Permissions", "(header absent)")
    print(f"{label}\n  GET {path}\n  HTTP {status}\n  accepted permissions: {accepted}")
    return body if status == 200 else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--env", action="append", required=True)
    parser.add_argument("--branch", default="main")
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("GITHUB_TOKEN is required", file=sys.stderr)
        return 1
    repo = args.repo
    for name in args.env:
        env = report("Get an environment", f"/repos/{repo}/environments/{name}", token)
        if isinstance(env, dict):
            rules = env.get("protection_rules") or []
            reviewers = [r for r in rules if r.get("type") == "required_reviewers"]
            print(f"  rule types: {sorted(r.get('type', '?') for r in rules)}")
            print(
                f"  required_reviewers rules: {len(reviewers)}; reviewers listed: "
                f"{sum(len(r.get('reviewers') or []) for r in reviewers)}"
            )
            print(
                f"  prevent_self_review values: {[r.get('prevent_self_review') for r in reviewers]}"
            )
            print(f"  deployment_branch_policy: {env.get('deployment_branch_policy')}")
            print(
                f"  can_admins_bypass present: {'can_admins_bypass' in env} value: {env.get('can_admins_bypass')}"
            )
        report(
            "Deployment branch policies",
            f"/repos/{repo}/environments/{name}/deployment-branch-policies",
            token,
        )
        report(
            "Deployment protection rules (custom, not reviewers)",
            f"/repos/{repo}/environments/{name}/deployment_protection_rules",
            token,
        )
    report(
        "Classic branch protection",
        f"/repos/{repo}/branches/{args.branch}/protection",
        token,
    )
    report(
        "Rules in force on the branch (rulesets)",
        f"/repos/{repo}/rules/branches/{args.branch}",
        token,
    )
    report(
        "Deployments (filtered)",
        f"/repos/{repo}/deployments?environment={args.env[0]}&per_page=1",
        token,
    )
    release_shapes(repo, args.branch, token)
    return 0


def release_shapes(repo: str, branch: str, token: str) -> None:
    """R1 shapes: the newest push run of ci.yml on the branch, its artifacts (names, digest presence), its check runs."""
    runs = report(
        "Runs of the CI workflow (push, branch)",
        f"/repos/{repo}/actions/workflows/ci.yml/runs?branch={branch}&event=push&per_page=1",
        token,
    )
    rows = runs.get("workflow_runs") if isinstance(runs, dict) else None
    if not rows:
        print("  no run found: the R1 shapes below could not be observed")
        return
    run = rows[0]
    print(
        f"  run fields present: {sorted(k for k in ('id', 'path', 'head_sha', 'head_branch', 'event', 'status', 'conclusion', 'check_suite_id', 'run_attempt', 'repository', 'head_repository') if k in run)}"
    )
    print(
        f"  path={run.get('path')} conclusion={run.get('conclusion')} check_suite_id present={'check_suite_id' in run}"
    )
    listing = report(
        "Artifacts of that run",
        f"/repos/{repo}/actions/runs/{run['id']}/artifacts?per_page=10",
        token,
    )
    for artifact in (listing or {}).get("artifacts", [])[:5]:
        print(
            f"  artifact name={artifact.get('name')} expired={artifact.get('expired')} "
            f"digest present={'digest' in artifact and bool(artifact.get('digest'))} "
            f"workflow_run keys={sorted(artifact.get('workflow_run') or {})}"
        )
    checks = report(
        "Check runs of that SHA",
        f"/repos/{repo}/commits/{run['head_sha']}/check-runs?per_page=20",
        token,
    )
    for check in (checks or {}).get("check_runs", [])[:10]:
        app = check.get("app") or {}
        print(
            f"  check {check.get('name')!r}: app id={app.get('id')} slug={app.get('slug')} "
            f"suite matches run={(check.get('check_suite') or {}).get('id') == run.get('check_suite_id')}"
        )


if __name__ == "__main__":
    sys.exit(main())
