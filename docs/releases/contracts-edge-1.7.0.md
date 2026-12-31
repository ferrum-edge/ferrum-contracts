# contracts-edge-1.7.0 release record

`contracts-edge-1.7.0` holds the contracts for Ferrum Edge `v1.7.0`. No schema major is
added or changed, and no vocabulary value or meaning text changes. One generated plugin
schema accepts one more value and has it in a default. No configuration schema change is
breaking. Edge's AI plugins can refuse requests and answers that `v1.6.0` accepted: see
[plugin-config-admission.md](../plugin-config-admission.md#edge-v170-admission-and-config-changes).
The tag is the merge commit of its release PR. The
[GitHub release](https://github.com/ferrum-edge/ferrum-contracts/releases/tag/contracts-edge-1.7.0)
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

Edge `v1.7.0` points to `4b510626b22ca87b3625f7d3db5a550a617899a8`, the merge
commit of Edge PR #8481 on Edge `main`. It is a minor release, dated
2026-12-31. Edge's assets, checksums, signed container indices,
provenance, SBOMs and application qualification belong to the
[Edge `v1.7.0` release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v1.7.0).
Every owner source used here is read directly from the Edge repository at that
commit and compared with `v1.6.0`
(`2c97e5870c91b6bef1e553496b6722a6fdb5f832`).

The tagged `openapi.yaml` has SHA-256
`866ca3b1bc55f23c66fda380393d06333cf0f3826022944eea4aeb750a712aa4` and
`info.version: 1.7.0`. No diagnostic, conditional-backup, egress or deployment
component changes.

## Vocabulary and schema refresh

All eight vocabularies set `edge_release: "v1.7.0"` and repin every Edge source
entry to `ref: "v1.7.0"` and
`commit: "4b510626b22ca87b3625f7d3db5a550a617899a8"`. Values observed in other
products retain those products' recorded provenance.

- **Plugin catalog** (`vocabularies/plugin-catalog.json`): the 82 plugins, two removed
  plugins, phases, priorities, protocols, failure policies and config requirements are
  unchanged. `config_schema_document` repins to the Edge `v1.7.0` `openapi.yaml`, and a
  provenance note records the two changes behind the pointers.
- **The other seven vocabularies** are unchanged in content.
- **Edge `main`**: `main_branch_delta` in the three files that carry it names Edge
  `main` `4b510626b22ca87b3625f7d3db5a550a617899a8` and lists no changes.
- **Canonical schemas with Edge provenance**:
  - `diagnostic-ref` v1 stays frozen with SHA-256
    `11508c19f571b57be7e755b5f17409ebc73cd270debd015d1a4ea49a37950520`.
  - `admin-conditional-snapshot` v1, `admin-deployment-snapshot` v2,
    `admin-deployment-mutation-acknowledgement` v1, `backend-egress-policy` v2
    and `vocabulary-backend-egress-policy` v2 keep their wire shapes and repin
    their Edge provenance.
  - The three legacy v1 majors are byte-identical to `contracts-edge-1.6.0`.
- **Non-Edge owner contracts and fixtures**: Anvil's `diagnostic-finding` v1,
  GitForgeOps's `gitforgeops-resource` v1, Alloy's `diagnostic-report` v1,
  `service-manifest` v1 and qualification file, and every fixture are
  byte-identical to `contracts-edge-1.6.0`.

## Owner configuration compatibility check (`v1.6.0` to `v1.7.0`)

All 82 `plugin-config-schemas/` files and all five `resource-schemas/` files were
compared per [release-process.md](../release-process.md#after-an-edge-release).

**Breaking changes**: none.

**Compatible change**, also in `PluginConfigCreate`:

- `ai_semantic_firewall` `extraction.response_json_paths` accepts
  `$.candidates[*].groundingMetadata`, the sources of a Gemini or Vertex answer. `v1.6.0`
  refuses this path.

**Changed default**:

- The default list of the same setting has this path too, so an instance without a list of
  its own reads these sources and sends them to its embedding provider.

**Description text change**: `ai_request_guard` `max_prompt_characters`, also in
`PluginConfigCreate`.

The other 84 generated files change only `$id`, the top-level `description` provenance text
and `x-generated.source`.

The Rust-only rules listed in
[`resource-schemas/README.md`](../../resource-schemas/README.md#rules-that-are-not-in-these-schemas)
are unchanged.

## Edge `v1.7.0` runtime changes for contract consumers

These are owner runtime changes, not schema or vocabulary changes. `v1.7.0` changes only AI
plugins. It refuses no configuration that `v1.6.0` accepted, but the plugins can refuse
requests and answers that `v1.6.0` let through. The full list is in
[plugin-config-admission.md](../plugin-config-admission.md#edge-v170-admission-and-config-changes).
The main items:

- `ai_response_guard` and `ai_semantic_firewall` read the sources that Anthropic, Bedrock and
  Gemini answers cite, and the input and results of tools that Google runs.
- `ai_prompt_shield`, `ai_semantic_firewall` and `ai_request_guard` read more of an earlier
  answer that a client sends back in a request.
- `ai_tool_governor` governs the calls of custom tools of the OpenAI Responses API, so a
  policy with `default_action: deny` needs a key for each such tool. It refuses a streamed
  call that gets more input after its end.
- No Admin API rule changes. `v1.7.0` adds no setting and no database migration. An upgrade
  from `v1.4.0` or earlier still applies the migration of `v1.5.0`.
- The ConfigSync protocol revision stays 12 and the build identity becomes
  `1.7.0+configsync.r12`, so `1.6.0` and `1.7.0` control and data planes refuse to
  sync and are upgraded together. `MeshSubscribe` refuses a peer on another
  major.minor version, so `1.6.0` and `1.7.0` mesh peers are upgraded together too.

## Source paths

The Edge source paths listed in
[`contracts-edge-1.0.0`](contracts-edge-1.0.0.md#source-paths-and-fixtures) are
read at `4b510626b22ca87b3625f7d3db5a550a617899a8`. Of the sources behind the
contracts, only `openapi.yaml` and `docs/plugins.md` differ from `v1.6.0`. The changes in
`docs/plugins.md` concern the text that AI plugins read.

## Validation and adoption

GitHub-hosted `Validate contracts` is the schema, fixture, cross-reference,
qualification, generated-schema and pinned-OpenAPI conformance gate. Consumers
adopting Edge `v1.7.0` pin `contracts-edge-1.7.0` and update the assertions
listed in
[adoption.md](../adoption.md#consumer-test-changes-at-the-next-re-pin).
