"""Verify published Server component bytes without a Docker daemon or Actions.

Requires Python 3.10+ and gh. Streams assets without unpacking or caching them.
This preflight does not replace the release_artifacts build or required CI checks.
"""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

DOCKERFILE = Path(__file__).resolve().parents[1] / "server/Dockerfile.web-compose-release"
SPECIAL = {
    "CATALOG_SERVICE": "catalog-service-{}.tar.xz",
    "COMPOSE_EXECUTOR": "compose-executor-{}-linux-amd64.gz",
    "HOST_API": "host-api-{}.tar.gz",
    "NODE_AGENT": "node-agent-{}.tar.gz",
    "NODE_AGENT_WINDOWS": "node-agent-{}-windows-amd64.zip",
    "PER_HOST_SUBNET": "per-host-subnet-{}-windows-amd64.zip",
}


def inputs(source):
    args = {}
    for key, value in re.findall(r"^ARG (\w+)=(\S+)\s*$", source, re.M):
        if key in args and args[key] != value and key.endswith(("_SHA256", "_RELEASE_TAG", "_VERSION",
                                                              "_RELEASE_BASE_URL", "_ASSET_API_URL", "_ARTIFACT")):
            raise ValueError("Conflicting pin: " + key)
        args[key] = value
    seen = set()
    for key, digest in sorted(args.items()):
        match = re.fullmatch(r"(\w+)_(ARCHIVE|ARTIFACT|RUNTIME_SBOM)_SHA256", key)
        if not match:
            continue
        name, kind = match.groups()
        prefix = "NODE_AGENT" if name == "NODE_AGENT_WINDOWS" else name
        repo = re.fullmatch(r"https://github\.com/(PastureStack/[\w.-]+)/releases/download", args[prefix + "_RELEASE_BASE_URL"])
        if not repo or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Invalid release pin: " + key)
        version = args.get(prefix + "_VERSION", "")
        tag = args.get(prefix + "_RELEASE_TAG", "v" + version)
        if kind == "ARCHIVE":
            filename = SPECIAL.get(name, name.lower().replace("_", "-") + "-{}-linux-amd64.tar.xz").format(version)
        else:
            filename = args[name + ("_RUNTIME_SBOM" if kind == "RUNTIME_SBOM" else "") + "_ARTIFACT"]
        if not re.fullmatch(r"v?\d+\.\d+\.\d+", tag) or not re.fullmatch(r"[a-zA-Z0-9][\w.-]+", filename):
            raise ValueError("Invalid release identity: " + key)
        identity = repo[1], tag, filename
        if identity in seen:
            raise ValueError("Duplicate asset: " + filename)
        seen.add(identity)
        asset_key = name + ("_SBOM" if kind == "RUNTIME_SBOM" else "") + "_ASSET_API_URL"
        asset_id = None
        if asset_key in args or name in ("COMPOSE_EXECUTOR", "ORCHESTRATION_ENGINE", "WEB_CONSOLE"):
            pinned = re.fullmatch(r"https://api\.github\.com/repos/" + re.escape(repo[1]) +
                                  r"/releases/assets/([1-9]\d*)", args.get(asset_key, ""))
            if not pinned:
                raise ValueError("Invalid or missing native coordinate: " + asset_key)
            asset_id = int(pinned[1])
        yield (*identity, digest, asset_id)
    if len(seen) < 18 or not {"WEB_CONSOLE_ARTIFACT_SHA256", "WEB_CONSOLE_RUNTIME_SBOM_SHA256"} <= args.keys():
        raise ValueError("Incomplete component input inventory")


def verify(pin):
    repo, tag, name, expected, asset_id = pin
    record = dict(repo=repo, tag=tag, name=name, expected=expected, pinnedAssetId=asset_id, ok=False)
    try:
        release = json.loads(subprocess.check_output(
            ["gh", "api", f"repos/{repo}/releases/tags/{tag}"], timeout=60))
        if release["draft"] or release["prerelease"] or release["tag_name"] != tag:
            raise ValueError("not an exact stable release")
        asset, = [a for a in release["assets"] if a["name"] == name]
        if asset_id is not None and asset["id"] != asset_id:
            raise ValueError("Dockerfile download points at a different release asset")
        if asset["state"] != "uploaded" or asset["size"] <= 0 or asset.get("digest") not in (None, "sha256:" + expected):
            raise ValueError("unexpected release metadata")
        sha = hashlib.sha256()
        size = 0
        with subprocess.Popen(["gh", "api", f"repos/{repo}/releases/assets/{int(asset['id'])}",
                               "-H", "Accept: application/octet-stream"], stdout=subprocess.PIPE) as download:
            while block := download.stdout.read(1024 * 1024):
                sha.update(block)
                size += len(block)
        record.update(size=size, sha256=sha.hexdigest(), assetId=asset["id"])
        record["ok"] = download.returncode == 0 and size == asset["size"] and sha.hexdigest() == expected
    except (KeyError, ValueError, OSError, subprocess.SubprocessError) as exc:
        record["error"] = str(exc)
    return record


def main():
    source = DOCKERFILE.read_bytes()
    pins = list(inputs(source.decode("utf-8")))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(verify, pins))
    ok = all(r["ok"] for r in records)
    print(json.dumps({"scope": "release_input_bytes", "dockerfileSha256": hashlib.sha256(source).hexdigest(),
                      "ok": ok, "inputs": records}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
