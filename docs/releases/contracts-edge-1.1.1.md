# contracts-edge-1.1.1 release record

`contracts-edge-1.1.1` holds the contracts for Ferrum Edge `v1.1.1`, refreshes
Anvil and GitForgeOps owner schema provenance to their `1.1.0` releases, adds
GitForgeOps `MeshConfig` `virtual_service_http_routes` validation within v1,
and syncs Edge `main` delta anchors to Edge `main`
`ab8e260f3028450d6dbb025235ab663b8df7e603`. The tag is the merge commit of its
release PR. The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.1.1)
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

Edge `v1.1.1` points to `ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`, the merge
commit of Edge PR #7601 on Edge `main`. It is a patch release on the Edge `1.1`
line, dated 2026-12-12. Edge's assets, checksums, signed container indices,
provenance, SBOMs and application qualification belong to the
[Edge `v1.1.1` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.1.1).
Every owner source used here is read directly from the Edge repository at
`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13` and compared with `v1.1.0`
(`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`) by
`git diff v1.1.0 ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`.

The tagged `openapi.yaml` has SHA-256
`b14909f8f08ba870604110248db9fc1561e7db624b9198c3fe2318d4dfac0c4b` and
`info.version: 1.1.1`. Relative to `v1.1.0`, its diff changes only
`info.version` and five example version strings (`"1.1.0"` to `"1.1.1"`). No
type, property, `required` list, enum, pattern, bound, `additionalProperties`
or description changes. Every `PluginConfigBase` per-plugin `if`/`then`
pointer, `config_required_when_enabled` and `scope_constraint` conditional, and
every diagnostic, conditional-backup, egress, deployment and attribution
OpenAPI component is unchanged in wire shape from `v1.1.0` (the
`BackupResponse.ferrum_version` example value aside).

## Vocabulary and schema refresh

Relative to [`contracts-edge-1.1.0`](contracts-edge-1.1.0.md),
`contracts-edge-1.1.1` adds no schema major or Edge vocabulary value change.
All eight vocabularies set `edge_release: "v1.1.1"` and repin every Edge source
entry to `ref: "v1.1.1"` and
`commit: "ff9cd8e0fc4a1456505d378d922773e9b3fbdb13"`. Values observed in other
products retain those products' recorded provenance.

- **Plugin catalog** (`vocabularies/plugin-catalog.json`): all 82 registered
  built-ins, two removed plugins, registration failure policies, parity
  priorities/phases/protocols, response-body producer and WebSocket framing
  membership, and every `PluginConfigBase` pointer,
  `config_required_when_enabled` and `scope_constraint` conditional are
  unchanged from `v1.1.0` (`src/plugins/mod.rs` and
  `src/plugins/builtin_parity.rs` are byte-identical to `v1.1.0`).
  `config_schema_document` repins to Edge `v1.1.1` `openapi.yaml`
  (`b14909f8f08ba870604110248db9fc1561e7db624b9198c3fe2318d4dfac0c4b`).
  `main_branch_delta` syncs to Edge `main`
  `ab8e260f3028450d6dbb025235ab663b8df7e603` (`openapi.yaml` SHA-256
  `9bc263570bf0073bdd5a885e4e8b06af36b18f93ecff0a0651eb6948d8adf8f7`),
  recording the post-`v1.1.1` Edge `main` additions and admission tightenings
  (native `pagerduty` and `opsgenie` channels and sensitivity rules in
  `proxy_alerts` from Edge #7613, optional Istio outlierDetection fields on
  `PassiveHealthCheck` and the `16777215` cap on
  `MeshOutlierDetection.consecutive_errors` from Edge #7609, Gateway API
  `TLSRoute` Terminate SNI group descriptions and ConfigSync revision 11 from
  Edge #7620, `ServiceEntry.workloadSelector` endpoint selection, the `65535`
  weight cap on `Workload.weight` / `MeshEndpoint.weight`, optional
  `MeshEndpoint.locality` and mismatched-namespace / duplicate-port-key
  refusals from Edge #7618, and H3 plain-bridge gRPC-Web 413/408 reject-path
  decorators and `response_committed` observer / `request_deduplication`
  in-flight release from Edge #7605).
- **Gateway errors** (`vocabularies/gateway-errors.json`): all 19 `ErrorClass`
  values, nine `X-Gateway-Error` tokens, 25 reserved HTTP metric labels,
  class-to-token mapping, rejection-phase mapping and
  `http_backend_failure_status_and_body` statuses are unchanged.
  `src/retry.rs`, `docs/error_classification.md` and `docs/size_limits.md` are
  byte-identical to `v1.1.0`; `src/proxy/mod.rs` changes only native HTTP/3
  backend `Host` synthesis and deduplication (#7594). `main_branch_delta` syncs
  to Edge `main` `ab8e260f3028450d6dbb025235ab663b8df7e603`, recording the
  post-`v1.1.1` Edge `main` raw diagnostic rejection phase
  `request_body_refused_during_dispatch` and `response_committed` observer /
  `request_deduplication` in-flight release on the two pre-wire upload
  terminals (Edge #7605, no `X-Gateway-Error` token) and RFC 8441 Extended
  CONNECT WebSocket upgrades over h2c Unix-socket backends (Edge #7622).
- **Gateway headers** (`vocabularies/gateway-headers.json`): all header names,
  prefixes, roles, directions, availability values and `not_headers` entries
  are unchanged. `src/proxy/headers.rs`,
  `refresh_backend_gateway_assertion_headers`, the `RequestContext` identity
  accessors, `src/plugins/mesh/`, `docs/plugins.md`,
  `docs/plugin_execution_order.md`, `docs/admin_api.md` and
  `docs/load_balancing.md` are byte-identical to `v1.1.0`. `main_branch_delta`
  syncs to Edge `main` `ab8e260f3028450d6dbb025235ab663b8df7e603`.
- **Attribution, egress, sensitivity, reserved headers and MCP bridge**:
  `provisioned-by.json`, `backend-egress-policy.json`,
  `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are unchanged in content; every owner Rust source
  and cited doc section is byte-identical to `v1.1.0`. All five repin
  `edge_release` and Edge provenance to `v1.1.1`.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 (`schemas/diagnostic-ref/v1.schema.json`): wire shape,
    `src/diagnostic_ref.rs` and the `DiagnosticRef*` OpenAPI components are
    byte-identical to `v1.1.0`; canonical v1 bytes remain frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - The four current Edge-owned admin/egress schemas
    (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
    and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema keep
    unchanged wire shapes (`src/admin/`, `src/config/`, `src/grpc/` and every
    backup, egress and deployment OpenAPI component are byte-identical to
    `v1.1.0`, apart from the `BackupResponse.ferrum_version` example value) and
    repin their Edge provenance to `v1.1.1`.
  - Legacy v1 majors (`backend-egress-policy` v1,
    `vocabulary-backend-egress-policy` v1, `admin-deployment-snapshot` v1)
    remain byte-identical to `contracts-edge-1.1.0`.
- **Non-Edge owner contracts**:
  - **Anvil (`diagnostic-finding` v1)**: `contracts/schemas/DiagnosticFinding.schema.json`
    is byte-identical from `c401a320dcc5d52f707a5d5c27e333587b7a5d86` through
    `anvil-v1.1.0` (`d1b05166e9e4e2d7eaebfd8fad7d088537a050b9`) and Anvil
    `main` (`78fcf6582ab0999bb61f4338521b3a41f2715dbb`). Its schema rules are
    unchanged; `x-contract.provenance` updates to released tag `anvil-v1.1.0`.
  - **GitForgeOps (`gitforgeops-resource` v1)**: `src/config/schema.rs` and
    `src/config/strict.rs` are re-read at released GitForgeOps `v1.1.0`
    (`ca9ed735b8c15b1101657cdd08bff8fff7613f47`, unchanged on `main` at
    `448ca00b532673c9ad95c64a092fa11e29d06070`). `MeshConfig` `spec.properties`
    adds optional `virtual_service_http_routes` (`type: "array"`, added in
    `ferrum-edge-git-forge-ops#749` before `contracts-edge-1.0.0`; GitForgeOps
    refused non-array values at and before `contracts-edge-1.0.0` and ever
    since, matching stability rule 2), covered by new invalid fixture
    `fixtures/gitforgeops-resource/invalid/mesh-null-virtual-service-http-routes.json`.
    `x-contract.source_version` and `x-contract.provenance` update to released
    tag `v1.1.0`.
  - **Alloy (`diagnostic-report` v1, `service-manifest` v1 and qualification)**:
    `contracts/diagnostics/diagnostic-report.v1.schema.json` (outside `$id` and
    `x-contract`) and the derived-ID qualification rule are unchanged from
    Alloy `v0.1.0` (`c949978d7e90be33bac6a16e23744bcdd4ee3924`) through Alloy
    `v1.0.0` (`d95e7aecd526c8973be7b1369519c342b086b3bf`), Alloy `v1.1.0`
    (`ed228498aac649a0c8ca92a7a3e0d53e8a4fe954`) and Alloy `main`
    (`21b118c0a48f9fb54aaa28d5461e78557ac1cd8b`);
    `crates/ferrum-alloy-edge/src/manifest.rs` wire fields and validation
    bounds are unchanged from Alloy `v1.0.0` through `v1.1.0` and `main`
    (relative to `v0.1.0`, Alloy #345
    `5de30bb2825f877edb3ccc8aa7fcaa2c1aeff431` tightened `otel_endpoint_issue`
    to reject upper-case schemes and `@` before the first `/`, inputs the
    shared `service-manifest` v1 schema already refused). Both schemas and
    `qualification/service-manifest/v1/derived-id-limit.json` remain
    byte-identical to `contracts-edge-1.1.0`, retaining first-released Alloy
    `v0.1.0` (`c949978d7e90be33bac6a16e23744bcdd4ee3924`) owner provenance.
    [ownership.md](../ownership.md) and [adoption.md](../adoption.md) now
    record Alloy `v1.0.0`, `v1.1.0` and Alloy's crates.io publication of its
    five library and CLI crates from `v1.1.0` (`ferrum-alloy#375`).

## Owner configuration compatibility check (`v1.1.0` to `v1.1.1`)

Comparing Edge `v1.1.0` (`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`) with Edge
`v1.1.1` (`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`) across all 82
`plugin-config-schemas/` files and all five `resource-schemas/` files per
[release-process.md](../release-process.md#after-an-edge-release):

- **Breaking changes**: none.
- **Compatible schema changes**: none.
- **Description text changes**: none.
- **Pin metadata refresh only**: every generated file changes only `$id`
  (`edge-v1.1.0` to `edge-v1.1.1`), its top-level `description` provenance text
  and `x-generated.source` (`ref`, `commit`, `sha256`).

## Edge `v1.1.1` runtime changes for contract consumers

These are owner runtime and security fixes, not schema or vocabulary changes;
details are in
[plugin-config-admission.md](../plugin-config-admission.md#edge-v111-admission-and-config-changes).

- **Native HTTP/3 backend `Host` synthesis and deduplication** (Edge #7590,
  #7594): both HTTP/3-to-HTTP/3 (`build_h3_backend_headers`) and
  HTTP/1.1/HTTP/2-to-HTTP/3 (`build_http3_backend_headers`) backend dispatch
  now match `host` and `:authority` case-insensitively, emit at most one `Host`
  header (exact lowercase `host` winning over other spellings and `:authority`
  when `preserve_host_header: true`), and synthesize the selected backend
  target's normalized authority (default HTTPS port `443` omitted, IPv6
  literals bracketed) whenever `preserve_host_header` is `false` or no
  authority survives request transforms. Mixed-case `Host` headers are also
  propagated consistently to `X-Forwarded-Host` and `Forwarded`.
- **`serde_json` updated to `1.0.157`** (Edge #7599): resolves
  `RUSTSEC-2026-0649`, `RUSTSEC-2026-0650` and `RUSTSEC-2026-0659` across the
  shipped binary and auxiliary workspaces with no configuration or API changes.
- **`ferrum-edge health` IPv4-mapped wildcard admin binds** (Edge #7591,
  #7594): `FERRUM_ADMIN_BIND_ADDRESS=::ffff:0.0.0.0` (or `::ffff:0:0`) probes
  `127.0.0.1`.
- **ConfigSync build identity**: revision 10 is unchanged and the build
  identity becomes `1.1.1+configsync.r10`, so `1.1.0` and `1.1.1` control and
  data planes refuse to sync and are upgraded together (CP first). The frozen
  `V001` database schema is unchanged and `v1.1.1` adds no migrations.

## Source paths

All Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
re-verified at `ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`. Changed contract
owner paths relative to `v1.1.0` are `openapi.yaml` (`info.version` and five
example version strings only) and `src/proxy/mod.rs` (native HTTP/3 backend
`Host` synthesis and deduplication in `build_http3_backend_headers`; no
vocabulary-listed symbol or `http_backend_failure_status_and_body` change).
Listed documentation sources that changed outside any contract surface:
`docs/client_ip_resolution.md` (example image tag), `docs/upgrade_guide.md`
(the `Upgrading to 1.1.1` section) and `CHANGELOG.md` (the `1.1.1` entry).
Every other listed owner source is byte-identical to `v1.1.0`.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting Edge `v1.1.1` pin `contracts-edge-1.1.1` and update the assertions
listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
