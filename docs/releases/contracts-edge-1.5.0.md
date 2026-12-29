# contracts-edge-1.5.0 release record

`contracts-edge-1.5.0` holds the contracts for Ferrum Edge `v1.5.0`. No schema major is
added or changed, no vocabulary value or meaning text changes, and no rule of a
generated configuration schema changes. The tag is the merge commit of its release PR.
The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.5.0)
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

Edge `v1.5.0` points to `bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`, the merge
commit of Edge PR #8308 on Edge `main`. It is a minor release, dated
2026-12-28. Edge's assets, checksums, signed container indices,
provenance, SBOMs and application qualification belong to the
[Edge `v1.5.0` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.5.0).
Every owner source used here is read directly from the Edge repository at that
commit and compared with `v1.4.0`
(`51db83be5d135b3d0351914a5555d52622a98865`).

The tagged `openapi.yaml` has SHA-256
`dc1303e9fb008bc615da53fc049978b4ceb76c1ee52bf4590e50f03066b3939b` and
`info.version: 1.5.0`. No diagnostic, conditional-backup, egress or deployment
component changes its wire shape.

## Vocabulary and schema refresh

All eight vocabularies set `edge_release: "v1.5.0"` and repin every Edge source
entry to `ref: "v1.5.0"` and
`commit: "bb0ac8d7ef7b4730503da236ac2ec4ede0a83366"`. Values observed in other
products retain those products' recorded provenance.

- **Gateway errors** (`vocabularies/gateway-errors.json`): the 21 `ErrorClass`
  values and their meanings, nine `X-Gateway-Error` tokens, 27 metric labels,
  class-to-token mapping and rejection-phase mapping are unchanged. `src/retry.rs`,
  `src/proxy/mod.rs` and `docs/error_classification.md` are byte-identical to
  `v1.4.0`.
- **Gateway headers** (`vocabularies/gateway-headers.json`): names, prefixes,
  roles, directions, availability and `not_headers` entries are unchanged.
  `src/proxy/headers.rs`, `src/proxy/mod.rs`, `src/plugins/mod.rs` and
  `docs/plugins.md` are byte-identical to `v1.4.0`.
- **Plugin catalog** (`vocabularies/plugin-catalog.json`): the 82 plugins, two
  removed plugins, priorities, phases, protocols, failure policies and config
  requirements are unchanged. `src/plugins/mod.rs` and
  `src/plugins/builtin_parity.rs` are byte-identical to `v1.4.0`.
  `config_schema_document` repins to the Edge `v1.5.0` `openapi.yaml`.
- **Attribution, egress, sensitivity, reserved headers and MCP bridge**:
  `provisioned-by.json`, `backend-egress-policy.json`,
  `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are unchanged in content. Of their sources, only
  `openapi.yaml` and `docs/admin_api.md` differ from `v1.4.0`, in parts that are not
  read here.
- **Edge `main`**: `main_branch_delta` in the three files that carry it names Edge
  `main` `bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`, the release commit itself, and
  lists no changes.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 stays frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - `admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2
    and `vocabulary-backend-egress-policy` v2 keep their wire shapes and repin
    their Edge provenance.
  - The three legacy v1 majors are byte-identical to `contracts-edge-1.4.0`.
- **Non-Edge owner contracts and fixtures**: Anvil's `diagnostic-finding` v1,
  GitForgeOps's `gitforgeops-resource` v1, Alloy's `diagnostic-report` v1,
  `service-manifest` v1 and qualification file, and every fixture are
  byte-identical to `contracts-edge-1.4.0`.

## Owner configuration compatibility check (`v1.4.0` to `v1.5.0`)

All 82 `plugin-config-schemas/` files and all five `resource-schemas/` files were
compared per [release-process.md](../release-process.md#after-an-edge-release).

- **Breaking changes**: none.
- **Compatible changes**: none.
- **Description text changes**: none.
- Every generated file changes only `$id`, its top-level `description` provenance
  text and `x-generated.source`.
- Outside these files, `openapi.yaml` changes `info.version`, the example version
  strings and the `500` answer of `POST /restore`: it adds `restore_error_details` and
  updates the description of `failure_class`.

The Rust-only rules listed in
[`resource-schemas/README.md`](../../resource-schemas/README.md#rules-that-are-not-in-these-schemas)
are unchanged.

## Edge `v1.5.0` runtime changes for contract consumers

These are owner runtime changes, not schema or vocabulary changes; details are in
[plugin-config-admission.md](../plugin-config-admission.md#edge-v150-admission-and-config-changes)
and [admin-contracts.md](../admin-contracts.md#edge-v150-admin-rules). `v1.5.0` refuses
no configuration or backup that `v1.4.0` accepted.

- The `500` answer of an unconditional `POST /restore` for a stored resource that
  cannot be decoded has the new field `restore_error_details` with `resource_type`
  and, when it is known, `resource_id`.
- On SQL stores, a stored gateway trust bundle that cannot be decoded stops such a
  restore with `500` and `failure_class: "data_integrity"`; `v1.4.0` answered `503`.
  On MongoDB, `restore_errors` names a resource by its id, no longer by the document
  `_id`.
- `request_deduplication` keeps stored responses that a cleanup could drop before
  (Edge #8266).
- SQL migration `V002` and version 2 of the MongoDB index plan add one index on
  `config_changes` (Edge #8270). It is the first database migration of the `1.x`
  line. `v1.4.0` refuses to start on a migrated database, so back up the database
  before the upgrade.
- The ConfigSync protocol revision stays 12 and the build identity becomes
  `1.5.0+configsync.r12`, so `1.4.0` and `1.5.0` control and data planes refuse to
  sync and are upgraded together. `MeshSubscribe` refuses a peer on another
  major.minor version, so `1.4.0` and `1.5.0` mesh peers are upgraded together
  too. `v1.5.0` adds no setting.

## Source paths

The Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
read at `bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`. Of all sources named in the
vocabularies and schemas, only `openapi.yaml`, `docs/admin_api.md`,
`docs/admin_backup_restore.md`, `src/config/db_backend.rs`,
`src/config/db_loader.rs` and `src/config/mongo_store.rs` differ from `v1.4.0`.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting Edge `v1.5.0` pin `contracts-edge-1.5.0` and update the assertions
listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
