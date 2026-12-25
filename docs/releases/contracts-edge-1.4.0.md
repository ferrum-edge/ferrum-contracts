# contracts-edge-1.4.0 release record

`contracts-edge-1.4.0` holds the contracts for Ferrum Edge `v1.4.0`. It updates the
meaning of three error classes and lists what Edge newly refuses. No schema major is
added or changed, no vocabulary value is added, renamed or removed, and no rule of a
generated configuration schema changes. The tag is the merge commit of its release PR.
The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.4.0)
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

Edge `v1.4.0` points to `51db83be5d135b3d0351914a5555d52622a98865`, the merge
commit of Edge PR #8303 on Edge `main`. It is a minor release, dated
2026-12-25. Edge's assets, checksums, signed container indices,
provenance, SBOMs and application qualification belong to the
[Edge `v1.4.0` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.4.0).
Every owner source used here is read directly from the Edge repository at that
commit and compared with `v1.3.0`
(`31b54427a73511f4702121b35bbc8f4b194f2718`).

The tagged `openapi.yaml` has SHA-256
`c45256e3a74d1bd97105ac03a9005ef12f11eb46bf0ffb2946052477ff818823` and
`info.version: 1.4.0`. No diagnostic, conditional-backup, egress or deployment
component changes its wire shape.

## Vocabulary and schema refresh

All eight vocabularies set `edge_release: "v1.4.0"` and repin every Edge source
entry to `ref: "v1.4.0"` and
`commit: "51db83be5d135b3d0351914a5555d52622a98865"`. Values observed in other
products retain those products' recorded provenance.

- **Gateway errors** (`vocabularies/gateway-errors.json`): the 21 `ErrorClass`
  values, nine `X-Gateway-Error` tokens, 27 metric labels, class-to-token mapping
  and rejection-phase mapping are unchanged. Some failures get another existing
  class:
  - `protocol_error` instead of `connection_reset`: a native gRPC response that the
    gateway buffers and the backend ends with `RST_STREAM` or `GOAWAY`, whatever the
    reason. A streamed response already had this class. The client still gets
    `UNAVAILABLE` under HTTP `200` (Edge #8252).
  - `connection_pool_error` instead of `protocol_error`: a request on a mesh sidecar's
    own HTTP/2 connection to a peer that the peer refused with `REFUSED_STREAM` or
    excluded from a graceful `GOAWAY`, when the request has no body or the gateway
    still holds all of it. The token changes with the class, from `backend_error` to
    `connection_failure`. `retry_on_connect_failure` alone then decides on a replay,
    whatever the method (Edge #8258).
  - `protocol_error` or `connection_closed`: an HTTP/3 backend response to an HTTP/3
    client that is longer or shorter than its `Content-Length`. `v1.3.0` passed it on
    as complete (Edge #8252).
  - `response_failed` in Edge's changelog is not an error class. It is a new `reason`
    label of `ferrum_mesh_service_waypoint_l7_tunnel_terminations_total` (Edge #8254),
    which no vocabulary here lists.
- **Gateway headers** (`vocabularies/gateway-headers.json`): names, prefixes,
  roles, directions, availability and `not_headers` entries are unchanged.
  `src/proxy/headers.rs`, `refresh_backend_gateway_assertion_headers` and the identity
  accessors of `RequestContext` are identical to `v1.3.0`.
- **Plugin catalog** (`vocabularies/plugin-catalog.json`): the 82 plugins, two
  removed plugins, priorities, phases, protocols, failure policies and config
  requirements are unchanged. The registration tables in `src/plugins/mod.rs` are
  identical to `v1.3.0`, and `src/plugins/builtin_parity.rs` is byte-identical.
  `config_schema_document` repins to the Edge `v1.4.0` `openapi.yaml`.
- **Attribution, egress, sensitivity, reserved headers and MCP bridge**:
  `provisioned-by.json`, `backend-egress-policy.json`,
  `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are unchanged in content. Of their sources, only
  `openapi.yaml`, `src/config/env_config.rs` (two comments) and `src/admin/crud.rs`
  (not the function that is read here) differ from `v1.3.0`.
- **Edge `main`**: `main_branch_delta` in the three files that carry it names Edge
  `main` `51db83be5d135b3d0351914a5555d52622a98865`, the release commit itself, and
  lists no changes.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 stays frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - `admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2
    and `vocabulary-backend-egress-policy` v2 keep their wire shapes and repin
    their Edge provenance.
  - The three legacy v1 majors are byte-identical to `contracts-edge-1.3.0`.
- **Non-Edge owner contracts and fixtures**: Anvil's `diagnostic-finding` v1,
  GitForgeOps's `gitforgeops-resource` v1, Alloy's `diagnostic-report` v1,
  `service-manifest` v1 and qualification file, and every fixture are
  byte-identical to `contracts-edge-1.3.0`.

### Why no new schema major

The [versioning rules](../versioning.md#closed-enumerations) ask for a new major
when a value that a schema copies is removed, renamed or gets another meaning. No
versioned schema copies `ErrorClass` values: `diagnostic-ref` v1 carries the class
as an open string. The classes keep their spelling, token, `request_reached_wire`
value and log kind; Edge `v1.4.0` only assigns them in other cases.

## Owner configuration compatibility check (`v1.3.0` to `v1.4.0`)

All 82 `plugin-config-schemas/` files and all five `resource-schemas/` files were
compared per [release-process.md](../release-process.md#after-an-edge-release).

- **Breaking changes**: none.
- **Compatible changes**: none.
- **Description text changes**: `jwks_auth` `cache_verified_tokens` (also in
  `PluginConfigCreate`) and `allowed_ws_origins` in `ProxyCreate`.
- The other 81 plugin schemas and three resource schemas change only `$id`, their
  top-level `description` provenance text and `x-generated.source`.
- Outside these files, `openapi.yaml` changes `info.version`, five example version
  strings and the descriptions of the `POST /batch` `409` and of
  `X-Ferrum-Namespace-Unserved`.

The Rust-only rules listed in
[`resource-schemas/README.md`](../../resource-schemas/README.md#rules-that-are-not-in-these-schemas)
are unchanged. Edge finds route conflicts through an index now, with the same
overlap rules (Edge #8264).

## What Edge `v1.4.0` refuses

Edge's
[support policy](https://github.com/ferrum-edge/ferrum-edge/blob/51db83be5d135b3d0351914a5555d52622a98865/docs/support_policy.md#tighter-validation)
allows a minor release to refuse more in some cases. `v1.3.0` accepted these, and
Edge marks them **Breaking.** in its
[upgrade guide](https://github.com/ferrum-edge/ferrum-edge/blob/51db83be5d135b3d0351914a5555d52622a98865/docs/upgrade_guide.md#at-a-glance-140).
None of them is a schema rule. Who is affected and what to use instead is in
[plugin-config-admission.md](../plugin-config-admission.md#what-v140-refuses).

- `POST /restore` of a proxy-scoped plugin config whose `proxy_id` names a proxy that
  does not support the plugin: `400` (Edge #8251). `v1.3.0` stored a conditional
  restore of it on MongoDB and answered `503` on the SQL stores.
  `ferrum-edge validate --backup` finds it.
- A value that is too long for its column on a MySQL server without strict mode, which
  cut it before (Edge #8252).
- An HTTP/3 backend response that does not match its `Content-Length`: the stream of
  an HTTP/3 client is reset (Edge #8252).
- An uploaded file whose metadata the multipart schema of `openapi_validator` does not
  allow, also when the part has an `encoding` (Edge #8252).
- A custom plugin that writes out every field of `BackendTlsConfig` does not compile
  (Edge #8297).

## Edge `v1.4.0` runtime changes for contract consumers

These are owner runtime changes, not schema or vocabulary changes; details are in
[plugin-config-admission.md](../plugin-config-admission.md#changed-plugin-behavior)
and [admin-contracts.md](../admin-contracts.md#edge-v140-admin-rules).

- The cache keys of `ai_semantic_cache` and `response_caching` cover more fields of
  the proxy. `ai_semantic_cache` entries that `v1.3.0` stored in Redis are not used
  again (Edge #8252).
- `ai_semantic_cache` accepts `redis_local_copy_max_bytes` in a decimal spelling such
  as `1024.0`, as its schema already said. `v1.3.0` refuses it (Edge #8252).
- A control plane broadcasts soon also when a restore was committed but answers an
  error for the namespace registry row or the restore guard alone, unless
  `apply=async` is given (Edge #8251 and #8252).
- An HTTP/2 upload without `Content-Length` whose first target does not resolve gets
  the `502` of that attempt instead of reaching the next target without its body
  (Edge #8259).
- The ConfigSync protocol revision stays 12 and the build identity becomes
  `1.4.0+configsync.r12`, so `1.3.0` and `1.4.0` control and data planes refuse to
  sync and are upgraded together. `MeshSubscribe` refuses a peer on another
  major.minor version, so `1.3.0` and `1.4.0` mesh peers are upgraded together
  too. `v1.4.0` adds no setting and no database migration.

## Source paths

The Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
read at `51db83be5d135b3d0351914a5555d52622a98865`. `src/admin/provisioning.rs`,
`src/admin/preconditions.rs`, `src/admin/backend_egress_policy.rs`,
`src/admin/deployment_mutations.rs`, `src/admin/conditional_snapshots.rs`,
`src/admin/backup.rs`, `src/grpc/backend_egress_attestation.rs`,
`src/config/deployment_mutation.rs`, `src/diagnostic_ref.rs`,
`src/proxy/headers.rs`, `docs/admin_api.md`, `docs/admin_backup_restore.md`,
`docs/deployment_mutations.md` and `docs/size_limits.md` are byte-identical to
`v1.3.0`.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting Edge `v1.4.0` pin `contracts-edge-1.4.0` and update the assertions
listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
