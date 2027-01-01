# Edge deployment snapshot and mutation contracts

**Published canonical contracts-edge-0.9.12.** Edge `v0.9.12` ships this profile
at `0d917701b63ef38210c49df830f48cf0457cbc7d` (`contracts-edge-0.9.12`). The canonical tag
points to `31f0a21d707795be293d15837c2f77c3d84219d8`, published on 2026-10-05 at
13:58:38 UTC. Publication does not itself record a consumer pin, supported
publisher profile or advisory closure. Nexus #522 (deployment-v1 consumer
adoption) and Foundry #544 (refuse guarded writes without a usable initial
strong ETag) merged on 2026-10-06; current consumer pins are in
[adoption.md](adoption.md).

## Edge v0.9.13: deployment snapshot v2

Edge `v0.9.13` (`9b83115de7ec23ab51ec4feae6bed65e596db425`, Edge #6017) keeps
the `deployment-v1` profile, routes, token syntax and acknowledgement members,
but changes the snapshot body incompatibly. `admin-deployment-snapshot` v2
describes it; v1 describes Edge `v0.9.12`. Owner sources for v2 are the same
paths at `v0.9.13`, plus `openapi.yaml` `StoredContentDigest` and
`NamespaceSnapshotTooLarge` and `docs/upgrade_guide.md` "Upgrading to 0.9.13".

- `evidence` and `api_specs` carry every stored spec document and
  external-reference snapshot as `StoredContentDigest`
  (`{"sha256": "<lowercase hex>", "len": <bytes>}`) instead of a byte array.
  Raw SQL blobs are `{sha256, len}` instead of `bytes_hex`; MongoDB rows carry
  `bson_sha256` instead of `bson_hex`, and binary values
  `binary_sha256`/`len`/`subtype`. `api_specs` is sorted by id in byte order and
  equals `evidence.resources[5]`. v2 requires `id`, `proxy_id` and
  `spec_content` on each `api_specs` item, as the owner OpenAPI does.
- The required `api_spec_contents` array holds, in `api_specs` order, one
  closed `{id, spec_content_base64, external_ref_snapshot_base64}` object per
  spec: standard padded base64 of the stored gzip document and of the stored
  external-reference snapshot (or null). It is outside `evidence` and not part
  of the token's digest, but each value decodes to the bytes whose digest the
  evidence fences, so one read still recovers the original documents. Verify
  each value against its digest before relying on it. `GET /api-specs/{id}`
  cannot replace it: it returns the decompressed, possibly converted document.
- The token keeps the `deployment-v1-` syntax, but is a keyed MAC in the
  `deployment_snapshot.v2` domain over a bounded SHA-256 of the canonical
  evidence. Every token issued by `v0.9.12` fails closed with `412`. Finish or
  abandon in-flight recoveries before upgrading, then read new authority.
- A namespace whose canonical evidence exceeds 64 MiB (spec bytes count as
  digest and length), or whose base64 spec content exceeds 256 MiB, gets `507`
  on `GET /deployment-snapshot` with `durable: "not_started"` and no token or
  evidence. The conditional mutations return `507` with `not_started` from the
  pre-transaction check and `not_committed` from inside the rolled-back
  mutation transaction; `live` is `unconfirmed` and cleanup is never
  authorized. A `507` is deterministic for unchanged state; do not retry it.

The JSON schema cannot check that base64 content matches its digest, that the
evidence is complete or that a token is authentic; those remain runtime checks.
The v2 fixtures carry the empty SQL and MongoDB snapshots forward and add a
synthetic SQL snapshot with one API spec, whose base64 content does decode to
the bytes its digest names; it omits the spec's proxy and raw stored rows, so
it is not a complete or captured response.
The sections below describe the profile as introduced in `v0.9.12`; where they
mention byte arrays, `bytes_hex` or `bson_hex`, `v0.9.13` uses the digest forms
above.

## Edge v0.9.14: durable outcomes and namespace-wide fence

Edge `v0.9.14` (`9bd4d5f9caa4ebe8f0ea13e76d8a6e2172eaca7d`, Edge #6027, issue #6021) keeps the
`deployment-v1` profile, `admin-deployment-snapshot` v2 and the
acknowledgement members and `durable` values. It narrows what each `durable`
value reports, and it documents two limits of the existing profile. Owner
sources are `src/admin/deployment_mutations.rs` (`store_error`),
`src/config/deployment_mutation.rs` (`DeploymentMutationNotStarted`,
`DeploymentCommitOutcomeUnknown`), `openapi.yaml`
`DeploymentMutationUnavailable` and `docs/deployment_mutations.md` at
`v0.9.14`.

- A `503` store failure before commit is attempted now reports
  `durable: "not_started"` when it precedes the mutation transaction (a read,
  transaction start or MongoDB mTLS admission refusal ahead of it), and
  `durable: "not_committed"` when the transaction opened and rolled back (a lost
  namespace admission lease, or a statement, admission or validation failure
  inside it). Only a failed commit or commit acknowledgement, or a settlement
  task that never reports, still reports `durable: "unknown"`. `v0.9.12` and
  `v0.9.13` reported `unknown` for every such store failure. None of these
  results authorizes cleanup or replay; `live` stays `unconfirmed`.
- A token fences the whole namespace, not only the target's dependency graph.
  Any consumer, credential, trust, registry-metadata or other resource write in
  the namespace makes every outstanding token stale (`412`), and a fresh token
  must not replay the refused recovery. Pause other writers to the namespace
  from capturing the snapshot until the acknowledgement arrives, or resolve the
  recovery manually. Writes to other namespaces, lease maintenance and audit
  records do not invalidate the token.
- Building `api_spec_contents` needs about twice its size in server memory (up
  to roughly 512 MiB at the 256 MiB bound), on top of the stored gzip bytes the
  snapshot already loaded.

`admin-deployment-mutation-acknowledgement` v1 already admits every value, so
the schema changes only its descriptions and provenance and gains a valid
fixture for the `503` `not_committed` body.

## Edge v0.9.15: unchanged profile

Edge `v0.9.15` (`25b37395ff61bfea0f3ffd189d9011c4984fa755`) leaves the
`deployment-v1` profile, `admin-deployment-snapshot` v2 and the
acknowledgement unchanged: `src/admin/deployment_mutations.rs`,
`src/config/deployment_mutation.rs`, `docs/deployment_mutations.md` and the
OpenAPI components are byte-identical to `v0.9.14`. The release's
`db_backend.rs`, `db_loader.rs`, `mongo_store.rs` and `types.rs` changes serve
plugin-graph admission, consumer deltas and MongoDB batch attachments; they do
not change the snapshot evidence or the acknowledgement. Both schemas repin
their provenance to `v0.9.15`.

## Edge v0.9.17: canonical typed inspection ordering

Edge `v0.9.17` (`669c574c1d1e88e84dccb26a8159939e6694644d`) retains
snapshot v2 and acknowledgement v1 wire rules. `DeploymentSnapshot` derives
the typed proxies, plugin configs, upstreams and API specs from canonical
evidence resource slots 0, 3, 2 and 5, with ID ordering and proxy associations
ordered by `plugin_config_id`. Typed inspection now matches the complete
evidence authenticated by the original deployment token. This does not
authorize fresh-token replay, partial evidence reconstruction or automatic
cleanup. Preserve complete secret-bearing original evidence, full gzip spec
bytes and original external references, and require explicit qualifying
acknowledgements before cleanup. Prior major files and fixtures remain intact.

## Edge v0.9.19: unchanged deployment envelopes

Published Edge `v0.9.19` at `510ce7121c3d9754110d330a30a3bd9b7a7b278e` retains
snapshot v2 and acknowledgement v1, canonical typed ordering, complete original
evidence and explicit cleanup authorization. Their current provenance is
re-read at the release tag; earlier majors and fixtures remain intact. The
new plugin-config association precondition `expected_proxy_ids` applies to
ordinary row updates/deletes as described in
[admin-contracts.md](admin-contracts.md); it does not replace original
deployment-token authority or authorize replay or cleanup.

## Edge v0.9.20: unchanged deployment envelopes

Published Edge `v0.9.20` at `e4a606a00352674daaef08636e3e359e6c48ba18` retains
snapshot v2 and acknowledgement v1 unchanged. `src/admin/deployment_mutations.rs`,
`src/config/deployment_mutation.rs`, `db_backend.rs`, `db_loader.rs`,
`mongo_store.rs` and the deployment OpenAPI components are byte-identical to
`v0.9.19`; `src/config/types.rs` changes only doc comments, and
`docs/deployment_mutations.md` only its availability and upgrade-link wording.
Both schemas repin their provenance to the release tag; earlier majors and
fixtures remain intact. Original deployment-token authority, complete original
evidence and explicit cleanup acknowledgements remain required.

## Edge v0.9.21: unchanged deployment envelopes

Published Edge `v0.9.21` at `f9915358c8032214f4034a17c28cdf72d14006c3` retains
snapshot v2 and acknowledgement v1 unchanged. `src/admin/deployment_mutations.rs`,
`docs/deployment_mutations.md` and the deployment OpenAPI components are
byte-identical to `v0.9.20`; `src/config/deployment_mutation.rs` drops only a
`#[allow(dead_code)]` attribute, and `db_backend.rs`, `db_loader.rs`,
`mongo_store.rs` and `types.rs` changes do not alter snapshot evidence or
acknowledgements. Both schemas repin their provenance to the release tag;
earlier majors and fixtures remain intact. Original deployment-token authority,
complete original evidence and explicit cleanup acknowledgements remain
required. `POST /api-specs` and `DELETE /api-specs/{id}` explicitly refuse
`If-Match` with `400` before lookup (Edge #7459); only
`PUT /api-specs/{id}?conditional=true` evaluates a `deployment-v1` token.

## Edge v1.0.0: unchanged deployment envelopes

Edge `v1.0.0` at `300d8d064e2ebf2e1d729978f696b0d132884576` retains
snapshot v2 and acknowledgement v1 wire shapes unchanged. `openapi.yaml`
explicitly types `DeploymentSnapshot` `api_specs[].id` and
`api_specs[].proxy_id` as `string`, matching the runtime Rust struct.
Conditional `PUT /api-specs/{id}?conditional=true` pre-checks raw MongoDB BSON
sizes and checks merged documents so every oversized replacement returns `409`
(`durable: "not_committed"`), and aborts before writing with a generic `500`
error body (no acknowledgement; retain journal) if decompressing the existing
stored spec or parsing its `x-ferrum-proxy.plugins` declaration fails (Edge
#7491). Both schemas repin their provenance to the `v1.0.0` tag; earlier majors
and fixtures remain intact.

## Edge v1.0.1: unchanged deployment envelopes

Edge `v1.0.1` at `a2974b9f1594de32fec3722612f899946486a8ab` keeps every
deployment source, OpenAPI deployment component and runtime rule byte-identical
to `v1.0.0`. Both schemas repin their provenance to the `v1.0.1` tag; earlier
majors and fixtures remain intact.

## Edge v1.1.0: unchanged deployment envelopes

Edge `v1.1.0` at `2835498fa6b0f270ea3e1110553fed55e2fc3c0c` keeps snapshot v2 and acknowledgement
v1 wire shapes unchanged. `src/admin/`, `src/config/deployment_mutation.rs`,
`db_backend.rs`, `db_loader.rs`, `mongo_store.rs`, `docs/deployment_mutations.md`,
`docs/api_specs.md` and every OpenAPI deployment component are byte-identical
to `v1.0.1`. `src/config/types.rs` adds only a process-local
`GatewayConfig` field that is never serialized (`#[serde(skip)]`, Edge
#7571), and the `docs/admin_api.md` changes describe consumer credentials, not
deployment evidence. Both schemas repin their provenance to the `v1.1.0` tag;
earlier majors and fixtures remain intact.

## Edge v1.1.1: unchanged deployment envelopes

Edge `v1.1.1` at `ff9cd8e0fc4a1456505d378d922773e9b3fbdb13` keeps every
deployment source (`src/admin/`, `src/config/`, `docs/deployment_mutations.md`,
`docs/admin_api.md`, `docs/api_specs.md`), OpenAPI deployment component and
runtime rule byte-identical to `v1.1.0`. Both schemas repin their provenance to
the `v1.1.1` tag; earlier majors and fixtures remain intact.

## Edge v1.2.0: standalone MongoDB acknowledgement

Edge `v1.2.0` at `409d89d65fa3df52f014e669d43735337dbd9865` keeps the `DeploymentSnapshot`,
`StoredContentDigest` and `DeploymentMutationAcknowledgement` components, and
`src/config/deployment_mutation.rs` and `docs/deployment_mutations.md` are
byte-identical to `v1.1.1`. Edge
[#7909](https://github.com/ferrum-edge/ferrum-edge/pull/7909) answers the
standalone-MongoDB `501` of `GET /deployment-snapshot` and of a mutation's
pre-transaction snapshot check with `durable: "not_started"` instead of
`not_committed`, because no mutation transaction opened. The body keeps
`live: "unconfirmed"` and `recovery_cleanup_authorized: false`, and the
acknowledgement shape and `durable` enum are unchanged. Both schemas repin their
provenance to the `v1.2.0` tag; earlier majors and fixtures remain intact.

## Edge v1.2.1: unchanged deployment envelopes

Edge `v1.2.1` at `39f4422d16d24aac8e246648900b9c58b72f1d1d` keeps every
deployment source (`src/admin/`, `src/config/`, `docs/deployment_mutations.md`,
`docs/admin_api.md`, `docs/api_specs.md`), OpenAPI deployment component and
runtime rule byte-identical to `v1.2.0`. Both schemas repin their provenance to
the `v1.2.1` tag; earlier majors and fixtures remain intact.

## Edge v1.3.0: unchanged deployment envelopes

Edge `v1.3.0` at `31b54427a73511f4702121b35bbc8f4b194f2718` keeps the
`DeploymentSnapshot`, `StoredContentDigest` and `DeploymentMutationAcknowledgement`
components, `docs/deployment_mutations.md` and the deployment status codes and
bodies of `v1.2.1`. A control plane broadcasts a committed write that it received sooner (Edge
[#8217](https://github.com/ferrum-edge/ferrum-edge/pull/8217); see
[admin-contracts.md](admin-contracts.md#edge-v130-admin-rules)). That is no
acknowledgement of data-plane application. Both schemas repin their provenance to
the `v1.3.0` tag; earlier majors and fixtures remain intact.

## Edge v1.4.0: unchanged deployment envelopes

Edge `v1.4.0` at `51db83be5d135b3d0351914a5555d52622a98865` keeps the
`DeploymentSnapshot`, `StoredContentDigest` and `DeploymentMutationAcknowledgement`
components. `src/admin/deployment_mutations.rs`,
`src/config/deployment_mutation.rs`, `docs/deployment_mutations.md`,
`docs/admin_api.md` and `docs/api_specs.md` are byte-identical to `v1.3.0`. The
other deployment sources change without changing these envelopes: the stores add
bulk reads, and on MySQL a value that is too long for its column now fails the
write instead of being cut
([admin-contracts.md](admin-contracts.md#edge-v140-admin-rules)). Both schemas repin
their provenance to the `v1.4.0` tag; earlier majors and fixtures remain intact.

## Edge v1.5.0: unchanged deployment envelopes

Edge `v1.5.0` at `bb0ac8d7ef7b4730503da236ac2ec4ede0a83366` keeps the
`DeploymentSnapshot`, `StoredContentDigest` and `DeploymentMutationAcknowledgement`
components. `src/admin/deployment_mutations.rs`,
`src/config/deployment_mutation.rs`, `docs/deployment_mutations.md` and
`docs/api_specs.md` are byte-identical to `v1.4.0`. The stores change without
changing these envelopes: a new index on `config_changes` finds the revision of a
list faster, and a restore names a stored resource that it cannot decode
([admin-contracts.md](admin-contracts.md#edge-v150-admin-rules)). Both schemas repin
their provenance to the `v1.5.0` tag; earlier majors and fixtures remain intact.

## Edge v1.6.0: unchanged deployment envelopes

Edge `v1.6.0` at `2c97e5870c91b6bef1e553496b6722a6fdb5f832` keeps the
`DeploymentSnapshot`, `StoredContentDigest` and `DeploymentMutationAcknowledgement`
components. `src/admin/deployment_mutations.rs` is byte-identical to `v1.5.0`.
`src/config/deployment_mutation.rs` changes only the form of one internal argument, and
`docs/deployment_mutations.md` only one wording. `docs/api_specs.md` now states the
size limits of the stored spec metadata and the depth limit of imported schemas. The
stores keep `proxy_group` plugin configs that no proxy lists yet
([admin-contracts.md](admin-contracts.md#edge-v160-admin-rules)). Both schemas repin
their provenance to the `v1.6.0` tag; earlier majors and fixtures remain intact.

## Edge v1.7.0: unchanged deployment envelopes

Edge `v1.7.0` at `4b510626b22ca87b3625f7d3db5a550a617899a8` keeps the
`DeploymentSnapshot`, `StoredContentDigest` and `DeploymentMutationAcknowledgement`
components. `src/admin/deployment_mutations.rs`,
`src/config/deployment_mutation.rs`, the stores, `docs/deployment_mutations.md` and
`docs/api_specs.md` are byte-identical to `v1.6.0`. Both schemas repin
their provenance to the `v1.7.0` tag; earlier majors and fixtures remain intact.

## Edge main after v1.7.0 (unreleased): undecodable stored resources

Edge `main` at `5ad78dc0ee1bf0c3b3a7ca7d7acfc2e5dbf62ef0`
(Edge [#8515](https://github.com/ferrum-edge/ferrum-edge/pull/8515)) is in no Edge release.
There, `GET /deployment-snapshot` and both conditional mutations answer `500` when a stored
resource of the namespace cannot be decoded. Releases up to `v1.7.0` answer `503`. The body
keeps the acknowledgement members: `durable: "not_started"` ahead of the mutation
transaction or `"not_committed"` inside the rolled-back one, `live: "unconfirmed"` and
`recovery_cleanup_authorized: false`. It adds `failure_class: "data_integrity"` and
`deployment_error_details`, an array with one entry that holds `resource_type` and, when it
is known, `resource_id`. Edge documents this body in a component of its own,
`DeploymentDataIntegrityError`. The `DeploymentMutationAcknowledgement` component does not
change, and acknowledgement v1 accepts the body, because it does not close the object.

Since Edge [#8524](https://github.com/ferrum-edge/ferrum-edge/pull/8524), which comes after that
commit, this includes a MongoDB namespace registry record that the driver refuses as invalid
BSON.

This `500` never authorizes cleanup: retain the journal, as after every refusal. The rule for
cleanup does not change, and no single member is enough for it; see
[Explicit acknowledgement and retained recovery state](#explicit-acknowledgement-and-retained-recovery-state).
A retry does not help until the resource is repaired, and the repair can make the original
token stale (`412`).

## Immutable owner sources and schema scope

All paths below belong to `ferrum-edge/ferrum-edge` at the initial `v0.9.12`
deployment-v1 commit `0d917701b63ef38210c49df830f48cf0457cbc7d` (re-read at
`v1.7.0` commit `4b510626b22ca87b3625f7d3db5a550a617899a8` for current schema
provenance):

| Source | Contract facts |
|---|---|
| [`openapi.yaml`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/openapi.yaml) | `/deployment-snapshot`, conditional proxy DELETE/API-spec PUT, `DeploymentSnapshot`, `DeploymentMutationAcknowledgement`, `ConditionalDeployment`, `DeploymentIfMatch`, `DeploymentMutationUnavailable` |
| [`src/admin/deployment_mutations.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/src/admin/deployment_mutations.rs) | `parse_request`, keyed token, complete snapshot response, refusal bodies, durable/live/audit/lease acknowledgement |
| [`src/admin/mod.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/src/admin/mod.rs), [`src/admin/api_specs/handlers.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/src/admin/api_specs/handlers.rs) | Role/namespace/read-only gates, strict route dispatch, ordinary spec body parsing and conditional replacement |
| [`src/config/deployment_mutation.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/src/config/deployment_mutation.rs), [`src/config/db_backend.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/src/config/db_backend.rs) | Complete comparison representation, target ownership/dependency checks, original expected representation |
| [`src/config/db_loader.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/src/config/db_loader.rs), [`src/config/mongo_store.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/src/config/mongo_store.rs) | Coherent raw SQL/BSON evidence and entry/commit transaction fences |
| [`src/config/types.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/src/config/types.rs) | Typed resources and full `ApiSpec` gzip bytes/external-reference evidence |
| [`docs/deployment_mutations.md`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/docs/deployment_mutations.md), [`docs/admin_api.md`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/docs/admin_api.md), [`docs/api_specs.md`](https://github.com/ferrum-edge/ferrum-edge/blob/0d917701b63ef38210c49df830f48cf0457cbc7d/docs/api_specs.md) | Owner recovery/adoption and preservation protocol |

The two new schemas transcribe the owner's machine-readable OpenAPI envelopes.
The protocol below transcribes owner code/docs where OpenAPI cannot express
HTTP headers, transaction behavior or consumer recovery decisions. Candidate
wording in the immutable owner docs predates the actual Edge publication;
the release record supplies the later verified facts.

`admin-deployment-snapshot` requires `profile`, `namespace`, `namespace_etag`,
`evidence`, `proxies`, `upstreams`, `plugin_configs` and `api_specs`. The owner
leaves the envelope, evidence and resource objects open. This schema preserves
that policy: it does not close raw metadata, invent nested required members,
or certify that a schema-valid object contains complete evidence. Its exact
quoted token pattern follows `parse_request`, including rejection of trailing
control bytes. Empty SQL and replica-set MongoDB fixtures transcribe the two
complete empty-state representations, with illustrative non-authorizing tokens.
They are not captured populated secret-bearing snapshots.

`admin-deployment-mutation-acknowledgement` requires exactly the three members
required by OpenAPI: `durable`, `live`, `recovery_cleanup_authorized`. `profile`,
`id` and `error` remain optional because owner refusals can omit profile/target.
Additional members remain open. A source-derived implication asserts that a
true cleanup flag requires `durable=committed` and `live=applied`. A consumer
must additionally require HTTP 200 and the expected profile/target; JSON
validation cannot attest status, audit admission, lease release or application.
The owner emits no `conditional_request` or `cleanup_safe` wire fields; use its
actual discriminator and acknowledgement members rather than inferred aliases.

## Complete original authority

Read `GET /deployment-snapshot` with an admin-role JWT and the intended
`X-Ferrum-Namespace`. No query string or resource filter is accepted. A success
is HTTP 200 with `Cache-Control: no-store` and exactly one strong quoted
`ETag` equal to `namespace_etag`: `"deployment-v1-<32 lowercase hex digits>"`.
Security audit admission precedes disclosure, independently of ordinary audit
enablement. There is no cached fallback. Missing/unavailable/undecodable state
is 503 (undecodable state is [500 on Edge `main`](#edge-main-after-v170-unreleased-undecodable-stored-resources),
unreleased); standalone MongoDB is 501. Existing authentication, namespace and
read-only/topology gates remain authoritative.

The response is secret-complete. Keep the entire original response and token
encrypted, and exclude them from routine logs. Typed inspection arrays come
from the same primary snapshot as `evidence`. Full stored `api_specs` include
`spec_content` as numeric gzip bytes, content encoding/hash/size, ownership and
metadata, plus any stored `external_ref_snapshot` bytes and
`external_ref_digest`. A redacted projection or ordinary spec GET cannot replace
this original dependency authority.

The comparison representation is an object with `profile`, `resources` and
`stored`. `resources` is the owner's ordered tuple: proxies, consumers,
upstreams, plugin configs, trust bundles, specs, namespace record (or null),
and durable change watermark. It binds complete historical credentials and
associations, not just the target proxy. Reverted changes and delete/recreate
invalidate authority; lease maintenance and audit records do not.

SQL `stored` includes every column in `proxies`, `consumers`, `upstreams`,
`plugin_configs`, `proxy_plugins`, `api_specs`, `gateway_trust_bundles`,
`consumer_identity_index`, `consumer_credential_index` and `namespaces`.
Each column retains `column_type`, runtime `value_type` and lossless `value`;
typed nulls, float bits and blob bytes are preserved. MongoDB covers the
resource/spec/trust/identity/namespace collections with both `document` and
`bson_hex`, including embedded association metadata. Its credential
representations and uniqueness hashes live on consumer documents, rather
than a separate credential-index collection.

Unknown metadata in supported associations and arbitrary credential/config
maps is retained and fenced. An unrepresentable top-level MongoDB resource
shape refuses authority rather than dropping fields. Unknown collections are
not represented as deployable resources or mutated by this profile. The
schema's open objects do not override those owner representability checks.
This is a response/evidence contract; it grants no acceptance of a consumer's
`FullSnapshotSecretsDTO` as a mutation/restore request, no plaintext replacement
route, and no extra baseline-membership requirement.

Tokens use a distinct keyed `deployment-v1-` profile under the admin JWT secret;
replicas must share that secret and rotation invalidates authority. The
[conditional backup contract](admin-contracts.md) retains its own namespace
and row-tag semantics. Neither its namespace token nor any row token
authorizes deployment mutation, and this response does not authorize restore.

## Strict partial writes

Compare the complete original target specification, proxy, generated plugin
bodies, associations and stored external-reference evidence against the intended
deployment before sending its original token on exactly one `If-Match` field:

```text
DELETE /proxies/{id}?conditional=true&cleanup_orphaned_upstream=false
PUT /api-specs/{id}?conditional=true
```

Removal requires operator role; replacement requires admin role. Both require
namespace authorization and the existing writable/topology gates. PUT takes
the ordinary OpenAPI JSON/YAML body and preserves proxy identity. Exactly one
`conditional=true` is required; DELETE additionally requires exactly one
`cleanup_orphaned_upstream=false`. At most one `apply=sync` is supported.
Unknown/duplicate/invalid parameters, `apply=async`, missing/duplicate/list/
weak/wildcard/wrong-profile headers and a deployment token without its mode
return 400. Other mutation routes refuse deployment mode. No refusal falls
back to ordinary DELETE, ordinary PUT, or restore-minus-target.

Stale original authority returns 412 without mutation. This includes target
hosts, plugins, document-only spec fields and unrelated namespace changes.
Original evidence is compared inside the selected transaction under live
entry/commit admission fences on SQLite, PostgreSQL, MySQL and replica-set
MongoDB. Driver retries retain the original expected representation. Missing
or inconsistent ownership/dependencies and proven external references to
spec-owned upstreams refuse with 409 before selected writes. Unsupported
atomic topology is 501; unavailable/uncertain state or acknowledgements are
503. Ordinary validation/authentication errors can retain their legacy bodies.

Removal affects only the selected cascade. Hand-owned last-referenced upstreams
and shared association owners survive; no namespace orphan sweeper runs.
Replacement preserves unrelated resources, hand-added plugin rows/associations,
supported unknown metadata, historical credentials, trust revisions and
unchanged surviving timestamps. Matching resource bundles update spec metadata
and record a covering proxy change for this profile's acknowledgement. Neither
operation prepares a whole-namespace restore or performs late compensation.

## Explicit acknowledgement and retained recovery state

| Result | HTTP | `durable` | `live` | `recovery_cleanup_authorized` |
|---|---|---|---|---|
| Confirmed commit, covering local application, final audit admission and lease release | 200 | `committed` | `applied` | `true` |
| Confirmed CP/unserved/no serving coordinator commit | 200 | `committed` | `not_applicable` | `false` |
| Confirmed commit but live/audit/cursor/lease acknowledgement unavailable | 503 | `committed` | `unconfirmed` | `false` |
| Commit or commit acknowledgement failed, or the settlement task was lost | 503 if available | `unknown` | `unconfirmed` | `false` |
| Store, lease or admission failure before the mutation transaction (v0.9.14; earlier releases reported `unknown`) | 503 | `not_started` | `unconfirmed` | `false` |
| Lease loss or statement/admission/validation failure inside the rolled-back mutation transaction (v0.9.14; earlier releases reported `unknown`) | 503 | `not_committed` | `unconfirmed` | `false` |
| Stale evidence or dependency/ownership refusal | 412/409 | `not_committed` | `unconfirmed` | `false` |
| MongoDB `api_specs` replacement over ~15 MiB BSON limit (`v0.9.21` returned `409` after `bson::to_vec` succeeded and `503` `not_committed` if binary fields exceeded BSON's 16 MiB serialization ceiling; from Edge `v1.0.0` raw blobs are pre-checked, BSON size failures are classified, and the merged document is checked after preserving retained unknown fields so all oversized replacements return `409`) | 409 | `not_committed` | `unconfirmed` | `false` |
| Namespace over the snapshot bound inside the mutation transaction (v0.9.13) | 507 | `not_committed` | `unconfirmed` | `false` |
| Namespace over the snapshot bound before the transaction (v0.9.13) | 507 | `not_started` | `unconfirmed` | `false` |
| A stored resource cannot be decoded (Edge `main`, unreleased, see [Undecodable stored resources](#edge-main-after-v170-unreleased-undecodable-stored-resources); up to `v1.7.0` a store failure, `503`) | 500 | `not_started` before the mutation transaction, `not_committed` inside it | `unconfirmed` | `false` |
| Initial mode/evidence/admission failure | 400/503 | `not_started` | `unconfirmed` | `false` |
| Existing stored spec decompression or `x-ferrum-proxy.plugins` parse failure on `PUT /api-specs/{id}?conditional=true` (from Edge `v1.0.0`; `v0.9.21` logged and proceeded with empty associations) | 500 | *(generic error body; no acknowledgement — retain journal)* | *(absent)* | *(absent)* |

Only a complete HTTP 200 acknowledgement with expected `profile=deployment-v1`
and target `id`, `durable=committed`, `live=applied` and explicit
`recovery_cleanup_authorized=true` permits automatic journal removal or
dependent cleanup. A covering local result carries `X-Ferrum-Config-Cursor`;
it does not attest every remote DP. CP consumers must independently qualify
downstream application while retaining recovery state.

Retain the encrypted original journal after every refusal, false or missing
flag, missing/unknown status, wrong profile/target, committed-but-not-live result,
audit/lease failure, cancellation or lost transport. Cancellation can leave an
owned transaction settling on the server. No 503 or fresh snapshot authorizes
automatic replay. Reconciliation may inspect current state; never refresh a
token solely to make the original destructive action pass.

Edge #6011 was closed without merging on 2026-10-06 and is not part of this
profile.
The existing token vocabulary and ordinary error contracts remain those in the
released owner source. Public-only publisher profile decisions, Nexus Part B,
consumer adoption and packaged/four-store qualification remain separate work.
