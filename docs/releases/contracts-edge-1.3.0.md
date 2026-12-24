# contracts-edge-1.3.0 release record

`contracts-edge-1.3.0` holds the contracts for Ferrum Edge `v1.3.0`. It adds two
optional plugin keys, updates the meaning of two error classes, and lists the
messages that Edge newly refuses. No schema major is added or changed, and no
vocabulary value is added, renamed or removed. The tag is the merge commit of its
release PR. The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.3.0)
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

Edge `v1.3.0` points to `31b54427a73511f4702121b35bbc8f4b194f2718`, the merge
commit of Edge PR #8249 on Edge `main`. It is a minor release, dated
2026-12-24. Edge's assets, checksums, signed container indices,
provenance, SBOMs and application qualification belong to the
[Edge `v1.3.0` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.3.0).
Every owner source used here is read directly from the Edge repository at that
commit and compared with `v1.2.1`
(`39f4422d16d24aac8e246648900b9c58b72f1d1d`).

The tagged `openapi.yaml` has SHA-256
`626f9dfd48c9038c504927e7b9142760f246be38ad3bdceb6bc7074edb57fd39` and
`info.version: 1.3.0`. No diagnostic, conditional-backup, egress or deployment
component changes its wire shape.

## Vocabulary and schema refresh

All eight vocabularies set `edge_release: "v1.3.0"` and repin every Edge source
entry to `ref: "v1.3.0"` and
`commit: "31b54427a73511f4702121b35bbc8f4b194f2718"`. Values observed in other
products retain those products' recorded provenance.

- **Gateway errors** (`vocabularies/gateway-errors.json`): the 21 `ErrorClass`
  values, nine `X-Gateway-Error` tokens, 27 metric labels, class-to-token mapping
  and rejection-phase mapping are unchanged. Two classes cover more cases
  (Edge #8244):
  - `protocol_error`: a backend HTTP/2 `RST_STREAM` or `GOAWAY` with reason
    `NO_ERROR` that ends a response while its body is being read. `v1.2.1` took it
    as the end of the body. The failure now counts against the target. A buffered
    HTTP response answers `502`. A streaming response ends with an error, and an
    HTTP/2 client's stream is reset with `INTERNAL_ERROR`. A native gRPC response
    that the gateway buffers is `connection_reset` instead and answers
    `UNAVAILABLE` under HTTP `200`. `NO_ERROR` before the
    response headers stays excluded, and a reset after the end of the response
    leaves it complete.
  - `connection_pool_error`: on the reqwest path, a new HTTP/1.1 connection that
    the backend closes while the request still waits to be sent on it. It was
    `connection_closed` or `connection_reset`. `retry_on_connect_failure` now
    applies whatever the method. A failed first write stays `connection_reset` or
    `connection_closed`.
  - The `docs/size_limits.md` note now says that the JSON `431` of gRPC-Web is the
    answer of the gateway's own header limits. An HTTP/1.1 request head above
    `FERRUM_MAX_HEADER_SIZE_BYTES` (at least 8 KiB) is refused earlier, usually
    with a `431` without a body.
- **Gateway headers** (`vocabularies/gateway-headers.json`): names, prefixes,
  roles, directions, availability and `not_headers` entries are unchanged.
  `src/proxy/headers.rs` is byte-identical to `v1.2.1`.
- **Plugin catalog** (`vocabularies/plugin-catalog.json`): the 82 plugins, two
  removed plugins, priorities, phases, protocols, failure policies and config
  requirements are unchanged (`src/plugins/mod.rs` and
  `src/plugins/builtin_parity.rs` are byte-identical to `v1.2.1`).
  `config_schema_document` repins to the Edge `v1.3.0` `openapi.yaml`.
- **Attribution, egress, sensitivity, reserved headers and MCP bridge**:
  `provisioned-by.json`, `backend-egress-policy.json`,
  `plugin-config-sensitivity.json`, `reserved-header-names.json` and
  `mcp-openapi-bridge.json` are unchanged in content.
- **Edge `main`**: `main_branch_delta` in the three files that carry it names Edge
  `main` `027388e6f3c6bbac9ca0565d3b7badebff168659` and what changed there
  after the `v1.3.0` commit. It describes no release.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 stays frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - `admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2
    and `vocabulary-backend-egress-policy` v2 keep their wire shapes and repin
    their Edge provenance.
  - The three legacy v1 majors are byte-identical to `contracts-edge-1.2.1`.
- **Non-Edge owner contracts and fixtures**: Anvil's `diagnostic-finding` v1,
  GitForgeOps's `gitforgeops-resource` v1, Alloy's `diagnostic-report` v1,
  `service-manifest` v1 and qualification file, and every fixture are
  byte-identical to `contracts-edge-1.2.1`.

### Why no new schema major

The [versioning rules](../versioning.md#closed-enumerations) ask for a new major
when a value that a schema copies is removed, renamed or gets another meaning. No
versioned schema copies `ErrorClass` values: `diagnostic-ref` v1 carries the class
as an open string. The two classes keep their spelling, token,
`request_reached_wire` value and log kind; Edge `v1.3.0` only assigns them in more
cases. The two new plugin keys are optional and belong to the generated owner
schemas, which are
[outside the stability promise](../versioning.md#stability-promise-for-contracts-edge-1)
and bound to one Edge release.

## Owner configuration compatibility check (`v1.2.1` to `v1.3.0`)

All 82 `plugin-config-schemas/` files and all five `resource-schemas/` files were
compared per [release-process.md](../release-process.md#after-an-edge-release).

- **Breaking changes**: none.
- **Compatible changes**: two new optional keys. Edge `v1.2.1` refuses both as
  unknown keys, on a disabled plugin config only once it is enabled, so send them
  only to `v1.3.0` or later.
  - `jwks_auth` `cache_verified_tokens`: boolean, default `true` (Edge #8223).
  - `ai_semantic_cache` `redis_local_copy_max_bytes`: integer from `0` to
    `1073741824`, default `0` (Edge #8218).
- **Description text changes**: `ai_semantic_cache` `sync_mode` and
  `semantic_similarity_enabled` say that an exact lookup reads local memory before
  Redis (Edge #8210).
- `PluginConfigCreate` includes both plugins and changes with them. The other 80
  plugin schemas and four resource schemas change only `$id`, their top-level
  `description` provenance text and `x-generated.source`.

## Messages that Edge `v1.3.0` refuses

Edge's
[support policy](https://github.com/ferrum-edge/ferrum-edge/blob/31b54427a73511f4702121b35bbc8f4b194f2718/docs/support_policy.md#tighter-validation)
allows a minor release to refuse more in some cases. `v1.2.1` accepted these, and
Edge marks them **Breaking.** in its
[upgrade guide](https://github.com/ferrum-edge/ferrum-edge/blob/31b54427a73511f4702121b35bbc8f4b194f2718/docs/upgrade_guide.md#at-a-glance-130).
None of them is a schema rule. Who is affected and what to use instead is in
[plugin-config-admission.md](../plugin-config-admission.md#messages-that-v130-refuses).

- A chunked HTTP/1.1 body whose trailer section contains a bare LF (Edge #8244).
- An HTTP/1.1 response head above 408 KiB from a backend, and a request head above
  408 KiB to the Admin API (Edge #8244).
- `POST /batch` with a `udp_rate_limiting` plugin config in a namespace that
  already holds an invalid attachment of that plugin: `409` when only the second
  check of the batch finds it (Edge #8230). The first check already answered `400`.
- An HTTP/3 CORS preflight with a body behind an empty DATA frame, on a route with
  `grpc_method_router`: `403` (Edge #8236).
- A DTLS 1.2 backend that picks a key exchange group the gateway did not offer
  (Edge #8243).
- Malformed DTLS handshake messages: extra bytes at the end, or an empty or
  malformed list in an extension that the gateway reads (Edge #8243).

## Edge `v1.3.0` runtime changes for contract consumers

These are owner runtime changes, not schema or vocabulary changes; details are in
[plugin-config-admission.md](../plugin-config-admission.md#edge-v130-admission-and-config-changes)
and [admin-contracts.md](../admin-contracts.md#edge-v130-admin-rules).

- `jwks_auth` keeps the verified claims of repeated tokens in process memory. It
  uses them for at most 15 minutes after the last signature check, and a sweep
  once a minute then frees them. `cache_verified_tokens: false` keeps no new
  claims for that plugin config. `FERRUM_JWKS_VERIFIED_TOKEN_CACHE_MAX_BYTES=0`
  turns the cache off for every instance (Edge #8223).
- `ai_semantic_cache` in `redis` mode answers from local memory first (Edge #8210).
  Its entries that `v1.2.1` stored in Redis are not used again (Edge #8233).
- A control plane broadcasts an admin write that it received, for a namespace it
  serves, soon after the commit unless `apply=async` is given, except on a
  standalone MongoDB. Other control planes see the write at their own poll. A
  failed restore that was rolled back starts the early poll too, also with
  `apply=async`. Send resources that belong together in one `POST /batch` or API
  spec (Edge #8217).
- The ConfigSync protocol revision stays 12 and the build identity becomes
  `1.3.0+configsync.r12`, so `1.2.x` and `1.3.0` control and data planes refuse to
  sync and are upgraded together. `MeshSubscribe` refuses a peer on another
  major.minor version, so `1.2.x` and `1.3.0` mesh peers are upgraded together
  too. `v1.3.0` adds no database migration.

## Source paths

The Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
read at `31b54427a73511f4702121b35bbc8f4b194f2718`. `src/admin/provisioning.rs`,
`src/admin/preconditions.rs`, `src/admin/backend_egress_policy.rs`,
`src/grpc/backend_egress_attestation.rs`, `src/config/deployment_mutation.rs`,
`src/diagnostic_ref.rs` and `docs/deployment_mutations.md` are byte-identical to
`v1.2.1`.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting Edge `v1.3.0` pin `contracts-edge-1.3.0` and update the assertions
listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
