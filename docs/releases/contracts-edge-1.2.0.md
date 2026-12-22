# contracts-edge-1.2.0 release record

`contracts-edge-1.2.0` holds the contracts for Ferrum Edge `v1.2.0`. It adds two
error classes, three sensitivity rules and one plugin phase, regenerates every
plugin config and resource schema, and lists two breaking changes in Edge's own
configuration schemas. No schema major is added or changed. The tag is the merge
commit of its release PR. The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.2.0)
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

Edge `v1.2.0` points to `409d89d65fa3df52f014e669d43735337dbd9865`, the merge commit of Edge PR
#8203 on Edge `main`. It is a minor release, dated
2026-12-22. Edge's assets, checksums, signed container indices,
provenance, SBOMs and application qualification belong to the
[Edge `v1.2.0` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.2.0).
Every owner source used here is read directly from the Edge repository at that
commit and compared with `v1.1.1`
(`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`).

The tagged `openapi.yaml` has SHA-256 `95d5f304aa8a7293b45e73d4be30a03f49ebc57a452f6afc5949f0bb4287a52b` and
`info.version: 1.2.0`. No diagnostic, conditional-backup, egress or deployment
component changes its wire shape: `DiagnosticRefLookup` changes only
descriptions and examples.

## Vocabulary and schema refresh

All eight vocabularies set `edge_release: "v1.2.0"` and repin every Edge source
entry to `ref: "v1.2.0"` and `commit: "409d89d65fa3df52f014e669d43735337dbd9865"`. Values observed in
other products retain those products' recorded provenance.

- **Gateway errors** (`vocabularies/gateway-errors.json`): 21 `ErrorClass`
  values, 19 before.
  - `request_header_too_large` (Edge #8082): a request header or trailer
    section above the limit that an HTTP/3 backend advertises. `431`, or native
    gRPC `RESOURCE_EXHAUSTED`. The `431` carries no `X-Gateway-Error`.
  - `backend_protocol_mismatch` (Edge #8170): the backend does not serve the
    HTTP version that the request needs. `502`; native gRPC `UNIMPLEMENTED` when
    that is known and `UNAVAILABLE` otherwise.
  - `dispatch_policy_rejected` maps to the token `connection_failure`; it mapped
    to `backend_error` before (Edge #7732).
  - The nine `X-Gateway-Error` tokens and the rejection-phase mapping are
    unchanged. `ferrum_requests_total{error_class}` has 27 labels, 25 before.
- **Plugin catalog** (`vocabularies/plugin-catalog.json`): the 82 plugins, two
  removed plugins, priorities, failure policies and protocols are unchanged.
  `config_required_when_enabled` is true for 57 plugins, 47 before
  (Edge #7953). `a2a_gateway` adds the phase `on_backend_path_resolved`
  (Edge #8131).
- **Plugin config sensitivity** (`vocabularies/plugin-config-sensitivity.json`):
  `proxy_alerts` adds `channels.*.api_url`, `channels.*.routing_key` and
  `channels.*.api_key` (Edge #7613).
- **Gateway headers** (`vocabularies/gateway-headers.json`): header names,
  prefixes, roles, directions and availability are unchanged. The provenance
  note records which spellings Edge removes or folds.
- **Backend egress policy** (`vocabularies/backend-egress-policy.json`): labels,
  scopes and rules are unchanged. Edge classifies `168.63.129.16` as
  `private-reserved` under the same label (Edge #8143); see
  [admin-contracts.md](../admin-contracts.md#edge-v120-admin-rules).
- **Attribution, reserved headers and MCP bridge**: `provisioned-by.json`,
  `reserved-header-names.json` and `mcp-openapi-bridge.json` are unchanged in
  content.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 stays frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`. Edge
    adds two raw rejection phases, `no_upstream_target` (Edge #7971) and
    `request_body_refused_during_dispatch` (Edge #7605), and writes
    `created_at` and `expires_at` with 0, 3, 6 or 9 fractional digits
    (Edge #7629).
  - `admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2
    and `vocabulary-backend-egress-policy` v2 keep their wire shapes and repin
    their Edge provenance.
  - The three legacy v1 majors are byte-identical to `contracts-edge-1.1.1`.
- **Non-Edge owner contracts**: Anvil's `diagnostic-finding` v1, GitForgeOps's
  `gitforgeops-resource` v1 and Alloy's `diagnostic-report` v1,
  `service-manifest` v1 and qualification file are byte-identical to
  `contracts-edge-1.1.1`.
- **Fixtures**: new `diagnostic-ref` fixtures for `no_upstream_target`, and a
  mutation acknowledgement with `durable: not_started` on a store without
  transactions. [fixtures/README.md](../../fixtures/README.md) names their
  sources.

## Owner configuration compatibility check (`v1.1.1` to `v1.2.0`)

All 82 `plugin-config-schemas/` files and all five `resource-schemas/` files were
compared per [release-process.md](../release-process.md#after-an-edge-release).

**Breaking changes**, both in Edge `v1.2.0`:

- `PluginConfigCreate` requires `config` while enabled for `a2a_gateway`,
  `api_chargeback`, `body_validator`, `cors`, `graphql`, `grpc_deadline`,
  `grpc_method_router`, `mesh_outbound_registry`, `request_transformer` and
  `response_transformer` (Edge #7953). Edge refused the omission before too.
  Send `config` for these plugins.
- `ai_transcript_audit` `redaction.builtins` has `uniqueItems: true`
  (Edge #8138). Remove duplicate names.

**Compatible changes**:

- `proxy_alerts` channel types `pagerduty` and `opsgenie` (Edge #7613).
- `jwks_auth` `providers[]`: `allow_id_tokens`, `required_token_types`,
  `required_claims` (Edge #8033).
- `ai_rate_limiter` and `ai_token_metrics` `provider: ollama` (Edge #8169);
  `ai_request_guard` `supported_schema: ollama` (Edge #8178).
- `ai_semantic_firewall`: eight new `extraction.request_json_paths` values
  (Edge #8184, #8193) and twenty new `extraction.response_json_paths` values
  (Edge #8176, #8192, #8194), also in the defaults.
- `mesh_authz` and `workload_metrics` `local_trust_domain` (Edge #8158).
- `UpstreamCreate` passive health: `min_health_percent`,
  `consecutive_gateway_errors`, `consecutive_local_origin_failures`,
  `split_external_local_origin_errors` (Edge #7609).
- `ErrorClass`: the two new values above.

## Edge `v1.2.0` runtime changes for contract consumers

Edge also refuses some configurations that pass these schemas, and changes how
some requests are answered. The full list is in
[plugin-config-admission.md](../plugin-config-admission.md#edge-v120-admission-and-config-changes).
The main items:

- A `backend_path` or target `path` with `?`, `#` or whitespace is refused
  (Edge #7894).
- Configured regular expressions have size limits (Edge #8138).
- `jwks_auth` refuses OpenID Connect ID tokens unless `allow_id_tokens` is
  `true` (Edge #8033).
- `trust_domain_aliases` names a set of equivalent trust domains; add
  `local_trust_domain` or list every member (Edge #8158).
- WebSocket upgrades answer `403` on routes with `serverless_function` or
  `ai_request_guard` (Edge #8149).
- The ConfigSync protocol revision is 12 and the build identity
  `1.2.0+configsync.r12`. Control planes and data planes run the same build.

Admin API and deployment changes are in
[admin-contracts.md](../admin-contracts.md#edge-v120-admin-rules) and
[deployment-contracts.md](../deployment-contracts.md#edge-v120-standalone-mongodb-acknowledgement).

## Source paths

The Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
read at `409d89d65fa3df52f014e669d43735337dbd9865`. `src/admin/provisioning.rs`,
`src/admin/preconditions.rs`, `src/admin/backend_egress_policy.rs`,
`src/grpc/backend_egress_attestation.rs`, `src/config/deployment_mutation.rs` and
`docs/deployment_mutations.md` are byte-identical to `v1.1.1`.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting Edge `v1.2.0` pin `contracts-edge-1.2.0` and update the assertions
listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
