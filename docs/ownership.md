# Ownership

This repository holds contracts that more than one Ferrum product reads or
writes. It does not own their meaning. Each contract has one owning product,
and that product's source code is the source of truth. The copy here is the
reviewed, versioned form that the consumers pin.

## Where each side is checked

- **Consumers.** Anvil, Alloy, Nexus, Foundry and GitForgeOps each vendor the
  files they use, a subset of a tagged release, and compare them with their
  `PIN` in their own CI ([consumer-pins.md](consumer-pins.md#required-checks)).
- **Edge.** Edge is the producer. It vendors nothing and has no `PIN`, so no
  Edge check compares its source with this repository. Its pull request
  template asks for the matching contracts update.
- **This repository.** The `Validate contracts` workflow checks the plugin
  catalog and the generated schemas against the `openapi.yaml` of the Edge
  release that the catalog pins, not against later Edge changes. The other Edge
  values are read again from Edge's source at each Edge release
  ([release-process.md](release-process.md#after-an-edge-release)).
- **Edge `main`.** Between releases, the consumers' scheduled checks compare
  what each consumer relies on with Edge `main`
  ([consumer-pins.md](consumer-pins.md#checking-against-edge-main)).

## Rules

1. **Edge owns the gateway vocabularies.** `ErrorClass`, the `X-Gateway-Error`
   tokens, the gateway-owned headers, the `provisioned-by` attribution rules
   and the plugin catalog change only when Ferrum Edge changes them. Edge also
   owns conditional snapshot/restore semantics and backend egress metadata,
   including its versioned classifier and process/enforcement scope labels,
   and deployment-v1 original authority, partial mutation and acknowledgement.
2. **Each product owns its own schemas.** Anvil owns `DiagnosticFinding`, Alloy
   owns `diagnostic_report` and `service_manifest`, GitForgeOps owns its
   resource file envelope, and Edge owns `diagnostic_ref`.
3. **Changes land by pull request here.** The owner changes its code first (or
   in the same release), then opens a PR here that updates the schema or
   vocabulary, its fixtures, its `provenance`, and `CHANGELOG.md`. A PR that
   changes a contract without a matching owner commit is not merged.
4. **Consumers do not edit a contract to fit their code.** A consumer that
   needs a change asks the owner, in the owner's repository.
5. **Provenance is mandatory.** Every schema owned by another repository has
   `x-contract.provenance` and every vocabulary has `provenance`: owner
   repository, path, and the full commit SHA the content was read from. CI
   enforces the schema rule. The `vocabulary-*` schemas describe the shape of
   files this repository owns; they carry provenance only where they also
   transcribe owner content (`vocabulary-backend-egress-policy`). Fixture
   provenance is in [fixtures/README.md](../fixtures/README.md).

## Contracts and owners

| Contract | File here | Owner | Source of truth | Status |
|---|---|---|---|---|
| Gateway error vocabulary (`ErrorClass`, `X-Gateway-Error`) | `vocabularies/gateway-errors.json` | ferrum-edge | `src/retry.rs`, `docs/error_classification.md` | implemented |
| Gateway-owned headers | `vocabularies/gateway-headers.json` | ferrum-edge | `src/proxy/headers.rs`, `src/proxy/mod.rs`, `src/plugins/mod.rs` (`RequestContext` identity accessors), `src/plugins/mesh/{spiffe_identity,ext_authz}.rs`, `docs/plugins.md`, `docs/admin_api.md`, `openapi.yaml` | implemented; v1.0.0 adds managed TLS/ACME `ETag`/`If-Match` and forwarded-client header consistency |
| `provisioned-by` label and `X-Ferrum-Provisioned-By` | `vocabularies/provisioned-by.json` | ferrum-edge | `src/admin/provisioning.rs`, `docs/admin_api.md` | implemented |
| Plugin catalog index | `vocabularies/plugin-catalog.json` | ferrum-edge | `src/plugins/mod.rs`, `src/plugins/builtin_parity.rs`, `openapi.yaml` | implemented |
| Plugin config sensitivity | `vocabularies/plugin-config-sensitivity.json` | ferrum-edge | `src/admin/plugin_config_projection.rs` (`PLUGIN_SENSITIVITY_SCHEMAS`, `KAFKA_SAFE_PRODUCER_PROPERTIES`), `src/plugins/utils/metadata_redaction.rs` (placeholders) | implemented; tables read by Foundry and GitForgeOps, placeholders also by Nexus and Alloy |
| Reserved header names | `vocabularies/reserved-header-names.json` | ferrum-edge | `src/plugins/correlation_id.rs` (`RESERVED_HEADER_NAMES`) | implemented; read by Nexus |
| MCP OpenAPI bridge admission (`x-ferrum-mcp`) | `vocabularies/mcp-openapi-bridge.json` | ferrum-edge | `src/admin/api_specs/extractor.rs` (`X_FERRUM_MCP_*`), `src/plugins/mcp_openapi_bridge.rs` (bounds, `ANNOTATION_KEYS`, `RESERVED_BRIDGE_HEADER_*`) | implemented; read by Alloy |
| `ferrum.diagnostic_ref.v1` | `schemas/diagnostic-ref/v1.schema.json` | ferrum-edge | `openapi.yaml` (`DiagnosticRefLookup`), `src/diagnostic_ref.rs` | released in Edge v0.9.9; v0.9.17 adds the mirrored `loop_detected` vocabulary token within v1; raw rejection phases stay open labels; re-checked unchanged through v1.6.0 with frozen canonical bytes |
| Conditional backup metadata | `schemas/admin-conditional-snapshot/v1.schema.json` | ferrum-edge | `openapi.yaml` (`ConditionalBackupMetadata`, `ResourceETagMap`), `src/admin/conditional_snapshots.rs`, `preconditions.rs`, `backup.rs` | released in Edge v0.9.11; wire shape unchanged through v1.6.0 |
| Backend egress policy response and vocabulary | `schemas/backend-egress-policy/v1.schema.json`, `v2.schema.json`, `vocabularies/backend-egress-policy.json` | ferrum-edge | `openapi.yaml` (`BackendEgressPolicyResponse`, `DataPlaneEgressAttestation`), `src/admin/backend_egress_policy.rs`, `src/grpc/backend_egress_attestation.rs`, `src/config/env_config.rs` | v1 emitted by Edge v0.9.11 and v0.9.12, [legacy](versioning.md#legacy-majors); v2 released in Edge v0.9.13, with optional CP `data_plane_attestation` from v0.9.14; shape unchanged through v1.6.0; v1.2.0 [classifies one more host](admin-contracts.md#edge-v120-admin-rules) as `private-reserved` |
| Deployment snapshot | `schemas/admin-deployment-snapshot/v1.schema.json`, `v2.schema.json` | ferrum-edge | `openapi.yaml` (`DeploymentSnapshot`, `StoredContentDigest`), `src/admin/deployment_mutations.rs`, `src/config/deployment_mutation.rs`, `db_backend.rs`, `db_loader.rs`, `mongo_store.rs` | v1 emitted by Edge v0.9.12, [legacy](versioning.md#legacy-majors); v2 released in Edge v0.9.13; v0.9.17 derives inspection lists from canonical evidence; shape retained through v1.6.0 |
| Deployment mutation acknowledgement | `schemas/admin-deployment-mutation-acknowledgement/v1.schema.json` | ferrum-edge | `openapi.yaml` (`DeploymentMutationAcknowledgement`, `NamespaceSnapshotTooLarge`), `src/admin/deployment_mutations.rs`, `src/config/deployment_mutation.rs` | released in Edge v0.9.12; shape unchanged through v1.6.0; v0.9.14 narrows the `durable: unknown` outcome; v1.2.0 answers `durable: not_started` on standalone MongoDB |
| `DiagnosticFinding` | `schemas/diagnostic-finding/v1.schema.json` | ferrum-anvil | `contracts/schemas/DiagnosticFinding.schema.json` (generated from Rust) | implemented; re-checked unchanged at Anvil `anvil-v1.1.0` |
| `ferrum.diagnostic_report` v1 | `schemas/diagnostic-report/v1.schema.json` | ferrum-alloy | `contracts/diagnostics/diagnostic-report.v1.schema.json` | implemented in Alloy; EXISTING shared v1 since `contracts-edge-0.9.11`; first released in Alloy `v0.1.0`, unchanged through Alloy `v1.1.0` |
| `ferrum.service_manifest` v1 | `schemas/service-manifest/v1.schema.json` | ferrum-alloy | `crates/ferrum-alloy-edge/src/manifest.rs` | implemented; EXISTING shared v1 since `contracts-edge-0.9.11`; first released in Alloy `v0.1.0`, unchanged through Alloy `v1.1.0` |
| GitForgeOps resource file envelope (`kind` + `spec`) | `schemas/gitforgeops-resource/v1.schema.json` | ferrum-edge-git-forge-ops | `src/config/schema.rs` (`Resource`), `src/config/strict.rs` | implemented; refreshed at GitForgeOps `v1.1.0` |

Owner implementation, shared freeze and publication are separate facts. Both
Alloy contracts have `x-contract.status: implemented` and **EXISTING** shared v1
status since `contracts-edge-0.9.11`. That
status did not release Alloy. Alloy first released both owner sources from Git
in `v0.1.0` (a lightweight tag on `c949978d7e90be33bac6a16e23744bcdd4ee3924`),
so their provenance retains `ref: v0.1.0`, `availability: released`, with the
qualified owner commit `81cbb410d34ff5fba1f3d54cfd2e7ebccaed397e` kept in
`x-contract.coordinated_release`. Alloy has since released `v1.0.0`
(`d95e7aecd526c8973be7b1369519c342b086b3bf`, Git-only) and `v1.1.0`
(`ed228498aac649a0c8ca92a7a3e0d53e8a4fe954`, 2026-12-07), with both v1 wire
contracts unchanged; from `v1.1.0` (`ferrum-alloy#375`, owner decision
2026-12-05), Alloy's five library and CLI crates (`ferrum-alloy`,
`ferrum-alloy-telemetry`, `ferrum-alloy-edge`, `ferrum-alloy-diagnostics` and
`ferrum-alloy-cli`) have `publish = true` and are published to crates.io.
Diagnostic-report pairing covers every description outside `$id`/`x-contract`,
so the copy keeps the owner's historical PROPOSED wording; current shared status
is recorded in `x-contract`. The manifest schema is a transcription of owner
code, with documented post-default/cross-field limits, not an owner-exported
schema. Release and consumer evidence: [releases/](releases) (from
`contracts-edge-1.0.0` onward; pre-1.0 release records remain at their
immutable Git tags and GitHub releases) and [adoption.md](adoption.md).

The Edge admin artifacts check metadata syntax/shape and owner-derived egress
invariants. [HTTP/runtime semantics](admin-contracts.md) and the
[deployment-v1 protocol](deployment-contracts.md), including credential
verification, audit admission, snapshot coherence, lease fences and serving-DP
checks, remain the owning implementation's responsibility; schema conformance
alone grants no authorization or enforcement attestation.

Consumer fixture tests or previews do not automatically promote schema
metadata, freeze v1 or publish a contracts tag. Root's accepted coordinated
metadata decision is recorded in the published release with owner provenance and
consumer evidence. Future contract changes require fixture review and owner
approval under the rules above.
All contracts follow [versioning.md](versioning.md), and every change is
recorded in `CHANGELOG.md`; published tags remain immutable.

The vocabulary schemas (`schemas/vocabulary-*`) describe the shape of the
vocabulary files. This repository owns those shapes; the values inside the
vocabularies belong to Edge.

## Reviewers

A contract PR needs approval from a maintainer of the owning product. A PR
that changes the validation workflow or `ci/` needs approval from a
maintainer of this repository.

Today the org has one maintainer, so `.github/CODEOWNERS` maps every path to
@jeremyjpj0916. When per-product teams exist, replace that line with one
entry per contract file (for example `schemas/diagnostic-finding/` to the
Anvil team, `vocabularies/` to the Edge team) and keep `ci/` and
`.github/` with this repository's maintainers.

## Branch protection

`main` requires:

- the status check **`Schemas, fixtures and vocabularies`** (the only job of
  the `Validate contracts` workflow, `.github/workflows/validate.yml`), and
- no approving reviews (ruleset 24239605; the repository is solo-maintained).

Changes land by pull request with all review threads resolved; force-push and
deletion are blocked. Ruleset 24979475 also requires the `validate.yml`
workflow from `main` to run (renaming or moving that file needs a ruleset
update).

If the job is renamed, update the required check in the same PR.
