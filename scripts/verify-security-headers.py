#!/usr/bin/env python3
"""Inspect real curl responses, not configuration strings. Standard library only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
from email.parser import Parser

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'docs/evidence'
REQUIRED = {
    'X-Frame-Options': 'SAMEORIGIN',
    'X-Content-Type-Options': 'nosniff',
    'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
}
ENDPOINTS = {
    '/': 200, '/health': 200, '/api/products': 200,
    '/verification/not-found': 404, '/verification/error': 500,
    '/verification/nginx-error': 403,
}


def log_command(args):
    log = os.environ.get('COMMAND_LOG')
    if log:
        with open(log, 'a') as f:
            f.write('$ ' + shlex.join(map(str, args)) + '\n')


def parse(raw):
    # curl is not following redirects here: exactly one response is expected.
    lines = raw.replace('\r\n', '\n').strip().split('\n')
    assert lines[0].startswith('HTTP/'), raw
    return int(lines[0].split()[1]), Parser().parsestr('\n'.join(lines[1:]) + '\n\n')


def check_headers(headers, absent=False):
    result = {}
    for name, expected in REQUIRED.items():
        values = headers.get_all(name, [])  # email Message lookup is case-insensitive.
        valid = values == ([] if absent else [expected])
        if name == 'Strict-Transport-Security' and not absent and len(values) == 1:
            directives = [x.strip() for x in values[0].split(';')]
            valid = valid and directives == ['max-age=31536000', 'includeSubDomains']
        result[name] = {'values': values, 'occurrences': len(values), 'verified': valid}
    return result


def request(method, path):
    port = os.environ.get('HTTPS_HOST_PORT', '18493')
    with tempfile.TemporaryDirectory(prefix='headers-', dir=ROOT / '.tmp') as tmp:
        headers_file = Path(tmp) / 'headers'
        body_file = Path(tmp) / 'body'
        cmd = ['curl', '--noproxy', '*', '--connect-timeout', '2', '--max-time', '8',
               '-sS', '--cacert', 'certificates/lab/ca.crt', '--resolve',
               f'secure.example.test:{port}:127.0.0.1']
        if method == 'HEAD':
            cmd += ['-I', f'https://secure.example.test:{port}{path}']
        else:
            cmd += ['-D', str(headers_file), '-o', str(body_file),
                    f'https://secure.example.test:{port}{path}']
        log_command(cmd)
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, timeout=12, check=True)
        raw = p.stdout.decode() if method == 'HEAD' else headers_file.read_text()
        body = b'' if method == 'HEAD' else body_file.read_bytes()
    status, headers = parse(raw)
    return status, headers, body, raw


def verify_all():
    E.mkdir(parents=True, exist_ok=True)
    (ROOT / '.tmp').mkdir(exist_ok=True)
    rows = []
    comparison = []
    for path, expected in ENDPOINTS.items():
        pair = {}
        for method in ('HEAD', 'GET'):
            status, headers, body, raw = request(method, path)
            security = check_headers(headers)
            content_type = headers.get('Content-Type', '')
            body_ok = not body if method == 'HEAD' else bool(body)
            if method == 'GET':
                if path == '/':
                    body_ok = b'<!doctype html>' in body and content_type.startswith('text/html')
                elif path != '/verification/nginx-error':
                    data = json.loads(body)
                    body_ok = content_type.startswith('application/json')
                    if path == '/health':
                        body_ok = body_ok and data['service'] == 'rikkei-ss12-bai03-backend' and data['status'] == 'ok'
                    elif path == '/api/products':
                        body_ok = body_ok and data['products'][0]['id'] == 1
                    elif path == '/verification/error':
                        body_ok = body_ok and data['error'] == 'controlled educational error'
                    elif path == '/verification/not-found':
                        body_ok = body_ok and data['error'] == 'controlled not found'
                else:
                    body_ok = b'403 Forbidden' in body and headers.get('X-Upstream-App') is None
            ok = status == expected and body_ok and all(x['verified'] for x in security.values())
            row = {'method': method, 'path': path, 'expected_status': expected,
                   'status': status, 'security_headers': security, 'content_type': content_type,
                   'body_bytes': len(body), 'body_sha256': hashlib.sha256(body).hexdigest(),
                   'body_verified': body_ok, 'verified': ok}
            rows.append(row)
            pair[method] = row
            if path == '/' and method == 'HEAD':
                (E / 'optimized-https-headers.txt').write_text(raw.replace('\r', ''))
            if path == '/' and method == 'GET':
                (E / 'get-index.html').write_bytes(body)
                (E / 'get-https-headers.txt').write_text(raw.replace('\r', ''))
        equal = pair['HEAD']['security_headers'] == pair['GET']['security_headers']
        comparison.append({'path': path, 'HEAD': pair['HEAD'], 'GET': pair['GET'],
                           'security_headers_equal': equal, 'verified': equal and all(x['verified'] for x in pair.values())})
    duplicates = [{'method': r['method'], 'path': r['path'],
                   'counts': {k: v['occurrences'] for k, v in r['security_headers'].items()}}
                  for r in rows]
    conflicts = sum(1 for r in rows for v in r['security_headers'].values()
                    if len(set(v['values'])) > 1)
    duplicate_count = sum(max(v['occurrences'] - 1, 0) for r in rows for v in r['security_headers'].values())
    for name, obj in [('security-header-status-matrix.json', rows),
                      ('head-get-header-comparison.json', comparison),
                      ('duplicate-header-verification.json', {
                          'responses': duplicates, 'conflicting_duplicate_values': conflicts,
                          'extra_occurrences': duplicate_count,
                          'verified': conflicts == 0 and duplicate_count == 0})]:
        (E / name).write_text(json.dumps(obj, indent=2) + '\n')
    assert all(r['verified'] for r in rows), 'response verification failed; inspect matrix'
    assert all(r['verified'] for r in comparison), 'HEAD / GET mismatch'
    assert conflicts == duplicate_count == 0
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, help='Parse a captured actual baseline HEAD response')
    args = parser.parse_args()
    if args.baseline:
        status, headers = parse(args.baseline.read_text())
        result = check_headers(headers, absent=True)
        assert status == 200 and all(x['verified'] for x in result.values())
        print(json.dumps({'status': status, 'baseline_absence_verified': result}, indent=2))
    else:
        for r in verify_all():
            print(f"{r['method']:4} {r['path']:30} HTTP {r['status']} headers=3 counts=1,1,1 verified={r['verified']}")
