"""Run the same component checks outside Actions. Never publishes or writes check statuses."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def tasks(scope, revision, epoch):
    if scope in ("source", "all"):
        yield "coverage-contract", [sys.executable, "-B", "server/security/test_scan_coverage.py"]
        yield "release-notes", [sys.executable, "-B", "scripts/test-render-server-release-notes.py"]
        yield "source-gates", ["bash", "scripts/check-server-source-gates.sh"]
    if scope in ("artifacts", "all"):
        yield "release_artifacts", [
            "docker", "build", "--target", "release_artifacts",
            "--build-arg", "SOURCE_DATE_EPOCH=" + epoch,
            "--tag", "local/pasturestack/verified-components:" + revision,
            "--file", "server/Dockerfile.web-compose-release", "server",
        ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="Expected full commit SHA")
    parser.add_argument("--scope", choices=("all", "source", "artifacts"), default="all")
    parser.add_argument("--out", type=Path, required=True, help="New directory outside the checkout")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(ROOT):
        parser.error("evidence directory must be outside checkout")
    revision = git("rev-parse", "HEAD")
    if revision != args.commit or git("status", "--porcelain", "--ignored"):
        parser.error("use a clean isolated checkout of the requested commit")
    out.mkdir(parents=True, exist_ok=False)
    proof = dict(scope=args.scope, commit=revision, tree=git("rev-parse", "HEAD^{tree}"),
                 workflowSha256=sha256((ROOT / ".github/workflows/verify-current-component-inputs.yml").read_bytes()).hexdigest(),
                 python=sys.version.split()[0], stages=[], complete=False)
    for name, command in tasks(args.scope, revision, git("show", "-s", "--format=%ct", "HEAD")):
        log = out / (name + ".log")
        with log.open("xb") as f:
            try:
                result = subprocess.run(command, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=900)
                code = result.returncode
            except (OSError, subprocess.TimeoutExpired) as exc:
                f.write(str(exc).encode())
                code = 124 if isinstance(exc, subprocess.TimeoutExpired) else 127
        stage = dict(name=name, exit=code, logSha256=sha256(log.read_bytes()).hexdigest())
        proof["stages"].append(stage)
        print(name, code, flush=True)
        (out / "receipt.json").write_text(json.dumps(proof, indent=2))
    unchanged = git("rev-parse", "HEAD") == revision and not git("status", "--porcelain", "--untracked-files=no")
    passed = unchanged and all(stage["exit"] == 0 for stage in proof["stages"])
    proof.update(scopePassed=passed, complete=passed and args.scope=="all", unchanged=unchanged)
    (out / "receipt.json").write_text(json.dumps(proof, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
