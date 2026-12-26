#!/usr/bin/env python3
"""Bounded, isolated HTTPS baseline -> hardened reload -> real assertions."""
import concurrent.futures
from datetime import datetime, timezone, timedelta
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import socket
import ssl
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
E = ROOT / 'docs/evidence'
TMP = ROOT / '.tmp'
PROJECT = 'rikkei-ss12-bai03'
LOG = ROOT / 'homework/session_12/exercise_03/linux_commands.txt'
os.environ['COMMAND_LOG'] = str(LOG)
spec = importlib.util.spec_from_file_location('headers', ROOT / 'scripts/verify-security-headers.py')
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
HTTP = int(os.environ.get('HTTP_HOST_PORT', '18093'))
HTTPS = int(os.environ.get('HTTPS_HOST_PORT', '18493'))
C = ['docker', 'compose', '-p', PROJECT]


def run(args, check=True, timeout=40, input=None):
    h.log_command(args)
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout, input=input)
    if check and p.returncode:
        raise RuntimeError(f'{shlex.join(args)}: exit {p.returncode}\n{p.stdout}{p.stderr}')
    return p


def save(name, data):
    (E / name).write_text(data if isinstance(data, str) else json.dumps(data, indent=2) + '\n')


def snapshot():
    cid = run(C + ['ps', '-q', 'nginx']).stdout.strip()
    backend = run(C + ['ps', '-q', 'backend']).stdout.strip()
    details = json.loads(run(['docker', 'inspect', cid, backend]).stdout)
    raw = run(C + ['exec', '-T', 'nginx', 'sh', '-c',
                  'cat /var/run/nginx.pid; cat /proc/1/stat; cat /proc/uptime; ps -o pid,ppid,args']).stdout.splitlines()
    pid = int(raw[0])
    assert pid == 1
    ticks = int(raw[1].rsplit(')', 1)[1].split()[19])
    hz = os.sysconf('SC_CLK_TCK')
    uptime = float(raw[2].split()[0])
    start = datetime.now(timezone.utc) - timedelta(seconds=uptime - ticks / hz)
    workers = [int(x.split()[0]) for x in raw[3:] if 'nginx: worker process' in x]
    assert workers
    return {'container_id': cid, 'container_started_at': details[0]['State']['StartedAt'],
            'host_master_pid': details[0]['State']['Pid'], 'master_pid': pid,
            'master_start_ticks': ticks, 'master_start_utc_estimated': start.isoformat(),
            'workers': workers, 'backend_container_id': backend,
            'backend_started_at': details[1]['State']['StartedAt'],
            'backend_host_pid': details[1]['State']['Pid']}


def ready(security):
    for _ in range(50):
        try:
            status, headers, body, _ = h.request('GET', '/health')
            observed = all(x['verified'] for x in h.check_headers(headers, absent=not security).values())
            if status == 200 and json.loads(body)['status'] == 'ok' and observed:
                return
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        time.sleep(.15)
    raise AssertionError('bounded readiness failed')


def main():
    E.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)
    assert HTTP != HTTPS and all(1024 < x < 65536 for x in [HTTP, HTTPS])
    assert not run(C + ['ps', '-aq']).stdout.strip(), 'Existing assignment containers: clean up explicitly before rerun'
    unrelated = json.loads(run(['docker', 'ps', '--format', 'json']).stdout.replace('}\n{', '},{').join(['[', ']']))
    # Keep unrelated identities local only; final public report contains counts.
    (TMP / 'unrelated-before.json').write_text(json.dumps(unrelated))
    for port in [HTTP, HTTPS]:
        with socket.socket() as s:
            s.bind(('127.0.0.1', port))
    save('port-selection.json', {'http': HTTP, 'https': HTTPS, 'bind_test': 'successful before startup'})
    final = (ROOT / 'nginx/default.conf').read_text()
    final = re.sub(r'https://secure\.example\.test:\d+\$request_uri',
                   f'https://secure.example.test:{HTTPS}$request_uri', final)
    assert len(re.findall(r'^    add_header ', final, re.M)) == 3
    (TMP / 'final.conf').write_text(final)
    baseline = '\n'.join(x for x in final.splitlines() if not x.strip().startswith(('add_header ', 'proxy_hide_header '))) + '\n'
    (ROOT / 'lab/baseline.conf.txt').write_text(baseline)
    (ROOT / 'nginx/.candidate.tmp').write_text(baseline)
    os.replace(ROOT / 'nginx/.candidate.tmp', ROOT / 'nginx/default.conf')
    cert = run(['bash', 'scripts/generate-lab-certificates.sh'])
    save('certificate-generation.txt', cert.stdout + cert.stderr)
    run(C + ['config', '-q'])
    run(C + ['up', '-d', '--pull', 'never'], timeout=80)
    ready(False)
    baseline_test = run(C + ['exec', '-T', 'nginx', 'nginx', '-t'])
    save('baseline-configuration-validation.txt', baseline_test.stdout + baseline_test.stderr)
    _, headers, _, raw = h.request('HEAD', '/')
    status, _ = h.parse(raw)
    assert status == 200 and all(x['verified'] for x in h.check_headers(headers, absent=True).values())
    save('baseline-https-headers.txt', raw.replace('\r', ''))
    save('baseline-header-verification.json', h.check_headers(headers, absent=True))

    upstream_js = """const rows=[];for(const path of ['/', '/health', '/api/products', '/verification/not-found', '/verification/error']){const r=await fetch('http://127.0.0.1:8080'+path);rows.push({path,status:r.status,headers:[...r.headers]});}console.log(JSON.stringify(rows));"""
    upstream = json.loads(run(C + ['exec', '-T', 'backend', 'node', '--input-type=module', '-e', upstream_js]).stdout)
    for row in upstream:
        assert not {x[0].lower() for x in row['headers']} & {x.lower() for x in h.REQUIRED}
    save('direct-backend-headers.json', upstream)

    metadata = run(['openssl', 'x509', '-in', 'certificates/lab/server/server.crt', '-noout',
                    '-subject', '-issuer', '-dates', '-ext', 'subjectAltName,extendedKeyUsage,keyUsage,basicConstraints'])
    chain = run(['openssl', 'verify', '-CAfile', 'certificates/lab/ca.crt', '-purpose', 'sslserver',
                 '-verify_hostname', 'secure.example.test', 'certificates/lab/server/server.crt'])
    tls_cmd = ['openssl', 's_client', '-connect', f'127.0.0.1:{HTTPS}', '-servername',
               'secure.example.test', '-verify_hostname', 'secure.example.test', '-verify_return_error',
               '-CAfile', 'certificates/lab/ca.crt', '-brief']
    tls = run(tls_cmd, input='', timeout=10)
    tls_text = tls.stdout + tls.stderr
    assert 'Verification: OK' in tls_text and 'TLSv1.3' in tls_text
    # brief output contains no session secrets, private keys, or PEM material.
    save('tls-certificate-verification.txt', '$ ' + shlex.join(tls_cmd) + ' </dev/null\n' + tls_text +
         '\n$ openssl verify -CAfile ... -purpose sslserver -verify_hostname secure.example.test ...\n' +
         chain.stdout + chain.stderr + '\n' + metadata.stdout + f'\nhandshake_exit={tls.returncode}\n')
    mismatch_cmd = ['curl', '--noproxy', '*', '-sS', '--max-time', '5', '--cacert',
                    'certificates/lab/ca.crt', '--resolve', f'wrong.example.test:{HTTPS}:127.0.0.1',
                    f'https://wrong.example.test:{HTTPS}/']
    mismatch = run(mismatch_cmd, check=False)
    assert mismatch.returncode == 60 and re.search(r'(does not match|subject name|hostname)', mismatch.stderr, re.I)
    save('tls-hostname-mismatch.txt', '$ ' + shlex.join(mismatch_cmd) + '\n' + mismatch.stderr +
         f'exit_code={mismatch.returncode}; expected certificate hostname rejection\n')

    before = snapshot()
    continuity = []
    def requests():
        for _ in range(30):
            started = datetime.now(timezone.utc).isoformat()
            try:
                code, _, body, _ = h.request('GET', '/health')
                ok = code == 200 and json.loads(body)['status'] == 'ok'
                continuity.append({'at': started, 'status': code, 'verified': ok})
            except Exception as ex:
                continuity.append({'at': started, 'verified': False, 'error': type(ex).__name__})
            time.sleep(.08)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        ongoing = pool.submit(requests)
        time.sleep(.2)
        (ROOT / 'nginx/.candidate.tmp').write_text(final)
        os.replace(ROOT / 'nginx/.candidate.tmp', ROOT / 'nginx/default.conf')
        test = run(C + ['exec', '-T', 'nginx', 'nginx', '-t'])
        save('nginx-configuration-validation.txt', test.stdout + test.stderr + f'exit_code={test.returncode}\n')
        dump = run(C + ['exec', '-T', 'nginx', 'nginx', '-T'])
        save('effective-nginx-configuration.txt', dump.stdout + dump.stderr)
        assert all(f'add_header {k} "{v}" always;' in dump.stdout for k, v in h.REQUIRED.items())
        # A single shell conditional gates the actual reload on a fresh syntax check.
        deploy = run(C + ['exec', '-T', 'nginx', 'sh', '-c', 'nginx -t && nginx -s reload'])
        reload_at = datetime.now(timezone.utc).isoformat()
        save('graceful-reload-command.txt', '$ docker compose -p rikkei-ss12-bai03 exec -T nginx sh -c '\
             "'nginx -t && nginx -s reload'\n" + deploy.stdout + deploy.stderr + f'exit_code={deploy.returncode}\n')
        ready(True)
        ongoing.result(timeout=15)
    after = snapshot()
    checks = {k + '_unchanged': before[k] == after[k] for k in [
        'container_id', 'container_started_at', 'host_master_pid', 'master_pid',
        'master_start_ticks', 'backend_container_id', 'backend_started_at', 'backend_host_pid']}
    checks['new_workers_observed'] = bool(set(after['workers']) - set(before['workers']))
    checks['https_requests_continued'] = len(continuity) == 30 and all(r['verified'] for r in continuity)
    assert all(checks.values())
    save('reload-process-verification.json', {'before': before, 'after': after,
         'reload_completed_at': reload_at, 'checks': checks, 'https_requests': continuity})
    rows = h.verify_all()

    # Independently read raw HEAD bytes until connection close, not a HEAD-aware
    # client that might discard an illegal body automatically.
    context = ssl.create_default_context(cafile='certificates/lab/ca.crt')
    with socket.create_connection(('127.0.0.1', HTTPS), timeout=5) as sock:
        with context.wrap_socket(sock, server_hostname='secure.example.test') as conn:
            conn.sendall(f'HEAD / HTTP/1.1\r\nHost: secure.example.test:{HTTPS}\r\nConnection: close\r\n\r\n'.encode())
            raw_bytes = b''
            while chunk := conn.recv(65536):
                raw_bytes += chunk
    wire_headers, wire_body = raw_bytes.split(b'\r\n\r\n', 1)
    assert not wire_body and h.parse(wire_headers.decode())[0] == 200
    save('head-wire-verification.json', {'method': 'HEAD', 'path': '/', 'bytes_after_header_terminator': len(wire_body),
                                        'tls_verified': True, 'verified': len(wire_body) == 0})

    url = f'http://secure.example.test:{HTTP}/health?source=header-lab&item=1'
    redirect_cmd = ['curl', '--noproxy', '*', '-sS', '-I', '--max-time', '5', '--resolve',
                    f'secure.example.test:{HTTP}:127.0.0.1', url]
    redirect = run(redirect_cmd)
    code, rh = h.parse(redirect.stdout)
    assert code == 301
    assert rh.get_all('Location') == [f'https://secure.example.test:{HTTPS}/health?source=header-lab&item=1']
    assert not rh.get_all('Strict-Transport-Security')
    follow = run(['curl', '--noproxy', '*', '-fsS', '-L', '--max-redirs', '2', '--max-time', '8',
                  '--cacert', 'certificates/lab/ca.crt', '--resolve', f'secure.example.test:{HTTP}:127.0.0.1',
                  '--resolve', f'secure.example.test:{HTTPS}:127.0.0.1', '-o', '/dev/null',
                  '-w', '%{http_code} %{num_redirects}', url])
    assert follow.stdout == '200 1'
    # Host injection must not alter the fixed intended redirect target.
    hostile = run(redirect_cmd[:-1] + ['-H', 'Host: untrusted.example.test', url])
    assert h.parse(hostile.stdout)[1]['Location'] == rh['Location']
    save('redirect-verification.txt', '$ ' + shlex.join(redirect_cmd) + '\n' + redirect.stdout +
         '\nFollow redirect: ' + follow.stdout + '\nFixed Host target verification:\n' + hostile.stdout)
    versions = run(C + ['exec', '-T', 'nginx', 'nginx', '-V'])
    save('nginx-version.txt', versions.stdout + versions.stderr)
    node_version = run(C + ['exec', '-T', 'backend', 'node', '--version']).stdout.strip()
    images = []
    for service in ['nginx', 'backend']:
        cid = run(C + ['ps', '-q', service]).stdout.strip()
        info = json.loads(run(['docker', 'inspect', cid]).stdout)[0]
        image = json.loads(run(['docker', 'image', 'inspect', info['Image']]).stdout)[0]
        images.append({'service': service, 'image_reference': info['Config']['Image'],
                       'image_id': info['Image'], 'repo_digests': image['RepoDigests']})
    save('dependency-versions.json', {'images': images, 'backend_node': node_version,
         'host_openssl': run(['openssl', 'version']).stdout.strip(),
         'curl': run(['curl', '--version']).stdout.splitlines()[0],
         'docker_compose': run(['docker', 'compose', 'version']).stdout.strip()})
    summary = [
        ('Baseline HTTPS connectivity', status == 200),
        ('Corrected Nginx configuration / nginx -t', test.returncode == 0),
        ('Graceful configuration reload', deploy.returncode == 0),
        ('Nginx master process unchanged', checks['master_start_ticks_unchanged'] and checks['host_master_pid_unchanged']),
        ('TLS certificate chain and hostname validation', chain.returncode == tls.returncode == 0),
        ('Mismatched hostname rejected', mismatch.returncode == 60),
        ('HEAD response verification (including raw body absence)', all(r['verified'] for r in rows if r['method'] == 'HEAD') and not wire_body),
        ('GET body and header verification', all(r['verified'] for r in rows if r['method'] == 'GET')),
    ]
    summary += [(f'HTTP {code} security headers', all(r['verified'] for r in rows if r['status'] == code)) for code in [200, 403, 404, 500]]
    duplicates = json.loads((E / 'duplicate-header-verification.json').read_text())
    summary += [('No duplicate header occurrences or conflicting values', duplicates['verified']),
                ('HTTP-to-HTTPS 301 / path-query / fixed Host / follow 200', h.parse(redirect.stdout)[0] == 301 and follow.stdout == '200 1')]
    text = '\n'.join(f'{name}: {"PASS" if ok else "FAIL"}' for name, ok in summary)
    text += '\nBaseline required security headers: ABSENT (case-insensitive parsing)\n'
    text += '\n'.join(f'{k}: {v}' for k, v in h.REQUIRED.items()) + '\n'
    text += f'Conflicting duplicate values: {duplicates["conflicting_duplicate_values"]}\n'
    text += 'Security header delivery: VERIFIED.\nBrowser enforcement: Explained through authoritative documentation.\nIndependent browser enforcement tests: NOT EXECUTED.\n'
    text += f'Overall mandatory verification: {"PASS" if all(ok for _, ok in summary) else "FAIL"}\n'
    save('verification-summary.txt', text)
    print(text)
    assert all(ok for _, ok in summary)


if __name__ == '__main__':
    main()
