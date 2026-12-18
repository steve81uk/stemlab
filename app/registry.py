from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / 'registry' / 'tools.yaml'
SAFE_PKG = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.\-@/]*(==[A-Za-z0-9_.\-]+)?$')


def load_registry(path: Path = REGISTRY_PATH) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def index(reg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {t['id']: t for t in reg['tools']}


def summary(reg: dict[str, Any]) -> dict[str, Any]:
    by_cat: dict[str, int] = {}
    for t in reg['tools']:
        by_cat[t['cat']] = by_cat.get(t['cat'], 0) + 1
    return {'count': len(reg['tools']), 'by_category': by_cat, 'backlog': len(reg.get('backlog', []))}


def probe(tool: dict[str, Any]) -> bool | None:
    spec = tool.get('probe')
    if not spec:
        return None
    kind, _, name = spec.partition(':')
    if kind == 'bin':
        return shutil.which(name) is not None
    if kind == 'py':
        return importlib.util.find_spec(name) is not None
    return None


def doctor(reg: dict[str, Any]) -> list[dict[str, Any]]:
    return [{'id': t['id'], 'cat': t['cat'], 'installed': probe(t)} for t in reg['tools'] if t.get('probe')]


def plan_install(reg: dict[str, Any], ids: list[str]) -> list[dict[str, Any]]:
    idx = index(reg)
    steps = []
    for tool_id in ids:
        tool = idx.get(tool_id)
        if tool is None:
            raise KeyError(f'Unknown tool id: {tool_id}')
        manager = 'pip' if 'pip' in tool else 'npm' if 'npm' in tool else 'manual'
        pkg = tool.get(manager, '')
        if manager != 'manual' and not SAFE_PKG.match(str(pkg)):
            raise ValueError(f'Unsafe package name for {tool_id}: {pkg!r}')
        steps.append({'id': tool_id, 'manager': manager, 'package': pkg, 'repo': tool.get('repo'),
                      'flag': tool.get('flag'), 'consent': tool.get('consent'), 'requires_approval': True})
    return steps


def apply_plan(steps: list[dict[str, Any]], approve: bool = False) -> list[dict[str, Any]]:
    results = []
    for s in steps:
        if not approve or s['manager'] == 'manual':
            results.append({**s, 'ran': False})
            continue
        cmd = [sys.executable, '-m', 'pip', 'install', s['package']] if s['manager'] == 'pip' else ['npm', 'install', s['package']]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        results.append({**s, 'ran': True, 'returncode': proc.returncode})
    return results


def _get(url: str) -> Any:
    req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'stemlab-registry'})
    if os.getenv('GITHUB_TOKEN'):
        req.add_header('Authorization', f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def verify(reg: dict[str, Any]) -> list[dict[str, Any]]:
    report = []
    for t in reg['tools']:
        row: dict[str, Any] = {'id': t['id'], 'repo': t.get('repo')}
        try:
            if t.get('repo'):
                d = _get(f"https://api.github.com/repos/{t['repo']}")
                row.update(ok=True, archived=d.get('archived'), licence=(d.get('license') or {}).get('spdx_id'),
                           stars=d.get('stargazers_count'), pushed_at=d.get('pushed_at'))
            else:
                q = urllib.parse.quote(t['id'])
                items = _get(f'https://api.github.com/search/repositories?q={q}&per_page=3').get('items', [])
                row.update(ok=False, candidates=[i['full_name'] for i in items])
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
            row.update(ok=False, error=str(exc))
        report.append(row)
    return report


def main(argv: list[str]) -> int:
    reg = load_registry()
    cmd = argv[0] if argv else 'summary'
    if cmd == 'summary':
        print(json.dumps(summary(reg), indent=2))
    elif cmd == 'doctor':
        print(json.dumps(doctor(reg), indent=2))
    elif cmd == 'plan':
        print(json.dumps(plan_install(reg, argv[1:]), indent=2))
    elif cmd == 'install':
        approve = '--approve' in argv
        ids = [a for a in argv[1:] if a != '--approve']
        print(json.dumps(apply_plan(plan_install(reg, ids), approve=approve), indent=2))
    elif cmd == 'verify':
        print(json.dumps(verify(reg), indent=2))
    else:
        print('Usage: python -m app.registry [summary|doctor|plan IDS|install IDS --approve|verify]')
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
