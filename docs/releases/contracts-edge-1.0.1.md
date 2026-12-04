# contracts-edge-1.0.1 release record

`contracts-edge-1.0.1` holds the contracts for Ferrum Edge `v1.0.1`. The tag is
the merge commit of its release PR. The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.0.1)
records the Contracts tag identity, publication time and tag verification
evidence.

This release follows the signed-tag policy in
[release-signing.md](../release-signing.md), requiring an SSH-signed annotated
tag made by an authorized maintainer with no unsigned fallback. The tag object
SHA, signer fingerprint, trust-policy commit and verification result exist only
after tagging and belong to the GitHub release notes rather than to this file.

The
[stability promise for `contracts-edge-1.*`](../versioning.md#stability-promise-for-contracts-edge-1)
applies throughout the `1.*` line: every schema major present at
`contracts-edge-1.0.0` remains present, breaking changes ship as side-by-side
`v<N+1>` files, and the three legacy majors (`backend-egress-policy` v1,
`vocabulary-backend-egress-policy` v1 and `admin-deployment-snapshot` v1) stay
present for readers of historical pre-`v0.9.13` payloads.

## Edge source

Edge `v1.0.1` points to `a2974b9f1594de32fec3722612f899946486a8ab`. It is the
`1.0` patch release cut directly after `v1.0.0`
(`300d8d064e2ebf2e1d729978f696b0d132884576`) to deliver the first `1.0` Edge
binary and container artifacts after all three `v1.0.0` release workflow
attempts timed out on `macos-26-arm64` runners (Edge #7563, #7564). Edge's
assets, checksums, signed container indices, provenance, SBOMs and application
qualification belong to the
[Edge `v1.0.1` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.0.1).
Every owner source used here is read directly from the Edge repository at
`a2974b9f1594de32fec3722612f899946486a8ab` and compared with `v1.0.0` by
`git diff v1.0.0 a2974b9f1594de32fec3722612f899946486a8ab`.

The tagged `openapi.yaml` has SHA-256
`f8f157402d2a01d3085e05e3d0be964ad66c4771616613b1c9804b6eeb8a5adf` and
`info.version: 1.0.1`. Relative to `v1.0.0`, no Rust source files under `src/`
changed, and the `openapi.yaml` diff changes only `info.version` (`1.0.0` to
`1.0.1`) and five example version strings (`"1.0.0"` to `"1.0.1"` in the
`GET /cluster` `cp_mode` example and `AdminMetricsGateway`/`BackupResponse`
`ferrum_version` examples). Every `PluginConfigBase`
per-plugin `if`/`then` pointer, `config_required_when_enabled` and
`scope_constraint` conditional, and every diagnostic, conditional-backup,
egress, deployment, attribution and resource OpenAPI component is byte-for-byte
identical in wire shape to `v1.0.0`.

## Vocabulary and schema refresh

Relative to [`contracts-edge-1.0.0`](contracts-edge-1.0.0.md),
`contracts-edge-1.0.1` introduces zero contract schema or vocabulary behavior
changes. All eight vocabularies set `edge_release: "v1.0.1"` and repin every
Edge source entry to `ref: "v1.0.1"` and
`commit: "a2974b9f1594de32fec3722612f899946486a8ab"`. Values observed in other
products retain those products' recorded provenance. No canonical schema adds a
new major or alters its wire shape.

- **Plugin catalog** (`vocabularies/plugin-catalog.json`): all 82 registered
  built-ins, two removed plugins, registration failure policies, parity
  priorities/phases/protocols, response-body producer and WebSocket framing
  membership, and every `PluginConfigBase` pointer,
  `config_required_when_enabled` and `scope_constraint` conditional are
  unchanged from `v1.0.0`. `config_schema_document` repins to Edge `v1.0.1`
  `openapi.yaml`
  (`f8f157402d2a01d3085e05e3d0be964ad66c4771616613b1c9804b6eeb8a5adf`).
  `main_branch_delta` resets cleanly against Edge `main`
  `a2974b9f1594de32fec3722612f899946486a8ab`.
- **Gateway errors** (`vocabularies/gateway-errors.json`): all 19 `ErrorClass`
  values, nine `X-Gateway-Error` tokens, 25 reserved HTTP metric labels,
  class-to-token mapping, rejection-phase mapping and
  `http_backend_failure_status_and_body` statuses are unchanged from `v1.0.0`
  (`src/retry.rs`, `src/proxy/mod.rs`, `docs/error_classification.md` and
  `docs/size_limits.md` are byte-identical to `v1.0.0`). `main_branch_delta`
  resets cleanly against Edge `main`
  `a2974b9f1594de32fec3722612f899946486a8ab`.
- **Gateway headers** (`vocabularies/gateway-headers.json`): all header names,
  prefixes, roles, directions, availability values, behavior notes and
  `not_headers` entries are unchanged from `v1.0.0`; Edge source entries repin
  to `v1.0.1` (`a2974b9f1594de32fec3722612f899946486a8ab`). `main_branch_delta`
  resets cleanly against Edge `main`
  `a2974b9f1594de32fec3722612f899946486a8ab`.
- **Attribution, egress, sensitivity, reserved headers and MCP bridge**:
  `provisioned-by.json`, `backend-egress-policy.json`,
  `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are unchanged in content from `v1.0.0` (all owner
  Rust sources are byte-identical to `v1.0.0`) and repin `edge_release` and
  Edge provenance to `v1.0.1` (`a2974b9f1594de32fec3722612f899946486a8ab`).
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 (`schemas/diagnostic-ref/v1.schema.json`): wire shape
    and all five `DiagnosticRef*` OpenAPI components are unchanged from
    `v1.0.0`; canonical v1 bytes remain frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - The four current Edge-owned admin/egress schemas
    (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
    and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema keep
    unchanged wire shapes and repin their Edge provenance to `v1.0.1`
    (`a2974b9f1594de32fec3722612f899946486a8ab`).
  - Legacy v1 majors (`backend-egress-policy` v1,
    `vocabulary-backend-egress-policy` v1, `admin-deployment-snapshot` v1),
    Alloy-owned schemas (`diagnostic-report` v1, `service-manifest` v1 at Alloy
    `v0.1.0`), Anvil/GitForgeOps schemas, fixtures and qualification cases
    remain byte-identical to `contracts-edge-1.0.0`.

## Owner configuration compatibility check (`v1.0.0` to `v1.0.1`)

Comparing Edge `v1.0.0` (`300d8d064e2ebf2e1d729978f696b0d132884576`) with Edge
`v1.0.1` (`a2974b9f1594de32fec3722612f899946486a8ab`) across all 82
`plugin-config-schemas/` files and all five `resource-schemas/` files per
[release-process.md](../release-process.md#after-an-edge-release):

- **Breaking changes**: none.
- **Compatible schema changes**: none.
- **Pin metadata refresh only**: every one of the 82 `plugin-config-schemas/`
  files and five `resource-schemas/` files is regenerated by
  `ci/plugin_config_schemas.py` from Edge `v1.0.1` `openapi.yaml` and changes
  only `$id` (`edge-v1.0.0` to `edge-v1.0.1`), `description` provenance text,
  and `x-generated.source` (`ref`, `commit`, `sha256`).

## Edge `v1.0.1` runtime and build identity note

All `1.0` admin, deployment, database rebuild, backup/restore, header and
plugin configuration admission rules documented in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md),
[admin-contracts.md](../admin-contracts.md#admin-authorization-and-write-rules),
[deployment-contracts.md](../deployment-contracts.md#edge-v101-unchanged-deployment-envelopes)
and
[plugin-config-admission.md](../plugin-config-admission.md#edge-v101-admission-and-config-changes)
remain unchanged in Edge `v1.0.1`. Because Edge's crate version bumps from
`1.0.0` to `1.0.1`, the ConfigSync build identity bumps from
`1.0.0+configsync.r10` to `1.0.1+configsync.r10`; control planes and data
planes must run the same build.

## Source paths

All Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
re-verified at `a2974b9f1594de32fec3722612f899946486a8ab`: every Rust source
file (`src/`) and every listed contract-governing document except
`docs/upgrade_guide.md` and `CHANGELOG.md` is byte-identical to `v1.0.0`,
`openapi.yaml` updates only `info.version` and the five example version strings
from `1.0.0` to `1.0.1`, and `docs/upgrade_guide.md`, `CHANGELOG.md`,
`README.md` and `docs/migrations.md` update operator and release wording for
`v1.0.1` without changing any contract or admission rule.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting the `1.0` Edge line pin `contracts-edge-1.0.1` directly (combining the
`1.0` contract transition from [`contracts-edge-1.0.0`](contracts-edge-1.0.0.md)
with the `v1.0.1` provenance pin; see
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin)).
