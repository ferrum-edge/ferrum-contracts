# contracts-edge-1.2.1 release record

`contracts-edge-1.2.1` holds the contracts for Ferrum Edge `v1.2.1`. No schema
rule, vocabulary value or fixture changes from `contracts-edge-1.2.0`; only
version and source references move. The tag is the merge commit of its release
PR. The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.2.1)
records the Contracts tag identity, publication time and tag verification
evidence.

This release follows the signed-tag policy in
[release-signing.md](../release-signing.md), requiring an SSH-signed annotated
tag made by an authorized maintainer with no unsigned fallback. Its GitHub
release is published by the `Publish release` workflow
(`.github/workflows/release.yml`) from this file when the signed tag is pushed;
see [release-process.md](../release-process.md#tagging). The tag object SHA,
signer fingerprint, trust-policy commit and verification result exist only
after tagging and belong to the GitHub release notes rather than to this file.

The
[stability promise for `contracts-edge-1.*`](../versioning.md#stability-promise-for-contracts-edge-1)
applies throughout the `1.*` line: every schema major present at
`contracts-edge-1.0.0` remains present, breaking changes ship as side-by-side
`v<N+1>` files, and the three legacy majors (`backend-egress-policy` v1,
`vocabulary-backend-egress-policy` v1 and `admin-deployment-snapshot` v1) stay
present for readers of historical pre-`v0.9.13` payloads.

## Edge source

Edge `v1.2.1` points to `39f4422d16d24aac8e246648900b9c58b72f1d1d`, the merge
commit of Edge PR #8209 on Edge `main`. It is a patch release on the Edge `1.2`
line, dated 2026-12-23. Edge's assets, checksums, signed container indices,
provenance, SBOMs and application qualification belong to the
[Edge `v1.2.1` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.2.1).
Every owner source used here is read directly from the Edge repository at that
commit and compared with `v1.2.0`
(`409d89d65fa3df52f014e669d43735337dbd9865`).

The tagged `openapi.yaml` has SHA-256
`e33a3611b0042510d89f1966f6d5a66d300fc0924bf8852ff5d9829e529ce52b` and
`info.version: 1.2.1`. Relative to `v1.2.0`, its diff changes only
`info.version` and five example version strings (`"1.2.0"` to `"1.2.1"`). No
type, property, `required` list, enum, pattern, bound, `additionalProperties`
or description changes.

## Vocabulary and schema refresh

All eight vocabularies set `edge_release: "v1.2.1"` and repin every Edge source
entry to `ref: "v1.2.1"` and
`commit: "39f4422d16d24aac8e246648900b9c58b72f1d1d"`. Values observed in other
products retain those products' recorded provenance.

- **Gateway errors** (`vocabularies/gateway-errors.json`): the 21 `ErrorClass`
  values, nine `X-Gateway-Error` tokens, class-to-token mapping and
  rejection-phase mapping are unchanged. `src/retry.rs`,
  `docs/error_classification.md`, `docs/size_limits.md` and `src/proxy/` are
  byte-identical to `v1.2.0`.
- **Gateway headers** (`vocabularies/gateway-headers.json`): names, prefixes,
  roles, directions, availability and `not_headers` entries are unchanged.
  `src/proxy/headers.rs`, `docs/plugins.md` and `docs/admin_api.md` are
  byte-identical to `v1.2.0`. `docs/mesh.md` changes only its mesh configuration
  client text, not the sections that this vocabulary cites.
- **Plugin catalog** (`vocabularies/plugin-catalog.json`): the 82 plugins, two
  removed plugins, priorities, phases, protocols, failure policies and config
  requirements are unchanged (`src/plugins/` is byte-identical to `v1.2.0`).
  `config_schema_document` repins to the Edge `v1.2.1` `openapi.yaml`.
- **Attribution, egress, sensitivity, reserved headers and MCP bridge**:
  `provisioned-by.json`, `backend-egress-policy.json`,
  `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are unchanged in content.
- **Edge `main`**: `main_branch_delta` in the three files that carry it syncs to
  Edge `main` `39f4422d16d24aac8e246648900b9c58b72f1d1d`.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 stays frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - `admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2
    and `vocabulary-backend-egress-policy` v2 keep their wire shapes and repin
    their Edge provenance.
  - The three legacy v1 majors are byte-identical to `contracts-edge-1.2.0`.
- **Non-Edge owner contracts and fixtures**: Anvil's `diagnostic-finding` v1,
  GitForgeOps's `gitforgeops-resource` v1, Alloy's `diagnostic-report` v1,
  `service-manifest` v1 and qualification file, and every fixture are
  byte-identical to `contracts-edge-1.2.0`.

## Owner configuration compatibility check (`v1.2.0` to `v1.2.1`)

All 82 `plugin-config-schemas/` files and all five `resource-schemas/` files were
compared per [release-process.md](../release-process.md#after-an-edge-release).

- **Breaking changes**: none.
- **Compatible schema changes**: none.
- **Description text changes**: none.
- **Pin metadata refresh only**: every generated file changes only `$id`
  (`edge-v1.2.0` to `edge-v1.2.1`), its top-level `description` provenance text
  and `x-generated.source` (`ref`, `commit`, `sha256`).

## Edge `v1.2.1` runtime changes for contract consumers

These are owner runtime fixes, not schema or vocabulary changes; details are in
[plugin-config-admission.md](../plugin-config-admission.md#edge-v121-admission-and-config-changes).

- An HTTP/2 or gRPC request that is handed to a backend connection while it
  closes fails at once with the existing class `connection_pool_error`, instead
  of after `backend_read_timeout_ms` (Edge #8205).
- A data plane waits at most 30 seconds for the answer to `Subscribe`, 150
  before (Edge #8205). Mesh configuration clients and the SPIRE agent client
  also have connection and first-message limits (Edge #8206).
- The sample `docker-compose.yml` publishes the control plane's gRPC port on
  host loopback only (Edge #8204).
- The ConfigSync protocol revision stays 12 and the build identity becomes
  `1.2.1+configsync.r12`, so `1.2.0` and `1.2.1` control and data planes refuse
  to sync and are upgraded together. `v1.2.1` adds no database migration.

## Source paths

The Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
read at `39f4422d16d24aac8e246648900b9c58b72f1d1d`. Relative to `v1.2.0`,
`openapi.yaml` changes only the version strings above, and `docs/mesh.md`
changes outside the sections that the contracts cite. Every other Edge path in
the provenance of a vocabulary or schema is byte-identical to `v1.2.0`.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. The files
of `contracts-edge-1.2.0` also describe Edge `v1.2.1`. Consumers that move their
own qualification to Edge `v1.2.1` pin `contracts-edge-1.2.1` and update the
assertions listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
