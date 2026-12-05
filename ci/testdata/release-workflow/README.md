# Public release-workflow verification fixture

These are inert public Git objects for `ci/test_release_workflow.py`, not an
authorized Ferrum signer or release:

- `tag.txt`: raw SSH-signed annotated tag `contracts-edge-0.0.1`, Git tag
  object `9368a97a8a5dc7b37f8778842f7bd6cb57c92786`.
- `commit.txt`: raw target commit `3e1df75a20e93a88fa80150ed749b7899f103384`
  referencing tree `c13242abc0faffde99f3a8112615cf6cb36aad62`.
- `allowed_signers`, `revoked_signers`, `release_record.md`: the three plain
  blobs that reconstruct tree `c13242abc0faffde99f3a8112615cf6cb36aad62`
  under `docs/` and `docs/releases/contracts-edge-0.0.1.md`.
- `signer.pub`: public Ed25519 key (`SHA256:D0KDCrtk6lig4typnetgH3pcZkApj2fRlG6z/MZfJzg`,
  principal `fixture@example.invalid`). The throwaway private key was discarded
  immediately after creating the inert tag object; no private key exists in
  this repository, and `ci/test_release_workflow.py` performs no key generation
  or signing. Never copy this test key into `docs/allowed_signers`.
