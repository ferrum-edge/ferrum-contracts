# Edge admin snapshot and egress contracts

This reference covers Edge's authoritative consumer verification, conditional
backup snapshots and restore preconditions, namespace-scoped admin
authorization and process backend egress discovery. The schemas check JSON
shape and owner-derived invariants only; canonical metadata alone does not
patch a product advisory or qualify a consumer integration. Plugin
configuration admission changes reached through the plugin catalog's pinned
`openapi.yaml` are in [plugin-config-admission.md](plugin-config-admission.md).

| Contracts release | Edge source | Change to this surface |
|---|---|---|
| `0.9.11` | `v0.9.11`, `c764084b3b51c3f7ffde268c039688d35e49c553` | Consumer verification, conditional backup metadata and namespace restore, process egress discovery (`backend-egress-policy` v1) |
| `0.9.12` | `v0.9.12`, `0d917701b63ef38210c49df830f48cf0457cbc7d` | Separate [deployment-v1 profile](deployment-contracts.md); backup/egress wire semantics unchanged. Deployment authority does not replace namespace/row tags or authorize whole restore |
| `0.9.13` | `v0.9.13`, `9b83115de7ec23ab51ec4feae6bed65e596db425` | Namespace token becomes a keyed MAC over a bounded snapshot digest (backup metadata stays v1); egress response moves to `schema_version: 2` (`backend-egress-policy` v2) |
| `0.9.14` | `v0.9.14`, `9bd4d5f9caa4ebe8f0ea13e76d8a6e2172eaca7d` | Optional CP `data_plane_attestation` within `schema_version: 2`; backup `ETag` documented as a namespace state token |
| `0.9.15` | `v0.9.15`, `25b37395ff61bfea0f3ffd189d9011c4984fa755` | Backup/egress sources byte-identical to `v0.9.14`; MongoDB batch/restore and TLS-reference [write rules](#admin-authorization-and-write-rules) |
| `0.9.17` | `v0.9.17`, `669c574c1d1e88e84dccb26a8159939e6694644d` | Wire shapes unchanged; [bounded-token authorization](#admin-authorization-and-write-rules) |
| `0.9.19` | `v0.9.19`, `510ce7121c3d9754110d330a30a3bd9b7a7b278e` | Wire shapes unchanged; [material-reference default-deny](#admin-authorization-and-write-rules) and the plugin-config [`expected_proxy_ids`](#authoritative-verification-and-replacement) precondition |
| `0.9.20` | `v0.9.20`, `e4a606a00352674daaef08636e3e359e6c48ba18` | Wire shapes and admin rules unchanged: `src/admin/` and the backup, egress and deployment OpenAPI components are byte-identical to `v0.9.19`; [closed nested plugin configs](plugin-config-admission.md#closed-nested-plugin-configs) |
| `0.9.21` | `v0.9.21`, `f9915358c8032214f4034a17c28cdf72d14006c3` | Wire shapes unchanged; `jwks_source` TLS material, `/admin/tls/jwks` admission, cross-namespace managed TLS delete guards, conditional consumer credential `If-Match`, explicit `If-Match` refusal on `POST`/`DELETE /api-specs`, viewer-key `ETag` withholding, `/config/export` fingerprint key, `charges:collect` scope and ConfigSync revision 6 |
| [`1.0.0`](releases/contracts-edge-1.0.0.md) | `v1.0.0`, `300d8d064e2ebf2e1d729978f696b0d132884576` | Wire shapes unchanged; closed nested proxy/upstream/trust/mesh and admin request objects, `PassiveHealthCheck` field removals, conditional managed TLS/ACME `ETag`/`If-Match`, list search/bulk-IDs/effective plugin policy/revisions, backup `namespace_registry`, restore-time API-spec extension admission and offline `validate --backup`, SQL `V001` baseline rebuild, MongoDB index plan, UTC timestamp range `-9999..=9999` off `chrono`, Admin API OpenAPI alignments and ConfigSync revision 10 |
| [`1.0.1`](releases/contracts-edge-1.0.1.md) | `v1.0.1`, `a2974b9f1594de32fec3722612f899946486a8ab` | Wire shapes and admin rules unchanged from `v1.0.0`; repinned to Edge `v1.0.1` (`openapi.yaml` bumps `info.version` and five example version strings `1.0.0` -> `1.0.1`; ConfigSync build identity bumps to `1.0.1+configsync.r10`) |
| [`1.1.0`](releases/contracts-edge-1.1.0.md) | `v1.1.0`, `2835498fa6b0f270ea3e1110553fed55e2fc3c0c` | Wire shapes and admin rules unchanged from `v1.0.1` (`src/admin/` is byte-identical); [consumer credential descriptions](#edge-v110-consumer-credential-descriptions) corrected in `openapi.yaml` and `docs/admin_api.md`; ConfigSync build identity bumps to `1.1.0+configsync.r10` |
| [`1.1.1`](releases/contracts-edge-1.1.1.md) | `v1.1.1`, `ff9cd8e0fc4a1456505d378d922773e9b3fbdb13` | Wire shapes and admin rules unchanged from `v1.1.0` (`src/admin/` and `docs/admin_api.md` are byte-identical); `openapi.yaml` bumps only `info.version` and five example version strings `1.1.0` -> `1.1.1`; ConfigSync build identity bumps to `1.1.1+configsync.r10` |
| [`1.2.0`](releases/contracts-edge-1.2.0.md) | `v1.2.0`, `409d89d65fa3df52f014e669d43735337dbd9865` | Wire shapes of the versioned schemas unchanged; new [admin rules](#edge-v120-admin-rules): `failure_class`, cached backup during a database outage, `confirm_non_atomic`, backend path refusal, `redis_key_prefix` bound, data-plane freshness; one more `private-reserved` host; ConfigSync build identity `1.2.0+configsync.r12` |
| [`1.2.1`](releases/contracts-edge-1.2.1.md) | `v1.2.1`, `39f4422d16d24aac8e246648900b9c58b72f1d1d` | Wire shapes and admin rules unchanged from `v1.2.0` (`src/admin/` and `docs/admin_api.md` are byte-identical); `openapi.yaml` bumps only `info.version` and five example version strings `1.2.0` -> `1.2.1`; ConfigSync build identity bumps to `1.2.1+configsync.r12` |
| [`1.3.0`](releases/contracts-edge-1.3.0.md) | `v1.3.0`, `31b54427a73511f4702121b35bbc8f4b194f2718` | Wire shapes of the versioned schemas unchanged; new [admin rules](#edge-v130-admin-rules): a control plane broadcasts the admin writes it received soon after the commit, `POST /batch` can answer `409` next to a stored invalid `udp_rate_limiting` attachment, undecodable rows block fewer writes; ConfigSync build identity `1.3.0+configsync.r12` |
| [`1.4.0`](releases/contracts-edge-1.4.0.md) | `v1.4.0`, `51db83be5d135b3d0351914a5555d52622a98865` | Wire shapes of the versioned schemas unchanged; new [admin rules](#edge-v140-admin-rules): a restore refuses a proxy-scoped plugin on a proxy that does not support it, MySQL refuses values that are too long for their column, and a control plane broadcasts soon after more restores that answer an error; ConfigSync build identity `1.4.0+configsync.r12` |
| [`1.5.0`](releases/contracts-edge-1.5.0.md) | `v1.5.0`, `bb0ac8d7ef7b4730503da236ac2ec4ede0a83366` | Wire shapes of the versioned schemas unchanged; new [admin rules](#edge-v150-admin-rules): the `500` answer of an unconditional restore names a stored resource that cannot be decoded in `restore_error_details`, and a stored gateway trust bundle that cannot be decoded answers it with `500` instead of `503` on SQL stores; first database migration of the `1.x` line; ConfigSync build identity `1.5.0+configsync.r12` |
| [`1.6.0`](releases/contracts-edge-1.6.0.md) | `v1.6.0`, `2c97e5870c91b6bef1e553496b6722a6fdb5f832` | Wire shapes of the versioned schemas unchanged; new [admin rules](#edge-v160-admin-rules): a write that waits too long for a namespace answers `503` with `Retry-After: 1` and no `failure_class`, proxy writes keep `proxy_group` plugin configs that no proxy lists yet, and FIPS mode refuses more plugin instances before it stores them; ConfigSync build identity `1.6.0+configsync.r12` |
| [`1.7.0`](releases/contracts-edge-1.7.0.md) | `v1.7.0`, `4b510626b22ca87b3625f7d3db5a550a617899a8` | Wire shapes of the versioned schemas and [admin rules](#edge-v170-admin-rules) unchanged; ConfigSync build identity `1.7.0+configsync.r12` |

## Admin authorization and write rules

These are owner runtime rules and OpenAPI descriptions, not envelope fields or
vocabulary values.

From Edge `v0.9.15`, on MongoDB, `POST /batch` and `POST /restore` (conditional
or not) attach a `scope: proxy` plugin config to its proxy in the same write,
as SQL already did (Edge #6065, #6074; rows written earlier are not
rewritten), and the owner documents that both paths reject a `proxy_id` that
does not exist in the namespace with `400` before anything is written. Where
the admin `ns` claim is enforced, a namespace-scoped `operator` that
introduces a `backend_tls_*` reference outside inline PEM, `system://` or a
`k8s://` Secret in the addressed namespace gets `400` (Edge #6094, issue
#6092); these are proxy and upstream field descriptions in the pinned OpenAPI.

From Edge `v0.9.17`, a present JWT `ns` claim always bounds the caller; the
namespace-scoped flag controls whether a claim is required, not whether a
present claim is enforced. Fleet-global routes and metrics return 403 for
bounded tokens, including allowlisted callers. Tenant observability routes
retain their tier restrictions. A cached read with no authoritative fallback
proof of absence returns 503 rather than a false 404.

From Edge `v0.9.19` (Edge PR
[#6316](https://github.com/ferrum-edge/ferrum-edge/pull/6316), issue #6092,
owner commit
[`d5417cd723120995666a7a14c6a4bc9022ba86a9`](https://github.com/ferrum-edge/ferrum-edge/commit/d5417cd723120995666a7a14c6a4bc9022ba86a9)),
gateway material references are default-deny for an `operator` token that
carries an `ns` claim, even when `FERRUM_ADMIN_REQUIRE_NAMESPACE_CLAIM=false`.

- **TLS material** admits only inline PEM, `system://` or a `k8s://` Secret
  in the addressed namespace. This covers proxy and upstream
  `backend_tls_client_cert_path`, `backend_tls_client_key_path` and
  `backend_tls_server_ca_cert_path`, `mesh_route_dispatch`
  `rules[].destination.backend_tls.{client_cert_path,client_key_path,server_ca_cert_path}`,
  `udp_logging` `dtls_cert_path`, `dtls_key_path` and `dtls_ca_cert_path`, and
  `soap_ws_security` `x509_signature.trusted_certs[]` and
  `saml.trusted_signing_certs[]`.
- **Gateway filesystem paths and native library settings** are refused with
  `400` whatever the value. This covers `kafka_logging`
  `ssl_certificate_location`, `ssl_key_location` and `ssl_ca_location`, and
  every `kafka_logging` `producer_config` key outside the owner's reviewed
  tuning-only list. It also covers `api_chargeback_sink`
  `clickhouse.tls.ca_file`, `clickhouse.tls.client_cert_file`,
  `clickhouse.tls.client_key_file` and `spool.dir`, the
  `ai_response_guard` and `ai_transcript_audit` `grpc.descriptor_path`,
  `body_validator` `protobuf_descriptor_path`, and `geo_restriction`
  `db_path`.
- **Non-built-in (custom) plugins**: such a token cannot introduce a custom
  plugin configuration or change an existing one's `plugin_name` or
  `config`. Other updates to an existing custom plugin (for example
  `enabled`) remain subject to ordinary validation.

A value already stored at the same field path (same array index) stays
admitted, and `admin` tokens are unaffected. The owner keeps the complete
classified set in
[`src/admin/crud/scoped_references.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/d5417cd723120995666a7a14c6a4bc9022ba86a9/src/admin/crud/scoped_references.rs);
the refusal is `tls_reference_refusal` in
[`src/admin/crud.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/d5417cd723120995666a7a14c6a4bc9022ba86a9/src/admin/crud.rs).
These rules are unchanged in Edge `v0.9.20`.

From Edge `v0.9.21` (`f9915358c8032214f4034a17c28cdf72d14006c3`), Edge PR
[#7373](https://github.com/ferrum-edge/ferrum-edge/pull/7373) (issue #7277,
owner commit
[`374297514e3b9e7ec6dc7782fe16c7e8eabddd6f`](https://github.com/ferrum-edge/ferrum-edge/commit/374297514e3b9e7ec6dc7782fe16c7e8eabddd6f))
registers `jwks_auth` and `oidc_relying_party` `providers[].jwks_source` as
TLS material. The field admits only a `managed://` reference to an
admin-managed JWKS record (`managed://jwks/<id>#jwks`), which a
namespace-bounded operator token cannot introduce. The same PR narrows
`POST`/`PUT /admin/tls/jwks`: `jwks_json` is admitted only with at least one
usable signing key, at most 1 MiB and 256 keys, and no duplicate usable
`kid`. The record checks apply to enabled configurations only. An enabled
plugin write, `POST /batch` or `POST /restore` row whose `jwks_source`
names a missing, wrong-kind or keyless record gets `400`. An enabled API-spec
`x-ferrum-plugins` entry gets `422` (Edge PR
[#7378](https://github.com/ferrum-edge/ferrum-edge/pull/7378)). A disabled
configuration is stored without the check, so it may be staged before its
JWKS record exists. `DELETE /admin/tls/jwks/{id}` returns `409` while an
enabled `jwks_auth` or `oidc_relying_party` configuration, or another
inventory reference, names the record; a disabled configuration does not
block the deletion. See [plugin-config-admission.md](plugin-config-admission.md#edge-v0921-admission-and-config-changes)
for the config schema changes.

From Edge `v0.9.21`, these admin rules also apply:

- **Managed TLS deletion across namespaces** (Edge PR
  [#7412](https://github.com/ferrum-edge/ferrum-edge/pull/7412), issue #7394,
  owner commit
  [`5f181df099adb0ba37f6d8cce1c6bb94e38c76b3`](https://github.com/ferrum-edge/ferrum-edge/commit/5f181df099adb0ba37f6d8cce1c6bb94e38c76b3)).
  `DELETE` of a managed certificate, CA bundle, CRL, OCSP response or JWKS
  record, or of an ACME certificate, returns `409` with the referencing
  resources in `used_by` while any configuration names the record. On a node
  with a configuration store (database and CP modes) the check covers every
  namespace in that store, not only the namespaces the node serves, and
  `used_by[].namespace` names the namespace of a reference found there.
  Disabled plugin configurations hold no reference. An unreadable store, a
  lapsed admission fence or a changed store topology is `503`. The delete
  holds every listed namespace's config admission lease until the record is
  removed, so configuration writes wait meanwhile; a first write into a
  namespace that has no rows can still race it.
- **Conditional credential writes and `/api-specs` `If-Match` refusal** (Edge
  PRs [#7412](https://github.com/ferrum-edge/ferrum-edge/pull/7412) and
  [#7459](https://github.com/ferrum-edge/ferrum-edge/pull/7459), issues #7393
  and #7439). `PUT`, `POST` and `DELETE /consumers/{consumer_id}/credentials/{cred_type}`
  and `DELETE /consumers/{consumer_id}/credentials/{cred_type}/{index}` take an
  optional `If-Match` with the Consumer's own `ETag` from
  `GET /consumers/{id}`. Any change to the Consumer since that read returns
  `412` and writes nothing; omitting the header keeps the write
  unconditional. `POST /api-specs` and `DELETE /api-specs/{id}` explicitly
  refuse `If-Match` with `400` before any lookup, including with the `ETag`
  from `GET /api-specs/{id}` (only `PUT /api-specs/{id}?conditional=true`
  accepts a `deployment-v1` token). The `If-Match` entry in
  `vocabularies/gateway-headers.json` records both rules.
- **Primary-secret detail** (Edge PR
  [#7413](https://github.com/ferrum-edge/ferrum-edge/pull/7413),
  GHSA-crqx-mp2f-v8c8 and GHSA-jjvr-vvwv-8qmh, owner commit
  [`45403deabb555a38306ff72dd766e180e785a18f`](https://github.com/ferrum-edge/ferrum-edge/commit/45403deabb555a38306ff72dd766e180e785a18f)).
  A token verified by `FERRUM_ADMIN_JWT_VIEWER_SECRET` receives no row
  `ETag`, and only a fleet-wide token verified by `FERRUM_ADMIN_JWT_SECRET`
  sees a non-null CP/DP trust `active_generation` on `/health` and `/status`.
  `GET /config/export` fingerprints
  are keyed by the new `FERRUM_ADMIN_CONFIG_EXPORT_FINGERPRINT_SECRET` (at
  least 32 characters, different from the admin, viewer and CP/DP JWT
  secrets), never by `FERRUM_ADMIN_JWT_SECRET`; without it the key is random
  per process, so fingerprints are not comparable across restarts or
  replicas. Only a token whose `scope` claim grants `charges:collect` is a
  billing collector on `GET /charges`: only its delivered responses count
  toward the two hand-offs that let an idle row be evicted. Every other
  read, including any viewer-key token, has no side effect.
- **Restore `api_specs` section and rollback guard** (Edge #7218). `POST /restore`
  retires `api_specs.section_version: "1"` and empty `resource_hash` values;
  an `incomplete` restore rollback retains the namespace admission guard until
  manual recovery.

From Edge `v1.0.0` (`300d8d064e2ebf2e1d729978f696b0d132884576`), these admin rules
also apply (the versioned schemas in this repository —
`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
`admin-deployment-mutation-acknowledgement` v1 and `backend-egress-policy` v2 —
keep unchanged wire shapes):

- **MongoDB `api_specs` BSON limits and restore validation** (Edge PR #7491).
  Edge `v0.9.21` checked `api_specs` documents against MongoDB's ~15 MiB BSON
  limit only after `bson::to_vec` succeeded: documents over ~15 MiB that
  serialized within BSON's 16 MiB ceiling returned `413` on unconditional
  `POST`/`PUT /api-specs`, `409` on conditional
  `PUT /api-specs/{id}?conditional=true`, and `503` on conditional
  `POST /restore?confirm=true` (where the check ran after local generation pins
  and leases), whereas documents whose binary fields exceeded BSON's 16 MiB
  serialization ceiling failed serialization first (`500` on unconditional
  `POST`/`PUT`, `503` `durable: "not_committed"` on conditional `PUT`, and
  `503` on conditional `POST /restore`). Edge `v1.0.0` adds a raw-blob size
  pre-check and classifies BSON serialization size failures so all oversized
  cases reach `413` or `409`; moves the conditional
  `POST /restore?confirm=true` (with `If-Match`) preflight check ahead of local
  generation pins and mTLS admission leases and maps the typed size error to
  `413`; and adds an in-transaction check on conditional
  `PUT /api-specs/{id}?conditional=true` after merging retained unknown BSON
  fields, returning `409` (`durable: "not_committed"`, `live: "unconfirmed"`,
  `recovery_cleanup_authorized: false`) if the merged document exceeds the limit
  even when the incoming spec passed preflight (see
  [deployment-contracts.md](deployment-contracts.md#explicit-acknowledgement-and-retained-recovery-state)).
  Both ordinary and conditional `PUT /api-specs/{id}` abort before writing with
  `500` — returning a generic `500` error body without a `deployment-v1`
  acknowledgement on the conditional path — if decompressing the existing stored
  spec or parsing its `x-ferrum-proxy.plugins` declaration fails, where
  `v0.9.21` logged the error and continued with an empty association set.
  `ApiSpecBackupItem.resource_hash` is required in `openapi.yaml`, conflicting
  repeated query flags (such as `?confirm=true&confirm=false`) fail closed, and
  corrupt/undecodable stored `api_specs` rows detected while capturing the
  unconditional restore's pre-clear rollback snapshot return `500` with
  `failure_class: "data_integrity"` before any deletion (whereas a corrupt
  stored `api_specs` row or persisted external-reference snapshot on the
  conditional backup/restore snapshot load returns `503` before any deletion).
  For unconditional restore failures, Edge `v1.0.0` reserves `503`
  `rollback: "not_needed_after_intervening_write"` strictly for definitive
  atomic clear aborts (nothing deleted, no manual recovery required); emits
  `503` `rollback: "unknown_clear_outcome"` both when another writer acquired
  the lease and when admission cannot be reacquired after an ambiguous clear
  (guard retained, manual recovery required); and also emits `503`
  `rollback: "skipped_after_intervening_write"` (in addition to the existing
  interrupted-import-rollback case) when a potentially partial non-atomic clear
  loses the lease to an intervening writer (guard retained, manual recovery
  required).
- **Backup `namespace_registry`, restore-time spec extension admission and
  offline `ferrum-edge validate --backup`** (Edge PR
  [#7539](https://github.com/ferrum-edge/ferrum-edge/pull/7539)). A full,
  unfiltered database-backed `GET /backup` carries the namespace's registry row
  in `namespace_registry` (`section_version: "1"`, `name` and, when one is set,
  `description`) when a registry row exists; conditional backups read it from the same snapshot
  covered by the namespace `ETag`. On `POST /restore`, `namespace_registry` is
  validated before any deletion and applied only when its `name` matches the
  target `X-Ferrum-Namespace` (inside the replacement transaction for
  conditional restores; after the chunked import for non-conditional restores;
  standalone MongoDB returns `501` if applying it would change the row). Every
  stored document in `api_specs.items` also runs through the same strict
  extension admission `POST`/`PUT /api-specs` uses (`x-ferrum-proxy`,
  `x-ferrum-upstream`, `x-ferrum-plugins`, `x-ferrum-validate`, `x-ferrum-mcp`)
  before anything is deleted, so stale or unknown keys inside stored specs are
  refused with `400` at restore time instead of only on later re-submission.
  `ferrum-edge validate --backup <file>` runs the same database-independent
  payload admission offline. See Edge's
  [backup and restore guide](https://github.com/ferrum-edge/ferrum-edge/blob/300d8d064e2ebf2e1d729978f696b0d132884576/docs/admin_backup_restore.md)
  for the authoritative restore-time extension admission, `namespace_registry`
  and offline preflight rules.
- **Conditional managed TLS and ACME certificate writes** (Edge PR
  [#7542](https://github.com/ferrum-edge/ferrum-edge/pull/7542)).
  `GET /admin/tls/{certificates|ca-bundles|crls|ocsp-responses|jwks}/{id}` and
  `GET /admin/tls/acme/certificates/{id}` return a strong keyed MAC `ETag`
  (withheld from `FERRUM_ADMIN_JWT_VIEWER_SECRET` tokens) backed by a monotonic
  store revision so every write advances the tag. `PUT`, `DELETE` and
  collection `POST` with `allow_overwrite: true` evaluate `If-Match` atomically
  under the cross-process managed TLS file-store lock (`412` on stale tag or
  when an overwrite `POST` targets a free id; `*` combined with anything else is
  `400` on all row and TLS writes; status precedence `400` malformed `If-Match`,
  `404` missing id, kind mismatch, `409` existing id without `allow_overwrite`,
  on `DELETE` `409` referenced / `503` lapsed fence, then `412`).
- **Config-collection list search, bulk IDs, effective plugin policy and
  revisions** (Edge PR
  [#7546](https://github.com/ferrum-edge/ferrum-edge/pull/7546)).
  `GET /proxies`, `GET /consumers`, `GET /upstreams` and `GET /plugins/config`
  add `pagination.revision` (opaque string advancing on collection mutations)
  and accept additive query parameters `q` (ASCII-case-insensitive literal
  substring search with a `viewer` `@`-guard), `ids` (up to 100 comma-separated
  IDs), `if_revision` (`409` with current `revision` on mismatch) and, on
  `/plugins/config`, `applies_to_proxy=<proxy-id>` (effective enabled plugin
  policy within the proxy's namespace).
- **API-spec admission refusals** (Edge PR #7491). `POST /api-specs` and
  `PUT /api-specs/{id}` reject non-object (positional) `x-ferrum-plugins`
  entries and the reserved `$serde_json::private::RawValue` key at any nesting
  depth in declared `x-ferrum-plugins` `config` subtrees or generated/merged
  `x-ferrum-validate` / `x-ferrum-mcp` plugin configs with
  `400 MalformedExtension`. External-`$ref` admission also applies the
  500,000-node ceiling to external JSON documents (`400 InvalidJson`), enforces
  a 120-container document nesting depth ceiling
  (`400 InvalidJson`/`InvalidYaml`), enforces aggregate normalized (128 MiB)
  and compressed (64 MiB) snapshot caps (`422 SchemaTooLarge`), and extends the
  disallowed-media-type allowlist with duplicate `Content-Type` header
  rejection and full media-type syntax validation (including parameters),
  returning `422 SchemaReference` for disallowed, malformed or repeated
  `Content-Type` headers.
- **API-spec conditional `GET` caching, content negotiation and read
  backpressure** (Edge PR #7491). `GET /api-specs/{id}` and
  `GET /api-specs/by-proxy/{proxy_id}` read every `Accept` and `If-None-Match`
  header field line (`v0.9.21` read only the first) and give `application/*`
  precedence over `*/*` in `Accept` negotiation (so
  `Accept: application/*;q=0, */*;q=1` returns `406`). Verbatim representation
  `ETag` values (`"<content_hash>-json"` / `"<content_hash>-yaml"`) are
  unchanged, whereas format-converted responses use
  `"<content_hash>-<target>-from-<stored>-v1"`. Exact `If-None-Match` matches
  are evaluated before the recorded-size check and short-circuit to `304` from
  metadata without consuming codec slots or per-connection buffered response
  budget; otherwise a stored spec exceeding the decompression cap returns `500`
  before the connection budget is checked, while verbatim `If-None-Match: *`
  within the cap short-circuits to `304`. Cross-format `If-None-Match: *`
  defers `304` until bounded conversion validation succeeds, and when the
  per-connection buffered response budget is the blocking condition, ordinary
  reads and cross-format `If-None-Match: *` return `503` with `Retry-After: 1`.
- **`If-Match` refusal precedence, TLS rotation reporting and Admin OpenAPI
  alignment** (Edge PR #7491). Role checks run before unsupported `If-Match` or
  deployment-mode refusals on bodyless mutating routes too (such as
  `POST /backend-capabilities/refresh` and `POST /mesh/config-revision/reset`),
  returning `403` before `400`. When `POST /admin/tls/rotate/all` queues
  independent material-set watcher reloads and gateway SVID reload then fails,
  the error response includes those already-queued surfaces in
  `accepted_surfaces`. The `/live`, `/health` and `/status` probes answer only
  `GET` and `HEAD`; `openapi.yaml` adds `HEAD` for all three, documents
  `Cache-Control: no-store` on `GET /consumers/{id}/verification`, and
  explicitly types `DeploymentSnapshot` `api_specs[].id` and
  `api_specs[].proxy_id` as `string`.
- **Database outage mapping and port-scoped `listen_path` conflicts** (Edge PRs
  [#7484](https://github.com/ferrum-edge/ferrum-edge/pull/7484) and
  [#7485](https://github.com/ferrum-edge/ferrum-edge/pull/7485)). Transient
  database errors on `/api-specs` return `503`
  (`{"error":"Database temporarily unavailable"}`) instead of `500`, and
  `listen_path` uniqueness is scoped by `listen_port` (affecting `409`
  route-conflict checks on proxies, API specs and batch writes).
- **Query flags, serialization failures, ACME errors and trust-bundle IDs**
  (Edge PR [#7491](https://github.com/ferrum-edge/ferrum-edge/pull/7491)).
  `confirm` and `confirm_api_spec_deletion` are read with form-urlencoded
  decoding and fail closed when any repeated occurrence is not `true`.
  `GET /metrics`, `GET /metrics/runtime` and backup serialization return `500`
  on a serialization failure instead of `200` with an empty object. ACME order
  creation and renewal map upstream transport and ACME client errors, unusable
  finalization material and a terminally invalid order to `502`; request
  validation failures and egress-policy refusals still return `400`. Gateway
  trust-bundle IDs enforce the shared resource-ID rule (at most 254 bytes,
  ASCII alphanumeric first, then alphanumerics, `.`, `_` or `-`) on both create
  and `POST /restore`.
- **Closed nested objects and JSON-object request bodies** (Edge PRs
  [#7520](https://github.com/ferrum-edge/ferrum-edge/pull/7520) and
  [#7524](https://github.com/ferrum-edge/ferrum-edge/pull/7524)). Edge `v1.0.0`
  refuses unknown keys in every nested proxy and upstream object
  (`health_checks` and its `active`/`passive` blocks, `targets[]`,
  `service_discovery` and its provider objects, `subsets[]` and their
  `traffic_policy`, `port_overrides`, `locality_lb_setting`,
  `hash_on_cookie_config`, backend TLS and TCP keepalive settings,
  `circuit_breaker`, `retry` and its `backoff` variants, and `plugins[]`
  associations), in every native mesh resource object, and in the managed TLS,
  ACME, namespace, `/admin/tls/validate` and `/mesh/egress-scope/test` request
  bodies, which must also be JSON objects (a positional array is refused).
  `health_checks.passive` drops `gateway_error_codes` and
  `split_external_local_origin_errors` (#7520). `labels`, plugin `config` and
  consumer `credentials` stay open. `openapi.yaml` marks the closed objects
  `additionalProperties: false`. The `admin-deployment-snapshot` v2 schema here
  keeps its resource objects open (`additionalProperties: true`) and
  `admin-conditional-snapshot` v1 carries only ETags, so neither changes; the
  owner's admission rules decide.
- **ConfigSync protocol revision 10** (Edge PRs #7520, #7524, #7499, #7500).
  The build identity becomes `1.0.0+configsync.r10` in Edge `v1.0.0`,
  `1.0.1+configsync.r10` in Edge `v1.0.1`, `1.1.0+configsync.r10` in Edge
  `v1.1.0` and `1.1.1+configsync.r10` in Edge `v1.1.1` (revision 10 is
  unchanged across the `1.0`/`1.1` releases; Edge `v1.2.0`,
  `v1.2.1`, `v1.3.0`, `v1.4.0`, `v1.5.0`, `v1.6.0` and `v1.7.0` have [revision 12](#edge-v120-admin-rules); mixed-version control and data
  planes refuse to sync, and `MeshSubscribe` refuses a peer on another
  major.minor version): revision 7 removes the two
  passive-health fields and closes the passive object, revision 8 closes the
  other nested proxy, upstream and mesh objects, revision 9 adds cross-namespace
  VirtualService destination metadata, and revision 10 adds ServiceWaypoint
  route projection metadata. Earlier peers (such as `0.9.21+configsync.r6`) are
  refused at `Subscribe` and `MeshSubscribe`, so control planes and data planes
  must run the same build.
- **Database rebuild for `1.0`** (Edge PRs
  [#7523](https://github.com/ferrum-edge/ferrum-edge/pull/7523) and
  [#7539](https://github.com/ferrum-edge/ferrum-edge/pull/7539)). The SQL
  `V001` baseline has a frozen DDL-derived identity and MongoDB records a
  versioned forward-only index plan (`_ferrum_migrations`). A `1.0` binary
  refuses `0.9.x` SQL databases; the supported upgrade for both SQL and MongoDB
  is a fresh database populated with `POST /restore` from per-namespace
  `GET /backup` exports, validated offline with `ferrum-edge validate --backup`
  (see Edge's
  [backup and restore guide](https://github.com/ferrum-edge/ferrum-edge/blob/2835498fa6b0f270ea3e1110553fed55e2fc3c0c/docs/admin_backup_restore.md)
  for restore-time extension admission and offline preflight, and Edge's
  [rebuild procedure](https://github.com/ferrum-edge/ferrum-edge/blob/2835498fa6b0f270ea3e1110553fed55e2fc3c0c/docs/upgrade_guide.md#every-09x-database-is-rebuilt-and-restored-7523)
  for the SQL and MongoDB rebuild steps).
- **Runtime timestamp range off `chrono`** (Edge issue #7419; PRs #7511–#7535).
  Parsed timestamps are held as UTC instants in years `-9999..=9999`, and a
  leap second (`:60`) is stored as the following second. Instants outside that
  range in UTC take each site's existing invalid-timestamp path (`400` on admin
  `since`/`start`/`end`/`updated_since` filters, refusal in
  `transaction_debugger` and `soap_ws_security`, unparseable date in
  `response_caching`, decode failure on config/backup/ConfigSync timestamps).
  Rendered in-range timestamps are byte-identical.

### Edge v1.1.0 consumer credential descriptions

Edge `v1.1.0` (`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`) changes no admin source (`src/admin/`
is byte-identical to `v1.0.1`) and no wire shape. Its `openapi.yaml`
(`ConsumerCredentialsInput`, `ConsumerCredentialsRedacted`, `KeyAuthCredential`) and
`docs/admin_api.md` correct how existing behavior is described:

- A credential value that serves as a lookup key (a `keyauth` `key`, an
  `mtls_auth` `identity`) must be unique across all consumers in the
  namespace, not globally. `POST /restore` and file-mode configuration refuse a
  `keyauth` key or `mtls_auth` identity repeated within one array.
- A credential map key other than the five built-in types, such as `key_auth`
  (the plugin's name, not the `keyauth` type), is accepted with `201` and stored
  as a custom credential type: ordinary Consumer responses omit it, no built-in
  auth plugin reads it, and only admin-role reads such as `GET /backup` and
  `GET /consumers/{id}/verification` return it. Earlier owner text said
  `key_auth` was rejected. Edge documents the two-step fix: store each key under
  `keyauth` (`PUT /consumers/{id}/credentials/keyauth` replaces the array;
  `POST` appends), then `DELETE /consumers/{id}/credentials/key_auth`.

The generated `resource-schemas/ConsumerCreate.schema.json` changes only those
descriptions.

### Edge v1.2.0 admin rules

Source: Edge `v1.2.0` (`409d89d65fa3df52f014e669d43735337dbd9865`). The versioned schemas in this
repository (`admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
`admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2 and
`diagnostic-ref` v1) keep their wire shapes. These are owner runtime rules and
OpenAPI descriptions.

- **Address class of one host in backend egress metadata** (Edge
  [#8143](https://github.com/ferrum-edge/ferrum-edge/pull/8143)). Edge
  classifies `168.63.129.16`, a cloud platform service address in a public
  block, and its embedded IPv6 forms as `private-reserved`. Every other class
  stays, and so do the label `ferrum-private-reserved-v1` and
  `schema_version: 2`. `mode: public` therefore refuses that host, and
  `public_only_guaranteed` keeps its rule and never covers more than before. A
  consumer that reads the response changes nothing; one that classifies
  addresses itself adds the host. The dangerous-ranges stage also covers more
  cloud metadata hosts outside link-local; Edge's `docs/configuration.md` lists
  them.
- **`failure_class` on admin errors** (Edge
  [#7912](https://github.com/ferrum-edge/ferrum-edge/pull/7912)). `Error`
  gains optional `failure_class` (`connectivity`, `data_integrity`). Once a
  database poll has failed, the admin write gate answers every config-database
  mutation (CRUD, API specs, batch, restore) with `503` and
  `failure_class: "connectivity"` before the handler runs, until a poll
  succeeds; `data_integrity` marks stored data that could not be decoded.
- **`GET /backup` during a database outage** (Edge
  [#7738](https://github.com/ferrum-edge/ferrum-edge/pull/7738)). A full
  export whose namespace admission lease cannot be acquired because the
  datastore is unreachable is served from the cached config and omits
  `api_specs`. It is still `503` when another writer holds the lease for the
  whole acquisition window, or when the cached config is missing or holds no
  resources in the requested namespace.
- **Unconditional `POST /restore` commits routes with their plugins** (Edge
  [#7980](https://github.com/ferrum-edge/ferrum-edge/pull/7980)). Proxies,
  plugin configs and associations commit in one transaction on PostgreSQL,
  MySQL, SQLite and replica-set MongoDB. On standalone MongoDB an
  unconditional restore is refused with `409` before anything is deleted
  unless the request passes the new `confirm_non_atomic=true` query parameter.
- **Deployment snapshot read on standalone MongoDB** (Edge
  [#7909](https://github.com/ferrum-edge/ferrum-edge/pull/7909)). The `501`
  answers `durable: "not_started"` instead of `not_committed`; see
  [deployment-contracts.md](deployment-contracts.md#edge-v120-standalone-mongodb-acknowledgement).
- **Omitted plugin `config`** (Edge
  [#7953](https://github.com/ferrum-edge/ferrum-edge/pull/7953)). An omitted
  `config` on `POST`/`PUT /plugins/config`, batch and file-mode entries is
  stored and validated as `{}` instead of `null`; an explicit `null` is kept.
  `PluginConfigBase` declares `config` required while enabled for ten more
  plugins whose omitted config Edge keeps refusing; see
  [plugin-config-admission.md](plugin-config-admission.md#breaking-schema-changes).
- **Backend paths** (Edge
  [#7894](https://github.com/ferrum-edge/ferrum-edge/pull/7894)). A proxy
  `backend_path` or upstream target `path` containing `?`, `#` or whitespace
  is refused on operator entry points (file-mode load and `validate`, Admin
  API writes, `x-ferrum-proxy` and `x-ferrum-upstream` API-spec extensions);
  `v1.1.1` admitted it.
- **Namespace-bounded `redis_key_prefix`** (Edge
  [#7976](https://github.com/ferrum-edge/ferrum-edge/pull/7976)). An
  `operator` token bounded by an `ns` claim may introduce an explicit
  `redis_key_prefix` on a Redis-backed plugin only when it is the addressed
  namespace or starts with `<namespace>:`. Stored values stay admitted on
  unchanged updates; `admin` tokens are unaffected.
- **Data-plane freshness and ConfigSync revision 12** (Edge
  [#7904](https://github.com/ferrum-edge/ferrum-edge/pull/7904),
  [#8067](https://github.com/ferrum-edge/ferrum-edge/pull/8067)).
  `DpConfigFreshnessSnapshot` adds the required `cp_source_stale_seconds` and
  the reason `cp_source_unavailable`: a connected control plane that reports
  its configuration database unavailable no longer keeps a data plane fresh
  past `max_stale_seconds`, and a multi-namespace full reload that ends in a
  validation rejection still marks namespaces that failed to load as stale in
  `config_source_stale_ms`. ConfigSync protocol revision moves to 12 (11 came
  with Edge #7620), so the build
  identity is `1.2.0+configsync.r12` and control and data planes run the same
  build. Edge `v1.2.1`, `v1.3.0`, `v1.4.0`, `v1.5.0`, `v1.6.0` and `v1.7.0` keep revision 12
  with the build identities `1.2.1+configsync.r12`, `1.3.0+configsync.r12`,
  `1.4.0+configsync.r12`, `1.5.0+configsync.r12`, `1.6.0+configsync.r12` and
  `1.7.0+configsync.r12`.
- **Mesh stream outcomes** (Edge
  [#7961](https://github.com/ferrum-edge/ferrum-edge/pull/7961)).
  `MeshConfigStreamStatus` adds last-attempt outcomes `admission_refused` and
  `auth_rejected`.
- **`GET /namespaces` on data planes** (Edge
  [#7936](https://github.com/ferrum-edge/ferrum-edge/pull/7936)). A DP lists
  the namespace its control plane serves it, and a mesh DP the namespace of
  its slice.
- **Data-plane admin secret** (Edge
  [#7977](https://github.com/ferrum-edge/ferrum-edge/pull/7977)). `dp` mode
  starts without `FERRUM_ADMIN_JWT_SECRET`; its read-only admin API falls back
  to a random primary key.
- **ACME** (Edge [#7843](https://github.com/ferrum-edge/ferrum-edge/pull/7843),
  [#7988](https://github.com/ferrum-edge/ferrum-edge/pull/7988)). A finalize
  that re-issues the certificate record its order targets replaces it without
  `allow_overwrite`; a directory hostname that resolves to a private address
  answers the existing `400` egress-policy error instead of `502`.
- **Stream proxy port probe** (Edge
  [#7917](https://github.com/ferrum-edge/ferrum-edge/pull/7917)). The host
  port `409` probe is skipped for a namespace the gateway does not serve.
- **OpenAPI `ErrorClass` adds two values** (Edge
  [#8082](https://github.com/ferrum-edge/ferrum-edge/pull/8082),
  [#8170](https://github.com/ferrum-edge/ferrum-edge/pull/8170)).
  `request_header_too_large` and `backend_protocol_mismatch`;
  `vocabularies/gateway-errors.json` gives their status, token and meaning.
- **Upstream target weight** (Edge
  [#8070](https://github.com/ferrum-edge/ferrum-edge/pull/8070)). The
  description of `UpstreamTarget.weight` says that a weight controls the target's
  share of picks for `weighted_round_robin` and its share of new keys (hash-ring
  points) for `consistent_hashing`.
- **API spec server URLs** (Edge
  [#8141](https://github.com/ferrum-edge/ferrum-edge/pull/8141)). A server URL or
  Swagger `basePath` is at most 2,048 bytes, before and after its variables are
  filled in, in an API spec that enables `x-ferrum-validate` or `x-ferrum-mcp`. A
  longer one is refused with `400`. A spec without these extensions is stored
  with the URL in its metadata cut to that length.
- **`/health` with a failed listener** (Edge
  [#8168](https://github.com/ferrum-edge/ferrum-edge/pull/8168)). A listener that
  readiness does not depend on reports `status: "degraded"` with `200` and
  `ready: true` when it fails. In mesh mode that is every listener except an
  east-west gateway's own; in DP mode, one that was opened only for
  VirtualService TCP or TLS routes.
- **AI request policy `fail_on_uninspectable_body` descriptions** (Edge
  [#8073](https://github.com/ferrum-edge/ferrum-edge/pull/8073),
  [#8159](https://github.com/ferrum-edge/ferrum-edge/pull/8159)).
  `AiSemanticFirewallConfig` and `AiRequestGuardConfig` describe which bodies are
  held to the setting when the `Content-Type` is missing or not JSON, or the
  charset is not UTF-8.
- **Description-only corrections** (Edge
  [#7870](https://github.com/ferrum-edge/ferrum-edge/pull/7870),
  [#7897](https://github.com/ferrum-edge/ferrum-edge/pull/7897),
  [#7902](https://github.com/ferrum-edge/ferrum-edge/pull/7902),
  [#7910](https://github.com/ferrum-edge/ferrum-edge/pull/7910),
  [#7938](https://github.com/ferrum-edge/ferrum-edge/pull/7938),
  [#8000](https://github.com/ferrum-edge/ferrum-edge/pull/8000)):
  direct-backend HTTP circuit breakers report `target`; published artifacts
  lack the `acme` feature; ConfigSync `node_id` must equal the JWT `sub`;
  `resources=` ignores empty segments and repeated tokens;
  `POST /mesh/egress-scope/test` requires an `operator` or `admin` token; a
  mesh DP binds its admin listeners only after its first slice.

### Edge v1.3.0 admin rules

Source: Edge `v1.3.0` (`31b54427a73511f4702121b35bbc8f4b194f2718`), compared
with `v1.2.1` (`39f4422d16d24aac8e246648900b9c58b72f1d1d`). The versioned
schemas in this repository keep their wire shapes. These are owner runtime rules
and OpenAPI descriptions.

- **`apply` on a control plane** (Edge
  [#8217](https://github.com/ferrum-edge/ferrum-edge/pull/8217)). Admin
  writes on a control plane still never wait for the change to be live, and
  their status codes and bodies are unchanged. By default the control plane that
  received the write now polls and broadcasts soon after the commit, if it serves
  that namespace and its store is not a standalone MongoDB. Other control planes
  see the write at their own poll. A successful write with `apply=async` does not
  start the early poll; a failed `POST /restore` that was rolled back does, also
  with `apply=async`. Without an early poll the change goes out
  at the next `FERRUM_DB_POLL_INTERVAL` tick, or earlier with another write's
  poll, so `apply=async` holds nothing back. Each request can now reach the data
  planes on its own: a proxy created in one request and secured by a plugin
  config in the next is normally served without that plugin for a couple of
  seconds. Send resources that belong together in one `POST /batch` or API spec.
- **`udp_rate_limiting` in `POST /batch`** (Edge
  [#8230](https://github.com/ferrum-edge/ferrum-edge/pull/8230)). The
  second attachment check of `POST /batch` and restore now also runs when
  `udp_rate_limiting` is the only plugin that needs it, as it did for
  `tcp_connection_throttle`. The first check covers what the write can affect,
  which is the whole namespace for a `global` plugin config, and still answers
  `400`. An invalid attachment that is already stored and that only the second
  check sees now refuses such a batch with `409` until it is repaired; `v1.2.1`
  accepted the batch. Invalid means an enabled `proxy` or `proxy_group` scoped
  config on a TCP or HTTP proxy, for example after a direct database edit.
  `ferrum-edge validate --backup` finds it. Attach the plugin to UDP or DTLS
  proxies only, or remove it. A restore replaces the namespace, so stored
  attachments do not affect it. One that a proxy in the payload lists in its
  `plugins` answers `400`, as before. A restore with `If-Match` on MongoDB runs
  only the first check.
- **Stored rows that cannot be decoded** (Edge
  [#8222](https://github.com/ferrum-edge/ferrum-edge/pull/8222)). Such a
  row no longer blocks creating or updating an unrelated HTTP proxy or a plugin
  config that is not `global`. It still blocks a write whose checks read it. The
  main cases:
  - Every such write reads the proxies and plugin configs attached to the written
    one, every `global` plugin config, and every `tcp_connection_throttle`,
    `udp_rate_limiting`, `mtls_auth`, `prometheus_metrics` and `api_chargeback`
    config, enabled or not.
  - A write that creates or changes a `global` plugin config reads every proxy and
    plugin config. So does every write while the namespace holds an enabled
    `tcp_connection_throttle`, `udp_rate_limiting` or `mtls_auth` with
    `cert_field: san_dns`. For that, SQL stores look at the state after the write
    and MongoDB also at the state before it. When such an `mtls_auth` applies to a
    proxy, consumers are read too.
  - A write of a stream proxy, of an `mtls_auth` config, of a `spiffe_identity`
    config that is not `global`, of a proxy to which an enabled one of these
    applies, or of an enabled `transaction_log_schema` or a config with a
    `schema_ref` reads every resource of the namespace.

  No policy check is dropped.

### Edge v1.4.0 admin rules

Source: Edge `v1.4.0` (`51db83be5d135b3d0351914a5555d52622a98865`), compared
with `v1.3.0` (`31b54427a73511f4702121b35bbc8f4b194f2718`). The versioned
schemas in this repository keep their wire shapes, and `docs/admin_api.md` and
`docs/admin_backup_restore.md` are byte-identical. These are owner runtime rules
and OpenAPI descriptions.

- **Restore checks the attachment that a proxy-scoped plugin implies** (Edge
  [#8251](https://github.com/ferrum-edge/ferrum-edge/pull/8251)). **Breaking.** A plugin
  config with `scope: proxy` is attached to the proxy that its `proxy_id` names,
  also when that proxy's `plugins` does not list it. The first check of
  `POST /restore` now sees this attachment. A payload with, for example,
  `tcp_connection_throttle` on a UDP proxy answers `400` and names the attachment
  in `validation_errors`, with and without `If-Match`. In `v1.3.0` a conditional
  restore of it was stored on MongoDB and answered `503` on the SQL stores.
  `ferrum-edge validate --backup` reports the same. Run it on an export of every
  namespace before the upgrade. If it names an attachment, remove the plugin config
  or point it to a proxy that supports the plugin, and take a new backup: the old
  one can no longer be restored unchanged.
- **Conditional restore on MongoDB** (Edge
  [#8252](https://github.com/ferrum-edge/ferrum-edge/pull/8252)). It checks plugin
  attachments and mTLS DNS identities again when it writes, as the SQL stores do.
- **MySQL sessions use strict mode** (Edge #8252). **Breaking** if a server without
  strict mode cut your values. Edge adds `STRICT_TRANS_TABLES` to the SQL mode of
  its own sessions, so a value that is too long for its column fails the write and
  nothing is stored. Shorten the value. MySQL 8 has strict mode by default;
  PostgreSQL, SQLite and MongoDB are not affected.
- **Early broadcast after a restore that answers an error** (Edge #8251 and #8252).
  When the configuration was committed and only the namespace registry row or the
  release of the restore guard failed, a control plane now polls and broadcasts soon,
  as after a successful restore, unless `apply=async` is given. Before, the data
  planes waited for the next poll tick. Such an answer does not mean that nothing
  changed.
- **`POST /batch` and API specs** (Edge
  [#8262](https://github.com/ferrum-edge/ferrum-edge/issues/8262),
  [#8278](https://github.com/ferrum-edge/ferrum-edge/issues/8278),
  [#8279](https://github.com/ferrum-edge/ferrum-edge/issues/8279)). Conflict and
  reference checks use bulk reads. Errors and their order are unchanged. The
  OpenAPI description of the batch `409` now also names an invalid
  `tcp_connection_throttle` or `udp_rate_limiting` attachment that is already stored
  and that graph validation did not read
  ([the `v1.3.0` rule](#edge-v130-admin-rules)).
- **No `PATCH` in two descriptions** (Edge
  [#8301](https://github.com/ferrum-edge/ferrum-edge/issues/8301)). The OpenAPI texts of
  `X-Ferrum-Namespace-Unserved` and a proxy's `allowed_ws_origins` no longer name
  `PATCH`, because the Admin API serves no `PATCH` route. No operation is removed.

### Edge v1.5.0 admin rules

Source: Edge `v1.5.0` (`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`), compared
with `v1.4.0` (`51db83be5d135b3d0351914a5555d52622a98865`). The versioned
schemas in this repository keep their wire shapes. These are owner runtime rules
and OpenAPI descriptions. `v1.5.0` refuses no configuration or backup that `v1.4.0`
accepted.

- **A restore names the stored resource that it cannot decode** (asked for in
  [GitForgeOps #867](https://github.com/ferrum-edge/ferrum-edge-git-forge-ops/issues/867)).
  The `500` of an unconditional `POST /restore` with `failure_class: "data_integrity"`
  has the new field `restore_error_details`: an array with one entry that holds
  `resource_type` and, when it is known, `resource_id` without the namespace. Read it
  instead of the text in `restore_errors`. A client that refuses unknown fields in
  this answer must accept the field. The entry carries no stored value and no decode
  error. Nothing was deleted when a client gets this answer. A conditional restore
  (`If-Match`) still answers `503` and names no resource.
- **A stored gateway trust bundle that cannot be decoded, on SQL stores.** An
  unconditional restore answers `500` with `failure_class: "data_integrity"` and names
  the bundle. `v1.4.0` answered `503`, as if the database were unavailable. Repair the
  bundle; a retry does not help.
- **`restore_errors` on MongoDB** names a resource by its id. `v1.4.0` printed the
  document `_id`: `<namespace>:<id>`, or the namespace for a gateway trust bundle.
- **Database migration** (Edge
  [#8270](https://github.com/ferrum-edge/ferrum-edge/issues/8270)). SQL migration `V002`
  and version 2 of the MongoDB index plan add one index on `config_changes`. The
  revision of a list, its meaning and its format do not change; it is found faster.
  `v1.4.0` refuses to start on a migrated database, so going back needs a database
  backup from before the upgrade.

### Edge v1.6.0 admin rules

Source: Edge `v1.6.0` (`2c97e5870c91b6bef1e553496b6722a6fdb5f832`), compared
with `v1.5.0` (`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`). The versioned
schemas in this repository keep their wire shapes. These are owner runtime rules
and OpenAPI descriptions.

- **A busy namespace** (Edge
  [#8339](https://github.com/ferrum-edge/ferrum-edge/issues/8339)). When another writer
  holds the config admission lease of the namespace for the whole wait, the answer is
  `503` with `Retry-After: 1` and
  `{"error":"Namespace mutation is temporarily unavailable; retry later"}`. It has no
  `failure_class`. This applies to create, update and delete of proxies, consumers,
  upstreams, plugin configs and gateway trust bundles, to `POST /batch` and to
  `POST /restore`. `v1.5.0` answered as if the database were unavailable, without
  `Retry-After`, and a restore added `failure_class: "connectivity"`. Repeat the request
  after the delay. The answers to a real database failure do not change.
- **`proxy_group` plugin configs that no proxy lists yet** (Edge
  [#8460](https://github.com/ferrum-edge/ferrum-edge/issues/8460)). Proxy writes, and the
  replacement and deletion of an API spec, no longer delete them. Only a config that
  loses its last association in that write is deleted. This applies to SQL stores and to
  MongoDB.
- **Refused rows of optional plugins** (Edge
  [#8461](https://github.com/ferrum-edge/ferrum-edge/issues/8461)). A stored row that Edge
  cannot construct, of a plugin with the failure policy `optional_fail_open`, no longer
  stops `database` mode when a proxy lists it. Edge leaves the plugin out and raises
  `config_rejected`. Several such rows with a `schema_ref` can be repaired or deleted one
  at a time.
- **FIPS mode.** With `FERRUM_FIPS_MODE=enforce`, a single write, `POST /batch` and
  `POST /restore` answer `400` for an enabled plugin instance that the next load would
  refuse, and store nothing. Edge does not check an instance with a `schema_ref` or an
  instance from an API spec at this point. The cleartext option of eight more plugins is
  refused in this mode
  ([plugin-config-admission.md](plugin-config-admission.md#edge-v160-admission-and-config-changes)).
- **Resource schemas.** A proxy with `listen_path` and `listen_port` may omit
  `backend_scheme`, and subset names have up to 255 characters; see the same page.
- **Metrics.** A mesh data plane exports `ferrum_mesh_config_stream_connected` (`1` or
  `0`), unless its mesh configuration comes from a file (Edge
  [#8355](https://github.com/ferrum-edge/ferrum-edge/issues/8355)).
- **No database migration.** `v1.6.0` uses a `v1.5.0` database as it is. An upgrade from
  `v1.4.0` or earlier still applies the [migration of `v1.5.0`](#edge-v150-admin-rules).

Edge also corrects texts for behavior that `v1.5.0` already has:

- `GET /audit` can list an event with `resource_type: "admin_mutation"` for a request that
  ended without an event of its own, for example a refused `PUT`. Its `action` is
  `<METHOD> <path>`, or contains `invalid` when the path cannot be stored, and
  `diff.outcome_evidence` names what is known about the result. A filter on the
  resource's own type does not return it.
- `POST /batch` refuses a backup that holds an `openapi_validator` plugin config together
  with its proxy. Import such a backup with `POST /restore`.
- A `PUT` that repairs a stored upstream or consumer that cannot be decoded does not keep
  omitted `labels`. Send them.
- `admin_writes_enabled` is also `false` after a `fail_closed` audit pipeline failed to
  record an event.

### Edge v1.7.0 admin rules

Source: Edge `v1.7.0` (`4b510626b22ca87b3625f7d3db5a550a617899a8`), compared
with `v1.6.0` (`2c97e5870c91b6bef1e553496b6722a6fdb5f832`). The versioned
schemas in this repository keep their wire shapes, and no Admin API rule changes: the
sources under `src/admin/` and `src/config/` are byte-identical. `v1.7.0` changes only AI
plugins
([plugin-config-admission.md](plugin-config-admission.md#edge-v170-admission-and-config-changes)).

- **One more accepted value.** The Admin API accepts the path
  `$.candidates[*].groundingMetadata` in `extraction.response_json_paths` of
  `ai_semantic_firewall`. `v1.6.0` refuses it, so remove it before a rollback.
- **No database migration.** `v1.7.0` uses a `v1.6.0` database as it is. An upgrade from
  `v1.4.0` or earlier still applies the [migration of `v1.5.0`](#edge-v150-admin-rules).

### Edge `main` after v1.7.0 (unreleased)

Source: Edge `main` at `8d7956575edf6affe3aca27e445cc70cdbf98701`
(Edge [#8514](https://github.com/ferrum-edge/ferrum-edge/pull/8514),
[#8515](https://github.com/ferrum-edge/ferrum-edge/pull/8515) and
[#8524](https://github.com/ferrum-edge/ferrum-edge/pull/8524)). No Edge release has this
behavior. The versioned schemas in this repository do not change.

- **A stored resource that cannot be decoded is a `500` that names it.** Up to
  `v1.7.0`, only an unconditional `POST /restore` answers that way, and the answers
  below are `503`, like an unavailable database. On `main`, each has
  `failure_class: "data_integrity"` and one array with one entry, in the form of
  `restore_error_details` ([v1.5.0](#edge-v150-admin-rules)): `resource_type` and, when
  it is known, `resource_id`.

  | Answer | Field |
  |---|---|
  | `POST /restore` with `If-Match` | `restore_error_details` |
  | `GET /backup?conditional=true` | `backup_error_details` |
  | `GET /consumers/{id}/verification` | `verification_error_details` |
  | `GET /deployment-snapshot` and the conditional deployment mutations | `deployment_error_details`, beside the [acknowledgement members](deployment-contracts.md#edge-main-after-v170-unreleased-undecodable-stored-resources) |

- **On MongoDB, an unknown top-level field** that the typed schema rejects makes the stored
  document undecodable, so it gives the same `500`.
- **On MongoDB, a document that the driver refuses as invalid BSON**, for example for a
  string that is not valid UTF-8, gives the same `500`. Where an answer reads the whole
  namespace, the entry has no `resource_id`. A namespace registry record and the consumer on
  `GET /consumers/{id}/verification` are named with their id
  (Edge [#8524](https://github.com/ferrum-edge/ferrum-edge/pull/8524)).
- **A stored value that the SQL driver itself cannot decode** counts too, for example SQLite
  text that is not valid UTF-8, and also on an unconditional `POST /restore`. When that
  fails the whole query, only a registry record and a verified consumer have a
  `resource_id`.
- **The namespace registry record counts as a resource**, with the type `namespace` and
  the namespace as its id. The conditional reads name it, and so does a restore whose
  body has `namespace_registry`, with or without `If-Match`.
- **`PUT` and `DELETE` by id repair a proxy, consumer, upstream or plugin config** that
  cannot be decoded, on SQL and on MongoDB
  (Edge [#8524](https://github.com/ferrum-edge/ferrum-edge/pull/8524)). Up to `v1.7.0`,
  both answer `503` on MongoDB for a consumer, an upstream or a plugin config, and for a proxy
  whose document is invalid BSON. For the other combinations, on SQL too, the repair can fail
  when a check before the write reads the damaged resource again.
  - The `PUT` body has to be the whole resource. An ordinary `PUT` keeps the `labels` and a
    proxy's `plugins` that the body omits; a repair cannot read them, so they are lost. A
    repaired proxy without `plugins` has no plugin config attached, also no authentication
    plugin.
  - On SQL, a `PUT` does not write the `api_spec_id` of a proxy, upstream or plugin config. If
    Edge cannot decode that column, the resource is still damaged after the `PUT`. Repair the
    column in the database.
  - SQLite text that is not valid UTF-8 has to be repaired in the database. The driver cannot
    return such a row, so `PUT` and `DELETE` answer `503`.
  - The write is refused, as for an intact resource, if something still refers to what it takes
    away, such as an `access_control` plugin config that allows the consumer. On MongoDB, an
    entry with the id or the reserved `custom_id` of a damaged consumer counts too, because the
    stored username may not be the original one.
  - Other resources are still read where a check needs them, so a second damaged resource can
    block the repair. With a policy that is checked against the whole namespace, such as
    `mtls_auth` with `cert_field: san_dns`, two damaged consumers or plugin configs block each
    other's repair and the removal of the policy. One then has to be repaired in the database.
  - A damaged `mtls_auth`, `tcp_connection_throttle` or `udp_rate_limiting` plugin config can
    block other repairs, also while it is disabled, because nobody can tell whether it is such a
    policy. Repair it first. Two of them can block each other; one then has to be repaired in
    the database.
  - An enabled `prometheus_metrics` config is checked against the plugin configs of every
    namespace. `PUT` answers `503` while another one is damaged, also in another namespace.
    Repair the others first.
  - In other cases, the repair of a plugin config goes on beside another damaged
    resource and leaves out the checks that have to read that one. So a log schema can be
    removed although a plugin config still refers to it, or the new plugin config may not go
    together with the others, which can block the next repair. Write back what was stored
    before where possible, and check after the last repair whether the gateway still reports
    `config_rejected`.
  - Until the last damaged resource is repaired, a repair can answer `503` with
    `"applied": false` and the `reason` `config_rejected`. The write is stored then, but the
    gateway cannot load the configuration yet. Go on with the next damaged resource. With
    `reload_timeout` or `sequence_unavailable` the write is stored too, but the answer does not
    say whether damage remains. Check whether the gateway reports `config_rejected`.
  - On MongoDB, these also have to be repaired in the database: a damaged namespace registry
    record or gateway trust bundle, and a document whose `_id` is not `<namespace>:<id>`.
  - On MongoDB, an upstream or plugin config whose `api_spec_id` is an empty string, or neither
    a string nor `null`, can only be deleted. `PUT` refuses it, because it would lose the owner.
  - On standalone MongoDB, `DELETE` answers `501` for a proxy with any stored `api_spec_id`, also
    a damaged one. `PUT` repairs the proxy first. A proxy that an API spec owns still cannot be
    deleted there.
- **What does not change.** Nothing is deleted or applied with such an answer, and it
  carries no stored value and no decode error. An unavailable database is still `503`, and
  a stale `If-Match` is still `412`. A client that retries on `503` must not expect a retry
  to help with this `500`: the resource has to be repaired first.

## Owner sources and artifact scope

The owner is `ferrum-edge/ferrum-edge`. Read the following paths at the full
`v0.9.11` commit `c764084b3b51c3f7ffde268c039688d35e49c553`, never a
consumer's copy:

- [`openapi.yaml`](https://github.com/ferrum-edge/ferrum-edge/blob/c764084b3b51c3f7ffde268c039688d35e49c553/openapi.yaml):
  `/consumers/{id}/verification`, `/backup`, `/restore`, `/backend-egress-policy`;
  parameters `IfMatch`/`NamespaceIfMatch`, header `ResourceETag`, and schemas
  `ConsumerVerification`, `ConditionalBackupMetadata`, `ResourceETagMap`,
  `BackupResponse`, `RestoreRequest`, `BackendEgressPolicyResponse`.
- [`docs/admin_api.md`](https://github.com/ferrum-edge/ferrum-edge/blob/c764084b3b51c3f7ffde268c039688d35e49c553/docs/admin_api.md)
  and [`docs/admin_backup_restore.md`](https://github.com/ferrum-edge/ferrum-edge/blob/c764084b3b51c3f7ffde268c039688d35e49c553/docs/admin_backup_restore.md).
- `src/admin/{conditional_snapshots,preconditions,crud,backup,backend_egress_policy,mod}.rs`
  and `src/config/{db_backend,db_loader,mongo_store,batch_atomicity,env_config}.rs`.

`schemas/admin-conditional-snapshot/v1.schema.json` transcribes only the
`conditional` metadata member of a backup. It requires `namespace_etag` and
all four maps in `row_etags`: `proxies`, `consumers`, `upstreams`,
`plugin_configs`. Empty maps are valid. Tokens must have quoted strong
entity-tag syntax and are opaque. A schema cannot verify their keyed MAC,
freshness, resource/namespace binding, authorization or snapshot coherence.
Fixtures contain illustrative tokens and no credentials.

The full backup, consumer verification and restore body shapes remain in the
pinned owner OpenAPI, including the historical credential fields allowed by
`ConsumerVerification`. This release does not substitute a narrower
credential model or validate authorization as JSON. `ETag` and `If-Match` are
standard HTTP headers; `gateway-headers.json` records Edge's admin semantics.

## Authoritative verification and replacement

| Route | Successful behavior | Refusals |
|---|---|---|
| `GET /consumers/{id}/verification` | `200`: admin-role, namespace-authorized read of the complete stored consumer and matching strong row `ETag`; security audit admission before response; `Cache-Control: no-store`; no cached fallback | `400` invalid input; `401` missing/invalid JWT; `403` role/namespace denial; `404` absent consumer; `503` unavailable authoritative state, tag key or audit admission |
| `GET /backup?conditional=true` | `200`: full unfiltered primary transaction snapshot; exact stored consumer fields; all four row-tag maps; header `ETag` equals `conditional.namespace_etag`; audit admission before response; `Cache-Control: no-store`; no cached fallback | `400` invalid opt-in/filter/namespace; `401` authentication; `403` authorization; `501` unsupported MongoDB topology; `503` unavailable authoritative snapshot, tag key or audit admission; `507` (v0.9.13) canonical representation over 64 MiB |
| `POST /restore?confirm=true` with namespace `If-Match` | Atomic compare and complete replacement in one transaction, including empty replacement and lease entry/commit fences; existing restore/live-apply response semantics; no new response `ETag` | `412` stale or weak-only tag (from v0.9.13, also any tag issued by v0.9.12 or earlier); `400` malformed/empty header or wildcard; `501` unsupported topology; `503` unavailable state/lease; `507` (v0.9.13) canonical representation over 64 MiB, nothing applied; existing authentication, admission, body-size, confirmation, conflict and live-apply failures still apply |

Row tags cover the complete stored row, including privately verified
credentials, rather than redacted response bytes. Ordinary consumer reads and
admin-only verification issue the same row tag. Use a row tag for `PUT`/`DELETE`
of its resource on `/proxies/{id}`, `/consumers/{id}`, `/upstreams/{id}` or
`/plugins/config/{id}`. Row `*` checks existence; weak tags never match, strong
lists match any member, malformed/empty headers return `400`. Comparison and
write serialize under the namespace admission lease across admin writers.
Cached row reads and write responses carry no tag: read the accepted state again.

From Edge `v0.9.19` (Edge PR #6744, forge-ops issue #569),
`PUT`/`DELETE /plugins/config/{id}` additionally require the
`expected_proxy_ids` query parameter: a comma-separated list of every proxy
the caller expects to reference the configuration (present-but-empty expects
none; absent, repeated, or malformed is `400`). A row tag cannot cover
association rows, which live on proxies and which those writes remove, so
the gateway compares the currently referencing proxies against the expected
set (plus a `proxy`-scoped `PUT`'s kept target) under the same namespace
admission lease and refuses with `412`, naming the unexpected proxies,
instead of silently detaching one attached after the caller's read. Clients
must send the parameter on every plugin-config update and delete once they
target Edge `v0.9.19`; earlier published gateways ignore it. No schema,
vocabulary, or fixture changes.

The namespace tag instead covers one coherent snapshot of all four resource
families, proxy/plugin associations, API-spec documents and ownership, gateway
trust bundles, namespace registry metadata, and the durable change watermark.
From Edge `v1.0.0` a conditional backup exports the registry row in
`namespace_registry`: its name and, when one is set, its description, but not
its timestamps. The section is absent when the namespace has no registry row. A
conditional restore into the namespace of that name applies the section
([rules](#admin-authorization-and-write-rules)): one without `description`
clears a stored description. A body without the section leaves the target's row
as it is. Earlier gateways neither export nor restore the row. Delete/recreate
and reverted mutations invalidate namespace tags; reads, lease maintenance,
audit events and missing-resource no-ops do not. Tags are keyed under the admin
JWT secret; replicas need the same secret, and rotation invalidates old tags.

From Edge v0.9.13 the namespace tag is a keyed MAC, in the
`namespace_snapshot.v2` domain, over a bounded SHA-256 of the canonical
snapshot. Stored API-spec documents, external-reference snapshots and other
binary values enter it as the SHA-256 and length of the stored bytes, so any
changed byte still invalidates the tag. Tags issued by v0.9.12 or earlier keep
their syntax but fail closed with `412`; re-read the backup after upgrading.
A namespace whose canonical representation (spec bytes excluded) exceeds
64 MiB gets `507` with no tag and nothing applied; the refusal is deterministic
for unchanged state. The metadata schema checks syntax only and is unchanged.

Edge v0.9.14 documents the conditional backup `ETag` (equal to
`conditional.namespace_etag`) as a namespace state token, not a validator of
the response bytes: two exports of unchanged state carry the same tag although
their bodies differ (`exported_at`). Use it only as the `If-Match` of a
conditional restore on the same namespace, never for HTTP caching or
`If-None-Match`.

Restore requires the namespace header token on the same `X-Ferrum-Namespace`.
A row token or `conditional` body metadata cannot authorize replacement.
Strong tag lists match any member, but namespace `*` is rejected. The
transaction compares state, clears and imports every chunk, restores ownership
and trust changes, records config changes and fences the lease at entry and
commit. Empty replacement still checks the precondition. Transaction failure
aborts replacement; an ambiguous MongoDB commit acknowledgement requires an
authoritative read before retry. Snapshot transactions require SQL or replica-set
MongoDB; this path never degrades to unconditional or chunked independent writes.

Omitting `If-Match` preserves unconditional restore. Body `conditional` metadata
is accepted and ignored by restore/batch. Existing body semantics still apply:
omitted resource collections are empty, legacy omission of API specs can require
`confirm_api_spec_deletion=true`, and omitted gateway trust bundles preserve
trust while an explicit empty list revokes it. Historical consumer credentials
are copied exactly by conditional reads (including rotation entries and fields);
they can require repair before restore admits them. Ordinary archival backup
keeps its existing credential canonicalization.

## Immutable process egress policy

`schemas/backend-egress-policy/v2.schema.json` transcribes
`BackendEgressPolicyResponse` as Edge v0.9.13 emits it (`schema_version: 2`);
`vocabularies/backend-egress-policy.json` (shape v2) records its labels.
`backend-egress-policy/v1.schema.json` and the v1 vocabulary shape describe
`schema_version: 1` from Edge v0.9.11 and v0.9.12. Each response major shares
its label/order definitions with the vocabulary shape of the same major, which
prevents vocabulary and response drift. Both majors assert the handler's exact
mode class lists and that release's guarantee calculation.

Validators must register `backend-egress-policy/v<N>.schema.json` and
`vocabulary-backend-egress-policy/v<N>.schema.json` of the same major by `$id`
from the same immutable canonical pin. Response references resolve to the latter's `$defs`;
the identifier URLs are not served documents (see [versioning.md](versioning.md)).

`GET /backend-egress-policy` returns `200` with `Cache-Control: no-store`.
Viewer, operator and admin JWTs, including viewer-key JWTs, can read it on
writable/read-only listeners. Metrics tokens/CIDR allowlists and anonymous
requests cannot authorize it. Invalid namespace is `400`, missing/invalid JWT
is `401`, namespace claim/ceiling denial is `403`, with no policy fields.
A present `ns` claim always constrains this read even when claim enforcement
is off; missing claims are denied when enforcement is on. The namespace need
not have stored resources; an absent namespace header selects `ferrum`.

The response has `schema_version=2` (Edge v0.9.13; `1` in v0.9.11 and v0.9.12),
`ip_classification=ferrum-private-reserved-v1`, and `policy_scope=process`.
It reads the immutable loaded policy from the serving `ProxyState`, otherwise
the loaded admin admission policy. It does not reread environment strings;
reloads do not change policy, and changes require process restart. No raw
CIDRs, addresses, counts, backend names, credentials or DNS probes are returned.

| `enforcement_scope` | Meaning |
|---|---|
| `local-data-plane` | This process serves the selected namespace |
| `unserved-namespace` | Its local data plane serves another namespace |
| `admission-only` | CP admission policy without a local proxy; its top-level fields attest no DP. From v0.9.14 the separate `data_plane_attestation` object reports its connected DPs |
| `no-data-plane` | No local proxy or CP admission scope, including node agents |

| `mode` | Allowed classes at the mode stage | Blocked classes at the mode stage |
|---|---|---|
| `both` (production default) | `public`, `private-reserved` | none |
| `public` | `public` | `private-reserved` |
| `private` | `private-reserved` | `public` |

`private-reserved` is Edge's versioned `is_private_ip` classifier, and `public`
is its complement. The pinned owner docs/code define exact IPv4/IPv6 ranges,
globally reachable IETF exceptions and recognized IPv4 embeddings. This
release adds no second classifier. Changes to classifier meaning require
versioned contract coordination. Edge `v1.2.0` counts the single host
`168.63.129.16` as `private-reserved`
([exception](versioning.md#vocabulary-versions)).

Evaluation is fixed first-match precedence: `allow-cidrs`, `deny-cidrs`,
`dangerous-ranges`, `ip-mode`. Recognized embedded IPv4 candidates are checked;
ambiguous local-use NAT64 must pass both decodings and the literal IPv6 policy.
Explicit allows can bypass the deny overlay, dangerous baseline and mode.
The dangerous-range flag defaults true but still permits ordinary
loopback/RFC1918/ULA under `both`; it alone never establishes public-only egress.
The overlay flags disclose only whether loaded lists are nonempty.

In `schema_version: 2`, `public_only_guaranteed` is true exactly when
`enforcement_scope=local-data-plane`, `mode=public` and
`allow_cidr_overrides_present=false`; `admission-only`, `unserved-namespace`
and `no-data-plane` always report false, and the v2 schema rejects a true
guarantee for them. In `schema_version: 1` it was true for public mode without
allow overrides on any scope, including CP admission metadata. Deny overrides
only restrict. Even a wholly public undisclosed allow list produces false;
false does not prove a private address is reachable. The CP's own top-level
fields never attest its DPs.

### Data-plane attestation on a control plane (Edge v0.9.14)

From Edge v0.9.14 (#6029, issue #6020) every data plane reports bounded
metadata about its own loaded policy on ConfigSync `Subscribe`: the mode and
the dangerous-range, allow-override and deny-override presence flags, never
CIDRs, addresses or counts. On a CP (`enforcement_scope=admission-only`) the
response adds `data_plane_attestation`. It is optional and absent on every
other response, so `schema_version` stays `2` and `backend-egress-policy` v2
gains an optional property rather than a new major. The v2 schema rejects the
object on any other `enforcement_scope`.

| Member | Meaning |
|---|---|
| `source` | `configsync-subscribe` |
| `connected_data_planes` | Live Subscribe streams for the selected namespace, counted per stream, not per distinct `node_id` |
| `reporting_data_planes`, `unknown_data_planes` | Streams with and without a recognised report |
| `weakest_policy` | Field-wise least restrictive policy over the reporting streams (mode admitting the union of their classes, dangerous ranges blocked only if all block, allow overrides if any has them, deny overrides only if all have them); `null` exactly when none reported |
| `weakest_policy_complete` | True only when at least one stream is connected and every one reported |
| `all_connected_public_only_guaranteed` | True exactly when `weakest_policy_complete` and `weakest_policy.public_only_guaranteed` are true |
| `data_planes[]` | `node_id`, `connected_at`, `attestation` (`reported` or `unknown`) and `policy` (null when unknown), sorted by `node_id` then `connected_at`, with no build version |

Each `policy` uses the top-level field meanings for a local data plane:
`public_only_guaranteed` is true exactly for `mode=public` without allow
overrides. The schema asserts the mode class lists, that guarantee, the
`attestation`/`policy` pairing, and the summary implications above. It cannot
check that the counts add up or that `weakest_policy` is the combination of
the listed policies; consumers that rely on them must recompute.

The reports come from JWT-authenticated data planes running the CP's exact
build (ConfigSync protocol revision 3 from Edge `v0.9.14` through `v0.9.20`,
revision 6 in `v0.9.21`, revision 10 from `v1.0.0` through `v1.1.1`, and
[revision 12](#edge-v120-admin-rules) from `v1.2.0`), but each is the data plane's own
description, not a cryptographic attestation of its host. The set is a
point-in-time view: a data plane partitioned from the CP keeps serving its
cached config without being listed, and one using another CP is never seen.
Another namespace's streams never appear. On a CP the endpoint discloses the
namespace's DP `node_id`s, connection times and reported policies to
namespace-authorized `viewer` tokens.

Edge `v0.9.21` (`f9915358c8032214f4034a17c28cdf72d14006c3`) uses ConfigSync
protocol revision 6 (build identity `<crate version>+configsync.r6`). Revision
4 came with Edge PR
[#7338](https://github.com/ferrum-edge/ferrum-edge/pull/7338) (owner commit
[`ad7063e1cc0a688e98fe049fafccc7ee1a836b32`](https://github.com/ferrum-edge/ferrum-edge/commit/ad7063e1cc0a688e98fe049fafccc7ee1a836b32),
a snapshot JSON change), and revision 5 with Edge PR
[#7371](https://github.com/ferrum-edge/ferrum-edge/pull/7371) (issue #7233,
owner commit
[`6289427f35b3213cc366f748d71c1349b5420694`](https://github.com/ferrum-edge/ferrum-edge/commit/6289427f35b3213cc366f748d71c1349b5420694)),
which adds `MeshConfig.virtual_service_http_routes` and
`MeshSlice.http_routes`. Revision 6 came with Edge PR
[#7417](https://github.com/ferrum-edge/ferrum-edge/pull/7417)
(GHSA-rxwj-x6c6-f4j5, owner commit
[`da5e350c21995afd9badf2832da99fe5cc6fa963`](https://github.com/ferrum-edge/ferrum-edge/commit/da5e350c21995afd9badf2832da99fe5cc6fa963)):
plugin triggers gain the `external_identity` and
`external_identity_authority` predicates, which an earlier peer's closed
`PluginTriggerMatch` refuses. A CP and DP from different builds still refuse
each other at `Subscribe`, so the exact-build rule above holds. The
attestation sources (`src/grpc/backend_egress_attestation.rs`,
`src/admin/backend_egress_policy.rs`) and the egress OpenAPI components are
unchanged from `v0.9.20`, so `backend-egress-policy` v2 is unaffected.

`GET /cluster` (admin-only) gains per-DP `backend_egress_policy_attestation`
and `backend_egress_policy` and a cluster-wide
`data_plane_backend_egress_policy` aggregate with the same summary members.
This repository has no `/cluster` contract; its shapes are in the pinned owner
OpenAPI (`ClusterStatusCp`, `ConnectedDpNode`, `DataPlaneEgressSummary`,
`DataPlaneEgressPolicy`).

A public-only publisher must recognize `schema_version: 2` and its complete
vocabulary, match its namespace, require `local-data-plane` and `public_only_guaranteed=true`, and
check every serving DP again after replacement/restart. A publisher that cannot
reach every DP's admin API may instead read the CP's `data_plane_attestation`
for its namespace and require `all_connected_public_only_guaranteed=true`
together with a count of distinct `node_id` values in `data_planes` that reaches
the number of data-plane processes it expects for the namespace. Each Edge DP
process reports its own random `node_id`; `connected_data_planes` counts
streams, so a reconnect overlap can double-count one process. An absent
object, an unknown attestation status or an empty set blocks publication. Missing/unknown
versions, labels or fields, authorization failure, unserved/CP-only scopes and
weaker policy block publication. Unknown values grant no known meaning or
permission. This is loaded-policy metadata, not external firewall attestation,
DNS ownership, a socket test or new enforcement on any outbound path. Existing
enforcement-path limitations in the owner's configuration docs remain applicable.
