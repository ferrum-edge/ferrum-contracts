# contracts-edge-1.1.0 release record

`contracts-edge-1.1.0` holds the contracts for Ferrum Edge `v1.1.0`. The tag is
the merge commit of its release PR. The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.1.0)
records the Contracts tag identity, publication time and tag verification
evidence.

This release follows the signed-tag policy in
[release-signing.md](../release-signing.md), requiring an SSH-signed annotated
tag made by an authorized maintainer with no unsigned fallback. It is the first
release whose GitHub release is published by the `Publish release` workflow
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

Edge `v1.1.0` points to `2835498fa6b0f270ea3e1110553fed55e2fc3c0c`, the merge commit of Edge PR
#7593 on Edge `main`. It is a minor release on the Edge `1.x` line, dated
2026-12-07. Edge's assets, checksums, signed container indices, provenance,
SBOMs and application qualification belong to the
[Edge `v1.1.0` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.1.0).
Every owner source used here is read directly from the Edge repository at
`2835498fa6b0f270ea3e1110553fed55e2fc3c0c` and compared with `v1.0.1`
(`a2974b9f1594de32fec3722612f899946486a8ab`) by
`git diff v1.0.1 2835498fa6b0f270ea3e1110553fed55e2fc3c0c`.

The tagged `openapi.yaml` has SHA-256
`91352fd2cd92ed8bc0158ae6f2d8700466e2e1332537212e4f0824b79de5b754` and
`info.version: 1.1.0`. Relative to `v1.0.1`, its diff changes `info.version`,
five example version strings (`"1.0.1"` to `"1.1.0"`) and these descriptions:
`Proxy` `backend_path` (single-slash join), `ConsumerCredentialsInput` and its
`keyauth` array, `ConsumerCredentialsRedacted`, `KeyAuthCredential` `key`
(per-namespace uniqueness, custom credential types), `AiRateLimiterConfig`
(oversized-reservation `400`) and `AiFederationConfig` `providers[].base_url`
(complete request URL). No type, property, `required` list, enum, pattern,
bound or `additionalProperties` changes. Every `PluginConfigBase` per-plugin
`if`/`then` pointer, `config_required_when_enabled` and `scope_constraint`
conditional, and every diagnostic, conditional-backup, egress, deployment and
attribution OpenAPI component is unchanged in wire shape from `v1.0.1` (the
`BackupResponse.ferrum_version` example value aside).

## Vocabulary and schema refresh

Relative to [`contracts-edge-1.0.1`](contracts-edge-1.0.1.md),
`contracts-edge-1.1.0` adds no schema major, vocabulary value or wire-shape
change. All eight vocabularies set `edge_release: "v1.1.0"` and repin every
Edge source entry to `ref: "v1.1.0"` and `commit: "2835498fa6b0f270ea3e1110553fed55e2fc3c0c"`.
Values observed in other products retain those products' recorded
provenance.

- **Plugin catalog** (`vocabularies/plugin-catalog.json`): all 82 registered
  built-ins, two removed plugins, registration failure policies, parity
  priorities/phases/protocols, response-body producer and WebSocket framing
  membership, and every `PluginConfigBase` pointer,
  `config_required_when_enabled` and `scope_constraint` conditional are
  unchanged from `v1.0.1` (`BUILTIN_PLUGIN_REGISTRATIONS`,
  `REMOVED_PLUGIN_REGISTRATIONS`, `ProxyProtocol` and
  `src/plugins/builtin_parity.rs` are unchanged). `config_schema_document`
  repins to Edge `v1.1.0` `openapi.yaml`
  (`91352fd2cd92ed8bc0158ae6f2d8700466e2e1332537212e4f0824b79de5b754`).
  `main_branch_delta` resets cleanly against Edge `main`
  `2835498fa6b0f270ea3e1110553fed55e2fc3c0c`.
- **Gateway errors** (`vocabularies/gateway-errors.json`): all 19 `ErrorClass`
  values, nine `X-Gateway-Error` tokens, 25 reserved HTTP metric labels,
  class-to-token mapping, rejection-phase mapping and
  `http_backend_failure_status_and_body` statuses are unchanged.
  `src/retry.rs`, `docs/error_classification.md` and `docs/size_limits.md` are
  byte-identical to `v1.0.1`; the `src/proxy/mod.rs` changes (authentication
  phase, `backend_path` join, ConfigSync delta base) leave
  `http_backend_failure_status_and_body` unchanged. The new repeated query
  credential `401` and `ai_rate_limiter` oversized-reservation `400` are plugin
  rejections with no `X-Gateway-Error` token or `error_class`.
  `main_branch_delta` resets cleanly against Edge `main`
  `2835498fa6b0f270ea3e1110553fed55e2fc3c0c`.
- **Gateway headers** (`vocabularies/gateway-headers.json`): all header names,
  prefixes, roles, directions, availability values and `not_headers` entries
  are unchanged. `src/proxy/headers.rs`, `refresh_backend_gateway_assertion_headers`,
  the `RequestContext` identity accessors, `src/plugins/mesh/` and the cited
  `docs/plugins.md` and `docs/plugin_execution_order.md` sections are
  unchanged. Of the files the vocabulary also cites as a whole,
  `docs/admin_api.md` changes only consumer-credential text and
  `docs/plugin_execution_order.md` adds the repeated-query-credential refusal
  phase outside the cited header sections; neither changes a header. Edge `v1.1.0` corrects `docs/load_balancing.md`
  for `X-Gateway-Upstream-Status` without a source change, so its
  `edge_behavior` now says that `degraded` marks a degraded initial target
  selection (the all-unhealthy fallback, or strict locality keeping an
  unhealthy local target while a remote target is healthy), stays when a retry
  is served by another target, can accompany a successful response, and can be
  absent from buffered native gRPC responses, WebSocket upgrades and
  gateway-local refusals after selection. Its `degraded` value is unchanged.
  `main_branch_delta` resets cleanly against Edge `main`
  `2835498fa6b0f270ea3e1110553fed55e2fc3c0c`.
- **Attribution, egress, sensitivity, reserved headers and MCP bridge**:
  `provisioned-by.json`, `backend-egress-policy.json`,
  `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are unchanged in content. The owner
  sources of `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are byte-identical to `v1.0.1`. For
  `provisioned-by.json` and `backend-egress-policy.json`, `src/admin/` is
  byte-identical, the cited attribution and egress sections and OpenAPI
  components of `docs/admin_api.md` and `openapi.yaml` are unchanged (those
  files change consumer-credential and other description text elsewhere), and
  the `src/config/env_config.rs` changes add admin health-probe and
  `FERRUM_MODE` messages, not egress policy. All five repin
  `edge_release` and Edge provenance to `v1.1.0`.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 (`schemas/diagnostic-ref/v1.schema.json`): wire shape,
    `src/diagnostic_ref.rs` and the `DiagnosticRef*` OpenAPI components are
    unchanged; canonical v1 bytes remain frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - The four current Edge-owned admin/egress schemas
    (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
    and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema keep
    unchanged wire shapes (`src/admin/`, the deployment stores and every
    backup, egress and deployment OpenAPI component are unchanged apart from
    the `BackupResponse.ferrum_version` example value) and repin
    their Edge provenance to `v1.1.0`.
  - Legacy v1 majors (`backend-egress-policy` v1,
    `vocabulary-backend-egress-policy` v1, `admin-deployment-snapshot` v1),
    Alloy-owned schemas (`diagnostic-report` v1, `service-manifest` v1 at Alloy
    `v0.1.0`), Anvil/GitForgeOps schemas, fixtures and qualification cases
    remain byte-identical to `contracts-edge-1.0.1`.

## Owner configuration compatibility check (`v1.0.1` to `v1.1.0`)

Comparing Edge `v1.0.1` (`a2974b9f1594de32fec3722612f899946486a8ab`) with Edge
`v1.1.0` (`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`) across all 82 `plugin-config-schemas/` files
and all five `resource-schemas/` files per
[release-process.md](../release-process.md#after-an-edge-release):

- **Breaking changes**: none.
- **Compatible schema changes**: none.
- **Description text only**: `plugin-config-schemas/ai_rate_limiter.schema.json`
  (`AiRateLimiterConfig`), `plugin-config-schemas/ai_federation.schema.json`
  (`providers[].base_url`), `resource-schemas/ProxyCreate.schema.json`
  (`Proxy.backend_path`), `resource-schemas/ConsumerCreate.schema.json`
  (`ConsumerCredentialsInput`, its `keyauth` array, `KeyAuthCredential.key`)
  and `resource-schemas/PluginConfigCreate.schema.json` (the same two plugin
  descriptions).
- **Pin metadata refresh only**: every generated file changes `$id`
  (`edge-v1.0.1` to `edge-v1.1.0`), its top-level `description` provenance text
  and `x-generated.source` (`ref`, `commit`, `sha256`).

## Edge `v1.1.0` runtime changes for contract consumers

These are owner runtime rules, not schema or vocabulary changes; details are
in
[plugin-config-admission.md](../plugin-config-admission.md#edge-v110-admission-and-config-changes)
and
[admin-contracts.md](../admin-contracts.md#edge-v110-consumer-credential-descriptions).

- **Repeated query credentials are refused.** A request whose configured
  `key_auth`, `jwt_auth`, `jwks_auth` or `oauth2_introspection` query
  credential name occurs in more than one `&`-separated pair is refused with
  `401` for the whole request in the authentication phase, before any
  mechanism runs and even when the owning instance is skipped by its execution
  trigger. Like every authentication refusal, it is normalized by protocol: ordinary HTTP gets the `401`, native gRPC gets `UNAUTHENTICATED` in an HTTP `200` response, and gRPC-Web gets HTTP `200` with `UNAUTHENTICATED` in its trailer frame. An `oidc_relying_party` callback that repeats `state`, `code` or
  `error` is refused with `400`.
- **`ai_rate_limiter` oversized requests** (Edge #7568): a request whose own
  reservation exceeds the effective ceiling is refused with a non-retryable
  `400` and no `Retry-After` instead of a budget `429`.
- **`backend_path` join** (Edge #7567): a base path ending in `/` and a
  forwarded path starting with `/` are joined with one slash.
- **HTTP/3 bridged `Host`** (Edge #7566): an HTTP/3 request bridged to an
  HTTP/1.1 or HTTP/2 backend sends the selected target's host and port, with
  the scheme's default port omitted, as `Host`, as the other frontends do.
  With `preserve_host_header: true` the bridge forwards the `Host` that
  survives request transforms (the client's, or a plugin-set value), and sends
  the target authority only when no `Host` survives.
- **Consumer credentials**: owner text now says lookup keys are unique per
  namespace and that a `key_auth` credential map key is stored as a custom type
  no built-in plugin reads; `src/admin/` is unchanged, so this corrects the
  description of existing behavior.
- **ConfigSync build identity**: revision 10 is unchanged and the build
  identity becomes `1.1.0+configsync.r10`, so `1.0.1` and `1.1.0` control and
  data planes refuse to sync and are upgraded together (CP first). The frozen
  `V001` database schema is unchanged and `v1.1.0` adds no migrations.

## Source paths

All Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
re-verified at `2835498fa6b0f270ea3e1110553fed55e2fc3c0c`. Changed contract owner paths are
`openapi.yaml` (descriptions and version strings above), `src/proxy/mod.rs`
and `src/plugins/mod.rs` (authentication-phase query credential check,
`backend_path` join and ConfigSync delta base; no vocabulary-listed symbol),
`src/config/env_config.rs` (admin health-probe warning and `FERRUM_MODE`
message; no egress symbol), `src/config/types.rs` (a `GatewayConfig` field that
is never serialized), `docs/plugins.md`, `docs/admin_api.md` and
`docs/plugin_execution_order.md` (repeated query credentials and consumer
credential text outside the cited sections), `docs/load_balancing.md`
(`X-Gateway-Upstream-Status`, above) and `docs/routing.md` (`backend_path`
join and outbound `Host`; no `X-Ferrum-Hops` change). Listed documentation
sources that changed outside any contract surface: `docs/cp_dp_mode.md` (DP
refusal-reason logging, Edge #7575; the stale-failover fencing comparison of
CP plugin rows, Edge #7571; SQLite `?mode=rwc`, Edge #7574; no egress-policy
change), `docs/client_ip_resolution.md` (example image tag),
`docs/upgrade_guide.md` (the `Upgrading to 1.1.0` section and the Compose
volume-removal note under Operational Notes, Edge #7573) and `CHANGELOG.md`
(the `1.1.0` entry). Every other listed owner source is byte-identical to
`v1.0.1`.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting Edge `v1.1.0` pin `contracts-edge-1.1.0` and update the assertions
listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
