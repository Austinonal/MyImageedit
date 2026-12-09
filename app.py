import os
import re
import sys
import runpy
import shutil
import subprocess
import tempfile


def _require_env(name):
    value = (os.environ.get(name) or "").strip()
    if not value:
        raise RuntimeError(f"Missing required Space secret: {name}")
    return value


def _normalize_repo_url(repo):
    """Accept 'owner/repo', 'github.com/owner/repo', SSH or HTTPS forms."""
    repo = repo.strip().rstrip("/")
    m = re.fullmatch(r"git@github\.com:(.+)", repo)
    if m:
        repo = m.group(1)
    repo = re.sub(r"^(https?://)?(www\.)?github\.com/", "", repo)
    if re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        if not repo.endswith(".git"):
            repo += ".git"
        return f"https://github.com/{repo}"
    return repo  # some other host / full URL: use as given


repo_url = _normalize_repo_url(_require_env("CODE_REPO"))
branch = _require_env("CODE_BRANCH")
token = _require_env("GH_TOKEN")

public_url = repo_url
if repo_url.startswith("https://github.com/") and token:
    repo_url = repo_url.replace("https://", f"https://x-access-token:{token}@", 1)

clone_dir = os.path.join(tempfile.gettempdir(), "app_code")
shutil.rmtree(clone_dir, ignore_errors=True)

print(f"Cloning {public_url} (branch {branch}) ...", flush=True)
result = subprocess.run(
    ["git", "clone", "--depth", "1", "--branch", branch, repo_url, clone_dir],
    capture_output=True,
    text=True,
    env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
)
if result.returncode != 0:
    # Never let the token reach the Space logs.
    err = (result.stderr or result.stdout or "").replace(token, "***")
    sys.exit(
        f"git clone failed (exit {result.returncode}) for {public_url} "
        f"branch {branch!r}:\n{err.strip()}"
    )

code_dir = os.environ.get("CODE_DIR", "").strip()
if code_dir and code_dir != ".":
    code_dir = os.path.join(clone_dir, code_dir)
else:
    code_dir = clone_dir

entry = os.path.join(code_dir, "app.py")
if not os.path.isfile(entry):
    sys.exit(f"No app.py found at {entry!r}; check the CODE_DIR secret.")

sys.path.insert(0, code_dir)
os.chdir(code_dir)
runpy.run_path(entry, run_name="__main__")
