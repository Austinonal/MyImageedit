import os
import re
import sys
import runpy
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

def _require_env(name):
    value = (os.environ.get(name) or "").strip()
    if not value:
        raise RuntimeError(f"Missing required Space secret: {name}")
    return value

repo = _require_env("CODE_REPO").strip().rstrip("/")
repo = re.sub(r"^(https?://)?(www\.)?github\.com/", "", repo).removesuffix(".git")
branch = _require_env("CODE_BRANCH")
token = _require_env("GH_TOKEN")

work_dir = tempfile.mkdtemp(prefix="hf_app_")
os.chdir(work_dir)

zip_url = "https://github.com" + "/" + repo + "/zipball/" + branch
zip_path = os.path.join(work_dir, "repo.zip")

print(f"Downloading {repo} (branch {branch}) ...", flush=True)
req = urllib.request.Request(zip_url, headers={
    "Authorization": f"token {token}",
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "HF-Space-Loader"
})

with urllib.request.urlopen(req) as resp, open(zip_path, "wb") as out:
    shutil.copyfileobj(resp, out)

with zipfile.ZipFile(zip_path, "r") as zf:
    zf.extractall(work_dir)
    extracted_folders = [f for f in os.listdir(work_dir) if os.path.isdir(os.path.join(work_dir, f))]

code_dir = os.path.join(work_dir, extracted_folders[0])
sub_dir = os.environ.get("CODE_DIR", "").strip()
if sub_dir and sub_dir != ".":
    code_dir = os.path.join(code_dir, sub_dir)

entry = os.path.join(code_dir, "app.py")
if not os.path.isfile(entry):
    sys.exit(f"No app.py found at {entry!r}")

req_file = os.path.join(code_dir, "requirements.txt")
if os.path.isfile(req_file):
    print("Installing requirements.txt ...", flush=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", req_file], check=False)

sys.path.insert(0, code_dir)
os.chdir(code_dir)
runpy.run_path(entry, run_name="__main__")
