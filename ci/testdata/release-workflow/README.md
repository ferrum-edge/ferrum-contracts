# Public release-workflow verification fixture

These are inert public Git objects for `ci/test_release_workflow.py`, not an
authorized Ferrum signer or release:

- `tag.txt`: raw SSH-signed annotated tag `contracts-edge-0.0.1`, Git tag
  object `6e941ca8e4d0b6461edc51a2bcb8d8c6df075b02`.
- `commit.txt`: raw target commit `44c8633226223eb9a27b55996aa18f90132c60d6`
  referencing tree `4e0e42885b45e6556521d7dbe46a996a0199ead9`.
- `allowed_signers`, `revoked_signers`, `release_record.md`: the three plain
  blobs that reconstruct tree `4e0e42885b45e6556521d7dbe46a996a0199ead9`
  under `docs/` and `docs/releases/contracts-edge-0.0.1.md`.
- `signer.pub`: public Ed25519 key (`SHA256:JfYnhnw3wlKO2nSWePr5Ji9E5e7s0BzCAkCPTduFhp0`,
  principal `fixture@example.invalid`). The throwaway private key was discarded
  immediately after creating the inert tag object; no private key exists in
  this repository, and `ci/test_release_workflow.py` performs no key generation
  or signing. Never copy this test key into `docs/allowed_signers`.
