import os
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    if os.environ.get('HF_GITHUB_LOADER_ACTIVE') == '1':
        raise RuntimeError('Recursive loader: replace GitHub app.py with the actual application, not this loader.')
    repo = os.environ.get('CODE_REPO', 'Austinonal/MyImageedit').strip().rstrip('/')
    repo = re.sub(r'^(https?://)?(www\.)?github\.com/', '', repo)
    repo = re.sub(r'^git@github\.com:', '', repo)
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', repo):
        raise ValueError('CODE_REPO must be a GitHub owner/repository.')
    url = 'https://github.com/' + repo.removesuffix('.git') + '.git'
    branch = os.environ.get('CODE_BRANCH', 'main').strip() or 'main'
    token = os.environ.get('GH_TOKEN', '').strip()
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
    if token:
        import base64
        auth = base64.b64encode(('x-access-token:' + token).encode()).decode()
        env.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.https://github.com/.extraheader', GIT_CONFIG_VALUE_0='Authorization: Basic ' + auth)
    base = Path(tempfile.mkdtemp(prefix='hf_app_'))
    target = base / 'repo'
    print(f'Cloning {url} (branch {branch}) ...', flush=True)
    result = subprocess.run(['git', 'clone', '--depth', '1', '--branch', branch, url, str(target)], cwd=base, env=env, capture_output=True, text=True)
    if result.returncode:
        err = result.stderr or result.stdout or ''
        if token:
            err = err.replace(token, '***').replace(auth, '***')
        raise RuntimeError(f'Git clone failed ({result.returncode}): {err.strip()}')
    code = (target / os.environ.get('CODE_DIR', '.')).resolve()
    if not code.is_relative_to(target.resolve()):
        raise ValueError('CODE_DIR must be inside the cloned repository.')
    entry = code / 'app.py'
    if not entry.is_file():
        raise FileNotFoundError(f'No app.py in {code}')
    os.environ['HF_GITHUB_LOADER_ACTIVE'] = '1'
    sys.path.insert(0, str(code))
    os.chdir(code)
    runpy.run_path(str(entry), run_name='__main__')


if __name__ == '__main__':
    main()

