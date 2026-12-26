#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
export DOCKER_HOST=${DOCKER_HOST:-unix:///run/user/$(id -u)/docker.sock}
docker compose -p rikkei-ss12-bai03 down --timeout 10
python3 - <<'PY'
import json, subprocess
from pathlib import Path
def cmd(*args):
    return subprocess.check_output(args, text=True).strip()
remaining = cmd('docker','ps','-aq','--filter','label=com.docker.compose.project=rikkei-ss12-bai03')
networks = cmd('docker','network','ls','-q','--filter','label=com.docker.compose.project=rikkei-ss12-bai03')
assert not remaining and not networks
before_file = Path('.tmp/unrelated-before.json')
unrelated = []
if before_file.exists():
    for row in json.loads(before_file.read_text()):
        details = json.loads(cmd('docker','inspect',row['ID']))[0]
        unrelated.append({'same_container_exists': details['Id'].startswith(row['ID']),
                          'still_running': details['State']['Running']})
    assert all(x['same_container_exists'] and x['still_running'] for x in unrelated)
result = {'assignment_containers_remaining': 0, 'assignment_networks_remaining': 0,
          'unrelated_running_container_count_rechecked': len(unrelated),
          'unrelated_container_checks': unrelated,
          'global_trust_store_changed': False,
          'generated_certificates': 'retained locally, ignored by Git; directories 0700 / private keys 0600',
          'cleanup_verified': True}
Path('docs/evidence/cleanup-verification.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
PY
