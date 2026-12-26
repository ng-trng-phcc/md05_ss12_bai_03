# Source provenance and dependency record

Các repository nguồn được inspect khi chúng ở trạng thái clean; không sửa chúng và không copy working tree đang được chỉnh sửa.

| Repository | Inspected commit | Reused idea |
|---|---|---|
| `/home/white_ember/DevOps-Lab/md05_ss11_bai_03` | `38675db280eadf8b78f898cc4d72048429d38ebf` | HTTPS lab, local CA script pattern, Nginx loopback mapping |
| `/home/white_ember/DevOps-Lab/md05_ss11_bai_04` | `ffc428395c4b27f19bbcd9a1b9ad4f7be418b56f` | Nginx graceful reload and process continuity evidence |
| `/home/white_ember/DevOps-Lab/md05_ss12_bai_01` | `9176799c4fc528b62bb9885b2fadeeca30a91c2e` | Nginx `1.30.9-alpine`, shared network namespace, Node educational fixture style |
| `/home/white_ember/DevOps-Lab/md05_ss12_bai_02` | `d67df2d2365dd86b30977b228adae826ff154b68` | Runtime report/provenance conventions; no business or timeout logic copied |

## Actual runtime dependency record

The exact image references and digests are in `docs/evidence/dependency-versions.json`:

- `nginx:1.30.9-alpine@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce`
- `node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400`
- Runtime Node observed in container: `v22.24.0`.
- Docker Compose observed: `5.8.0`.
- Nginx version output is recorded in `docs/evidence/nginx-version.txt`.

The repository is an independent new Git history. “Reuse” means documented architecture/provenance, not parent-child Git history.
