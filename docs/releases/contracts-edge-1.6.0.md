# contracts-edge-1.6.0 release record

`contracts-edge-1.6.0` holds the contracts for Ferrum Edge `v1.6.0`. No schema major is
added or changed. The plugin catalog lists three more phases, and six generated
configuration schemas change. One of these changes is breaking for an existing
configuration: the narrower `mesh_authz` patterns. The tag is the merge commit of its
release PR. The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.6.0)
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
present for readers of historical pre-`v0.9.13` payloads. The generated
configuration schemas are Edge's own API and follow Edge's support policy (rule 5).

## Edge source

Edge `v1.6.0` points to `2c97e5870c91b6bef1e553496b6722a6fdb5f832`, the merge
commit of Edge PR #8478 on Edge `main`. It is a minor release, dated
2026-12-30. Edge's assets, checksums, signed container indices,
provenance, SBOMs and application qualification belong to the
[Edge `v1.6.0` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.6.0).
Every owner source used here is read directly from the Edge repository at that
commit and compared with `v1.5.0`
(`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`).

The tagged `openapi.yaml` has SHA-256
`9fc22497782a392b0f22697671780485f25dde34f599c8668f6de7aa0f826b40` and
`info.version: 1.6.0`. No diagnostic, conditional-backup, egress or deployment
component changes its wire shape. `ConditionalBackupMetadata` changes only its
description: the backup exports the namespace registry row, without its timestamps.

## Vocabulary and schema refresh

All eight vocabularies set `edge_release: "v1.6.0"` and repin every Edge source
entry to `ref: "v1.6.0"` and
`commit: "2c97e5870c91b6bef1e553496b6722a6fdb5f832"`. Values observed in other
products retain those products' recorded provenance.

- **Plugin catalog** (`vocabularies/plugin-catalog.json`): `active_phases` of
  `rate_limiting` gains `on_final_request_body`, and that of `ai_transcript_audit` gains
  `on_backend_path_resolved` and `on_response_stream_selected`. Both plugins ran in these
  phases at `v1.5.0` too; Edge completed its list. The 82 plugins, two removed plugins,
  priorities, protocols, failure policies and config requirements are unchanged.
  `config_schema_document` repins to the Edge `v1.6.0` `openapi.yaml`.
- **Gateway headers** (`vocabularies/gateway-headers.json`): names, prefixes,
  roles, directions, availability and `not_headers` entries are unchanged. A provenance
  note records that request trailers lose the whole `x-forwarded-*` namespace.
- **Gateway errors** (`vocabularies/gateway-errors.json`): the 21 `ErrorClass`
  values and their meanings, nine `X-Gateway-Error` tokens, 27 metric labels,
  class-to-token mapping and rejection-phase mapping are unchanged. `src/retry.rs` is
  byte-identical to `v1.5.0`. A provenance note records that the raw phase
  `no_upstream_target` also covers a mesh HBONE CONNECT.
- **Attribution, egress, sensitivity, reserved headers and MCP bridge**:
  `provisioned-by.json`, `backend-egress-policy.json`,
  `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are unchanged in content.
- **Edge `main`**: `main_branch_delta` in the three files that carry it names Edge
  `main` `2c97e5870c91b6bef1e553496b6722a6fdb5f832` and lists no changes.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 stays frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - `admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2
    and `vocabulary-backend-egress-policy` v2 keep their wire shapes and repin
    their Edge provenance.
  - The three legacy v1 majors are byte-identical to `contracts-edge-1.5.0`.
- **Non-Edge owner contracts and fixtures**: Anvil's `diagnostic-finding` v1,
  GitForgeOps's `gitforgeops-resource` v1, Alloy's `diagnostic-report` v1,
  `service-manifest` v1 and qualification file, and every fixture are
  byte-identical to `contracts-edge-1.5.0`.

## Owner configuration compatibility check (`v1.5.0` to `v1.6.0`)

All 82 `plugin-config-schemas/` files and all five `resource-schemas/` files were
compared per [release-process.md](../release-process.md#after-an-edge-release).

**Breaking changes**, in Edge `v1.6.0`, in `mesh_authz` and so also in
`PluginConfigCreate`:

- The identity patterns in `from[]` and `source_negation` refuse `?`, `[` and `]`.
  `*` is the only wildcard.
- `to[]` `methods` and `not_methods` accept only a method, `*`, `<prefix>*` or
  `*<suffix>`.
- `to[]` `paths` and `not_paths` refuse the path templates `{*}` and `{**}`.
- The three patterns in `from[]` refuse a `**` that is not a whole segment between `/`.
  `v1.5.0` refused this when it loaded a policy; the schema now says so.

**Compatible changes**:

- `a2a_gateway`, also in `PluginConfigCreate`: `policy.methods` accepts
  `SetTaskPushNotificationConfig`.
- `ProxyCreate` `upstream_subset` and `UpstreamCreate` `subsets[].name`: at most 255
  characters, 128 before (Edge #8325).
- `ProxyCreate`: a proxy with `listen_path` and `listen_port` may omit `backend_scheme`,
  unless it sets a field that only stream proxies use (Edge #8323).

**Changed default**:

- `ai_semantic_firewall`, also in `PluginConfigCreate`: `streaming.max_window_bytes` has no
  static `default` any more. Edge uses `65536` for the windows `sentence`, `paragraph` and
  `tokens`, and `4096` for `bytes`; it was `4096` for all of them (Edge #8470). Edge records
  this as an exception to its support policy.

**Description text changes** only: `ConsumerCreate` and the plugins `ai_federation`,
`ai_prompt_shield`, `ai_rate_limiter`, `ai_semantic_cache`, `ai_stream_router`,
`ai_tool_governor`, `ai_transcript_audit`, `api_chargeback_sink`, `graphql`, `jwks_auth`,
`kafka_logging`, `ldap_auth`, `load_testing`, `loki_logging`, `mcp_gateway`,
`mesh_route_dispatch`, `opa`, `otel_tracing`, `proxy_alerts`, `request_deduplication`,
`serverless_function`, `statsd_logging`, `udp_logging`, `waf` and `workload_metrics`.

The other 55 generated files, `GatewayTrustBundleCreate` among them, change only `$id`,
the top-level `description` provenance text and `x-generated.source`.

The Rust-only rules listed in
[`resource-schemas/README.md`](../../resource-schemas/README.md#rules-that-are-not-in-these-schemas)
are unchanged, except that Edge derives `https` for the proxies of Edge #8323.

## Edge `v1.6.0` runtime changes for contract consumers

These are owner runtime changes, not schema or vocabulary changes. `v1.6.0` refuses more
configurations and requests than `v1.5.0`. The full list is in
[plugin-config-admission.md](../plugin-config-admission.md#edge-v160-admission-and-config-changes)
and [admin-contracts.md](../admin-contracts.md#edge-v160-admin-rules). The main items:

- An admin write that waits too long for a busy namespace answers `503` with
  `Retry-After: 1` and no `failure_class`; `v1.5.0` answered as if the database were
  unavailable (Edge #8339).
- Proxy writes no longer delete `proxy_group` plugin configs that no proxy lists yet
  (Edge #8460).
- With `FERRUM_FIPS_MODE=enforce`, Edge refuses the cleartext option of eight more plugins,
  and the Admin API answers `400` before it stores such an instance. It does not check an
  instance with a `schema_ref` or an instance from an API spec; the next load still refuses
  those.
- `ai_tool_governor` refuses two exact keys for one A2A method, and
  `SetTaskPushNotificationConfig` now counts as such a name. Its policy also covers the
  tools that Anthropic runs.
- A translated gRPC-Web request with an `x-forwarded-*` trailer does not reach the backend.
- Edge refuses more mesh, Istio and `HTTPRoute` values that it cannot apply. Mesh policies
  match more method, port and claim values, so some ALLOW policies grant more requests.
- `v1.6.0` adds no setting and no database migration. An upgrade from `v1.4.0` or earlier
  still applies the migration of `v1.5.0`.
- The ConfigSync protocol revision stays 12 and the build identity becomes
  `1.6.0+configsync.r12`, so `1.5.0` and `1.6.0` control and data planes refuse to
  sync and are upgraded together. `MeshSubscribe` refuses a peer on another
  major.minor version, so `1.5.0` and `1.6.0` mesh peers are upgraded together too.

## Source paths

The Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
read at `2c97e5870c91b6bef1e553496b6722a6fdb5f832`. Of the sources of the changed
values, `src/plugins/builtin_parity.rs`, `src/proxy/headers.rs` and `openapi.yaml` differ
from `v1.5.0`. `src/retry.rs`, `src/diagnostic_ref.rs`, `src/admin/provisioning.rs`,
`src/admin/preconditions.rs`, `src/admin/conditional_snapshots.rs`,
`src/admin/deployment_mutations.rs`, `src/admin/backend_egress_policy.rs`,
`src/admin/plugin_config_projection.rs`, `src/admin/api_specs/extractor.rs`,
`src/grpc/backend_egress_attestation.rs` and `src/plugins/correlation_id.rs` are
byte-identical to `v1.5.0`.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting Edge `v1.6.0` pin `contracts-edge-1.6.0` and update the assertions
listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
