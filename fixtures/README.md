# Conformance fixtures

`fixtures/<name>/valid/*.json` are payloads each producer must be able to emit
and each consumer must accept. `fixtures/<name>/invalid/*.json` must be
rejected. CI (`ci/validate.py`) checks both against `schemas/<name>/`, and also
checks every valid `diagnostic-finding` fixture against
`diagnostic-report#/$defs/Finding`. A schema with several majors keeps each
major's fixtures in `fixtures/<name>/v<N>/valid/` and
`fixtures/<name>/v<N>/invalid/`, checked against `v<N>.schema.json`
(`backend-egress-policy`, `vocabulary-backend-egress-policy` and
`admin-deployment-snapshot` since contracts-edge-0.9.13).

Fixtures are taken from the owners' existing fixtures or examples where they
exist. Where an owner keeps its fixtures in another format (TOML, YAML), the
JSON here is a field-for-field transcription with comments removed. Invalid
fixtures are a valid fixture with one change, listed below.

A valid fixture passes the schema; it does not prove the producer accepts
every payload the schema accepts. Producer rules applied after defaults (for
example Alloy's derived resource ID limit) are recorded as qualification
cases in [`qualification/`](../qualification), not as fixtures.

`valid/` and `invalid/` hold only `*.json` fixtures; CI fails on any other
file. Every invalid fixture has an entry in
[`invalid-expectations.json`](invalid-expectations.json) with the JSON
Pointer (`instance_path`, `""` for the root) and the JSON Schema `keyword`
of the error it must produce. CI requires exactly one top-level error and
that it, or an error nested under it (for `oneOf` / `anyOf`), matches the
entry, so a fixture cannot pass by failing for an unrelated reason. An entry
may also carry `top_keyword`, which CI checks against the top-level error,
pinning a `oneOf` / `anyOf` failure to that keyword rather than to a single
branch of it.

## Provenance

| Fixture set | Source | Commit |
|---|---|---|
| `diagnostic-ref/valid/*` | ferrum-edge `openapi.yaml`, `GET /diagnostics/v1/refs/{ref}` `200` examples `connection_failure`, `tls_retry`, `plugin_rejection`; the fd2 reference form and replica id are documented in `docs/error_classification.md` | `234717ce41965cd1e2b5c6c761a25475c5d7628c` (v0.9.9) |
| `diagnostic-report/valid/*`, `diagnostic-report/invalid/unsupported-major.json` | ferrum-alloy `contracts/fixtures/reports/*.json`, copied byte for byte | `fa471ccb79a444aee04661880af2385596d9da45` |
| `diagnostic-finding/valid/ferrum-token-connection-failure.json` | Built from ferrum-anvil's `ferrum.token.connection_failure` rule output: rule `ferrum.marker` v1 (`crates/anvil-diagnostics/src/rules/ferrum_rules.rs`, `lib.rs` `Draft::new`) with the wording of `catalog/diagnostics/findings.en.json` | `c401a320dcc5d52f707a5d5c27e333587b7a5d86` |
| `diagnostic-finding/valid/ferrum-token-backend-error.json` | Built from the same rule for `backend_error` (scope and owner `unknown`, confidence `likely`, as asserted by the `ferrum_rules.rs` tests). Anvil keeps no JSON finding fixtures. | `c401a320dcc5d52f707a5d5c27e333587b7a5d86` |
| `service-manifest/valid/orders-api.json` | ferrum-alloy `contracts/fixtures/manifests/orders-api.toml`, transcribed. Since ferrum-alloy `d6e43716` its `gateway.otel_endpoint` is `https://otel-collector:4318/v1/traces`, as Edge v0.9.19 and later drop a cleartext OTLP exporter to a host that is not a loopback IP literal (#82); the rest is unchanged since `fa471ccb79a444aee04661880af2385596d9da45` | `d6e437169c15b67a8b9e218b54b4135f9a0dcc5e` |
| `service-manifest/valid/plain-http.json` | ferrum-alloy `contracts/fixtures/manifests/plain-http.toml`, transcribed | `fa471ccb79a444aee04661880af2385596d9da45` |
| `service-manifest/valid/agents-enabled.json` | ferrum-alloy `contracts/fixtures/openapi/orders-api.toml`, transcribed | `4cba0f4a66f85bcee3140e3b92e299275a2507fb` |
| `service-manifest/valid/edge-limits.json` | `valid/orders-api.json` with every Edge-bounded field at Edge's limit: a 500-character `api.public_path` (`listen_path`, `MAX_LISTEN_PATH_LENGTH`), a 2048-character `api.service_base_path` (`backend_path`, `MAX_BACKEND_PATH_LENGTH`; the schema admits 2049 with the trailing `/`, but Nexus and Foundry cap every preview string at 2048 characters), a 255-character `upstream.host` (`MAX_BACKEND_HOST_LENGTH`), a 2048-character `health.path` (`active.http_path`), `health.interval_seconds` 3600 (`MAX_HEALTH_CHECK_INTERVAL`), and `health.timeout_ms` and every `timeouts` member at 86400000 (`MAX_TIMEOUT_MS`), all from ferrum-edge `src/config/types.rs` | `e4a606a00352674daaef08636e3e359e6c48ba18` (v0.9.20) |
| `service-manifest/valid/unicode-host.json` | `valid/plain-http.json` with only `upstream.host` changed to 30 `a`s, `.`, 30 `b`s and `.é.example`: 71 characters and 72 UTF-8 bytes. Alloy's host rule and Edge's 255-byte `backend_host` check both accept it, so the schema must too (no narrower non-ASCII limit) | `e4a606a00352674daaef08636e3e359e6c48ba18` (v0.9.20) |
| `gitforgeops-resource/valid/quickstart-*.json` | ferrum-edge-git-forge-ops `tests/fixtures/quickstart/resources/ferrum/{proxies,plugins,consumers,upstreams}/*.yaml`, transcribed | `36206d8de8929884f62c65a040f3a08d35bd5863` |
| `gitforgeops-resource/valid/mesh-minimal.json` | ferrum-edge-git-forge-ops `tests/fixtures/mesh-minimal/ferrum/mesh/minimal.yaml`, transcribed | `36206d8de8929884f62c65a040f3a08d35bd5863` |
| `vocabulary-*/valid/*` | Subsets of the vocabulary files in `vocabularies/` | this repository |
| `admin-conditional-snapshot/valid/metadata.json` | ferrum-edge `docs/admin_backup_restore.md`, "Conditional snapshots and restore" JSON example, transcribed. Illustrative opaque tokens are not credential-derived MACs. | `c764084b3b51c3f7ffde268c039688d35e49c553` (published v0.9.11; upstream distribution verified) |
| `admin-conditional-snapshot/valid/empty-maps.json` | Same metadata with empty resource maps, as emitted by `src/admin/conditional_snapshots.rs` `row_tags`/`serialize_snapshot` for an empty snapshot; token remains illustrative. | `c764084b3b51c3f7ffde268c039688d35e49c553` |
| `backend-egress-policy/v1/valid/default-control-plane.json` | ferrum-edge `openapi.yaml`, `/backend-egress-policy` `defaultControlPlane` example, transcribed field for field | `c764084b3b51c3f7ffde268c039688d35e49c553` |
| `backend-egress-policy/v1/valid/public-serving.json` | ferrum-edge `tests/integration/admin_backend_egress_policy_tests.rs` `serving_modes_report_the_proxy_policy_and_selected_namespace_scope`, field values completed from `src/admin/backend_egress_policy.rs` `handle_get` with `BackendAllowIps::Public`, no overlays and the production baseline | `c764084b3b51c3f7ffde268c039688d35e49c553` |
| `backend-egress-policy/v1/valid/public-with-allow-overrides.json`, `private-control-plane.json` | ferrum-edge `src/admin/backend_egress_policy.rs` `handle_get` and `src/config/env_config.rs` `BackendEgressPolicy::metadata`; sanitized transcriptions of public-with-allow-overlay and private-mode branches. No operator CIDRs, JWTs or credentials. | `c764084b3b51c3f7ffde268c039688d35e49c553` |
| `vocabulary-backend-egress-policy/v1/valid/v1.json`, `vocabulary-gateway-headers/valid/admin-standard-conditional.json` | Initial-candidate egress vocabulary snapshot and admin-header subset; owner paths/full provenance recorded in each fixture | `c764084b3b51c3f7ffde268c039688d35e49c553` |
| `admin-deployment-snapshot/v1/valid/empty-sql.json` | ferrum-edge/ferrum-edge `src/admin/deployment_mutations.rs` `snapshot`, `src/config/deployment_mutation.rs` `DeploymentSnapshot::representation`, `src/config/db_backend.rs` `ConditionalNamespaceSnapshot::representation`, and `src/config/db_loader.rs` `deployment_snapshot_tx`: transcribed complete empty SQL namespace, no registry record and zero watermark. The namespace fixes the owner integration test's `deployment-{UUID}` form to an illustrative all-zero UUID, avoiding the seeded `ferrum` registry row. Token is the illustrative all-zero form used in `tests/integration/admin_conditional_write_tests.rs`, not a captured MAC. | `0d917701b63ef38210c49df830f48cf0457cbc7d` (actual released v0.9.12) |
| `admin-deployment-snapshot/v1/valid/empty-mongodb.json` | Same owner snapshot/representation sources, with `src/config/mongo_store.rs` `deployment_snapshot_in_session`'s exact empty collection set instead of SQL tables. MongoDB embeds associations and credential uniqueness metadata; no separate SQL junction/credential-index collections are fabricated. | `0d917701b63ef38210c49df830f48cf0457cbc7d` |
| `admin-deployment-mutation-acknowledgement/valid/applied.json`, `durable-only.json` | ferrum-edge/ferrum-edge `src/admin/deployment_mutations.rs` `finish` success branches, transcribed. IDs `live`/`deployment` come from `tests/integration/admin_conditional_write_tests.rs` `assert_deployment_cancellation_and_live_ack` / `assert_deployment_mutation_contract`; those tests assert local applied versus CP durable-only cleanup authorization. | `0d917701b63ef38210c49df830f48cf0457cbc7d` |
| `admin-deployment-mutation-acknowledgement/valid/stale.json` | ferrum-edge/ferrum-edge `src/admin/deployment_mutations.rs` `store_error` precondition branch, transcribed with its exact error text and no success profile/target. | `0d917701b63ef38210c49df830f48cf0457cbc7d` |
| `backend-egress-policy/v2/valid/default-control-plane.json` | ferrum-edge `openapi.yaml`, `/backend-egress-policy` `defaultControlPlane` example (`schema_version: 2`), transcribed field for field | `9b83115de7ec23ab51ec4feae6bed65e596db425` (v0.9.13) |
| `backend-egress-policy/v2/valid/public-serving.json`, `public-control-plane.json`, `public-no-data-plane.json`, `public-unserved-namespace.json` | ferrum-edge `tests/integration/admin_backend_egress_policy_tests.rs` `public_only_is_never_guaranteed_without_local_enforcement` (CP `admission-only`, node agent `no-data-plane`, `unserved-namespace` for `other`, `local-data-plane` for `staging`), field values completed from `src/admin/backend_egress_policy.rs` `handle_get` with `BackendAllowIps::Public`, no overlays and the production baseline | `9b83115de7ec23ab51ec4feae6bed65e596db425` |
| `backend-egress-policy/v2/valid/public-with-allow-overrides.json`, `private-control-plane.json` | The v1 fixtures with `schema_version: 2`; `handle_get` gives both `public_only_guaranteed: false` in v2 as in v1 | `9b83115de7ec23ab51ec4feae6bed65e596db425` |
| `vocabulary-backend-egress-policy/v2/valid/v2.json` | `vocabularies/backend-egress-policy.json` at this release, copied | this repository |
| `admin-deployment-snapshot/v2/valid/empty-sql.json`, `empty-mongodb.json` | The v1 empty-state fixtures with `api_spec_contents: []`, as `src/admin/deployment_mutations.rs` `snapshot` emits for a namespace without specs; the empty `evidence` shape is unchanged in `src/config/deployment_mutation.rs` and `src/config/db_backend.rs`. Tokens stay illustrative. | `9b83115de7ec23ab51ec4feae6bed65e596db425` |
| `admin-deployment-snapshot/v2/valid/one-spec-sql.json` | Synthetic. `v2/valid/empty-sql.json` with one API spec in `api_specs` and `evidence.resources[5]`, shaped by `openapi.yaml` `DeploymentSnapshot`/`StoredContentDigest` and `src/config/db_backend.rs` `ApiSpecSnapshotView` (every field, `None` as `null`, `external_ref_snapshot: null`), and the matching `api_spec_contents` item from `src/admin/deployment_mutations.rs` `api_spec_content`. The spec document is the 75-byte `{"openapi":"3.1.0","info":{"title":"Fixture","version":"1.0.0"},"paths":{}}` written for the fixture; `content_hash` and `uncompressed_size` are its SHA-256 and length, and `spec_content` is the SHA-256 and length of the 88-byte gzip stream that `spec_content_base64` encodes. `resource_hash` is all zeros and the token is illustrative. The proxy the spec names and the raw `evidence.stored` rows are omitted: JSON conformance does not check evidence completeness. | `9b83115de7ec23ab51ec4feae6bed65e596db425` |
| `admin-deployment-mutation-acknowledgement/valid/snapshot-too-large-not-started.json`, `snapshot-too-large-not-committed.json` | ferrum-edge `src/admin/deployment_mutations.rs` `snapshot_too_large`, with the exact `SNAPSHOT_CONTENT_TOO_LARGE` message and `not_started` from `snapshot`, and the `NamespaceSnapshotTooLarge` message (`src/config/db_backend.rs`) with `not_committed` from `store_error` | `9b83115de7ec23ab51ec4feae6bed65e596db425` |
| `admin-deployment-mutation-acknowledgement/valid/not-started.json`, `unknown.json`, `committed-unconfirmed.json` | ferrum-edge/ferrum-edge `src/admin/deployment_mutations.rs` `unavailable`, with the exact `not_started`, `unknown` and `committed` arguments used by snapshot/admission, uncertain task/store and post-commit completion failure branches; literal source-body transcriptions. | `0d917701b63ef38210c49df830f48cf0457cbc7d` |
| `backend-egress-policy/v2/valid/control-plane-attestation-empty.json`, `control-plane-attestation-reported.json` | ferrum-edge `openapi.yaml`, `/backend-egress-policy` `defaultControlPlane` and `controlPlaneAttestingPublicOnlyDataPlanes` examples (CP with no connected data plane, and two reporting public-only data planes), transcribed field for field | `9bd4d5f9caa4ebe8f0ea13e76d8a6e2172eaca7d` (v0.9.14) |
| `backend-egress-policy/v2/valid/control-plane-attestation-unknown.json`, `control-plane-attestation-allow-overlay.json`, `control-plane-attestation-shared-node-id.json` | ferrum-edge `tests/integration/admin_backend_egress_policy_tests.rs` `control_plane_attests_connected_data_planes_of_the_selected_namespace` (the unknown `dp-old` step and the `dp-c` allow-overlay step) and `every_stream_of_one_node_id_is_counted_and_weakens_the_aggregate`, with each policy view and aggregate completed from `src/grpc/backend_egress_attestation.rs` (`ReportedEgressPolicy` serialization, `weaken`, `DataPlaneEgressSummary::from_reports`). The CP top-level fields are the `defaultControlPlane` example's; `connected_at` values are illustrative RFC 3339 times in the owner's `to_rfc3339` form. No CIDRs or credentials. | `9bd4d5f9caa4ebe8f0ea13e76d8a6e2172eaca7d` (v0.9.14) |
| `vocabulary-backend-egress-policy/v2/valid/data-plane-attestation.json` | `vocabularies/backend-egress-policy.json` at this release, copied | this repository |
| `admin-deployment-mutation-acknowledgement/valid/store-failure-not-committed.json` | ferrum-edge `src/admin/deployment_mutations.rs` `store_error`, which from v0.9.14 calls `unavailable("not_committed")` for a store failure inside the rolled-back mutation transaction; literal source-body transcription | `9bd4d5f9caa4ebe8f0ea13e76d8a6e2172eaca7d` (v0.9.14) |
| `diagnostic-ref/valid/route-protocol-admission.json` | The `plugin_rejection` example of ferrum-edge `openapi.yaml` (`GET /diagnostics/v1/refs/{ref}` `200`) with only `protocol` `http1`, `status` `403`, `detail.backend_target` and `detail.rejection` changed. `src/proxy/mod.rs` logs the refusal through `log_pre_backend_rejected_request`, which omits `backend_target` (null), and the rejection is the gateway rejection that `src/diagnostic_ref.rs` `DiagnosticRejection::new` records for `ROUTE_PROTOCOL_ADMISSION_PHASE` (no plugin hook phase and no rejecting plugin, so `source: gateway` and no `plugin`). `detail.rejection_phase` stays null because `src/retry.rs` `token_for_rejection_phase` maps the phase to no token. The fixture is the WebSocket upgrade refusal, a `403` on HTTP/1.1, which only an `all`-mode reference records. Reference, times and proxy are the example's illustrative values. | `25b37395ff61bfea0f3ffd189d9011c4984fa755` (v0.9.15) |
| `vocabulary-gateway-headers/valid/authenticated-identity.json` | `vocabularies/gateway-headers.json` at this release: its top-level members, the `src/proxy/headers.rs` provenance entry and the `X-Consumer-Username` and `X-Authenticated-Identity` entries, copied | this repository |
| `diagnostic-ref/valid/proxy-hop-limit.json`, `proxy-hops-invalid.json` | Owner `openapi.yaml` plugin-rejection example as already transcribed by the route-protocol fixture, with protocol/status/token and unrouted rejection detail changed to match `src/proxy/hop_limit.rs`, `src/proxy/mod.rs` `proxy_hop_limit_refusal_response` and its `record_admission_fence` call, `src/diagnostic_ref.rs` and `src/retry.rs`. All-mode references retain null token-mapped detail phase, null proxy/backend and not_dispatched; raw phases are proxy_hop_limit or proxy_hops_invalid. This fence emits no terminal transaction summary. Reference/times/duration are illustrative owner-example values, not captured traffic. | `669c574c1d1e88e84dccb26a8159939e6694644d` (v0.9.17) |
| `diagnostic-ref/valid/client-disconnect-upload.json` | Owner `openapi.yaml` plugin-rejection example with protocol/status/error class and rejection changed to the source's HTTP/1 upload refusal. `src/proxy/mod.rs` calls the client-disconnect helper with phase client_disconnect_upload_before_dispatch and include_backend_target=true; `src/diagnostic_ref.rs` maps its raw phase to no token. Illustrative matched proxy/backend coordinates and times remain from the owner example. | `669c574c1d1e88e84dccb26a8159939e6694644d` (v0.9.17) |
| `vocabulary-gateway-headers/valid/proxy-hops.json` | Current vocabulary's top-level metadata and X-Ferrum-Hops entry copied; owner provenance is carried inside the fixture. | this repository |

The existing backup/egress fixtures are canonical artifacts from published v0.9.11
owner source. Distribution evidence is recorded in the `contracts-edge-0.9.11`
GitHub release;
fixtures alone do not establish consumer adoption. Their schemas
check JSON conformance only: token authenticity, authorization, authoritative
state/coherence, audit admission and serving-DP policy are runtime requirements.
Existing Alloy fixtures are unchanged and retain their historical source
provenance; Alloy schema/manifest provenance was re-read at qualified owner
`81cbb410d34ff5fba1f3d54cfd2e7ebccaed397e` and now names Alloy `v0.1.0`
(`c949978d7e90be33bac6a16e23744bcdd4ee3924`), without altering fixture semantics.
All fixture bytes are retained. The egress vocabulary fixtures include the initial
candidate description from before upstream publication; that historical fixture
text is not current availability metadata. Current availability is recorded above
and in the release record.

The original v1 deployment fixtures transcribe released Edge `v0.9.12` owner
source (published in `contracts-edge-0.9.12`);
the table above records the later v2 fixtures from `v0.9.13`, including the
explicitly synthetic `one-spec-sql.json`. Empty-state fixtures cover exact SQL
versus MongoDB evidence families. No populated secret-bearing HTTP golden is
invented, and the only gzip bytes are the synthetic one-spec document's.
Nested evidence is open in owner OpenAPI and requires runtime completeness
checks, including full raw/spec/external-reference retention.
Acknowledgement fixtures cover explicit success, CP durable-only, stale,
not-started, uncertain and committed-not-live results. Optional profile/target
on refusals remain optional; consumers must require expected success identity
and HTTP status in addition to the three required body fields. All pre-existing
fixtures retain their original bytes and provenance.

## Edge v0.9.21 refresh fixtures

The four new fixtures below transcribe vocabulary metadata and diagnostic
emission fields from `ferrum-edge/ferrum-edge` tag `v0.9.21`, full commit
`f9915358c8032214f4034a17c28cdf72d14006c3`. Historical fixture bytes retain
their original source identity.

| Fixture | Source and transcription |
|---|---|
| `vocabulary-plugin-catalog/valid/edge-0.9.21-metadata.json` | Current vocabulary metadata and the `http_logging`, `ws_frame_logging`, `request_transformer`, `response_transformer` and `compression` entries, copied. Failure policy is from `src/plugins/mod.rs` `BUILTIN_PLUGIN_REGISTRATIONS`; priority/phases/protocols/rationale are from `src/plugins/builtin_parity.rs`; config references are from `openapi.yaml` `PluginConfigBase`, all at the full owner commit above. |
| `diagnostic-ref/valid/grpc-post-required.json` | Transcription of the tagged `openapi.yaml` `GET /diagnostics/v1/refs/{ref}` `plugin_rejection` example, with `protocol: http1`, `status: 200`, null `detail.backend_target`, and gateway `detail.rejection.phase: grpc_post_required`. `src/proxy/mod.rs` emits `GRPC_POST_REQUIRED_PHASE` through `log_pre_backend_rejected_request` with the client wire status (`200` for gRPC-Web and native gRPC Trailers-Only), omitting the backend target; `src/http3/server.rs` emits the same phase on HTTP/3. `src/diagnostic_ref.rs` `DiagnosticRejection::new` supplies `source: gateway` and marks gRPC-Web trailer-frame rejections so `all`-mode references resolve with status `200`; `src/retry.rs` `token_for_rejection_phase` leaves `detail.rejection_phase` null. Reference, namespace, proxy, timestamps and duration bucket are illustrative values retained from the tagged OpenAPI example, not captured traffic. |

## Edge v0.9.19 refresh fixtures

The eight new fixtures below transcribe vocabulary metadata and diagnostic
emission fields from `ferrum-edge/ferrum-edge` tag `v0.9.19`, full commit
`510ce7121c3d9754110d330a30a3bd9b7a7b278e`. Historical fixture bytes retain their
original source identity.

| Fixture | Source and transcription |
|---|---|
| `vocabulary-gateway-headers/valid/mesh-identity-assertions.json` | Current vocabulary metadata plus the five new mesh assertion entries; names and behavior come from `src/plugins/mesh/spiffe_identity.rs` (`FORWARDED_IDENTITY_HEADER`, `before_proxy`), `src/plugins/mesh/ext_authz.rs` (the four `*_CHECK_HEADER` constants and `stamp_identity_check_headers`), `src/proxy/headers.rs` (folded trailer boundary), `openapi.yaml` (`SpiffeIdentityConfig`), `docs/plugins.md` and `docs/mesh.md`, all at the full owner commit above. |
| `vocabulary-plugin-catalog/valid/edge-0.9.19-metadata.json` | Current vocabulary metadata and the `stdout_logging`, `request_transformer`, `ai_token_metrics` and `ws_frame_logging` entries, copied. Failure policy is from `src/plugins/mod.rs` `BUILTIN_PLUGIN_REGISTRATIONS`; priority/phases/protocols/rationale are from `src/plugins/builtin_parity.rs`; config references are from `openapi.yaml` `PluginConfigBase`, all at the full owner commit above. |
| `diagnostic-ref/valid/query-trigger-admission.json` | Transcription of the tagged `openapi.yaml` `GET /diagnostics/v1/refs/{ref}` `plugin_rejection` example, with `protocol: http1`, `status: 400`, null `detail.backend_target`, and gateway `detail.rejection.phase: query_trigger_admission`. `src/proxy/mod.rs`'s `QUERY_TRIGGER_ADMISSION_PHASE` emission uses `log_pre_backend_rejected_request`, omitting the backend target; `docs/plugins.md`'s terminal-logging table gives the matched-proxy 400 refusal before plugin hooks for an unencoded `;` with a query-reading execution trigger. `src/http3/server.rs` emits the same phase for H3. `src/diagnostic_ref.rs` `DiagnosticRejection::new` supplies `source: gateway`; `src/retry.rs` `token_for_rejection_phase` leaves `detail.rejection_phase` null. All sources are at the full owner commit above. |
| `diagnostic-ref/valid/gateway-closed-h3-upload.json` | Transcription of the same tagged OpenAPI example, with `protocol: http3`, `status: 503`, and gateway `detail.rejection.phase: gateway_closed_h3_upload`. `src/http3/server.rs` `boxed_finalize_h3_upload_read_failure` selects `src/proxy/client_abort.rs` `GATEWAY_CLOSED_UPLOAD_TERMINAL` for a gateway-closed stream, then calls `finalize_h3_terminal_body_rejection_with_headers` with `client_disconnected=false`. Its `log_rejected_request_with_path` call retains the illustrative configured backend target, leaves the error class null and records no backend dispatch. `src/diagnostic_ref.rs` admits the raw gateway phase; `src/retry.rs` maps it to no token. All sources are at the full owner commit above. |

The corresponding invalid fixtures each change exactly one field; their
instance paths and keywords are in `invalid-expectations.json`.
The owner has no JSON examples for these two raw phases, so the diagnostic
fixtures transcribe the emission branches above. Reference, namespace, proxy,
timestamps, duration bucket and the H3 fixture's configured backend origin are
illustrative values retained from the tagged OpenAPI example, not captured
traffic. Both fixtures represent `all`-mode references with no gateway token.

## Edge v1.2.0 refresh fixtures

The two new valid fixtures below transcribe emission branches of
`ferrum-edge/ferrum-edge` tag `v1.2.0`, full commit `409d89d65fa3df52f014e669d43735337dbd9865`.

| Fixture | Source and transcription |
|---|---|
| `diagnostic-ref/valid/no-upstream-target.json` | Transcription of the tagged `openapi.yaml` `GET /diagnostics/v1/refs/{ref}` `plugin_rejection` example, with `protocol: http1`, `status: 503`, and gateway `detail.rejection.phase: no_upstream_target`. `src/proxy/mod.rs` refuses a request whose upstream has no target to select, before any dial, and logs it with `NO_UPSTREAM_TARGET_PHASE` and the configured backend target; `src/http3/server.rs` does the same on HTTP/3. `src/diagnostic_ref.rs` lists the raw phase; `src/retry.rs` `token_for_rejection_phase` maps it to no token. The timestamps have six fractional digits, because `src/diagnostic_ref.rs` writes the recorded precision (0, 3, 6 or 9 digits). Reference, namespace, proxy, backend target and duration bucket are illustrative values retained from the tagged OpenAPI example. |
| `admin-deployment-mutation-acknowledgement/valid/unsupported-store-not-started.json` | `src/admin/deployment_mutations.rs` `read_error`, the `501` of a failed snapshot read or pre-transaction check on a store without the needed transactions, with its exact body. Releases before `v1.2.0` answered `durable: not_committed` here. |

## Invalid fixtures

| Fixture | Why it must fail |
|---|---|
| `diagnostic-ref/invalid/grpc-post-required-as-detail-phase.json` | From `valid/grpc-post-required.json`: change only `/detail/rejection_phase` from null to `grpc_post_required`; the raw label has no token mapping, so the closed `enum` rejects it with top-level `oneOf`. |
| `vocabulary-plugin-catalog/invalid/edge-0.9.21-unknown-failure-policy.json` | From `valid/edge-0.9.21-metadata.json`: change only `/plugins/0/failure_policy` from `keep_last_known_good` to `fail_open`; `enum` rejects the unknown policy. |
| `diagnostic-ref/invalid/query-trigger-admission-as-detail-phase.json` | From `valid/query-trigger-admission.json`: change only `/detail/rejection_phase` from null to `query_trigger_admission`; the raw label has no token mapping, so the closed `enum` rejects it with top-level `oneOf`. |
| `diagnostic-ref/invalid/gateway-closed-h3-upload-as-detail-phase.json` | From `valid/gateway-closed-h3-upload.json`: change only `/detail/rejection_phase` from null to `gateway_closed_h3_upload`; the raw label has no token mapping, so the closed `enum` rejects it with top-level `oneOf`. |
| `diagnostic-ref/invalid/no-upstream-target-as-detail-phase.json` | From `valid/no-upstream-target.json`: change only `/detail/rejection_phase` from null to `no_upstream_target`; the raw label has no token mapping, so the closed `enum` rejects it with top-level `oneOf`. |
| `vocabulary-gateway-headers/invalid/mesh-identity-availability-without-v.json` | From `valid/mesh-identity-assertions.json`: change only `/headers/0/availability` from `v0.9.19` to `0.9.19`; `pattern` requires an Edge tag. |
| `vocabulary-plugin-catalog/invalid/edge-0.9.19-unknown-failure-policy.json` | From `valid/edge-0.9.19-metadata.json`: change only `/plugins/0/failure_policy` from `keep_last_known_good` to `fail_open`; `enum` rejects the unknown policy. |
| `diagnostic-ref/invalid/proxy-hop-limit-as-detail-phase.json`, `proxy-hops-invalid-as-detail-phase.json`, `client-disconnect-upload-as-detail-phase.json` | From each same-named valid response, change only detail.rejection_phase from null to its raw label. The closed token-mapped enum rejects it at /detail/rejection_phase; the top-level failure is oneOf. |
| `vocabulary-gateway-headers/invalid/proxy-hops-availability-without-v.json` | From valid/proxy-hops.json, change only headers[0].availability from v0.9.17 to 0.9.17, failing its Edge-tag pattern. |
| `backend-egress-policy/v2/invalid/previous-version.json` | From `v2/valid/default-control-plane.json`: change only `schema_version` to `1`; Edge v0.9.13 never emits it |
| `backend-egress-policy/v2/invalid/unknown-version.json` | From `v2/valid/default-control-plane.json`: change only `schema_version` to `3` |
| `backend-egress-policy/v2/invalid/unknown-classification.json` | From `v2/valid/default-control-plane.json`: change only `ip_classification` to `unknown` |
| `backend-egress-policy/v2/invalid/unknown-enforcement-scope.json` | From `v2/valid/default-control-plane.json`: change only `enforcement_scope` to `unknown` |
| `backend-egress-policy/v2/invalid/unknown-mode.json` | From `v2/valid/default-control-plane.json`: change only `mode` to `unknown` |
| `backend-egress-policy/v2/invalid/wrong-evaluation-stage.json` | From `v2/valid/default-control-plane.json`: change only evaluation index 0 from `allow-cidrs` to `ip-mode` |
| `backend-egress-policy/v2/invalid/leaked-cidr-field.json` | From `v2/valid/default-control-plane.json`: add only `allow_cidrs`; the closed response withholds raw CIDRs |
| `backend-egress-policy/v2/invalid/mode-class-mismatch.json` | From `v2/valid/public-serving.json`: change only the allowed mode list to `["private-reserved"]` |
| `backend-egress-policy/v2/invalid/false-public-guarantee.json` | From `v2/valid/public-serving.json`: change only the guarantee to false; a local data plane in public mode without allow overlays reports true |
| `backend-egress-policy/v2/invalid/allow-overlay-guarantee.json` | From `v2/valid/public-with-allow-overrides.json`: change only the guarantee to true; undisclosed allow overlays prevent certification |
| `backend-egress-policy/v2/invalid/admission-only-guarantee.json` | From `v2/valid/public-control-plane.json`: change only the guarantee to true; v2 never guarantees CP admission metadata |
| `backend-egress-policy/v2/invalid/no-data-plane-guarantee.json` | From `v2/valid/public-no-data-plane.json`: change only the guarantee to true |
| `backend-egress-policy/v2/invalid/unserved-namespace-guarantee.json` | From `v2/valid/public-unserved-namespace.json`: change only the guarantee to true |
| `vocabulary-backend-egress-policy/v2/invalid/previous-schema-version.json` | From `v2/valid/v2.json`: change only `schema_version` to `1` against the v2 shape |
| `vocabulary-backend-egress-policy/v2/invalid/unknown-mode.json` | From `v2/valid/v2.json`: change only modes index 0 to `unknown` |
| `backend-egress-policy/v2/invalid/attestation-on-local-data-plane.json` | From `v2/valid/public-serving.json`: add only the empty `data_plane_attestation` object; it is CP-only (`admission-only`) |
| `backend-egress-policy/v2/invalid/attestation-unknown-source.json` | From `v2/valid/control-plane-attestation-empty.json`: change only `source` to `configsync-heartbeat` |
| `backend-egress-policy/v2/invalid/attestation-leaked-cidr-field.json` | From `v2/valid/control-plane-attestation-reported.json`: add only `allow_cidrs` to the attestation object, which is closed (owner `unevaluatedProperties: false`) |
| `backend-egress-policy/v2/invalid/attestation-negative-count.json` | From `v2/valid/control-plane-attestation-empty.json`: change only `connected_data_planes` to `-1` |
| `backend-egress-policy/v2/invalid/attestation-missing-data-planes.json` | From `v2/valid/control-plane-attestation-empty.json`: remove only required `data_planes` |
| `backend-egress-policy/v2/invalid/weakest-policy-without-reports.json` | From `v2/valid/control-plane-attestation-empty.json`: change only `weakest_policy` to a public-only policy; it is null exactly when no data plane reported |
| `backend-egress-policy/v2/invalid/reports-without-weakest-policy.json` | From `v2/valid/control-plane-attestation-unknown.json`: change only `weakest_policy` to null although two data planes reported |
| `backend-egress-policy/v2/invalid/empty-set-complete.json` | From `v2/valid/control-plane-attestation-empty.json`: change only `weakest_policy_complete` to true; an empty set is never complete |
| `backend-egress-policy/v2/invalid/guarantee-with-unknown-data-plane.json` | From `v2/valid/control-plane-attestation-unknown.json`: change only `all_connected_public_only_guaranteed` to true; an unknown data plane makes the set incomplete |
| `backend-egress-policy/v2/invalid/guarantee-with-allow-overlay.json` | From `v2/valid/control-plane-attestation-allow-overlay.json`: change only `all_connected_public_only_guaranteed` to true; the weakest policy has allow overrides |
| `backend-egress-policy/v2/invalid/public-only-not-aggregated.json` | From `v2/valid/control-plane-attestation-reported.json`: change only `all_connected_public_only_guaranteed` to false; a complete public-only weakest policy makes it true |
| `backend-egress-policy/v2/invalid/weakest-policy-unknown-mode.json` | From `v2/valid/control-plane-attestation-shared-node-id.json`: change only `weakest_policy.mode` to `hybrid` |
| `backend-egress-policy/v2/invalid/entry-build-version.json` | From `v2/valid/control-plane-attestation-reported.json`: add only `ferrum_version` to `data_planes[0]`; namespace-scoped entries carry no build version |
| `backend-egress-policy/v2/invalid/entry-unknown-attestation.json` | From `v2/valid/control-plane-attestation-reported.json`: change only `data_planes[0].attestation` to `trusted` |
| `backend-egress-policy/v2/invalid/entry-reported-without-policy.json` | From `v2/valid/control-plane-attestation-reported.json`: change only `data_planes[1].policy` to null while `attestation` stays `reported` |
| `backend-egress-policy/v2/invalid/entry-unknown-with-policy.json` | From `v2/valid/control-plane-attestation-unknown.json`: change only `data_planes[2].policy` to a policy object while `attestation` stays `unknown` |
| `backend-egress-policy/v2/invalid/entry-connected-at-without-offset.json` | From `v2/valid/control-plane-attestation-reported.json`: drop only the UTC offset from `data_planes[0].connected_at`; RFC 3339 `date-time` requires it (format assertion) |
| `backend-egress-policy/v2/invalid/entry-policy-leaked-cidr-field.json` | From `v2/valid/control-plane-attestation-reported.json`: add only `allow_cidrs` to `data_planes[0].policy`; `DataPlaneEgressPolicy` is closed |
| `backend-egress-policy/v2/invalid/entry-policy-mode-class-mismatch.json` | From `v2/valid/control-plane-attestation-reported.json`: change only `data_planes[1].policy.mode_blocked_ip_classes` to `[]` for public mode |
| `backend-egress-policy/v2/invalid/entry-policy-false-public-guarantee.json` | From `v2/valid/control-plane-attestation-reported.json`: change only `data_planes[1].policy.public_only_guaranteed` to false; public mode without allow overrides reports true |
| `backend-egress-policy/v2/invalid/entry-policy-allow-overlay-guarantee.json` | From `v2/valid/control-plane-attestation-allow-overlay.json`: change only `data_planes[2].policy.public_only_guaranteed` to true; allow overrides prevent the guarantee |
| `vocabulary-backend-egress-policy/v2/invalid/unknown-attestation-status.json` | From `v2/valid/data-plane-attestation.json`: change only attestation status index 1 to `trusted` |
| `vocabulary-backend-egress-policy/v2/invalid/attestation-rule-missing.json` | From `v2/valid/data-plane-attestation.json`: remove only `data_plane_attestation_rule`; the three attestation members are present together or not at all |
| `admin-deployment-snapshot/v2/invalid/missing-api-spec-contents.json` | From `v2/valid/empty-sql.json`: remove only required `api_spec_contents` |
| `admin-deployment-snapshot/v2/invalid/spec-content-byte-array.json` | From `v2/valid/empty-sql.json`: change only `api_specs` to one item whose `spec_content` is the v0.9.12 byte-array form (empty) instead of a `StoredContentDigest` |
| `admin-deployment-snapshot/v2/invalid/spec-contents-extra-member.json` | From `v2/valid/empty-sql.json`: change only `api_spec_contents` to one item with an extra `spec_content` member; the owner closes these items |
| `admin-deployment-snapshot/v2/invalid/spec-missing-proxy-id.json` | From `v2/valid/one-spec-sql.json`: remove only required `proxy_id` from the `api_specs` item |
| `admin-deployment-snapshot/v2/invalid/spec-digest-uppercase-sha256.json` | From `v2/valid/one-spec-sql.json`: change only `spec_content.sha256` to uppercase hex; the owner emits lowercase |
| `admin-deployment-snapshot/v2/invalid/spec-digest-sha256-byte-array.json` | From `v2/valid/one-spec-sql.json`: change only `spec_content.sha256` to an empty array instead of a hex string |
| `admin-deployment-snapshot/v2/invalid/spec-digest-negative-len.json` | From `v2/valid/one-spec-sql.json`: change only `spec_content.len` to `-1` |
| `admin-deployment-snapshot/v2/invalid/spec-digest-string-len.json` | From `v2/valid/one-spec-sql.json`: change only `spec_content.len` to the string `"88"` |
| `admin-deployment-snapshot/v2/invalid/spec-digest-missing-len.json` | From `v2/valid/one-spec-sql.json`: remove only required `len` from `spec_content` |
| `admin-deployment-snapshot/v2/invalid/spec-digest-extra-member.json` | From `v2/valid/one-spec-sql.json`: add only a `bytes` member to `spec_content`; `StoredContentDigest` is closed |
| `admin-deployment-snapshot/v2/invalid/external-ref-byte-array.json` | From `v2/valid/one-spec-sql.json`: change only `external_ref_snapshot` to the v0.9.12 byte-array form (empty), which is neither a `StoredContentDigest` nor null |
| `admin-deployment-snapshot/v2/invalid/spec-contents-missing-external-ref.json` | From `v2/valid/one-spec-sql.json`: remove only required `external_ref_snapshot_base64` from the `api_spec_contents` item; the owner emits `null` when no snapshot is stored |
| `admin-deployment-snapshot/v2/invalid/spec-contents-numeric-id.json` | From `v2/valid/one-spec-sql.json`: change only the `api_spec_contents` item's `id` to the number `0` |
| `admin-deployment-snapshot/v2/invalid/spec-contents-base64-byte-array.json` | From `v2/valid/one-spec-sql.json`: change only `spec_content_base64` to an empty array instead of a base64 string |
| `admin-deployment-snapshot/v2/invalid/spec-contents-external-ref-byte-array.json` | From `v2/valid/one-spec-sql.json`: change only `external_ref_snapshot_base64` to an empty array instead of a base64 string or null |
| `admin-deployment-snapshot/v2/invalid/{missing-evidence,weak-token,row-token,token-list,token-with-line-break,unknown-profile,evidence-not-object,spec-not-object}.json` | The v1 invalid fixtures of the same name with `api_spec_contents: []` added, so each still makes only its original change against `v2/valid/empty-sql.json` |
| `admin-deployment-snapshot/v1/invalid/missing-evidence.json` | From `v1/valid/empty-sql.json`: remove only required `evidence` |
| `admin-deployment-snapshot/v1/invalid/weak-token.json` | From `v1/valid/empty-sql.json`: change only `namespace_etag` to its weak `W/` form |
| `admin-deployment-snapshot/v1/invalid/row-token.json` | From `v1/valid/empty-sql.json`: change only `namespace_etag` to the owner test's quoted `row-token`, outside deployment authority |
| `admin-deployment-snapshot/v1/invalid/token-list.json` | From `v1/valid/empty-sql.json`: change only `namespace_etag` to the two-token list used by the owner malformed-authority regression |
| `admin-deployment-snapshot/v1/invalid/token-with-line-break.json` | From `v1/valid/empty-sql.json`: append only a line break to `namespace_etag`; the parser requires exact original token bytes |
| `admin-deployment-snapshot/v1/invalid/unknown-profile.json` | From `v1/valid/empty-sql.json`: change only `profile` to `backup-v1`, outside the released deployment profile |
| `admin-deployment-snapshot/v1/invalid/evidence-not-object.json` | From `v1/valid/empty-sql.json`: change only `evidence` from an object to an array |
| `admin-deployment-snapshot/v1/invalid/spec-not-object.json` | From `v1/valid/empty-sql.json`: change only `api_specs` to an array containing a string rather than an object |
| `admin-deployment-mutation-acknowledgement/invalid/unknown-profile.json` | From `valid/applied.json`: change only `profile` to `backup-v1` |
| `admin-deployment-mutation-acknowledgement/invalid/unknown-durable.json` | From `valid/durable-only.json`: change only `durable` to `pending` |
| `admin-deployment-mutation-acknowledgement/invalid/unknown-live.json` | From `valid/durable-only.json`: change only `live` to `all_data_planes_applied`; local acknowledgement does not assert that state |
| `admin-deployment-mutation-acknowledgement/invalid/cleanup-not-boolean.json` | From `valid/durable-only.json`: change only cleanup authorization to the string `false` |
| `admin-deployment-mutation-acknowledgement/invalid/missing-cleanup-authorization.json` | From `valid/durable-only.json`: remove only required `recovery_cleanup_authorized` |
| `admin-deployment-mutation-acknowledgement/invalid/durable-only-cleanup.json` | From `valid/durable-only.json`: change only cleanup authorization to true; `live=not_applicable` violates its source-derived implication |
| `admin-deployment-mutation-acknowledgement/invalid/unknown-durable-cleanup.json` | From `valid/applied.json`: change only `durable` to `unknown`; true cleanup authorization requires committed state |
| `admin-deployment-mutation-acknowledgement/invalid/unconfirmed-cleanup.json` | From `valid/committed-unconfirmed.json`: change only cleanup authorization to true; unconfirmed live state cannot authorize cleanup |
| `admin-conditional-snapshot/invalid/missing-consumer-map.json` | From `valid/metadata.json`: remove only required `row_etags.consumers` |
| `admin-conditional-snapshot/invalid/weak-namespace-tag.json` | From `valid/metadata.json`: change only the namespace token to a weak `W/` tag |
| `admin-conditional-snapshot/invalid/token-with-line-break.json` | From `valid/metadata.json`: append only a line break to the namespace token; quoted entity-tag syntax has no trailing control bytes |
| `admin-conditional-snapshot/invalid/unquoted-row-tag.json` | From `valid/metadata.json`: remove only the quotes from the proxy row token |
| `admin-conditional-snapshot/invalid/unknown-row-map.json` | From `valid/metadata.json`: add only the unsupported `row_etags.api_specs` map; namespace coverage of API specs does not add a row map |
| `backend-egress-policy/v1/invalid/unknown-version.json` | From `v1/valid/default-control-plane.json`: change only `schema_version` to `2` |
| `backend-egress-policy/v1/invalid/unknown-classification.json` | From `v1/valid/default-control-plane.json`: change only `ip_classification` to `unknown` |
| `backend-egress-policy/v1/invalid/unknown-enforcement-scope.json` | From `v1/valid/default-control-plane.json`: change only `enforcement_scope` to `unknown` |
| `backend-egress-policy/v1/invalid/unknown-mode.json` | From `v1/valid/default-control-plane.json`: change only `mode` to `unknown` |
| `backend-egress-policy/v1/invalid/wrong-evaluation-stage.json` | From `v1/valid/default-control-plane.json`: change only evaluation index 0 from `allow-cidrs` to `ip-mode` |
| `backend-egress-policy/v1/invalid/mode-class-mismatch.json` | From `v1/valid/public-serving.json`: change only the allowed mode list to `["private-reserved"]` |
| `backend-egress-policy/v1/invalid/false-public-guarantee.json` | From `v1/valid/public-serving.json`: change only the guarantee to false; the owner emits true for public mode without allow overlays |
| `backend-egress-policy/v1/invalid/allow-overlay-guarantee.json` | From `v1/valid/public-with-allow-overrides.json`: change only the guarantee to true; undisclosed allow overlays prevent certification |
| `backend-egress-policy/v1/invalid/leaked-cidr-field.json` | From `v1/valid/default-control-plane.json`: add only `allow_cidrs`; the closed response withholds raw CIDRs |
| `vocabulary-backend-egress-policy/v1/invalid/unknown-mode.json` | From `v1/valid/v1.json`: change only modes index 0 to `unknown` |
| `vocabulary-backend-egress-policy/v1/invalid/short-commit.json` | From `v1/valid/v1.json`: shorten only provenance index 0's full commit SHA |
| `diagnostic-ref/invalid/unknown-schema-version.json` | `schema_version` is `ferrum.diagnostic_ref.v2` |
| `diagnostic-ref/invalid/malformed-ref.json` | `ref` is not `fd1_` plus 32 lowercase hex digits |
| `diagnostic-ref/invalid/granular-class-as-token.json` | `gateway_error` is an `ErrorClass` (`dns_lookup_error`), not an `X-Gateway-Error` token |
| `diagnostic-ref/invalid/detail-missing-backend-dispatch.json` | `detail.backend_dispatch` is required |
| `diagnostic-ref/invalid/created-at-not-rfc3339.json` | `created_at` is not an RFC 3339 `date-time` (format assertion) |
| `diagnostic-ref/invalid/uppercase-replica-id.json` | `replica_id` is uppercase instead of eight lowercase hexadecimal digits |
| `diagnostic-ref/invalid/route-protocol-admission-as-detail-phase.json` | From `valid/route-protocol-admission.json`: change only `detail.rejection_phase` to `route_protocol_admission`; that member carries the `X-Gateway-Error` token of the phase (`token_for_rejection_phase`), and this phase has none, so the label belongs only in `detail.rejection.phase` |
| `diagnostic-report/invalid/unsupported-major.json` | `schema_version` `2.0`; readers reject other majors (Alloy's own fixture) |
| `diagnostic-report/invalid/missing-collection.json` | `collection` is required |
| `diagnostic-report/invalid/uppercase-span-id.json` | `span_id` must be 16 lowercase hex digits |
| `diagnostic-report/invalid/finding-missing-owner.json` | a finding without `owner` |
| `diagnostic-finding/invalid/probability-confidence.json` | `confidence` is a percentage; Anvil never invents probabilities |
| `diagnostic-finding/invalid/missing-does-not-prove.json` | `does_not_prove` is required |
| `diagnostic-finding/invalid/alloy-only-evidence-source.json` | `gateway_telemetry` is an Alloy evidence source that Anvil's `DiagnosticFinding` does not accept |
| `service-manifest/invalid/unsupported-major.json` | `schema_version` `2.0` |
| `service-manifest/invalid/agents-unknown-key.json` | adds unknown `agents.read_only`; Alloy's agents object denies unknown fields |
| `service-manifest/invalid/agents-bad-namespace.json` | `agents.namespace` contains a space, outside the 1-64 character `A-Za-z0-9_-` rule |
| `service-manifest/invalid/agents-enabled-not-boolean.json` | `agents.enabled` is a string instead of a boolean |
| `service-manifest/invalid/agents-endpoint-control-character.json` | From `valid/agents-enabled.json`: change only `agents.endpoint_path` to `/shop/mcp` followed by a tab; Alloy's `valid_path` refuses control characters, and the path control-character `pattern` rejects it |
| `service-manifest/invalid/unknown-field.json` | unknown `upstream.backend_scheme` (the manifest uses `deny_unknown_fields`) |
| `service-manifest/invalid/base-path-without-trailing-slash.json` | `api.service_base_path` must end in `/` |
| `service-manifest/invalid/tls-path-with-http-scheme.json` | `server_ca_path` with `scheme = "http"` |
| `service-manifest/invalid/client-cert-without-key.json` | client certificate without its key |
| `service-manifest/invalid/http3-protocol.json` | `http3` is not a supported service protocol |
| `service-manifest/invalid/public-path-semicolon.json` | From `valid/plain-http.json`: change only `api.public_path` to `/catalog;v=1`; Alloy's `valid_path` refuses `;` |
| `service-manifest/invalid/public-path-tilde.json` | From `valid/plain-http.json`: change only `api.public_path` to `/catalog/~staff`; v1 and Alloy's `valid_path` refuse `~` |
| `service-manifest/invalid/public-path-star.json` | From `valid/plain-http.json`: change only `api.public_path` to `/catalog/*`; v1 and Alloy's `valid_path` refuse `*` |
| `service-manifest/invalid/otel-endpoint-cleartext-non-loopback.json` | From `valid/orders-api.json`: change only `gateway.otel_endpoint` to `http://otel-collector:4318/v1/traces`. Alloy's export writes no `allow_plaintext`, so Edge v0.9.19 and later drop a cleartext exporter to a host that is not a loopback IP literal (`127.d.d.d` or `[::1]`), and Alloy main refuses it; `pattern` |
| `service-manifest/invalid/health-path-dot-segment.json` | From `valid/orders-api.json`: change only `health.path` to `/./readyz`; Alloy's `valid_path` refuses a `.` segment |
| `service-manifest/invalid/timeout-connect-over-edge-max.json` | From `valid/orders-api.json`: change only `timeouts.connect_ms` to 86400001; Edge refuses a `backend_connect_timeout_ms` above `MAX_TIMEOUT_MS` (86400000) |
| `service-manifest/invalid/timeout-read-over-edge-max.json` | From `valid/orders-api.json`: change only `timeouts.read_ms` to 86400001; Edge refuses a `backend_read_timeout_ms` above `MAX_TIMEOUT_MS` |
| `service-manifest/invalid/timeout-write-over-edge-max.json` | From `valid/orders-api.json`: change only `timeouts.write_ms` to 86400001; Edge refuses a `backend_write_timeout_ms` above `MAX_TIMEOUT_MS` |
| `service-manifest/invalid/health-interval-over-edge-max.json` | From `valid/orders-api.json`: change only `health.interval_seconds` to 3601; Edge refuses an `active.interval_seconds` above `MAX_HEALTH_CHECK_INTERVAL` (3600) |
| `service-manifest/invalid/health-timeout-over-edge-max.json` | From `valid/orders-api.json`: change only `health.timeout_ms` to 86400001; Edge refuses an `active.timeout_ms` above `MAX_TIMEOUT_MS` |
| `service-manifest/invalid/health-path-over-edge-max.json` | From `valid/orders-api.json`: change only `health.path` to `/` and 2048 `r`s (2049 characters); Edge refuses an `active.http_path` over `MAX_BACKEND_PATH_LENGTH` (2048 bytes); `maxLength` |
| `service-manifest/invalid/upstream-host-over-edge-max.json` | From `valid/orders-api.json`: change only `upstream.host` to 252 `h`s and `.net` (256 characters); Edge refuses a `targets[].host` or `backend_host` over `MAX_BACKEND_HOST_LENGTH` (255 bytes); `maxLength` |
| `service-manifest/invalid/upstream-host-control-character.json` | From `valid/orders-api.json`: change only `upstream.host` to `orders` BS (U+0008) `internal`; Edge's `contains_control_chars` refuses the byte in `targets[].host`; the host control-character `pattern` (Edge's exact set) rejects it |
| `service-manifest/invalid/public-path-over-edge-max.json` | From `valid/plain-http.json`: change only `api.public_path` to `/` and 500 `c`s (501 characters); Edge refuses a `listen_path` over `MAX_LISTEN_PATH_LENGTH` (500 bytes); `maxLength` |
| `service-manifest/invalid/public-path-control-character.json` | From `valid/plain-http.json`: change only `api.public_path` to `/catalog` ESC (U+001B); Edge refuses a `listen_path` with a control character and Alloy's `valid_path` refuses it; the path control-character `pattern` rejects it |
| `service-manifest/invalid/base-path-over-edge-max.json` | From `valid/plain-http.json`: change only `api.service_base_path` to `/`, 2048 `v`s and `/` (2050 characters); exported without the trailing `/` it is a 2049-byte `backend_path`, over `MAX_BACKEND_PATH_LENGTH`; `maxLength` 2049 |
| `gitforgeops-resource/invalid/unknown-kind.json` | `kind` `Service` does not exist |
| `gitforgeops-resource/invalid/lowercase-kind.json` | `kind` is case-sensitive (`proxy`) |
| `gitforgeops-resource/invalid/missing-spec.json` | `spec` is required |
| `gitforgeops-resource/invalid/plugin-config-unknown-scope.json` | `scope` `tenant` is not `global`, `proxy` or `proxy_group` |
| `gitforgeops-resource/invalid/consumer-missing-username.json` | `Consumer.spec.username` is required |
| `gitforgeops-resource/invalid/proxy-with-id.json` | From `valid/quickstart-proxy.json`: add only the wrapper key `id: orders`; `id` is MeshConfig-only, and GitForgeOps' strict loader refuses `.id` on any other kind |
| `gitforgeops-resource/invalid/upstream-null-id.json` | From `valid/quickstart-upstream.json`: add only `id: null`; the strict loader refuses the key on a non-MeshConfig kind whatever its value |
| `gitforgeops-resource/invalid/proxy-unknown-wrapper-key.json` | From `valid/quickstart-proxy.json`: add only the wrapper key `metadata`; the envelope is closed, as GitForgeOps' strict loader refuses `.metadata` |
| `gitforgeops-resource/invalid/mesh-null-virtual-service-http-routes.json` | From `valid/mesh-minimal.json`: add only `spec.virtual_service_http_routes: null`; `MeshConfigSpec.virtual_service_http_routes` is `Vec<serde_json::Value>`, which serde refuses when null |
| `vocabulary-gateway-errors/invalid/token-without-meaning.json` | a token without `meaning` |
| `vocabulary-gateway-errors/invalid/class-not-snake-case.json` | an error class spelled as its Rust variant |
| `vocabulary-gateway-errors/invalid/wrong-version.json` | `version` `2` against the v1 shape |
| `vocabulary-gateway-headers/invalid/prefix-without-trailing-dash.json` | a prefix entry whose name does not end in `-` |
| `vocabulary-gateway-headers/invalid/unknown-role.json` | `role` outside the closed set |
| `vocabulary-gateway-headers/invalid/short-commit.json` | a provenance commit that is not a full SHA |
| `vocabulary-gateway-headers/invalid/availability-without-v.json` | From `valid/authenticated-identity.json`: change only the `X-Authenticated-Identity` `availability` to `0.9.15`; availability names an Edge tag (`v0.9.15`) or `unreleased` |
| `vocabulary-provisioned-by/invalid/untrimmed-value.json` | a value with leading whitespace; Edge trims the header |
| `vocabulary-provisioned-by/invalid/wrong-label-key.json` | label key `provisioned_by` |
| `vocabulary-mcp-openapi-bridge/invalid/prefix-without-trailing-dash.json` | From `valid/edge-0.9.21.json`: the reserved prefix `proxy-` spelled `proxy`, which would also reserve names such as `proxyname` |
| `vocabulary-mcp-openapi-bridge/invalid/uppercase-predicate-name.json` | From `valid/edge-0.9.21.json`: the backend strip set's `x-grpc-web-mode` spelled `X-Grpc-Web-Mode`; every listed name is lowercase, as Edge compares them |
| `vocabulary-mcp-openapi-bridge/invalid/zero-bound.json` | From `valid/edge-0.9.21.json`: `bounds.max_operations` is `0`; every Edge bound is a positive count |
| `vocabulary-plugin-config-sensitivity/invalid/unknown-sensitivity.json` | From `valid/edge-0.9.21-subset.json`: the first `otel_tracing` rule's `sensitivity` is `Hidden`, which is not an Edge `FieldSensitivity` variant |
| `vocabulary-plugin-config-sensitivity/invalid/empty-rule-path.json` | From `valid/edge-0.9.21-subset.json`: the `rate_limiting` `redis_url` rule's `path` is empty, so it addresses no config value |
| `vocabulary-reserved-header-names/invalid/uppercase-name.json` | From `valid/correlation-id.json`: `authorization` spelled `Authorization`; the set holds lowercase names, as Edge compares them |
| `vocabulary-reserved-header-names/invalid/trailing-newline.json` | From `valid/correlation-id.json`: `authorization` followed by a newline, which is not an HTTP field name; a `$`-anchored pattern would accept it under Python `re` semantics (ECMA-262 `$` refuses it, and `ci/validate.py` applies ECMA-262 `$`) |
| `vocabulary-reserved-header-names/invalid/missing-also-refused.json` | From `valid/correlation-id.json`: the set drops `also_refused`, which says which gateway-owned names the same Edge check refuses outside the set |
| `vocabulary-plugin-catalog/invalid/unknown-protocol.json` | protocol `http2`; the catalog uses Edge's five protocol families |
| `vocabulary-plugin-catalog/invalid/unknown-websocket-framing-plugin.json` | `websocket_framing_plugins` contains a name not declared by Edge |
| `vocabulary-plugin-catalog/invalid/unknown-failure-policy.json` | failure policy `fail_open` |
| `vocabulary-plugin-catalog/invalid/bad-schema-pointer.json` | a config schema pointer that is not a component name |
