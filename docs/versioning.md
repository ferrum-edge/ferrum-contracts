# Versioning

Two things are versioned here: each contract (by its schema major version)
and the repository as a whole (by release tags pinned to Edge releases).

## Schema versions

A schema lives at `schemas/<name>/v<N>.schema.json`. Its `$id` is
`https://github.com/ferrum-edge/ferrum-contracts/schemas/<name>/v<N>.schema.json`
and its `x-contract` block repeats `name` and `version`. CI rejects a schema
whose file name, `$id` and `x-contract` disagree.

The `$id` URLs are identifiers, not locations: nothing is served at them, and
a request to one returns 404. Resolve a schema by its path in a pinned tag
(for example
`https://raw.githubusercontent.com/ferrum-edge/ferrum-contracts/contracts-edge-0.9.8/schemas/diagnostic-ref/v1.schema.json`),
or load the files into your validator's schema registry by `$id`.

`N` is a major version. Within a major version only these changes are
allowed:

- a new optional property;
- a new value in an enumeration that the schema already declares open (for
  example Alloy's `anyOf` enumerations, which accept unknown strings);
- a clearer `description`, or a tighter pattern or bound that every existing
  producer already meets and every fixture still passes; from
  `contracts-edge-1.0.0` on, a tightening must also refuse only values that
  the owner already refused at or before the owner release (or recorded owner
  revision) the major was first published against, and has refused ever
  since. A rejection the owner introduces later is an incompatible change
  and needs a new major (see
  [Stability promise](#stability-promise-for-contracts-edge-1));
- a new value in a closed enumeration that mirrors an Edge-owned
  vocabulary, under the rule in [Closed enumerations](#closed-enumerations).

Anything else is breaking and needs `v<N+1>.schema.json` next to the old
file: removing or renaming a property or a value, making an optional
property required, adding a value to any other closed enumeration, or
changing the meaning of a value. The old major stays in the repository: no
schema major has been removed from any `contracts-edge-0.9.*` tag, and within
the `contracts-edge-1.*` line no major is removed at all (see
[Stability promise](#stability-promise-for-contracts-edge-1)). Retention does
not depend on [adoption.md](adoption.md): that file lists the Ferrum products
that pin this repository, but anyone may pin a tag, so a major is kept for
readers this repository does not know about.

## Closed enumerations

Some schemas copy a closed Edge vocabulary. `diagnostic-ref` v1 lists the
nine `X-Gateway-Error` tokens in `gateway_error`, exactly as Edge's own
`openapi.yaml` does, and CI fails if that list and
`vocabularies/gateway-errors.json` differ.

On Edge's side a new token is additive: Edge v0.9.8 added `request_timeout`
without changing anything else. Contracts follow the same rule:

- **A token or class Edge adds is not a new major.** It is added to the
  vocabulary and to every schema enumeration that copies it (the newest
  implemented major, once a schema has several), in the release
  tag for the Edge version that ships it, and listed under "Added" in
  `CHANGELOG.md`. The tag is what binds a consumer to an Edge release, so a
  consumer pinned to `contracts-edge-0.9.8` keeps validating exactly what
  Edge v0.9.8 emits.
- **Schemas stay closed; readers stay open.** The closed enumeration is the
  producer contract for that Edge release. A consumer that may meet a newer
  Edge than its pin must treat an unknown value as "unknown" (not as an
  error and never as any known value) when it interprets a payload, and
  should validate against the schema only in its own conformance tests.
  Alloy's schemas use the same strategy explicitly, with `anyOf` open
  enumerations.
- **Removing, renaming or re-meaning a value is breaking** and needs a new
  major of every schema that copies it.

Payloads that carry their own version keep it: `schema_version:
ferrum.diagnostic_ref.v1`, `schema: ferrum.diagnostic_report` with
`schema_version: 1.x`, `schema: ferrum.service_manifest` with
`schema_version: 1.x`, and the backend egress response's integer
`schema_version` (1 in `backend-egress-policy` v1, 2 in v2). The contract
major matches the payload major.

A schema with one major keeps its fixtures in `fixtures/<name>/valid/` and
`fixtures/<name>/invalid/`. Once a schema has a second major, every major keeps
its own fixtures in `fixtures/<name>/v<N>/valid/` and
`fixtures/<name>/v<N>/invalid/`, and `ci/validate.py` checks each directory
against its own major. `contracts-edge-0.9.13` introduced this layout for
`backend-egress-policy`, `vocabulary-backend-egress-policy` and
`admin-deployment-snapshot`.

### Majors added in contracts-edge-0.9.13

Edge `v0.9.13` changed two Edge-owned responses incompatibly, so each gets a
new major and keeps its v1 file for consumers of earlier Edge releases:

- `backend-egress-policy` v2: Edge emits `schema_version: 2` only, and
  `public_only_guaranteed` changes meaning (it now also requires
  `enforcement_scope=local-data-plane`). Removing a value and changing a
  value's meaning are breaking. The vocabulary shape follows as
  `vocabulary-backend-egress-policy` v2, and `vocabularies/backend-egress-policy.json`
  has `version: 2`.
- `admin-deployment-snapshot` v2: `api_spec_contents` becomes a required
  member and `api_specs[].spec_content` changes from a byte array to a
  `StoredContentDigest`. Both are breaking.

`admin-conditional-snapshot` and `admin-deployment-mutation-acknowledgement`
stay at v1: their wire shape did not change. Their tokens and bodies follow the
owner's runtime rules for the release a consumer talks to (for example, Edge
`v0.9.13` rejects tokens issued by `v0.9.12` with `412`).

### Additions in contracts-edge-0.9.14

Edge `v0.9.14` adds the CP-only `data_plane_attestation` object to the backend
egress response without changing `schema_version: 2`, and narrows which
failures report deployment `durable: unknown` without changing the enum. Both
fit within the current majors: `backend-egress-policy` v2 and
`vocabulary-backend-egress-policy` v2 gain optional properties, and
`admin-deployment-mutation-acknowledgement` v1 gains descriptions. The closed
v2 response schema in `contracts-edge-0.9.13` rejects a v0.9.14 CP response
that carries the object; that is the tag binding a consumer to the Edge release
it names. The new `ErrorClass` assignments for HTTP/2 resets and buffered read
errors reuse existing values, so `gateway-errors.json` only notes them.

Later releases' changes within the existing majors are recorded in their
[release records](releases) (from `contracts-edge-1.0.0` onward) and at each
pre-1.0 immutable Git tag / GitHub release. Plugin configuration changes reached through the
catalog's pinned `openapi.yaml` are owner config rules bound to one Edge
release by that file's SHA-256 pin, not new schema majors; see
[plugin-config-admission.md](plugin-config-admission.md).

## Vocabulary versions

A vocabulary file's `version` is the version of its shape
(`schemas/vocabulary-<name>/v<version>.schema.json`), not of its values.
The values change with Edge releases; `edge_release` names the Edge tag they
were read from. A vocabulary may also list entries that exist only on Edge
`main`; those are marked (`availability: unreleased`, or the
`main_branch_delta` block) and are never presented as released.

Backend egress response version 2, current from Edge v0.9.13, and
`ferrum-private-reserved-v1` identify the owner's exact classifier and label
meanings. Version 2 narrowed `public_only_guaranteed` to local data-plane
enforcement; version 1 is retained for Edge v0.9.11 and v0.9.12. A change of
meaning requires versioned coordination. Producer labels remain strict; unknown labels grant
no known meaning or permission. Public-only publication additionally fails
closed on missing/unknown policy data, an unexpected namespace, a non-serving
scope or a false guarantee, as [the owner contract](admin-contracts.md) requires.
This safety decision does not turn an unknown label into a known class.

Edge `v1.2.0` adds the single host `168.63.129.16` to `private-reserved` and
keeps both the label `ferrum-private-reserved-v1` and `schema_version: 2`. This
repository records it as an exception within v2 instead of a new major: Edge
emits no new label or version that a new major could describe, `public` only
becomes narrower, and `public_only_guaranteed` keeps its rule. See
[admin-contracts.md](admin-contracts.md#edge-v120-admin-rules).

Edge `v1.3.0` applies `protocol_error` and `connection_pool_error` to more cases
and keeps their spelling, token, `request_reached_wire` value and log kind. No
versioned schema copies `ErrorClass` values: `diagnostic-ref` v1 carries the class
as an open string. The generated owner schemas that list the values
(`proxy_alerts` and `PluginConfigCreate`) are outside the stability promise and
keep the same list. So `gateway-errors.json` only updates the two `meaning` texts
within `vocabulary-gateway-errors` v1, as it did for the HTTP/2 reset assignments
of Edge `v0.9.14`.

Edge `v1.4.0` moves some failures between existing classes: `connection_reset` to
`protocol_error`, and `protocol_error` to `connection_pool_error`. The second also
changes the token of such a request from `backend_error` to `connection_failure`,
because the class now says that the peer did not process it. The classes keep
their spelling, token, `request_reached_wire` value and log kind, so the same
reasoning applies and only `meaning` texts change.

Conditional metadata v1 checks quoted strong token syntax and all four maps.
It cannot distinguish cryptographic row/namespace bindings or authorize restore;
the owner's HTTP precondition and transaction semantics remain authoritative.

Deployment snapshot and mutation acknowledgement v1 do not change the meaning
of `admin-conditional-snapshot` v1. Their original strong `deployment-v1-` token
cannot substitute for backup namespace or row authority. Open raw
evidence/resource objects follow owner OpenAPI; producer labels are strict and
unknown acknowledgement states grant no cleanup/replay authority.
See [deployment-contracts.md](deployment-contracts.md) for runtime requirements.

## Formats

`format` is asserted, not only annotated: CI validates with jsonschema's
format checker, and `ci/validate.py` collects every `format` the schemas use
and fails if any JSON Schema 2020-12 standard format has no registered
checker (`date-time` needs the hash-pinned `rfc3339-validator`; `regex` is
built in). Formats outside that standard, such as Anvil's generated
`uint32`, remain annotations. Consumers that validate should enable format
assertion too.

## Release tags

Releases are git tags pinned to Edge releases:

| Tag | Meaning |
|---|---|
| `contracts-edge-X.Y.Z` | Contracts as of Ferrum Edge `vX.Y.Z`. Every vocabulary has `edge_release: vX.Y.Z`. |
| `contracts-edge-X.Y.Z-rN` | A later revision for the same Edge release (a fixture fix, a newly adopted non-Edge schema). `N` starts at 2. |

Tags are immutable. A tag is never moved, deleted or re-created; a mistake is
fixed with the next `-rN` tag. The repository's active "Immutable release
tags" ruleset enforces this: it blocks update and deletion of tags matching
`v*` and `contracts-*`. Consumers pin a tag, or the commit SHA a tag points
to, never a branch.

A `contracts-edge-X.Y.Z` tag describes Edge `vX.Y.Z`, but it may also carry
items that Edge has only on `main`, provided they are marked unreleased. A
consumer must not assume that an unreleased item exists on the Edge release
its tag names.

An Edge release that changes no contract source maps to the latest
`contracts-edge-*` tag and does not need a new tag. For example, Edge v0.9.10
contains no contract-source changes after v0.9.9, so it maps to
`contracts-edge-0.9.9`.

An Edge tag that was never published (`v0.9.16`, `v0.9.18`) gets no
Contracts tag; the next published Edge release carries its changes forward
once. Edge `v0.9.4` is the first published release: tags `v0.9.0` to `v0.9.3`
and `v0.9.6` were never published either. A vocabulary entry's
`availability` names a published release, and `ci/validate.py` refuses one of
these tags or a release later than the vocabulary's `edge_release`. It also
refuses these tags in every other Edge release field: a vocabulary's
`edge_release`, an `available_since`, and the `ref` of an Edge source in a
vocabulary or a schema's `x-contract`.

| Edge release | Contracts tag | Reason |
|---|---|---|
| `v0.9.8` | `contracts-edge-0.9.8` | Initial Edge-aligned contracts release |
| `v0.9.9` | `contracts-edge-0.9.9` | Refreshed Edge-owned contract sources |
| `v0.9.10` | `contracts-edge-0.9.9` | No contract-source changes after v0.9.9 |
| `v0.9.11` | `contracts-edge-0.9.11` | Edge admin contracts and accepted unchanged shared v1 freeze at `390edbd5b2485af0988e02f7827fde778d76ae0a` |
| `v0.9.12` | `contracts-edge-0.9.12` | Refreshed Edge-owned sources and deployment-v1 contracts from released owner `0d917701b63ef38210c49df830f48cf0457cbc7d`, tagged at `31f0a21d707795be293d15837c2f77c3d84219d8` |
| `v0.9.13` | `contracts-edge-0.9.13` | Backend egress policy v2 and deployment snapshot v2 from released owner `9b83115de7ec23ab51ec4feae6bed65e596db425`, tagged on the merge commit of its release PR |
| `v0.9.14` | `contracts-edge-0.9.14` | Optional CP `data_plane_attestation` within backend egress policy v2, narrowed deployment `durable` outcomes and error-classification notes from released owner `9bd4d5f9caa4ebe8f0ea13e76d8a6e2172eaca7d`, tagged on the merge commit of its release PR |
| `v0.9.15` | `contracts-edge-0.9.15` | `X-Authenticated-Identity`, `Connection` nomination and `_`/`-` assertion rules, the `route_protocol_admission` phase and plugin config schema changes within the current majors, from released owner `25b37395ff61bfea0f3ffd189d9011c4984fa755`, tagged on the merge commit of its release PR |
| `v0.9.17` | `contracts-edge-0.9.17` | Protected hop-count assertion and mirrored loop token within existing majors, plus current source and deployment ordering from released owner `669c574c1d1e88e84dccb26a8159939e6694644d` |
| `v0.9.19` | `contracts-edge-0.9.19` | Mesh identity assertions, plugin metadata and OpenAPI repin, plus raw diagnostic rejection-phase fixtures within existing majors, from released owner `510ce7121c3d9754110d330a30a3bd9b7a7b278e`, tagged on the merge commit of its release PR |
| `v0.9.20` | `contracts-edge-0.9.20` | Closed nested plugin and mesh Telemetry configs through the OpenAPI repin, and the released gRPC pre-routing refusal framing, within existing majors, from released owner `e4a606a00352674daaef08636e3e359e6c48ba18`, tagged on the merge commit of its release PR |
| `v0.9.21` | `contracts-edge-0.9.21` | Refreshed plugin catalog metadata (log sinks `keep_last_known_good`, `on_ws_disconnect`, transformer body phases, `zstd`), OpenAPI repin (`jwks_source`, `weighted_splits`, `external_identity` triggers, `access_control` authority, removed obsolete keys), `circuit_breaker` alias removal, gRPC-Web `200` diagnostic-ref fixtures, WebSocket handshake and admin `If-Match`/`ETag` rules within existing majors, plus the v1 `service-manifest` and `gitforgeops-resource` tightenings and Alloy derived-ID qualification cases, from released owner `f9915358c8032214f4034a17c28cdf72d14006c3`, tagged on the merge commit of its release PR |
| `v1.0.0` | [`contracts-edge-1.0.0`](releases/contracts-edge-1.0.0.md) | First stable contracts release: all eight vocabularies, generated `plugin-config-schemas/` (82) and `resource-schemas/` (5), new `plugin-config-sensitivity`, `reserved-header-names` and `mcp-openapi-bridge` vocabularies, retained `main_branch_delta` anchors, Alloy `v0.1.0` owner provenance, and refreshed Edge `v1.0.0` OpenAPI and header/admin rules within existing majors from owner `300d8d064e2ebf2e1d729978f696b0d132884576` (Edge `v1.0.0` did not publish a GitHub Release or versioned container manifests due to `macos-26-arm64` runner timeouts; superseded by `v1.0.1`), tagged on the merge commit of its release PR |
| `v1.0.1` | [`contracts-edge-1.0.1`](releases/contracts-edge-1.0.1.md) | Repin all eight Edge vocabularies, five Edge-provenanced schemas, 82 `plugin-config-schemas/` and five `resource-schemas/` to Edge `v1.0.1` (`a2974b9f1594de32fec3722612f899946486a8ab`, the `1.0` patch release cut to deliver the first `1.0` Edge binaries and containers after `v1.0.0` timed out on `macos-26-arm64` runners) with zero contract schema or vocabulary behavior changes (`openapi.yaml` bumps only `info.version` and five example version strings `1.0.0` -> `1.0.1`), tagged on the merge commit of its release PR |
| `v1.1.0` | [`contracts-edge-1.1.0`](releases/contracts-edge-1.1.0.md) | Repin all eight Edge vocabularies, five Edge-provenanced schemas, 82 `plugin-config-schemas/` and five `resource-schemas/` to Edge `v1.1.0` (`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`) with no schema major, vocabulary value or wire-shape change; generated schemas change only `description` text, `X-Gateway-Upstream-Status` behavior text follows Edge's corrected load-balancing docs, and the repeated query credential and `ai_rate_limiter` oversized-reservation runtime refusals are recorded in [plugin-config-admission.md](plugin-config-admission.md#edge-v110-admission-and-config-changes), tagged on the merge commit of its release PR |
| `v1.1.1` | [`contracts-edge-1.1.1`](releases/contracts-edge-1.1.1.md) | Repin all eight Edge vocabularies, five Edge-provenanced schemas, 82 `plugin-config-schemas/` and five `resource-schemas/` to Edge `v1.1.1` (`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`) with zero Edge schema, vocabulary value or description-text changes (`openapi.yaml` bumps only `info.version` and five example version strings `1.1.0` -> `1.1.1`), sync `main_branch_delta` anchors to Edge `main` `ab8e260f3028450d6dbb025235ab663b8df7e603`, refresh Anvil (`anvil-v1.1.0`) and GitForgeOps (`v1.1.0`) owner provenance, and add GitForgeOps `MeshConfig.spec.virtual_service_http_routes` within v1, tagged on the merge commit of its release PR |
| `v1.2.0` | [`contracts-edge-1.2.0`](releases/contracts-edge-1.2.0.md) | Two error classes, three `proxy_alerts` sensitivity rules, one `a2a_gateway` phase and `config` required for ten more plugins, within the current majors, with all generated schemas from Edge `v1.2.0` (`409d89d65fa3df52f014e669d43735337dbd9865`); two breaking changes in Edge's configuration schemas are listed in the record; tagged on the merge commit of its release PR |
| `v1.2.1` | [`contracts-edge-1.2.1`](releases/contracts-edge-1.2.1.md) | Repin all eight Edge vocabularies, five Edge-provenanced schemas, 82 `plugin-config-schemas/` and five `resource-schemas/` to Edge `v1.2.1` (`39f4422d16d24aac8e246648900b9c58b72f1d1d`) with zero contract schema, vocabulary value or description-text changes (`openapi.yaml` bumps only `info.version` and five example version strings `1.2.0` -> `1.2.1`), tagged on the merge commit of its release PR |
| `v1.3.0` | [`contracts-edge-1.3.0`](releases/contracts-edge-1.3.0.md) | Optional `jwks_auth` `cache_verified_tokens` and `ai_semantic_cache` `redis_local_copy_max_bytes` in the generated schemas, and more cases for the existing classes `protocol_error` and `connection_pool_error`, within the current majors, from Edge `v1.3.0` (`31b54427a73511f4702121b35bbc8f4b194f2718`); the messages that Edge newly refuses are listed in the record; tagged on the merge commit of its release PR |
| `v1.4.0` | [`contracts-edge-1.4.0`](releases/contracts-edge-1.4.0.md) | Other cases for the existing classes `protocol_error`, `connection_pool_error` and `connection_closed`, and two changed descriptions in the generated schemas, within the current majors, from Edge `v1.4.0` (`51db83be5d135b3d0351914a5555d52622a98865`); what Edge newly refuses is listed in the record; tagged on the merge commit of its release PR |
| `v1.5.0` | [`contracts-edge-1.5.0`](releases/contracts-edge-1.5.0.md) | Repin all eight Edge vocabularies, five Edge-provenanced schemas, 82 `plugin-config-schemas/` and five `resource-schemas/` to Edge `v1.5.0` (`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`) with no contract schema, vocabulary value or description-text change; the new `restore_error_details` field of an Edge restore answer is listed in the record; tagged on the merge commit of its release PR |
| `v1.6.0` | [`contracts-edge-1.6.0`](releases/contracts-edge-1.6.0.md) | Three more catalog phases, narrower `mesh_authz` patterns, longer subset names, a conditional `backend_scheme` and one more `a2a_gateway` method name in the generated schemas, within the current majors, from Edge `v1.6.0` (`2c97e5870c91b6bef1e553496b6722a6fdb5f832`); the breaking change in Edge's configuration schemas, one changed default and what Edge newly refuses are listed in the record; tagged on the merge commit of its release PR |
| `v1.7.0` | [`contracts-edge-1.7.0`](releases/contracts-edge-1.7.0.md) | One more path for `ai_semantic_firewall` `extraction.response_json_paths`, also in its default, and one changed description in the generated schemas, within the current majors, from Edge `v1.7.0` (`4b510626b22ca87b3625f7d3db5a550a617899a8`); the text that the AI plugins now read is listed in the record; tagged on the merge commit of its release PR |

The Alloy-owned `[agents]` section of `service-manifest` first appeared in
`contracts-edge-0.9.9-r2`, which is otherwise identical to
`contracts-edge-0.9.9`, and remains in every later tag. Current consumer pins
are in [adoption.md](adoption.md).

A non-Edge contract change, such as the Alloy-owned `[agents]` addition to
`service-manifest` in #8, is released as a revision of the latest applicable
Edge tag. Under the revision rule above, #8 is released as
`contracts-edge-0.9.9-r2`; it retains the Edge v0.9.9 mapping (and so also
v0.9.10) and does not claim that the change shipped in Edge.

## Edge release candidates

Contracts never tags an Edge prerelease or release candidate. Tag names stay
`contracts-edge-X.Y.Z`, with an optional `-rN` revision, and every
`edge_release` names a published `vX.Y.Z` Edge tag. The vocabulary schemas
and `ci/validate.py` accept only that form, and so does every consumer's
`PIN` parser ([consumer-pins.md](consumer-pins.md#format)). There is no
`-rc.N`, `-beta` or other suffixed contracts tag or `edge_release` value.

An Edge release candidate is a prepared commit on Edge `main` that is validated
before Edge tags it. While it is validated:

- Consumers stay on the newest published pair: the newest published Edge tag
  and its `contracts-edge-*` tag (for example Edge `v1.7.0` and
  `contracts-edge-1.7.0`). The candidate gets no contracts tag, and no
  contracts file presents it as released.
- This repository's `main` records the candidate in the `main_branch_delta`
  of `vocabularies/plugin-catalog.json`, `vocabularies/gateway-headers.json`
  and `vocabularies/gateway-errors.json`: `commit` names the candidate commit
  and `summary` lists every contract-visible change between the published
  release that `edge_release` names and the candidate. Entries that only the
  candidate has keep their unreleased markers (`availability: unreleased`,
  `x-contract.edge_availability`). The consumers' scheduled Edge `main`
  checks read that `commit` as their anchor
  ([consumer-pins.md](consumer-pins.md#checking-against-edge-main)).
- If a later `main` commit replaces the candidate, the delta is synced again
  to that commit.

Each `contracts-edge-X.Y.Z` release is cut when Edge `vX.Y.Z` is published,
from that published tag, by the
[release process](release-process.md#after-an-edge-release). The release PR
reads the Edge tag, not the candidate record; if Edge publishes `vX.Y.Z` at a
different commit, the published commit wins. Historically, Edge's first
`v1.0.0` (`300d8d064e2ebf2e1d729978f696b0d132884576`) release workflow attempt
timed out on `macos-26-arm64` at 16:37:48 UTC on 2026-12-03;
`contracts-edge-1.0.0` was tagged at 21:06:27 UTC and published at 21:10:38 UTC
before later Edge `v1.0.0` retries also timed out without publishing a GitHub
Release or versioned container manifests (per-platform eBPF jobs pushed images
by digest). `contracts-edge-1.0.0` stays immutable as historical record, and
`contracts-edge-1.0.1` repins to Edge `v1.0.1`
(`a2974b9f1594de32fec3722612f899946486a8ab`).

## Stability promise for contracts-edge-1.*

From `contracts-edge-1.0.0` until a `contracts-edge-2.0.0`, every
`contracts-edge-1.*` tag, `-rN` revisions included, keeps these promises:

1. **Majors stay.** Every schema major present at `contracts-edge-1.0.0`
   (`schemas/<name>/v<N>.schema.json`, with the same `$id`), and every major a
   later `1.*` tag adds, is present in every later `1.*` tag. No schema major
   is removed before a `contracts-edge-2.0.0`.
2. **A major keeps accepting what it accepted.** Within a major only the
   changes listed in [Schema versions](#schema-versions) are made. A document
   that a major accepts in one `1.*` tag is accepted by the same major in
   every later `1.*` tag. The only exception is a document that the owner
   already refused at or before the owner release (or recorded owner
   revision) the major was first published against, and has refused in
   every release since: a tightening may catch such a document earlier. A
   rejection that a later owner release introduces never justifies
   tightening an existing major; it is an incompatible change and ships
   under rule 3. A valid fixture of a major stays valid.
3. **Breaking changes ship side by side.** An incompatible change is a new
   `v<N+1>.schema.json` next to the existing major, which keeps working for
   readers that have not moved. Payload version fields follow the contract
   major.
4. **Vocabularies.** A vocabulary's shape follows rules 1 to 3 through its
   `vocabulary-<name>` schema major. Its values describe the Edge release
   that `edge_release` names: a value Edge adds follows the
   [closed-enumeration rule](#closed-enumerations), and readers stay open (an
   unknown value is "unknown", never an error and never a known value).
   Removing, renaming or re-meaning a value that a schema copies needs a new
   major of that schema. Once a schema has several majors, only its newest
   `implemented` major copies the current vocabulary (and receives values
   Edge adds); an older major keeps the values it was published with, and CI
   checks it against its own fixtures only. A value that no schema copies
   changes only when the Edge release it describes changes it.
5. **Referenced owner configuration is separate.** The plugin catalog points
   into Edge's `openapi.yaml` (`config_schema_document`, each plugin's
   `config_schema` pointer and the transcribed `PluginConfigBase`
   conditionals) and pins that file by SHA-256. The vocabulary's JSON shape
   is covered by rules 1 to 4; the configuration schemas it points to are
   Edge's own API and are governed by Edge's support policy for its 1.x
   line, not by this promise; the same holds for the Admin API resource
   request schemas published from it in `resource-schemas/`. A `1.*` release
   re-pins `openapi.yaml` only after the compatibility check, which covers
   both, in
   [release-process.md](release-process.md#after-an-edge-release), and
   records any incompatible owner configuration change it finds in its
   release record instead of passing it off as compatible. The standalone
   documents in `plugin-config-schemas/` are generated from that pinned file
   (`ci/plugin_config_schemas.py`), as are the Admin API resource request
   schemas in `resource-schemas/`, and both follow the same rule: they change
   exactly when the pinned `openapi.yaml` changes, and they are not schema
   majors of this repository.
6. **Tags are signed and immutable.** Every `1.*` tag is an SSH-signed
   annotated tag ([release-signing.md](release-signing.md)) that is never
   moved, deleted or re-created; a correction is a new `-rN` tag.

Outside the promise:

- `main_branch_delta`. It is informational: it describes unreleased Edge
  `main` and changes in any commit. Consumers read its `commit` as a drift
  anchor; its `summary` is for review and is not parsed.
- Anything marked `availability: unreleased` or described by an
  `x-contract.edge_availability` statement about Edge `main`.
- A schema whose `x-contract.status` is `proposed`, until it is
  `implemented`.
- `x-contract` annotations other than `name` and `version` (provenance,
  notes, shared status). They record where content came from and may be
  corrected.
- This repository's `main` branch between tags, and its tooling (`ci/`,
  `.agents/`, `.claude/`). Consumers pin tags.

CI checks rules 1 and 2 against the newest `contracts-edge-1.*` tag that is
not the commit being checked (`ci/validate.py --compat-tag latest`, in
`validate.yml` and `release.yml`). Every `implemented` major at that tag must
still be in the tree with the same `$id`; every valid fixture and vocabulary
published at the tag must still pass the tree's schema of the same major; and
a major whose constraints differ from the tag (anything but `title`,
`description` and `$comment` annotations and the root `x-contract`) needs an
entry under that tag in `ci/compat-acknowledgements.json`: the sha256 the
check prints and a reason the change keeps rule 2. The entry is the reviewed
decision; it never makes a narrowing that breaks rule 2 acceptable. The tag is
read from the Git worktree whose top directory is `--root` (by default this
repository); any other directory fails, because there would be nothing to compare.

A `contracts-edge-2.0.0` exists only for an Edge `v2.0.0`. It may remove
majors; its release record and `CHANGELOG.md` section list every removed
major, and the promise above then applies to the `contracts-edge-2.*` line.

### Legacy majors

Three majors present at `contracts-edge-1.0.0` describe only Edge releases
before v0.9.13:

| Major | Describes | Current major |
|---|---|---|
| `backend-egress-policy` v1 | Responses with `schema_version: 1`, emitted by Edge v0.9.11 and v0.9.12 | v2, from Edge v0.9.13 |
| `vocabulary-backend-egress-policy` v1 | The egress vocabulary shape for Edge v0.9.11 and v0.9.12 | v2, from Edge v0.9.13 |
| `admin-deployment-snapshot` v1 | Deployment snapshots emitted by Edge v0.9.12 | v2, from Edge v0.9.13 |

They are legacy. They stay present under rule 1 and keep accepting what they
accept under rule 2, so a reader of a recorded v0.9.11 or v0.9.12 payload can
still validate it, but no Edge release from v0.9.13 on emits them. New
consumers must not adopt them, and they receive no new properties or values,
only description corrections. A `contracts-edge-2.0.0` may remove them.

See [release-process.md](release-process.md) for the release steps.
