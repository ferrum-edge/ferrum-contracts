# Public release-workflow verification fixture

These are inert public Git objects for `ci/test_release_workflow.py`, not an
authorized Ferrum signer or release:

- `tag.txt`: raw SSH-signed annotated tag `contracts-edge-0.0.1`, Git tag
  object `1a0cde7f88d5166e9cea674c4e7e38acb60103fe`.
- `commit.txt`: raw target commit `d78067cf7e60611a51f93c66b5fcd85c0d04532c`
  referencing tree `44db5c5d79f3920815c545484865d3bb7a8ca890`.
- `allowed_signers`, `revoked_signers`, `release_record.md`: the three plain
  blobs that reconstruct tree `44db5c5d79f3920815c545484865d3bb7a8ca890`
  under `docs/` and `docs/releases/contracts-edge-0.0.1.md`.
- `signer.pub`: public Ed25519 key (`SHA256:7ovn8OQSR+xtNx+cgIaWriACKPFtIzuZck6vsgyUxSg`,
  principal `fixture@example.invalid`). The throwaway private key was discarded
  immediately after creating the inert tag object; no private key exists in
  this repository, and `ci/test_release_workflow.py` performs no key generation
  or signing. Never copy this test key into `docs/allowed_signers`.
