# Changelog

All notable changes to the Ferrum contracts are recorded here. Releases are
tags named `contracts-edge-X.Y.Z` pinned to Ferrum Edge releases; see
[docs/versioning.md](docs/versioning.md).

## [Unreleased]

### Added

- `ci/test_validate.py` covers the schema header, fixture expectation and
  format checks, the `gateway-errors`, `gateway-headers` and `provisioned-by`
  consistency checks, the pinned `openapi.yaml` digest and component checks,
  and the exit code of `ci/validate.py`. No contract content changes.

### Changed

- The README says that the contract copies in Ferrum Alloy and Ferrum Anvil are available under
  Apache-2.0 with those projects, on their `main` and in their releases after `1.7.0`. Earlier
  releases keep the license they shipped with. This repository stays under PolyForm Noncommercial
  1.0.0. No contract content changes.
- `docs/admin-contracts.md` and `docs/deployment-contracts.md` describe a change on Edge
  `main` that is in no Edge release: a stored resource that cannot be decoded is a `500` with
  `failure_class: "data_integrity"` that names the resource, on a conditional restore and
  backup, on consumer verification and on the deployment snapshot and mutations. Up to Edge
  `v1.7.0` these answer `503`. `PUT` and `DELETE` by id now repair a proxy, consumer, upstream or
  plugin config that cannot be decoded on MongoDB too, with the limits that
  `docs/admin-contracts.md` names. No schema, fixture or vocabulary changes.
- The agent guide says how to handle CodeRabbit findings before a pull request is ready, and the
  dispatch skills and worker briefs point to it.

### Fixed

- `ci/validate.py` lists a malformed schema or fixture expectation as a problem
  and checks the rest. It stopped with a traceback on a schema without `$id`,
  with an `$id` that is not a URL or with an unknown `$schema`, an `x-contract`
  that is not an object, an expectation without `instance_path` or `keyword`,
  and a `diagnostic-ref` property that is not an object. No contract content
  changes, here or in the entries below.
- `ci/validate.py --compat-tag` fails when `--root` is not the top directory of
  a Git worktree, or when the tag holds no implemented major. It compared nothing
  and passed. A released schema whose `x-contract` status is missing or unknown,
  and a released fixture or vocabulary without a schema of its major, fail too.
- `ci/validate.py --compat-tag` ignores the `GIT_*` variables of its caller. With
  `GIT_DIR`, which Git sets for a hook, it read another repository, and with
  `GIT_SHALLOW_FILE` it could miss the newest release.
- `ci/validate.py --compat-tag latest` fails when Git cannot read a release
  record. It took the record for missing and compared with an older release.
- `ci/validate.py --compat-tag ""` fails. The empty value turned the check off.
- `ci/validate.py` refuses a schema file or a version directory whose name ends
  in a line feed. Such a file replaced the real major of the same number.
- `ci/validate.py` reads `PluginConfigBase` only from `components.schemas` of the
  pinned `openapi.yaml`, not from a block of that name elsewhere in the file, and
  only up to the next component, whatever the name of that component.

## [contracts-edge-1.7.0]

`contracts-edge-1.7.0` (2026-12-31) aligns with Ferrum Edge `v1.7.0`
(`4b510626b22ca87b3625f7d3db5a550a617899a8`, tagged `openapi.yaml` SHA-256
`866ca3b1bc55f23c66fda380393d06333cf0f3826022944eea4aeb750a712aa4`), a minor release. No schema
major, vocabulary value or fixture changes, and no change in Edge's configuration schemas
is breaking. Full release details:
[release record](docs/releases/contracts-edge-1.7.0.md).

### Added

- Release record `docs/releases/contracts-edge-1.7.0.md`.

### Changed

- **Owner configuration compatibility check (`v1.6.0` to `v1.7.0`)**: no breaking changes.
  All 82 `plugin-config-schemas/` files and all five `resource-schemas/` files are
  regenerated from Edge `v1.7.0` `openapi.yaml`. `ai_semantic_firewall`, also in
  `PluginConfigCreate`, accepts the path `$.candidates[*].groundingMetadata` in
  `extraction.response_json_paths`. The description of `ai_request_guard`
  `max_prompt_characters` changes. The other files change only their pin.
- **Changed default**: the default list of `ai_semantic_firewall`
  `extraction.response_json_paths` has the path `$.candidates[*].groundingMetadata` too.
- `docs/plugin-config-admission.md` lists the text of AI requests and answers that the AI
  plugins now read, and the calls that `ai_tool_governor` now governs.
- `docs/admin-contracts.md` records that no Admin API rule changes.
- All eight vocabularies, the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.7.0`. The four Edge-owned schemas record the
  unchanged wire shape in `x-contract.edge_availability`.
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
- `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` moves to Edge `main`
  `4b510626b22ca87b3625f7d3db5a550a617899a8`, the release commit, and lists no
  changes.
- `README.md`, `docs/deployment-contracts.md`, `docs/versioning.md`,
  `docs/ownership.md` and `docs/adoption.md` reflect `contracts-edge-1.7.0`, Edge
  `v1.7.0`, the `1.7.0+configsync.r12` build identity, the consumer `PIN`
  snapshot verified on 2026-12-31 (298 rows) and the assertions each consumer updates
  at its re-pin.

## [contracts-edge-1.6.0]

`contracts-edge-1.6.0` (2026-12-30) aligns with Ferrum Edge `v1.6.0`
(`2c97e5870c91b6bef1e553496b6722a6fdb5f832`, tagged `openapi.yaml` SHA-256
`9fc22497782a392b0f22697671780485f25dde34f599c8668f6de7aa0f826b40`), a minor release. No schema major or
fixture changes. One change in Edge's configuration schemas is breaking and is listed
under "Changed". Full release details:
[release record](docs/releases/contracts-edge-1.6.0.md).

### Added

- Release record `docs/releases/contracts-edge-1.6.0.md`.

### Changed

- **Owner configuration compatibility check (`v1.5.0` to `v1.6.0`)**. All 82
  `plugin-config-schemas/` files and all five `resource-schemas/` files are
  regenerated from Edge `v1.6.0` `openapi.yaml`. One change is breaking:
  - `mesh_authz`, also in `PluginConfigCreate`: identity patterns refuse `?`, `[`, `]` and
    a `**` that is not a whole segment, `methods` and `not_methods` accept only a method,
    `*`, `<prefix>*` or `*<suffix>`, and `paths` and `not_paths` refuse the path templates
    `{*}` and `{**}`.

  Compatible changes: `a2a_gateway` `policy.methods` accepts
  `SetTaskPushNotificationConfig`; `ProxyCreate` `upstream_subset` and `UpstreamCreate`
  `subsets[].name` accept 255 characters (Edge #8325); and `ProxyCreate` accepts a proxy
  with `listen_path` and `listen_port` without `backend_scheme` (Edge #8323). Another 26
  files change only descriptions.
- **Changed default**: `ai_semantic_firewall` `streaming.max_window_bytes` is `65536` for
  the windows `sentence`, `paragraph` and `tokens`, `4096` before (Edge #8470). The schema
  has no static `default` for it any more.
- `plugin-catalog.json` adds the phase `on_final_request_body` to `rate_limiting`, and
  `on_backend_path_resolved` and `on_response_stream_selected` to `ai_transcript_audit`.
  Both plugins ran in these phases before.
- `gateway-headers.json` records that request trailers lose the whole `x-forwarded-*`
  namespace, and `gateway-errors.json` that the phase `no_upstream_target` also covers a
  mesh HBONE CONNECT. No header, class, token, metric label or token mapping changes.
- `docs/plugin-config-admission.md` lists what Edge `v1.6.0` refuses and `v1.5.0`
  accepted, and the runtime changes behind unchanged configs.
- `docs/admin-contracts.md` describes the `503` with `Retry-After: 1` of a busy namespace
  (Edge #8339), the `proxy_group` plugin configs that a proxy write now keeps (Edge
  #8460), the repair of refused rows of optional plugins (Edge #8461), the check of
  plugin instances in FIPS mode and the audit events of the type `admin_mutation`.
- All eight vocabularies, the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.6.0`. The four Edge-owned schemas record the
  unchanged wire shape in `x-contract.edge_availability`.
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
- `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` moves to Edge `main`
  `2c97e5870c91b6bef1e553496b6722a6fdb5f832` and lists no changes.
- `README.md`, `docs/deployment-contracts.md`, `docs/versioning.md`,
  `docs/ownership.md` and `docs/adoption.md` reflect `contracts-edge-1.6.0`, Edge
  `v1.6.0`, the `1.6.0+configsync.r12` build identity, the consumer `PIN`
  snapshot verified on 2026-12-30 (298 rows) and the assertions each consumer updates
  at its re-pin.
- Documentation corrections: `docs/admin-contracts.md` says that conditional backups
  export the namespace registry row and restores apply it from Edge `v1.0.0`, and names
  ConfigSync revisions 10 and 12. `README.md` and `docs/ownership.md` say which
  repositories vendor contracts and where a change in Edge is checked.
  `docs/adoption.md` lists every contract that the consumers pin.
  `docs/consumer-pins.md` shows the complete tag pattern. `resource-schemas/README.md`
  records that Alloy compares literal backslashes with Edge `main`.
- The agent briefs and skills run `ci/validate.py` with `--compat-tag latest`, as
  CI does, and no longer list test flakes of another repository.

## [contracts-edge-1.5.0]

`contracts-edge-1.5.0` (2026-12-28) aligns with Ferrum Edge `v1.5.0`
(`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`, tagged `openapi.yaml` SHA-256
`dc1303e9fb008bc615da53fc049978b4ceb76c1ee52bf4590e50f03066b3939b`), a minor
release. No schema major, vocabulary value, meaning text or fixture changes. Full
release details: [release record](docs/releases/contracts-edge-1.5.0.md).

### Added

- Release record `docs/releases/contracts-edge-1.5.0.md`.

### Changed

- All eight vocabularies, the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.5.0`. The four Edge-owned schemas record the
  unchanged wire shape in `x-contract.edge_availability`.
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
- `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` moves to Edge `main`
  `bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`, the release commit, and lists no
  changes.
- **Owner configuration compatibility check (`v1.4.0` to `v1.5.0`)**: no breaking
  and no compatible changes, and no changed descriptions. All 82
  `plugin-config-schemas/` files and all five `resource-schemas/` files are
  regenerated from Edge `v1.5.0` `openapi.yaml`.
- `docs/admin-contracts.md` describes the new field `restore_error_details` in the
  `500` answer of Edge's unconditional `POST /restore`, the `500` for a stored gateway
  trust bundle that cannot be decoded on SQL stores, and Edge's first `1.x` database migration.
  `docs/plugin-config-admission.md` describes the changed `request_deduplication`
  cleanup (Edge #8266).
- `README.md`, `docs/deployment-contracts.md`, `docs/versioning.md`,
  `docs/ownership.md` and `docs/adoption.md` reflect `contracts-edge-1.5.0`, Edge
  `v1.5.0`, the `1.5.0+configsync.r12` build identity, the consumer `PIN`
  snapshot verified on 2026-12-28 (298 rows) and the assertions each consumer updates
  at its re-pin.

## [contracts-edge-1.4.0]

`contracts-edge-1.4.0` (2026-12-25) aligns with Ferrum Edge `v1.4.0`
(`51db83be5d135b3d0351914a5555d52622a98865`, tagged `openapi.yaml` SHA-256
`c45256e3a74d1bd97105ac03a9005ef12f11eb46bf0ffb2946052477ff818823`), a minor
release. No schema major, vocabulary value or fixture changes. Full release
details: [release record](docs/releases/contracts-edge-1.4.0.md).

### Added

- Release record `docs/releases/contracts-edge-1.4.0.md`.

### Changed

- `vocabularies/gateway-errors.json`: existing classes cover other cases. A buffered
  native gRPC response that the backend cuts off with `RST_STREAM` or `GOAWAY` is
  `protocol_error`, no longer `connection_reset` (Edge #8252). A mesh sidecar's
  request that the peer refused without processing it is `connection_pool_error`, no
  longer `protocol_error` (Edge #8258). For HTTP/3 clients, an HTTP/3 backend response
  that does not match its `Content-Length` is `protocol_error` when it is longer and
  `connection_closed` when it is shorter (Edge #8252). No class, token, metric label
  or token mapping changes.
- All eight vocabularies, the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.4.0`. The four Edge-owned schemas record the
  unchanged wire shape in `x-contract.edge_availability`.
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
- `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` moves to Edge `main`
  `51db83be5d135b3d0351914a5555d52622a98865`, the release commit, and lists no
  changes.
- **Owner configuration compatibility check (`v1.3.0` to `v1.4.0`)**: no breaking
  and no compatible changes, and two changed descriptions (`jwks_auth`
  `cache_verified_tokens` and a proxy's `allowed_ws_origins`). All 82
  `plugin-config-schemas/` files and all five `resource-schemas/` files are
  regenerated from Edge `v1.4.0` `openapi.yaml`.
- `docs/plugin-config-admission.md` and `docs/admin-contracts.md` list what Edge
  `v1.4.0` refuses and `v1.3.0` accepted: a restore with a proxy-scoped plugin on a
  proxy that does not support it (Edge #8251), values too long for a MySQL column,
  HTTP/3 backend responses with a wrong `Content-Length`, uploads that an
  `openapi_validator` file schema does not allow (Edge #8252) and custom plugins that
  write out every field of `BackendTlsConfig` (Edge #8297). They also list the changed
  plugin behavior and the new ServiceWaypoint tunnel reason `response_failed` (Edge
  #8254).
- `README.md`, `docs/deployment-contracts.md`, `docs/versioning.md`,
  `docs/ownership.md` and `docs/adoption.md` reflect `contracts-edge-1.4.0`, Edge
  `v1.4.0`, the `1.4.0+configsync.r12` build identity, the consumer `PIN`
  snapshot verified on 2026-12-25 (298 rows) and the assertions each consumer updates
  at its re-pin.
- `resource-schemas/README.md` and `docs/consumer-pins.md` name the consumer
  jobs that compare a copied Edge rule with Edge `main`: GitForgeOps for an
  omitted `backend_scheme`, Alloy for canonical request paths, Nexus for a proxy
  `backend_path`, and more Foundry and GitForgeOps checks.
  `resource-schemas/README.md` also says that ferrum-migration mirrors the
  pattern budgets. `docs/consumer-pins.md` states when a run fails separately
  from when it files an issue; a Nexus pull request run fails unless it is clean
  (#132).
- `ci/validate.py --compat-tag` reads the released files through one
  `git cat-file --batch` process instead of one `git show` per file. A missing
  or incomplete object is reported as a problem (#130).
- `ci/validate.py` generates the plugin config and resource schemas from the
  `openapi.yaml` document its YAML reader check already parsed, instead of
  parsing the file again (#133).

### Fixed

- `ci/plugin_config_schemas.py` refuses a `$dynamicRef` or `$recursiveRef`,
  which it copied without resolving, an embedded `$id`, and a `$ref` or
  discriminator target in literal data such as a `default`. It rewrites and
  checks references in schemas under the deprecated `dependencies`, and
  percent-decodes a pointer before resolving it. No generated file changes
  (#131).

## [contracts-edge-1.3.0]

`contracts-edge-1.3.0` (2026-12-24) aligns with Ferrum Edge `v1.3.0`
(`31b54427a73511f4702121b35bbc8f4b194f2718`, tagged `openapi.yaml` SHA-256
`626f9dfd48c9038c504927e7b9142760f246be38ad3bdceb6bc7074edb57fd39`), a minor
release. No schema major, vocabulary value or fixture changes. Full release
details: [release record](docs/releases/contracts-edge-1.3.0.md).

### Added

- Release record `docs/releases/contracts-edge-1.3.0.md`.
- Optional plugin keys from the Edge `v1.3.0` `openapi.yaml`: `jwks_auth`
  `cache_verified_tokens` (Edge #8223) and `ai_semantic_cache`
  `redis_local_copy_max_bytes` (Edge #8218). Edge `v1.2.1` refuses both as
  unknown keys, on a disabled plugin config only once it is enabled.

### Changed

- `vocabularies/gateway-errors.json`: two existing classes cover more cases
  (Edge #8244). `protocol_error` includes a backend HTTP/2 reset or `GOAWAY` with
  `NO_ERROR` that cuts a response body short; it counts against the target. A
  buffered native gRPC response is `connection_reset`. `connection_pool_error`
  includes a new HTTP/1.1 connection that the backend closes while the request
  still waits to be sent, on the reqwest path too. No class, token, metric label
  or token mapping changes. The `docs/size_limits.md` note says when
  gRPC-Web gets the `431` without a body instead of the JSON `431`.
- All eight vocabularies, the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.3.0`. The four Edge-owned schemas record the
  unchanged wire shape in `x-contract.edge_availability`.
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
- `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` moves to Edge `main`
  `027388e6f3c6bbac9ca0565d3b7badebff168659`. The changes that `v1.3.0`
  ships are now part of the vocabularies.
- **Owner configuration compatibility check (`v1.2.1` to `v1.3.0`)**: no breaking
  changes, two compatible changes (the two optional keys above) and two changed
  descriptions (`ai_semantic_cache` `sync_mode` and
  `semantic_similarity_enabled`). All 82 `plugin-config-schemas/` files and all
  five `resource-schemas/` files are regenerated from Edge `v1.3.0`
  `openapi.yaml`.
- `docs/plugin-config-admission.md` and `docs/admin-contracts.md` list the
  messages that Edge `v1.3.0` refuses and `v1.2.1` accepted (Edge #8230, #8236,
  #8243, #8244), the changed cache behavior (Edge #8210, #8233), the earlier
  broadcast of admin writes by the control plane that received them (Edge #8217),
  the `409` for a batch when only its second check finds an invalid
  `udp_rate_limiting` attachment (Edge #8230) and undecodable
  stored rows that no longer block unrelated writes (Edge #8222).
- `README.md`, `docs/deployment-contracts.md`, `docs/versioning.md`,
  `docs/ownership.md` and `docs/adoption.md` reflect `contracts-edge-1.3.0`, Edge
  `v1.3.0`, the `1.3.0+configsync.r12` build identity, the consumer `PIN`
  snapshot verified on 2026-12-24 (298 rows) and the assertions each consumer updates
  at its re-pin.

### Fixed

- `docs/plugin-config-admission.md`: in Edge `v1.2.1`, only the `xds` and
  `stock_xds` mesh configuration clients extend the 20-second connection limit
  with `FERRUM_MESH_XDS_CONNECT_TIMEOUT_SECONDS`. The native `MeshSubscribe`
  client does not.
- `docs/admin-contracts.md` states which stored rows the checks of a write read,
  so which undecodable ones still block it (Edge #8222).
- The release record of `contracts-edge-1.2.0` says that `jwks_auth` refuses
  OpenID Connect ID tokens by default. It refuses those that carry a marker, such
  as an `at_hash` claim or `token_use: id`. For a provider whose ID tokens carry
  none, set `required_token_types` or `required_claims`.
- The release record of `contracts-edge-1.2.1` says that a gRPC request handed to
  a closing backend connection fails with `connection_pool_error`. When the
  request body is streamed, the class is `connection_reset`.
- `docs/admin-contracts.md`: Edge `v1.2.0` refuses a server URL above 2,048 bytes
  only in an API spec with `x-ferrum-validate` or `x-ferrum-mcp`.
- `docs/plugin-config-admission.md`, Edge `v1.2.0` and `v1.2.1` rules: the
  conditions for a refused `spool.dir`, `redis_key_prefix` and header spelling,
  the 256-byte minimum below which a log record is dropped, and the 30-second
  startup limit of a mesh process.
- `docs/adoption.md` links the consumer changes for `contracts-edge-1.2.0` and
  names Foundry's Edge source check again.

## [contracts-edge-1.2.1]

`contracts-edge-1.2.1` (2026-12-23) aligns with Ferrum Edge `v1.2.1`
(`39f4422d16d24aac8e246648900b9c58b72f1d1d`, tagged `openapi.yaml` SHA-256
`e33a3611b0042510d89f1966f6d5a66d300fc0924bf8852ff5d9829e529ce52b`), a patch
release on the Edge `1.2` line. No schema rule, vocabulary value or fixture
changes. Full release details:
[release record](docs/releases/contracts-edge-1.2.1.md).

### Added

- Release record `docs/releases/contracts-edge-1.2.1.md`.

### Changed

- All eight vocabularies, the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.2.1`. The four Edge-owned schemas record the
  unchanged wire shape in `x-contract.edge_availability`.
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
- `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` syncs to Edge `main`
  `39f4422d16d24aac8e246648900b9c58b72f1d1d`.
- **Owner configuration compatibility check (`v1.2.0` to `v1.2.1`)**: no
  breaking, compatible or description-text changes. All 82
  `plugin-config-schemas/` files and all five `resource-schemas/` files are
  regenerated from Edge `v1.2.1` `openapi.yaml` (which bumps only `info.version`
  and five example version strings `1.2.0` to `1.2.1`) and update only `$id`,
  top-level provenance `description` and `x-generated.source` pin metadata.
- `docs/plugin-config-admission.md` records the Edge `v1.2.1` runtime fixes
  (Edge #8204, #8205, #8206).
- `README.md`, `docs/admin-contracts.md`, `docs/deployment-contracts.md`,
  `docs/versioning.md`, `docs/ownership.md` and `docs/adoption.md` reflect
  `contracts-edge-1.2.1`, Edge `v1.2.1`, the `1.2.1+configsync.r12` build
  identity, the consumer `PIN` snapshot verified on 2026-12-22 (all five on
  `contracts-edge-1.2.0`, 298 rows) and the assertions each consumer updates at
  its re-pin.

## [contracts-edge-1.2.0]

`contracts-edge-1.2.0` (2026-12-22) aligns with Ferrum Edge `v1.2.0`
(`409d89d65fa3df52f014e669d43735337dbd9865`, tagged `openapi.yaml` SHA-256
`95d5f304aa8a7293b45e73d4be30a03f49ebc57a452f6afc5949f0bb4287a52b`), a minor release. No schema major is added or changed.
Two changes in Edge's configuration schemas are breaking and are listed under
"Changed". Full release details:
[release record](docs/releases/contracts-edge-1.2.0.md).

### Added

- `ci/validate.py --compat-tag latest`, run by `validate.yml` (now with
  `fetch-depth: 0`) and `release.yml`, checks the `contracts-edge-1.*`
  stability promise against the newest released tag: every released major
  is still present with the same `$id`, every released valid fixture and
  vocabulary still passes the tree's schema of that major, and a changed
  major's constraints are acknowledged in `ci/compat-acknowledgements.json`
  (#109).

### Changed

- `gateway-errors.json` adds the error classes `request_header_too_large`
  (Edge #8082) and `backend_protocol_mismatch` (Edge #8170), maps
  `dispatch_policy_rejected` to `connection_failure` instead of `backend_error`
  (Edge #7732), and counts 21 classes and 27 metric labels.
- `plugin-catalog.json` sets `config_required_when_enabled` for ten more plugins
  (Edge #7953) and adds the phase `on_backend_path_resolved` to `a2a_gateway`
  (Edge #8131).
- `plugin-config-sensitivity.json` adds `channels.*.api_url`,
  `channels.*.routing_key` and `channels.*.api_key` for `proxy_alerts`
  (Edge #7613).
- `backend-egress-policy.json` records that Edge classifies `168.63.129.16` as
  `private-reserved` under the unchanged label `ferrum-private-reserved-v1`
  (Edge #8143).
- **Owner configuration compatibility check (`v1.1.1` to `v1.2.0`)**. All 82
  `plugin-config-schemas/` files and all five `resource-schemas/` files are
  regenerated from Edge `v1.2.0` `openapi.yaml`. Two changes are breaking:
  - `PluginConfigCreate` requires `config` while enabled for `a2a_gateway`,
    `api_chargeback`, `body_validator`, `cors`, `graphql`, `grpc_deadline`,
    `grpc_method_router`, `mesh_outbound_registry`, `request_transformer` and
    `response_transformer` (Edge #7953).
  - `ai_transcript_audit` `redaction.builtins` refuses duplicate names
    (Edge #8138).

  The compatible changes are in the release record.
- `docs/plugin-config-admission.md` lists the configurations that Edge `v1.2.0`
  refuses although they pass the schemas, and the runtime changes behind
  unchanged configs.
- `docs/admin-contracts.md` and `docs/deployment-contracts.md` record the Edge
  `v1.2.0` admin rules: `failure_class` on errors, cached `GET /backup` during a
  database outage, `confirm_non_atomic` on restore, `durable: "not_started"` on
  standalone MongoDB, data-plane freshness and ConfigSync revision 12.
- The eight vocabularies and five Edge-provenanced schemas repin to Edge
  `v1.2.0`. No schema major changes, and `diagnostic-ref` v1 keeps its bytes.
- `docs/adoption.md` has the consumer `PIN` snapshot of 2026-12-22 and the tests
  each consumer updates at its re-pin.

### Fixed

- `ci/validate.py` evaluates schema `pattern` and `patternProperties`
  regular expressions with ECMA-262 end anchors, as JSON Schema specifies:
  `$` matches only at the end of the input, so a value with a trailing line
  feed (for example a `gateway-headers` `availability` of `"v0.9.16\n"`, or a
  valid fixture's `service.name`) is refused as Ajv and the Rust `jsonschema`
  crate refuse it. Python's `$` also matched before a final line feed (#110).
- The dispatch launchers under `.agents/skills/` start each CLI with its
  project configuration turned off and stop when the worktree adds or changes a
  file such a CLI loads, compared with the default branch
  (`--allow-agent-config-changes` overrides). `ci/test_agent_launchers.py` runs
  their tests (repository tooling only; not contract content).
- `ci/validate.py` treats a file holding JSON `null` as a document, not as a
  read failure: a `null` vocabulary now fails as a non-object, a `null` fixture
  is validated against its schema (so a valid one fails and an invalid one
  must match its expectation), and a `null` or other non-object schema file
  fails (#107).
- `ci/validate.py` requires `x-contract.version`, and a vocabulary's
  `version`, to be the JSON integer major: `true` and `1.0` no longer pass as
  major 1 (#108).
- `ci/validate.py` resolves every `$ref` and `$dynamicRef` in every schema
  (#111). jsonschema looks a reference up only when an instance reaches it, so
  a dangling reference in a branch no fixture exercised passed CI while
  consumers that compile a schema up front refuse the whole schema. A
  reference must reach a valid 2020-12 schema (formats asserted), JSON
  Pointers follow RFC 6901 (escapes and array indices), references inside a
  referenced subschema are checked too, and the 2020-12 meta-schemas resolve
  as they do for jsonschema. When a reference does not resolve, the instance checks are
  skipped and the run fails with a report line instead of a traceback. Tests:
  `RefResolutionTests` in `ci/test_validate.py`.

## [contracts-edge-1.1.1]

`contracts-edge-1.1.1` (2026-12-13) aligns with Ferrum Edge `v1.1.1`
(`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`, tagged `openapi.yaml` SHA-256
`b14909f8f08ba870604110248db9fc1561e7db624b9198c3fe2318d4dfac0c4b`), a patch
release on the Edge `1.1` line, refreshes Anvil and GitForgeOps owner schema
provenance to their `1.1.0` releases, adds GitForgeOps `MeshConfig`
`virtual_service_http_routes` validation within v1, and syncs Edge `main` delta
anchors to Edge `main` `ab8e260f3028450d6dbb025235ab663b8df7e603`. Full release
details: [release record](docs/releases/contracts-edge-1.1.1.md).

### Added

- Final release record `docs/releases/contracts-edge-1.1.1.md`.
- Invalid fixture
  `fixtures/gitforgeops-resource/invalid/mesh-null-virtual-service-http-routes.json`
  (with expectation in `fixtures/invalid-expectations.json` and description in
  `fixtures/README.md`) covering `MeshConfig.spec.virtual_service_http_routes`.

### Changed

- All eight Edge-owned vocabularies (`gateway-errors`, `gateway-headers`,
  `provisioned-by`, `plugin-catalog`, `backend-egress-policy`,
  `plugin-config-sensitivity`, `reserved-header-names`, `mcp-openapi-bridge`),
  the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.1.1`
  (`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`); the four Edge-owned schemas
  record the unchanged wire shape in `x-contract.edge_availability`.
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
- `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` syncs to Edge `main`
  `ab8e260f3028450d6dbb025235ab663b8df7e603` (`openapi.yaml` SHA-256
  `9bc263570bf0073bdd5a885e4e8b06af36b18f93ecff0a0651eb6948d8adf8f7`), recording
  post-`v1.1.1` Edge `main` changes (Edge #7605 H3 plain-bridge gRPC-Web
  413/408 decorator, `response_committed` observer / `request_deduplication`
  in-flight release and raw diagnostic phase
  `request_body_refused_during_dispatch`, Edge #7609 optional
  `PassiveHealthCheck` outlierDetection fields and `16777215`
  `MeshOutlierDetection.consecutive_errors` cap, Edge #7613 native `pagerduty`
  and `opsgenie` `proxy_alerts` channels and sensitivity rules, Edge #7618
  `ServiceEntry.workloadSelector`, `65535` weight cap, optional
  `MeshEndpoint.weight`/`locality` and mismatched-namespace / duplicate-port-key
  refusals, Edge #7620 Gateway API `TLSRoute` Terminate SNI groups and
  ConfigSync revision 11, and Edge #7622 RFC 8441 WebSocket over h2c
  Unix-socket backends).
- **Owner configuration compatibility check (`v1.1.0` to `v1.1.1`)**: zero
  breaking, compatible or description-text changes. All 82
  `plugin-config-schemas/` files and all five `resource-schemas/` files are
  regenerated from Edge `v1.1.1` `openapi.yaml` (which bumps only
  `info.version` and five example version strings `1.1.0` to `1.1.1`) and
  update only `$id`, top-level provenance `description` and
  `x-generated.source` pin metadata.
- `schemas/diagnostic-finding/v1.schema.json` updates `x-contract.provenance`
  to released Ferrum Anvil `anvil-v1.1.0`
  (`d1b05166e9e4e2d7eaebfd8fad7d088537a050b9`, `availability: "released"`,
  schema unchanged from `c401a320dcc5d52f707a5d5c27e333587b7a5d86` and on Anvil
  `main` at `78fcf6582ab0999bb61f4338521b3a41f2715dbb`).
- `schemas/gitforgeops-resource/v1.schema.json` adds optional
  `virtual_service_http_routes` (`type: "array"`) under `MeshConfig`
  `spec.properties` (matching GitForgeOps's `MeshConfigSpec`, which refused
  non-array values at and before `contracts-edge-1.0.0` and ever since) and
  updates `x-contract.source_version` and `x-contract.provenance` to released
  GitForgeOps `v1.1.0` (`ca9ed735b8c15b1101657cdd08bff8fff7613f47`,
  `availability: "released"`, unchanged on `main` at
  `448ca00b532673c9ad95c64a092fa11e29d06070`).
- `docs/plugin-config-admission.md` records the Edge `v1.1.1` native HTTP/3
  backend `Host` synthesis/deduplication fix (Edge #7590, #7594) and
  `serde_json` `1.0.157` update (Edge #7599).
- `docs/admin-contracts.md` and `docs/deployment-contracts.md` reflect Edge
  `v1.1.1` and the `1.1.1+configsync.r10` build identity.
- `README.md`, `docs/versioning.md`, `docs/ownership.md`, `docs/adoption.md`
  and `resource-schemas/README.md` reflect `contracts-edge-1.1.1`, Edge
  `v1.1.1`, Alloy `v1.0.0`/`v1.1.0` and crates.io publication of Alloy's five
  library and CLI crates (`ferrum-alloy#375`), `ferrum-migration`'s
  `src/ferrum_migration/matching.py`, the consumer `PIN` snapshot verified on
  2026-12-13 (all five on `contracts-edge-1.1.0`, 294 rows), and the assertions
  each consumer updates at its re-pin.

## [contracts-edge-1.1.0]

`contracts-edge-1.1.0` (2026-12-07) aligns with Ferrum Edge `v1.1.0`
(`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`, tagged `openapi.yaml` SHA-256
`91352fd2cd92ed8bc0158ae6f2d8700466e2e1332537212e4f0824b79de5b754`), a minor
release on the Edge `1.x` line. It adds no schema major, vocabulary value or
wire-shape change. Full release details:
[release record](docs/releases/contracts-edge-1.1.0.md).

### Added

- Final release record `docs/releases/contracts-edge-1.1.0.md`.
- `.github/workflows/release.yml` (`Publish release`): triggered on pushed
  `contracts-edge-*` tags; checks out full history (`fetch-depth: 0`,
  `persist-credentials: false`), verifies `origin/main` reachability and the
  SSH tag signature fail-closed against `origin/main`'s `docs/allowed_signers`
  and `docs/revoked_signers`, runs the full validation suite, and idempotently
  publishes the GitHub Release from `docs/releases/<tag>.md` (rewriting
  repository-relative Markdown links to commit-pinned URLs and verifying
  evidence on existing releases) with verification evidence prepended.
- `ci/test_release_workflow.py` and inert public fixture
  `ci/testdata/release-workflow/`: offline tests covering
  `.github/workflows/release.yml` pinning/permissions, happy-path and
  fail-closed tag verification (including key revocation on `origin/main`),
  commit-pinned link rewriting and release notes assembly, and idempotent
  release publication behavior.

### Changed

- All eight Edge-owned vocabularies (`gateway-errors`, `gateway-headers`,
  `provisioned-by`, `plugin-catalog`, `backend-egress-policy`,
  `plugin-config-sensitivity`, `reserved-header-names`, `mcp-openapi-bridge`),
  the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.1.0` (`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`); the four
  Edge-owned schemas record the unchanged wire shape in
  `x-contract.edge_availability`. `schemas/diagnostic-ref/v1.schema.json`
  stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
  `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` resets to Edge `main` `2835498fa6b0f270ea3e1110553fed55e2fc3c0c`.
- `gateway-headers.json`: the `X-Gateway-Upstream-Status` `edge_behavior`
  follows Edge `v1.1.0`'s corrected `docs/load_balancing.md`: `degraded` marks
  a degraded initial target selection (the all-unhealthy fallback, or strict
  locality keeping an unhealthy local target while a remote one is healthy),
  stays when a retry is served by another target, can accompany a successful
  response, and can be absent from responses built outside the ordinary HTTP
  response path. Its name, direction, role and `degraded` value are unchanged.
- `gateway-errors.json` and `plugin-catalog.json` notes record the `v1.1.0`
  re-read: the nine tokens, 19 `ErrorClass` values, 25 reserved metric labels,
  82 registered plugins, two removed names, parity metadata and every
  `PluginConfigBase` pointer and conditional are unchanged.
- **Owner configuration compatibility check (`v1.0.1` to `v1.1.0`)**: no
  breaking changes and no compatible schema changes. All 82
  `plugin-config-schemas/` files and all five `resource-schemas/` files are
  regenerated from Edge `v1.1.0` `openapi.yaml`; beyond `$id`, the top-level
  provenance `description` and `x-generated.source`, only `description` text
  changes, in `ai_rate_limiter` and `ai_federation` (`providers[].base_url`)
  and in `resource-schemas/` `ProxyCreate` (`backend_path`), `ConsumerCreate`
  (`ConsumerCredentialsInput`, `keyauth`, `KeyAuthCredential.key`) and
  `PluginConfigCreate` (the same two plugin descriptions).
- `docs/plugin-config-admission.md` records the Edge `v1.1.0` runtime
  refusals: a repeated query credential (`key_auth`, `jwt_auth`, `jwks_auth`,
  `oauth2_introspection`) is refused with `401` for the whole request (`UNAUTHENTICATED` in an HTTP `200` on native
  gRPC and in the trailer frame of an HTTP `200` on gRPC-Web), an
  `oidc_relying_party` callback repeating `state`, `code` or `error` with `400`,
  and an `ai_rate_limiter` request whose own reservation exceeds the ceiling
  with a non-retryable `400` instead of a `429` (Edge #7568), plus the
  single-slash `backend_path` join (Edge #7567).
- `docs/admin-contracts.md` records Edge `v1.1.0`'s corrected consumer
  credential descriptions (per-namespace lookup-key uniqueness, `key_auth` as a
  custom credential type) and the `1.1.0+configsync.r10` build identity.
- `README.md`, `docs/versioning.md`, `docs/adoption.md`,
  `docs/admin-contracts.md`, `docs/deployment-contracts.md`,
  `docs/plugin-config-admission.md` and `docs/ownership.md` reflect
  `contracts-edge-1.1.0` and Edge `v1.1.0`; `docs/adoption.md` records the
  consumer `PIN` snapshot verified on 2026-12-06 (all five on
  `contracts-edge-1.0.1`, 294 rows) and the assertions each consumer updates
  at its re-pin.
- `docs/release-signing.md`, `docs/release-process.md`, and `AGENTS.md`
  document automated GitHub Release publication on signed `contracts-edge-*`
  tag pushes and optional session-scoped `ssh-agent` key loading for
  non-interactive agent-assisted tagging.

## [contracts-edge-1.0.1]

`contracts-edge-1.0.1` aligns with Ferrum Edge `v1.0.1`
(`a2974b9f1594de32fec3722612f899946486a8ab`, tagged `openapi.yaml` SHA-256
`f8f157402d2a01d3085e05e3d0be964ad66c4771616613b1c9804b6eeb8a5adf`), the `1.0`
patch release cut to deliver the first `1.0` Edge binary and container
artifacts after `v1.0.0` (`300d8d064e2ebf2e1d729978f696b0d132884576`) timed out
on `macos-26-arm64` release runners. Full release details:
[release record](docs/releases/contracts-edge-1.0.1.md).

### Added

- Final release record `docs/releases/contracts-edge-1.0.1.md`.

### Changed

- All eight Edge-owned vocabularies (`gateway-errors`, `gateway-headers`,
  `provisioned-by`, `plugin-catalog`, `backend-egress-policy`,
  `plugin-config-sensitivity`, `reserved-header-names`, `mcp-openapi-bridge`),
  the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to Edge `v1.0.1`
  (`a2974b9f1594de32fec3722612f899946486a8ab`) with zero contract schema or
  vocabulary behavior changes relative to `contracts-edge-1.0.0`.
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
  `main_branch_delta` in `plugin-catalog.json`, `gateway-headers.json` and
  `gateway-errors.json` resets to Edge `main`
  `a2974b9f1594de32fec3722612f899946486a8ab`.
- **Owner configuration compatibility check (`v1.0.0` to `v1.0.1`)**: zero
  breaking or compatible schema changes. All 82 `plugin-config-schemas/` files
  and all five `resource-schemas/` files are regenerated by
  `ci/plugin_config_schemas.py` from Edge `v1.0.1` `openapi.yaml` (which bumps
  only `info.version` and five example version strings from `1.0.0` to `1.0.1`)
  and update only `$id`, `description` provenance text and `x-generated.source`
  pin metadata.
- `README.md`, `docs/versioning.md`, `docs/adoption.md`,
  `docs/admin-contracts.md`, `docs/deployment-contracts.md`,
  `docs/plugin-config-admission.md` and `docs/ownership.md` reflect
  `contracts-edge-1.0.1` and Edge `v1.0.1` (including ConfigSync build identity
  `1.0.1+configsync.r10`).

## [contracts-edge-1.0.0]

`contracts-edge-1.0.0` is the first stable contracts release, aligned with
published Ferrum Edge `v1.0.0` (`300d8d064e2ebf2e1d729978f696b0d132884576`,
tagged `openapi.yaml` SHA-256
`489a5b735819f674fa7f807e0f47095e2137a2104983c2d5bb5b9c34cbfcf6db`). Full
release details and source paths:
[release record](docs/releases/contracts-edge-1.0.0.md). From this release
onward the
[stability promise for `contracts-edge-1.*`](docs/versioning.md#stability-promise-for-contracts-edge-1)
applies.

### Added

- `plugin-config-schemas/<plugin>.schema.json`: 82 self-contained JSON Schema
  2020-12 documents, one per built-in Edge plugin, generated by
  `ci/plugin_config_schemas.py` from the pinned Edge `v1.0.0` `openapi.yaml`
  with `$id` per Edge release (`plugin-config-schemas/edge-v1.0.0/<plugin>.schema.json`)
  and `x-generated` recording source provenance, `config_required_when_enabled`
  and `scope_constraint`. `ci/validate.py` checks every file against the
  2020-12 meta-schema and catalog pin offline, and byte for byte against the
  generator (cross-checked against PyYAML 6.0.4 with YAML 1.2 core resolvers)
  with `--fetch-openapi`.
- `resource-schemas/<Component>.schema.json`: standalone JSON Schema 2020-12
  documents for Edge's five Admin API resource request bodies (`ProxyCreate`,
  `UpstreamCreate`, `ConsumerCreate`, `PluginConfigCreate`,
  `GatewayTrustBundleCreate`), generated from the same pinned Edge `v1.0.0`
  `openapi.yaml`. `resource-schemas/README.md` lists the Rust-only admission
  rules omitted by JSON Schema (`wildcard_matches` / `hosts_overlap` /
  `ambiguous_path_host_overlap`, `Proxy::effective_scheme`,
  `canonicalize_policy_path`, and `validate_fields`).
- `vocabularies/plugin-config-sensitivity.json` (shape
  `schemas/vocabulary-plugin-config-sensitivity/v1.schema.json`): Edge's 82
  built-in plugin config sensitivity tables (`PLUGIN_SENSITIVITY_SCHEMAS`, 125
  rules with shared rule sets expanded), 32 visible librdkafka producer
  properties (`KAFKA_SAFE_PRODUCER_PROPERTIES`), redaction placeholders and
  executable `path_examples`, with valid and invalid fixtures.
- `vocabularies/reserved-header-names.json` (shape
  `schemas/vocabulary-reserved-header-names/v1.schema.json`): the 45 header
  names Edge refuses for `correlation_id.header_name`
  (`RESERVED_HEADER_NAMES`), with valid and invalid fixtures.
- `vocabularies/mcp-openapi-bridge.json` (shape
  `schemas/vocabulary-mcp-openapi-bridge/v1.schema.json`): Edge's
  `x-ferrum-mcp` admission rules (closed key sets, bounds, bridged methods, 38
  reserved request header names, 12 prefixes, predicate tables and default
  forwarded client headers), with valid and invalid fixtures.
- `docs/versioning.md` defines the `contracts-edge-1.*` stability promise,
  marks `backend-egress-policy` v1, `vocabulary-backend-egress-policy` v1 and
  `admin-deployment-snapshot` v1 as legacy majors retained through `1.*`, and
  documents Edge release-tag rules.
- `ci/validate.py` requires `main_branch_delta` naming
  `ferrum-edge/ferrum-edge` `main` in `vocabularies/plugin-catalog.json`,
  `vocabularies/gateway-headers.json` and `vocabularies/gateway-errors.json`,
  and compares `gateway-errors` and `gateway-headers` against the newest
  implemented `diagnostic-ref` major.
- Final release record `docs/releases/contracts-edge-1.0.0.md`.
- Agent dispatch skills under `.agents/skills/` and `.claude/skills/`
  (repository tooling only; not contract content).

### Changed

- All eight Edge-owned vocabularies (`gateway-errors`, `gateway-headers`,
  `provisioned-by`, `plugin-catalog`, `backend-egress-policy`,
  `plugin-config-sensitivity`, `reserved-header-names`, `mcp-openapi-bridge`),
  the four current Edge-owned admin/egress schemas
  (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
  `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2)
  and the Contracts-owned `vocabulary-backend-egress-policy` v2 schema repin
  their Edge provenance to published Edge `v1.0.0`
  (`300d8d064e2ebf2e1d729978f696b0d132884576`).
  `schemas/diagnostic-ref/v1.schema.json` stays byte-identical (SHA-256
  `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`).
  `main_branch_delta` is retained in `plugin-catalog.json`,
  `gateway-headers.json` and `gateway-errors.json` and reset to Edge `main`
  `300d8d064e2ebf2e1d729978f696b0d132884576`.
- **Owner configuration compatibility check (`v0.9.21` to `v1.0.0`)**:
  - **Breaking (Edge `v1.0.0` pre-1.0 closure and removals)**:
    - `ProxyCreate`, `UpstreamCreate`, `PluginConfigCreate` (`PluginConfigBase`)
      and `GatewayTrustBundleCreate` add `additionalProperties: false` across
      top-level and nested resource objects (Edge #7520, #7524).
    - `UpstreamCreate` (`PassiveHealthCheck`) removes `gateway_error_codes` and
      `split_external_local_origin_errors` (Edge #7520).
    - `GatewayTrustBundleCreate` narrows `id` from `maxLength: 255` to
      `maxLength: 254` with `pattern: "^$|^[a-zA-Z0-9][a-zA-Z0-9._-]*$"`
      (Edge #7491).
    - `mesh_route_dispatch` (`MeshRouteDispatchConfig`) adds `rules[].fault`
      `allOf` constraints requiring at least one of `delay` or `abort` when
      non-null and requiring `abort` when `secondary_abort` is non-null (Edge
      #7538).
  - **Compatible**: `mesh_authz` (`MeshAuthzConfig`) adds optional read-only
    `node_waypoint_route_destination_workloads` and
    `node_waypoint_route_destination_policies` (Edge #7499);
    `mesh_route_dispatch` adds optional `rules[].fault.secondary_abort` (with
    its own optional `body`; `rules[].fault.abort.body` was already in
    `v0.9.21`; Edge #7538); `ai_semantic_cache` refines
    description text (Edge #7531); `GatewayTrustBundleCreate` adds optional
    accepted-and-ignored `namespace`, `updated_by`, `created_at` and
    `updated_at` (Edge #7524); `ConsumerCreate` and the other 79 plugin config
    schemas change only pin metadata.
- `vocabularies/gateway-headers.json` documents Edge `v1.0.0` forwarded-client
  header consistency (Edge #7547), conditional managed TLS and ACME certificate
  `ETag`/`If-Match` writes (Edge #7542), API-spec representation `ETag`s and
  multi-line `Accept`/`If-None-Match` handling (Edge #7491), role-before-`If-Match`
  refusal on bodyless mutating routes, conditional backup/restore
  `namespace_registry` coverage (Edge #7539), and removes the retired
  `docs/upgrade_guide.md` source entry from `X-Authenticated-Identity`.
- `vocabularies/provisioned-by.json` removes the retired `docs/hardening.md`
  provenance entry (`docs/admin_api.md`, `src/admin/provisioning.rs` and
  `openapi.yaml` remain authoritative).
- `schemas/diagnostic-report/v1.schema.json` and
  `schemas/service-manifest/v1.schema.json` name released Alloy `v0.1.0`
  (`c949978d7e90be33bac6a16e23744bcdd4ee3924`) as owner provenance while
  keeping `81cbb410d34ff5fba1f3d54cfd2e7ebccaed397e` in
  `x-contract.coordinated_release`.
- `docs/admin-contracts.md`, `docs/deployment-contracts.md`,
  `docs/plugin-config-admission.md`, `docs/ownership.md`, `docs/adoption.md`,
  `docs/versioning.md` and `README.md` reflect Edge `v1.0.0` (ConfigSync
  revision 10, SQL `V001` baseline rebuild and MongoDB versioned index plan,
  backup `namespace_registry` and offline `ferrum-edge validate --backup`,
  list search `q`/`ids`/`applies_to_proxy`/`pagination.revision`/`if_revision`,
  conditional managed TLS and ACME writes, UTC timestamp range `-9999..=9999`
  off `chrono`, and Admin API OpenAPI alignments).
- `ci/requirements.txt` pins `pyyaml==6.0.4`.

### Removed

- Historical pre-1.0 release records (`docs/releases/contracts-edge-0.9.*.md`)
  and historical `contracts-edge-0.9.*` changelog sections removed for the
  `contracts-edge-1.0.0` launch; the immutable pre-1.0 Git tags remain in
  repository history.
