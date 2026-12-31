# Adoption

All five consumer repositories pin published contracts releases. The table
below records the `PIN` on each consumer's `main` as verified on 2026-12-31,
at the full commit listed: every `PIN` names a signed annotated
`contracts-edge-*` tag and that tag's commit, and every vendored file each
lists (298 rows across five `PIN` files) hash-matches the pinned tag. A
consumer's re-pin PR changes only its own `PIN`; this table is re-verified at
the next contracts release or adoption review rather than edited for each
consumer PR, so between verifications the consumer's
`contracts/ferrum-contracts/PIN` on `main` is authoritative.
Consumer qualification is scoped to the files and behavior actually checked.
The proposal and adoption work tracked by
[ferrum-edge/.github#4](https://github.com/ferrum-edge/.github/issues/4) is
complete; that issue is closed. The later Alloy consumer work tracked by
[ferrum-alloy#27](https://github.com/ferrum-edge/ferrum-alloy/issues/27) is
complete; that issue closed on 2026-10-06.

| Repository | Commit read (consumers: `main`, verified 2026-12-31; Edge: `v1.7.0` release commit) | Pinned tag on that commit |
|---|---|---|
| ferrum-edge | `4b510626b22ca87b3625f7d3db5a550a617899a8` | producer: `v1.7.0` source; maps to [`contracts-edge-1.7.0`](releases/contracts-edge-1.7.0.md); historical `v1.6.0` (`2c97e5870c91b6bef1e553496b6722a6fdb5f832`) maps to [`contracts-edge-1.6.0`](releases/contracts-edge-1.6.0.md) at `844e283df52724a5ca98255224d44b702e5bc9ac`; historical `v1.5.0` (`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`) maps to [`contracts-edge-1.5.0`](releases/contracts-edge-1.5.0.md) at `80d0953bc4bc35a27a6a1c84fd8b2db7ae4cdce1`; historical `v1.4.0` (`51db83be5d135b3d0351914a5555d52622a98865`) maps to [`contracts-edge-1.4.0`](releases/contracts-edge-1.4.0.md) at `8f10c57c3293cae0a578bc73a908a60deaeea2f6`; historical `v1.3.0` (`31b54427a73511f4702121b35bbc8f4b194f2718`) maps to [`contracts-edge-1.3.0`](releases/contracts-edge-1.3.0.md) at `33e9ca2d530faca2a30895f0fa1908b16701b23b`; historical `v1.2.1` (`39f4422d16d24aac8e246648900b9c58b72f1d1d`) maps to [`contracts-edge-1.2.1`](releases/contracts-edge-1.2.1.md) at `3566db430163a24b4ec45b6f536f1d6592cdac85`; historical `v1.2.0` (`409d89d65fa3df52f014e669d43735337dbd9865`) maps to [`contracts-edge-1.2.0`](releases/contracts-edge-1.2.0.md) at `119cafd9bb306fb0bad461cd97b5189134538935`; historical `v1.1.1` (`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`) maps to [`contracts-edge-1.1.1`](releases/contracts-edge-1.1.1.md) at `10dd907b8051372b69cac1e699ba6bada4ac8688`; historical `v1.1.0` (`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`) maps to [`contracts-edge-1.1.0`](releases/contracts-edge-1.1.0.md) at `d773575ae688a5c66f5a0b36949c52700d8a871c`; historical `v1.0.1` (`a2974b9f1594de32fec3722612f899946486a8ab`) maps to [`contracts-edge-1.0.1`](releases/contracts-edge-1.0.1.md) at `fe3d0661d5262fb920fe44c481b73f1bd1c5df7d`; historical `v1.0.0` (`300d8d064e2ebf2e1d729978f696b0d132884576`, no binary/container release due to macOS runner timeouts) maps to [`contracts-edge-1.0.0`](releases/contracts-edge-1.0.0.md) at `cb6e2953c989e6be9e83ff40692b95ad5b4a48d5`; historical `v0.9.21` (`f9915358c8032214f4034a17c28cdf72d14006c3`) maps to `contracts-edge-0.9.21` at `92d8da5be93ea1ece9f47729b1f7aa10ae8a7c3f`; `v0.9.20` (`e4a606a00352674daaef08636e3e359e6c48ba18`) maps to `contracts-edge-0.9.20` at `39da322083044c2e92617209e62983c92387f0ad`; `v0.9.19` (`510ce7121c3d9754110d330a30a3bd9b7a7b278e`) maps to `contracts-edge-0.9.19` at `d96b0292a0f87647f7552f25e0e5ce1b4ae30f8b`; `v0.9.18` was tagged but never published (no matching Contracts release); `v0.9.17` maps to `contracts-edge-0.9.17`; `v0.9.15` maps to `contracts-edge-0.9.15` at `6fb64c5dc2e014204c17609fc717d976f3b4589e`; `v0.9.14` (`9bd4d5f9caa4ebe8f0ea13e76d8a6e2172eaca7d`) maps to `contracts-edge-0.9.14` at `ddbdd845733b7046c4393ac951011dafb774db33`; `v0.9.13` (`9b83115de7ec23ab51ec4feae6bed65e596db425`) maps to `contracts-edge-0.9.13`; `v0.9.12` (`0d917701b63ef38210c49df830f48cf0457cbc7d`) maps to published `contracts-edge-0.9.12` at `31f0a21d707795be293d15837c2f77c3d84219d8`; historical `v0.9.11` mapping is `contracts-edge-0.9.11` |
| ferrum-anvil | `4bc8444df8cf3b3b2b2f5b5f4d221e27998a328e` | [`PIN`](https://github.com/ferrum-edge/ferrum-anvil/blob/4bc8444df8cf3b3b2b2f5b5f4d221e27998a328e/contracts/ferrum-contracts/PIN): `contracts-edge-1.6.0` (49 rows) |
| ferrum-alloy | `e3ee933debffdfc34a2818dddef43e9e8038f1bf` | [`PIN`](https://github.com/ferrum-edge/ferrum-alloy/blob/e3ee933debffdfc34a2818dddef43e9e8038f1bf/contracts/ferrum-contracts/PIN): `contracts-edge-1.6.0` (35 rows), `edge_version=v1.6.0` |
| ferrum-nexus | `b055ae5a71601ae84080957fa3ba19ae193ed171` | [`PIN`](https://github.com/ferrum-edge/ferrum-nexus/blob/b055ae5a71601ae84080957fa3ba19ae193ed171/contracts/ferrum-contracts/PIN): `contracts-edge-1.6.0` (157 rows), the service-manifest set included |
| ferrum-foundry | `0f61f9b5df48cc2d4961f03d55ce40f6b57bd008` | [`PIN`](https://github.com/ferrum-edge/ferrum-foundry/blob/0f61f9b5df48cc2d4961f03d55ce40f6b57bd008/contracts/ferrum-contracts/PIN): `contracts-edge-1.6.0` (39 rows) |
| ferrum-edge-git-forge-ops | `246a791cd96532822f2775b201286fc67fcb7e00` | [`PIN`](https://github.com/ferrum-edge/ferrum-edge-git-forge-ops/blob/246a791cd96532822f2775b201286fc67fcb7e00/contracts/ferrum-contracts/PIN): `contracts-edge-1.6.0` (18 rows), `edge_version=v1.6.0` |

On 2026-12-31 all five consumers pin `contracts-edge-1.6.0` (tag commit
`844e283df52724a5ca98255224d44b702e5bc9ac`). A tag pin does not imply
consumption of every file in that tagged release, nor a qualified admin or
publisher integration.

### Consumer test changes at the next re-pin

A consumer that still pins `contracts-edge-1.1.x` first needs the
[changes for `contracts-edge-1.2.0`](https://github.com/ferrum-edge/ferrum-contracts/blob/contracts-edge-1.2.0/docs/adoption.md#consumer-test-changes-at-the-next-re-pin),
which add vocabulary values.

A consumer that still pins `contracts-edge-1.2.x` first needs the
[changes for `contracts-edge-1.3.0`](https://github.com/ferrum-edge/ferrum-contracts/blob/contracts-edge-1.3.0/docs/adoption.md#consumer-test-changes-at-the-next-re-pin),
which add two optional plugin keys and update two error-class meanings.

A consumer that still pins `contracts-edge-1.3.x` first needs the
[changes for `contracts-edge-1.4.0`](https://github.com/ferrum-edge/ferrum-contracts/blob/contracts-edge-1.4.0/docs/adoption.md#consumer-test-changes-at-the-next-re-pin),
which update three error-class meanings.

A consumer that still pins `contracts-edge-1.4.x` first needs the
[changes for `contracts-edge-1.5.0`](https://github.com/ferrum-edge/ferrum-contracts/blob/contracts-edge-1.5.0/docs/adoption.md#consumer-test-changes-at-the-next-re-pin),
which only move the pin.

A consumer that still pins `contracts-edge-1.5.x` first needs the
[changes for `contracts-edge-1.6.0`](https://github.com/ferrum-edge/ferrum-contracts/blob/contracts-edge-1.6.0/docs/adoption.md#consumer-test-changes-at-the-next-re-pin),
which add three phases to the plugin catalog.

Moving from `contracts-edge-1.6.0` to `contracts-edge-1.7.0` changes no schema
major, no vocabulary value and no fixture. What changes:

- the pinned tag and commit, every vocabulary's `edge_release` and every Edge
  provenance `ref`/`commit` that tracks the current release (`v1.7.0`,
  `4b510626b22ca87b3625f7d3db5a550a617899a8`; the frozen `diagnostic-ref` v1 and the
  legacy majors keep theirs), and so the digest of every vendored vocabulary;
- the plugin catalog's `description`, one provenance note and
  `config_schema_document` (`openapi.yaml` SHA-256
  `866ca3b1bc55f23c66fda380393d06333cf0f3826022944eea4aeb750a712aa4`);
- two generated schemas (`ai_semantic_firewall` and `PluginConfigCreate`) accept one more
  path and have it in a default, and the description of one `ai_request_guard` setting
  changes. No consumer vendors these files;
- `edge_availability` in the four Edge-owned admin and egress schemas, and
  `main_branch_delta`, now anchored to Edge `main`
  `4b510626b22ca87b3625f7d3db5a550a617899a8`.

A product that copies Edge rules or defaults compares its copy of the
`ai_semantic_firewall` `extraction.response_json_paths` list with
[plugin-config-admission.md](plugin-config-admission.md#edge-v170-admission-and-config-changes).
A consumer re-pins when it moves its own qualification to Edge `v1.7.0`. Its
Edge-release qualification files (container digests, compatibility records, catalogs,
OpenAPI drift markers and release baselines) move in the same change. The table
records the tests and snapshots on each consumer's `main` (commits above, checked on
2026-12-31) that assert the current pin or Edge provenance:

| Consumer | Test | Change at re-pin |
|---|---|---|
| ferrum-alloy | `crates/ferrum-alloy-edge/tests/pairing.rs`, `crates/ferrum-alloy-edge/src/contract.rs`, `contracts/diagnostics/diagnostic-report.v1.schema.json`, `crates/ferrum-alloy-cli/tests/cli.rs`, `crates/ferrum-alloy-edge/tests/export.rs` and `contracts/fixtures/manifests/*.edge.yaml` | Update the asserted `pin.tag` and `pin.commit`, the local schema's `contracts_tag` and `contracts_commit`, the Edge release literals and the generated snapshots when `edge_version` moves to `v1.7.0`. |
| ferrum-foundry | `scripts/ferrum-contracts.test.mjs`, `scripts/supported-pairing.test.mjs` and `scripts/edge-source-parity.test.mjs` | Follow [Changing the pairing](https://github.com/ferrum-edge/ferrum-foundry/blob/main/docs/compatibility.md#changing-the-pairing), which also moves the source commits of tables that did not change. Add `contracts-edge-1.7.0` -> `v1.7.0` to the tag map and update `pin.tag`, `pin.commit` and the digests of the three pinned vocabularies. `main_branch_delta.commit` is an Edge `main` commit and equals the release commit only when `main` has not moved. |
| ferrum-nexus | `shared/src/ferrum-contracts.test.ts` and `server/src/test/service-manifest.test.ts` | Update the asserted `PIN` `tag` and `commit`, `CONTRACT_COMMIT` in `server/src/service-manifest/service.ts` and the matching `contract_commit` assertion. |
| ferrum-anvil | `crates/anvil-diagnostics/tests/contracts_adoption.rs` | Update the pinned tag and commit, `edge_version`, the asserted `edge_release` and the Edge provenance. Error-class and token parity runs against the catalogs that `PINNED_RELEASES` names, so a `ferrum-edge-1.7.0` catalog is registered first. |
| ferrum-edge-git-forge-ops | `tests/unit/contracts_tests.rs`, `tests/unit/quickstart_tests.rs` and `tests/fixtures/edge-openapi/resource-fields.json` | Update the asserted `tag`, `commit` and `edge_version`. Moving the Edge baseline also regenerates `resource-fields.json` and updates `release/baseline.json`, `.github/ferrum-edge-checksums.txt`, the Dockerfile gateway stage and `docs/quickstart.md`. |

An earlier snapshot inspected Edge main
`66f25f5f89f1dbd4f7d523f3c57e2ace7f59d017` and published
[v0.9.10](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v0.9.10),
which changed no contract source after v0.9.9 and maps to 0.9.9, with r2 for
the Alloy addition. [Edge #6005](https://github.com/ferrum-edge/ferrum-edge/pull/6005)
merged as `c764084b3b51c3f7ffde268c039688d35e49c553`; its actual unsigned
lightweight `v0.9.11` tag was created at 19:46:47 UTC on 2026-10-04 and maps to
published `contracts-edge-0.9.11`. Release
403215981 was published at 21:26:11 UTC, and all 20 jobs in Release run 37229572280
succeeded by 21:30:12 UTC. Edge's published assets/checksums, image digests and
hosted signature/SLSA/SBOM/ABI facts are recorded in the
[Edge v0.9.11 release](https://github.com/ferrum-edge/ferrum-edge/releases/tag/v0.9.11),
not in these contracts docs.

The current release mapping is [`contracts-edge-1.7.0`](releases/contracts-edge-1.7.0.md),
for Ferrum Edge `v1.7.0` at `4b510626b22ca87b3625f7d3db5a550a617899a8`.
Historical [`contracts-edge-1.6.0`](releases/contracts-edge-1.6.0.md) (at
`844e283df52724a5ca98255224d44b702e5bc9ac`) maps to Edge `v1.6.0` at
`2c97e5870c91b6bef1e553496b6722a6fdb5f832`.
Historical [`contracts-edge-1.5.0`](releases/contracts-edge-1.5.0.md) (at
`80d0953bc4bc35a27a6a1c84fd8b2db7ae4cdce1`) maps to Edge `v1.5.0` at
`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`.
Historical [`contracts-edge-1.4.0`](releases/contracts-edge-1.4.0.md) (at
`8f10c57c3293cae0a578bc73a908a60deaeea2f6`) maps to Edge `v1.4.0` at
`51db83be5d135b3d0351914a5555d52622a98865`.
Historical [`contracts-edge-1.3.0`](releases/contracts-edge-1.3.0.md) (at
`33e9ca2d530faca2a30895f0fa1908b16701b23b`) maps to Edge `v1.3.0` at
`31b54427a73511f4702121b35bbc8f4b194f2718`.
Historical [`contracts-edge-1.2.1`](releases/contracts-edge-1.2.1.md) (at
`3566db430163a24b4ec45b6f536f1d6592cdac85`) maps to Edge `v1.2.1` at
`39f4422d16d24aac8e246648900b9c58b72f1d1d`.
Historical [`contracts-edge-1.2.0`](releases/contracts-edge-1.2.0.md) (at
`119cafd9bb306fb0bad461cd97b5189134538935`) maps to Edge `v1.2.0` at
`409d89d65fa3df52f014e669d43735337dbd9865`.
Historical [`contracts-edge-1.1.1`](releases/contracts-edge-1.1.1.md) (at
`10dd907b8051372b69cac1e699ba6bada4ac8688`) maps to Edge `v1.1.1` at
`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`.
Historical [`contracts-edge-1.1.0`](releases/contracts-edge-1.1.0.md) (at
`d773575ae688a5c66f5a0b36949c52700d8a871c`) maps to Edge `v1.1.0` at
`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`.
Historical [`contracts-edge-1.0.1`](releases/contracts-edge-1.0.1.md) (at
`fe3d0661d5262fb920fe44c481b73f1bd1c5df7d`) maps to Edge `v1.0.1` at
`a2974b9f1594de32fec3722612f899946486a8ab`.
Historical [`contracts-edge-1.0.0`](releases/contracts-edge-1.0.0.md) (at
`cb6e2953c989e6be9e83ff40692b95ad5b4a48d5`) maps to Edge `v1.0.0` at
`300d8d064e2ebf2e1d729978f696b0d132884576`.
Historical `contracts-edge-0.9.21` maps to Edge `v0.9.21` at
`f9915358c8032214f4034a17c28cdf72d14006c3`.
Historical `contracts-edge-0.9.20` maps to Edge `v0.9.20` at
`e4a606a00352674daaef08636e3e359e6c48ba18`.
Historical `contracts-edge-0.9.19` maps to Edge `v0.9.19` at
`510ce7121c3d9754110d330a30a3bd9b7a7b278e`.
Historical `contracts-edge-0.9.17` maps to Edge `v0.9.17` at
`669c574c1d1e88e84dccb26a8159939e6694644d`.
Consumer snapshots below retain their recorded inspection date and exact pins.
Historical `contracts-edge-0.9.15`,
tagged on the merge commit of its release PR, is for Edge `v0.9.15` at
`25b37395ff61bfea0f3ffd189d9011c4984fa755`. `contracts-edge-0.9.14`,
at `ddbdd845733b7046c4393ac951011dafb774db33` (the merge commit of PR #22), is
for Edge `v0.9.14` at `9bd4d5f9caa4ebe8f0ea13e76d8a6e2172eaca7d`.
`contracts-edge-0.9.13`,
also tagged on the merge commit of its release PR, is for Edge `v0.9.13` at
`9b83115de7ec23ab51ec4feae6bed65e596db425`. `contracts-edge-0.9.12` at
`31f0a21d707795be293d15837c2f77c3d84219d8` refreshed all five Edge
vocabularies and the plugin OpenAPI pin and added deployment snapshot and
mutation acknowledgement schemas from released Edge `v0.9.12` at
`0d917701b63ef38210c49df830f48cf0457cbc7d`; that tag was published on 2026-10-05.
Historical 0.9.11 remains at `390edbd5b2485af0988e02f7827fde778d76ae0a`, and
historical r2 remains at `591c73a3f965fdab440c3a76b2707accdf491ba5`.

## Published admin and shared v1 adoption boundary

### contracts-edge-1.7.0 Edge v1.7.0 refresh

`contracts-edge-1.7.0` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.7.0`
(`4b510626b22ca87b3625f7d3db5a550a617899a8`, `openapi.yaml` SHA-256
`866ca3b1bc55f23c66fda380393d06333cf0f3826022944eea4aeb750a712aa4`). It changes no schema major,
vocabulary value or fixture. `ai_semantic_firewall` accepts one more path and has it in its
default; no configuration schema change is breaking. At runtime, the AI plugins read more text
and can refuse requests and answers that Edge `v1.6.0` accepted: see
[plugin-config-admission.md](plugin-config-admission.md#edge-v170-admission-and-config-changes).
Consumers adopting Edge `v1.7.0` pin `contracts-edge-1.7.0` and update the assertions
listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.6.0 Edge v1.6.0 refresh

`contracts-edge-1.6.0` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.6.0`
(`2c97e5870c91b6bef1e553496b6722a6fdb5f832`, `openapi.yaml` SHA-256
`9fc22497782a392b0f22697671780485f25dde34f599c8668f6de7aa0f826b40`). It changes no schema major or
fixture. It adds three phases to the plugin catalog. Six generated schemas change; the
narrower `mesh_authz` patterns are breaking. Edge's changes, including what it newly
refuses, are in
[plugin-config-admission.md](plugin-config-admission.md#edge-v160-admission-and-config-changes)
and [admin-contracts.md](admin-contracts.md#edge-v160-admin-rules). Consumers
adopting Edge `v1.6.0` pin `contracts-edge-1.6.0` and update the assertions
listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.5.0 Edge v1.5.0 repin

`contracts-edge-1.5.0` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.5.0`
(`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`, `openapi.yaml` SHA-256
`dc1303e9fb008bc615da53fc049978b4ceb76c1ee52bf4590e50f03066b3939b`) with no
schema major, vocabulary value, fixture or generated-rule change relative to
`contracts-edge-1.4.0`. Edge's changes are in
[plugin-config-admission.md](plugin-config-admission.md#edge-v150-admission-and-config-changes)
and [admin-contracts.md](admin-contracts.md#edge-v150-admin-rules). Consumers
adopting Edge `v1.5.0` pin `contracts-edge-1.5.0` and update the assertions
listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.4.0 Edge v1.4.0 refresh

`contracts-edge-1.4.0` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.4.0`
(`51db83be5d135b3d0351914a5555d52622a98865`, `openapi.yaml` SHA-256
`c45256e3a74d1bd97105ac03a9005ef12f11eb46bf0ffb2946052477ff818823`). It
changes no schema major, vocabulary value, fixture or generated rule. It updates the
meaning texts of three error classes. Edge's changes, including what it newly
refuses, are in
[plugin-config-admission.md](plugin-config-admission.md#edge-v140-admission-and-config-changes)
and [admin-contracts.md](admin-contracts.md#edge-v140-admin-rules). Consumers
adopting Edge `v1.4.0` pin `contracts-edge-1.4.0` and update the assertions
listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.3.0 Edge v1.3.0 refresh

`contracts-edge-1.3.0` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.3.0`
(`31b54427a73511f4702121b35bbc8f4b194f2718`, `openapi.yaml` SHA-256
`626f9dfd48c9038c504927e7b9142760f246be38ad3bdceb6bc7074edb57fd39`). It
changes no schema major, vocabulary value or fixture. It adds two optional plugin
keys and updates the meaning texts of two error classes. Edge's changes,
including the messages it newly refuses, are in
[plugin-config-admission.md](plugin-config-admission.md#edge-v130-admission-and-config-changes)
and [admin-contracts.md](admin-contracts.md#edge-v130-admin-rules). Consumers
adopting Edge `v1.3.0` pin `contracts-edge-1.3.0` and update the assertions
listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.2.1 Edge v1.2.1 repin

`contracts-edge-1.2.1` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.2.1`
(`39f4422d16d24aac8e246648900b9c58b72f1d1d`, `openapi.yaml` SHA-256
`e33a3611b0042510d89f1966f6d5a66d300fc0924bf8852ff5d9829e529ce52b`) with no
schema major, vocabulary value, fixture or wire-shape change relative to
`contracts-edge-1.2.0`. The Edge runtime fixes are in
[plugin-config-admission.md](plugin-config-admission.md#edge-v121-admission-and-config-changes).
Consumers adopting Edge `v1.2.1` pin `contracts-edge-1.2.1` and update the
assertions listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.2.0 Edge v1.2.0 refresh

`contracts-edge-1.2.0` moves all eight vocabularies, the five Edge-provenanced
schemas, all 82 `plugin-config-schemas/` files and all five `resource-schemas/`
files to Edge `v1.2.0` (`409d89d65fa3df52f014e669d43735337dbd9865`, `openapi.yaml` SHA-256
`95d5f304aa8a7293b45e73d4be30a03f49ebc57a452f6afc5949f0bb4287a52b`). It adds values within the existing majors and lists
two breaking changes in Edge's configuration schemas; see the
[release record](releases/contracts-edge-1.2.0.md). Consumers adopting Edge
`v1.2.0` pin `contracts-edge-1.2.0`, follow
[plugin-config-admission.md](plugin-config-admission.md#edge-v120-admission-and-config-changes)
and [admin-contracts.md](admin-contracts.md#edge-v120-admin-rules), and update
the assertions listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.1.1 Edge v1.1.1 repin and product refresh

`contracts-edge-1.1.1` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.1.1`
(`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`, `openapi.yaml` SHA-256
`b14909f8f08ba870604110248db9fc1561e7db624b9198c3fe2318d4dfac0c4b`) with zero
Edge schema, vocabulary value or description-text changes relative to
`contracts-edge-1.1.0`. It also syncs `main_branch_delta` anchors to Edge
`main` `ab8e260f3028450d6dbb025235ab663b8df7e603`, refreshes Anvil
(`anvil-v1.1.0`) and GitForgeOps (`v1.1.0`) owner schema provenance, and adds
optional `MeshConfig.spec.virtual_service_http_routes` (`type: "array"`) to
`schemas/gitforgeops-resource/v1.schema.json` with a new invalid fixture.
Consumers adopting Edge `v1.1.1` pin `contracts-edge-1.1.1` and update the
assertions listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.1.0 Edge v1.1.0 repin

`contracts-edge-1.1.0` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.1.0` (`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`,
`openapi.yaml` SHA-256
`91352fd2cd92ed8bc0158ae6f2d8700466e2e1332537212e4f0824b79de5b754`) with no
schema major, vocabulary value or wire-shape change relative to
`contracts-edge-1.0.1`. Consumers adopting Edge `v1.1.0` pin
`contracts-edge-1.1.0`, follow the `v1.1.0` runtime refusals in
[plugin-config-admission.md](plugin-config-admission.md#edge-v110-admission-and-config-changes)
(send each query credential once; treat an `ai_rate_limiter` `400` as
terminal) and the credential descriptions in
[admin-contracts.md](admin-contracts.md#edge-v110-consumer-credential-descriptions),
and update the assertions listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin).

### contracts-edge-1.0.1 Edge v1.0.1 repin

`contracts-edge-1.0.1` repins all eight Edge vocabularies, the five
Edge-provenanced schemas, all 82 `plugin-config-schemas/` files and all five
`resource-schemas/` files to Edge `v1.0.1`
(`a2974b9f1594de32fec3722612f899946486a8ab`, `openapi.yaml` SHA-256
`f8f157402d2a01d3085e05e3d0be964ad66c4771616613b1c9804b6eeb8a5adf`) with zero
contract schema or vocabulary behavior changes relative to
`contracts-edge-1.0.0`. Consumers adopting the `1.0` Edge line pin
`contracts-edge-1.0.1` directly and follow the `1.0` contract rules and
re-pin test updates documented below.

### contracts-edge-1.0.0 stable release, generated schemas and Edge v1.0.0 refresh

`contracts-edge-1.0.0` pins Edge `v1.0.0` `openapi.yaml`
(`489a5b735819f674fa7f807e0f47095e2137a2104983c2d5bb5b9c34cbfcf6db`) and begins
the [`contracts-edge-1.*` stability promise](versioning.md#stability-promise-for-contracts-edge-1).
In addition to refreshing all eight Edge vocabularies, the four current
Edge-owned admin/egress schemas and the Contracts-owned
`vocabulary-backend-egress-policy` v2 schema, it ships the standalone
`plugin-config-schemas/` (82 files), `resource-schemas/` (5 files),
`vocabularies/plugin-config-sensitivity.json`,
`vocabularies/reserved-header-names.json`, `vocabularies/mcp-openapi-bridge.json`,
Alloy `v0.1.0` owner provenance on `diagnostic-report` v1 and
`service-manifest` v1, and retained `main_branch_delta` anchors in
`plugin-catalog.json`, `gateway-headers.json` and `gateway-errors.json`.

Consumers targeting Edge `v1.0.0` must stop emitting removed passive-health
fields (`gateway_error_codes`, `split_external_local_origin_errors`) and
unknown keys inside nested proxy, upstream, trust-bundle, mesh and admin
request objects, follow the `v1.0.0` admin and header rules in
[admin-contracts.md](admin-contracts.md#admin-authorization-and-write-rules)
and [plugin-config-admission.md](plugin-config-admission.md#edge-v100-admission-and-config-changes),
and update the test assertions listed in
[Consumer test changes at the next re-pin](#consumer-test-changes-at-the-next-re-pin)
when re-pinning. Each consumer opens its own re-pin PR; the verified 2026-12-06
consumer `PIN` snapshot in the table above stays as recorded until re-verified.

### contracts-edge-0.9.21 plugin catalog refresh, OpenAPI repin and v1 tightenings

Consumers targeting Edge `v0.9.21` must generate plugin configs accepted by its
pinned OpenAPI (`13c21d12d3028c8044ad2f467cbca6425d9bd2f3fce787d6fe7ae78316c21bee`):
remove the retired plugin keys (`hmac_auth` v1 profile, `ip_restriction.mode`,
`jwks_auth` `audience`, `mcp_gateway` aliases, `response_caching` key toggles,
`tcp_connection_throttle.cleanup_interval_seconds`, `workload_metrics` aliases,
`ai_semantic_firewall.log_raw_text`, `Proxy.pool_max_requests_per_connection`),
use loopback IP literals (not `localhost`) for gateway-dialed cleartext auth
and audit sinks, set `request_mirror.allow_plaintext: true` or HTTPS for remote
mirrors, handle `keep_last_known_good` log-sink reloads and viewer-key `ETag`
omission, and follow the mapped-Consumer isolation, `external_identity` trigger
and `access_control` `authority` rules in
[plugin-config-admission.md](plugin-config-admission.md#edge-v0921-admission-and-config-changes)
and [admin-contracts.md](admin-contracts.md#admin-authorization-and-write-rules).

The Edge-owned schemas keep their existing majors and accept the same payloads
as in `contracts-edge-0.9.20` (`diagnostic-ref` v1 stays byte-identical, with
new fixtures for `grpc_post_required` at `status: 200`; `gateway-errors` drops
the `circuit_breaker` rejection-phase alias). `contracts-edge-0.9.21` also
ships the v1 `service-manifest` tightenings (Edge upper bounds, path and host
control-character rules, cleartext `otel_endpoint` loopback rule), the closed
`gitforgeops-resource` v1 envelope, and the Alloy derived-ID qualification
cases. Each consumer needs its own pin/copy/checksum PR and qualification;
recorded consumer pins in the table above are unchanged by this release.

### contracts-edge-0.9.20 closed plugin configs and gRPC refusal framing

Consumers targeting Edge `v0.9.20` must generate plugin configs with no
unknown keys in any nested object: Edge rejects them at admission and when it
loads stored configuration, and the closed mesh Telemetry documents and
policy `targetRefs` attachments follow the same rule. Every policy
`targetRefs` attachment needs `name`, plus `namespace` on `service` and
`gateway` kinds. See [plugin-config-admission.md](plugin-config-admission.md).
Every plugin `config_schema.pointer`, registration, failure policy and
lifecycle phase is unchanged from 0.9.19; only the pinned OpenAPI hash moves.

gRPC and gRPC-Web clients of Edge `v0.9.20` receive pre-routing refusals on
HTTP/1.1 and HTTP/2 in their own framing, as on HTTP/3: read `grpc-status`
rather than the JSON `400`, `414` or `429` body. These framed HTTP `200`
refusals carry no `X-Gateway-Error` token. The error vocabularies, header
vocabulary and every schema accept the same payloads as in
`contracts-edge-0.9.19`, so no consumer pin has to move for validation alone.
Each consumer still needs its own pin/copy/checksum change and qualification.

### contracts-edge-0.9.19 plugin admission and mesh assertions

Consumers targeting Edge `v0.9.19` must generate configs accepted by its pinned
OpenAPI, including the hard resource bounds, authentication/claim-header and
security-header admission rules, telemetry allowlists and native Kafka-key
restrictions in [plugin-config-admission.md](plugin-config-admission.md) and the
material-reference rules in
[admin-contracts.md](admin-contracts.md#admin-authorization-and-write-rules). Plugin-config updates
and deletes must send `expected_proxy_ids`; handle `412` by reading current
associations before retrying. Do not treat a row tag as association authority.
The owner upgrade guide covers the further production-launch plugin changes.

The gateway-owned peer SPIFFE assertion is opt-in; the four CUSTOM check
identity headers are sent to the authorization provider and do not imply
backend forwarding. `stdout_logging` reloads retain the last known good
configuration, `ai_token_metrics` runs at priority 4070, and protocol/lifecycle
metadata follows the owner catalog. The diagnostic-ref schema is byte-identical
to 0.9.17; fixtures cover the new raw `query_trigger_admission` and
`gateway_closed_h3_upload` labels in open `detail.rejection.phase`, with null
token-mapped `detail.rejection_phase`. All existing wire majors remain in place.
Edge 0.9.18 has no published release and no Contracts mapping. Each consumer
needs its own pin/copy/checksum change and qualification.

### contracts-edge-0.9.17 hop budget and bounded authorization

Conformance tests for Edge `v0.9.17` diagnostic references require the
`loop_detected` token addition; older closed-schema pins reject it. Runtime
readers encountering newer owners must preserve an unknown token. Hop-limit
and malformed-hop raw phases have null `detail.rejection_phase`; a cancelled
upload is backend-neutral and has no new token. The protected hop header is
gateway-owned when enabled, and zero disables parsing, refusal and stamping.
Consumers cannot infer backend receipt from the backend_timeout handoff.

An admin token with an `ns` claim is always namespace-bounded, and metrics and
fleet-global routes reject bounded tokens. Nexus integration requires a
separately authorized metrics token; publishing these contracts alone does not
qualify that consumer change. Deployment consumers preserve full original
evidence, raw gzip specs and external references and canonical typed ordering;
they still require the original token and explicit qualifying acknowledgement
for cleanup. Each consumer needs its own pin/copy/checksum PR and hosted parity
qualification. No consumer in the historical pin table is silently upgraded.

### contracts-edge-0.9.15 identity headers and route protocol admission

Every schema in `contracts-edge-0.9.15` accepts the same payloads as in
`contracts-edge-0.9.14`, so no consumer pin has to move for validation alone.
The Edge `v0.9.15` changes consumers act on are meanings. A backend or product
that reads `X-Consumer-Username` for an external (JWKS, OIDC, introspection,
LDAP or SOAP) identity receives it as `X-Authenticated-Identity` from Edge
`v0.9.15`, and must not treat that display value as a mapped Consumer. A
diagnostic-reference reader sees `rejection.phase: "route_protocol_admission"`
with no `X-Gateway-Error` token on a refused native gRPC or WebSocket request.
A product that generates plugin configs must stop emitting the LDAP
`consumer_mapping` option and name only
`FERRUM_PLUGIN_SECRET_<NAME>` variables in environment-reference fields; the
catalog's pinned `openapi.yaml` encodes both. Consumer pins in the table above
are unchanged by this release.

### contracts-edge-0.9.14 data-plane attestation and durable outcomes

Edge `v0.9.14` adds the optional `data_plane_attestation` object to a control
plane's `GET /backend-egress-policy` response within `schema_version: 2`. The
closed `backend-egress-policy` v2 schema in `contracts-edge-0.9.13` rejects such
a response, so a consumer that validates CP responses from Edge `v0.9.14` needs
`contracts-edge-0.9.14`. Edge names Nexus GHSA-93rq Part B as a consumer of the
attestation. A public-only publisher that relies on it must still require
`all_connected_public_only_guaranteed=true` together with a count of distinct
`node_id` values in `data_planes` that reaches the number of data-plane
processes it expects for the namespace, as the vocabulary `consumer_rule` and
[admin-contracts.md](admin-contracts.md) say (`connected_data_planes` counts
streams, so a reconnect overlap can double-count one process). It must treat an
absent object, an unknown status or an empty set as blocking. Nexus counts
distinct settled `node_id`s against `NEXUS_EXPECTED_DATA_PLANES`.
Deployment recovery consumers see `durable: "unknown"` only for commit or
commit-acknowledgement uncertainty from Edge `v0.9.14`; `not_started` and
`not_committed` remain non-authorizing. Consumer pins in the table above are
unchanged by this release.

### contracts-edge-0.9.13 v2 contracts

Edge `v0.9.13` emits backend egress `schema_version: 2` and the deployment
snapshot with digest-only spec evidence and `api_spec_contents`; it rejects
namespace and deployment tokens issued by `v0.9.12` with `412`. A consumer
that reads either response from Edge `v0.9.13` needs `backend-egress-policy`
v2 or `admin-deployment-snapshot` v2 from `contracts-edge-0.9.13`; the v1 files
still describe Edge `v0.9.11` and `v0.9.12`. At that release no consumer had
adopted either contract, so no pin was affected. A public-only publisher
(Nexus Part B, Foundry) that knows only `schema_version: 1` fails closed against
`v0.9.13` until it adopts v2, and deployment recovery consumers must re-read
authority after the Edge upgrade.

### Published contracts-edge-0.9.12; consumer adoption qualification

Actual Edge `v0.9.12` at `0d917701b63ef38210c49df830f48cf0457cbc7d` is
published with root-qualified distribution and all 20 actual Release jobs
successful. Canonical `contracts-edge-0.9.12` was published
at `31f0a21d707795be293d15837c2f77c3d84219d8` on 2026-10-05 after the reviewed
PR #15 merge, final-head and main PUSH hosted validation. The published 0.9.11
mapping stays historical.

[Deployment-v1](deployment-contracts.md) supplies complete original spec/plugin
and raw dependency authority, atomic partial cascade removal and conditional
API-spec replacement with explicit durable/live cleanup acknowledgements.
It does not widen backup/restore or row-token authority. No supported
public-only profile, Part B completion or advisory closure is recorded here.
Foundry decided its guarded-write behavior separately, in Foundry #544 (merged
on 2026-10-06: guarded writes without a usable initial strong ETag are
refused), not through the existence of this owner capability. Publisher
serving-DP egress requirements and other owner-unreleased features remain
intact. Edge #6011 was closed without merging on 2026-10-06 and is not part of
v0.9.12.

The owner exports OpenAPI envelope schemas, but no standalone machine-readable
schema for complete raw SQL/BSON deployment evidence. The canonical snapshot
schema therefore preserves open nested objects and requires runtime completeness
and original-byte retention. The source-transcribed empty-state fixtures are not
captured populated HTTP goldens. Consumer full-secret DTO request acceptance and
broader production recovery qualification are gaps, not inferred capabilities.

### Published 0.9.11 qualification

The new [admin contracts](admin-contracts.md) cover Edge #5992/#5994 source at
the immutable v0.9.11 commit: credential-complete consumer verification,
coherent conditional backup metadata/namespace restore and process egress
discovery. The schema/fixtures are published canonical contracts; consumer
adoption requires separate evidence. GitForgeOps must adopt complete verification
and coherent tokens; Nexus (GHSA-93rq-89vr-38pc part B), Foundry and other
publishers must check every relevant serving DP's policy and scope. CP policy
metadata cannot substitute for DP checks. Missing/unknown policy data or
incompatible scopes block public-only publication. No newly released patched
consumer version or pin is recorded by this publication record.

Alloy report/manifest provenance is re-read at qualified owner
`81cbb410d34ff5fba1f3d54cfd2e7ebccaed397e`, the ordinary squash of reviewed
Alloy #144, with all 18 main checks/jobs and its sole applicable PUSH workflow
successful. Root reviewed the owner chain/new delta and fresh independent
review 4 reported no findings. On 2026-10-04 root accepted the coordinated
freeze of the unchanged report and manifest shared v1 contracts. Published
metadata now marks both **EXISTING**/implemented, retaining owner-unreleased
availability. This records root's authorized metadata choice; it does not invent
prior separate human approval or grant separate Alloy crate publishing approval.
Alloy was unpublished at that time. Alloy first released both owner sources
from Git as `v0.1.0` (a lightweight tag on
`c949978d7e90be33bac6a16e23744bcdd4ee3924`, the merge of ferrum-alloy#331,
2026-11-21); it has since released `v1.0.0`
(`d95e7aecd526c8973be7b1369519c342b086b3bf`, Git-only) and `v1.1.0`
(`ed228498aac649a0c8ca92a7a3e0d53e8a4fe954`, 2026-12-07), publishing its five
library and CLI crates to crates.io from `v1.1.0` (`ferrum-alloy#375`, owner
decision 2026-12-05). Both schemas' provenance retains `ref: v0.1.0`,
`availability: released`, with `81cbb410` kept as the qualified owner commit.

Every wire field, bound and fixture is retained. Report pairing preserves every
description outside `$id`/`x-contract`, including the owner's historical PROPOSED
wording. The manifest remains an owner-code transcription with post-default and
cross-field limits. Historical r2 snapshots retain their original metadata;
qualified r2 fixture consumption does not mean a new pin has been adopted.

Canonical [PR #13](https://github.com/ferrum-edge/ferrum-contracts/pull/13)
merged at 22:40:08 UTC with exact reviewed second parent
`0cf926686f2164ad0b4de7b27e2eb5a25df6a261`. All actual main PUSH workflows
succeeded before tag creation, including [run 37240886730](https://github.com/ferrum-edge/ferrum-contracts/actions/runs/37240886730)
and required job 111549212572. Release 403239814 was published at 22:41:21 UTC.
Prepared/pending wording in the immutable tagged source records its earlier
pre-publication state; it is not a new approval requirement.

Historical 2026-10-01 audit: all five consumers then pinned 0.9.9. Foundry
(#523) and GitForgeOps (#443) had moved from 0.9.8 and checked the mapping to
their qualified Edge release. The table above supersedes those current-pin
claims.

## Status by consumer

| Consumer | Contract | Consumer source and pinned copy | Status |
|---|---|---|---|
| ferrum-anvil | Gateway error vocabulary | Local release catalogs, finding labels, token mappings and `TOKENS` list; pinned copy at `contracts/ferrum-contracts/vocabularies/gateway-errors.json` | adopted: `contracts_adoption` checks hashes and local token/class parity |
| ferrum-anvil | Gateway-owned headers | `catalog/ferrum/ferrum-edge-*/outcomes.json`; pinned copy at `contracts/ferrum-contracts/vocabularies/gateway-headers.json` | adopted: CI checks released diagnostic headers against the pin; `X-Ferrum-Diagnostic-Ref` is released in Edge v0.9.9 |
| ferrum-anvil | `DiagnosticFinding` (owner) | `contracts/schemas/DiagnosticFinding.schema.json` remains the generated schema; pinned schema and valid/invalid fixtures are under `contracts/ferrum-contracts/` | adopted: CI checks schema parity (excluding `$id` and `x-contract`) and validates the pinned fixtures |
| ferrum-anvil | `diagnostic_ref` | `docs/g01-gateway-diagnostic-contract.md`; shared schema at `schemas/diagnostic-ref/v1.schema.json` | adopted: pinned at `contracts/ferrum-contracts/schemas/diagnostic-ref/v1.schema.json` (ferrum-anvil#271); `contracts_adoption` checks the reference pattern and lookup vocabularies against Anvil's reader (ferrum-anvil#274) |
| ferrum-anvil | `diagnostic_report` | `crates/anvil-diagnostics/src/import.rs`, dedicated desktop command and preview; pinned report schema and all report fixtures under `contracts/ferrum-contracts/` | consumer implemented and qualified in #312: bounded, unverified, read-only import; shared v1 is **EXISTING** in published 0.9.11 |
| ferrum-alloy | Gateway error vocabulary | Local token explanations in `crates/ferrum-alloy-diagnostics/src/catalog.rs` and `rules.rs`, plus `crates/ferrum-alloy-edge/src/contract.rs`; pinned vocabulary under `contracts/ferrum-contracts/` | adopted: the pin hashes the vocabulary; pairing CI checks local tokens and recorded meanings |
| ferrum-alloy | Gateway-owned headers | `crates/ferrum-alloy-edge/src/contract.rs`; pinned vocabulary at `contracts/ferrum-contracts/vocabularies/gateway-headers.json` | adopted: pairing CI checks the released diagnostic headers against the pin |
| ferrum-alloy | `diagnostic_report` (owner) | Local schema `contracts/diagnostics/diagnostic-report.v1.schema.json`; pinned schema and Finding fixtures under `contracts/ferrum-contracts/` | adopted: CI checks schema parity and pinned Finding fixtures; Anvil now qualifies import of shared fixtures and an immutable real exporter report; shared v1 is **EXISTING** in published 0.9.11 |
| ferrum-alloy | `service_manifest` (owner) | `crates/ferrum-alloy-edge/src/manifest.rs`; fixtures `contracts/fixtures/manifests/*.toml`; pinned schema and twelve shared manifest fixtures under `contracts/ferrum-contracts/` | owner parser/exporter implemented; shared v1 is **EXISTING** in published 0.9.11; historical r2 includes `[agents]`; CI runs the pinned fixtures through the owner parser (`crates/ferrum-alloy-edge/tests/pairing.rs`) and validates serialized manifests against the pinned schema (`crates/ferrum-alloy-cli/tests/contract_output.rs`); Nexus and Foundry qualify JSON preview consumption |
| ferrum-alloy | `diagnostic_ref` | `docs/edge-contract-inventory.md`; shared schema at `schemas/diagnostic-ref/v1.schema.json` | adopted in ferrum-alloy#117: pinned at `contracts/ferrum-contracts/schemas/diagnostic-ref/v1.schema.json`; pairing CI checks `EDGE_DIAGNOSTIC_REF_PATTERN` against the schema |
| ferrum-alloy | GitForgeOps envelope | `crates/ferrum-alloy-edge/src/export.rs` `gitforgeops_files` output | consumer qualified in GitForgeOps #461: CI generates two trees from an immutable Alloy CLI and validates them through the actual consumer loader, assembler and CLIs |
| ferrum-alloy | MCP OpenAPI bridge admission (`x-ferrum-mcp`) | `crates/ferrum-alloy-edge/src/agents.rs`; pinned vocabulary, its schema and fixtures under `contracts/ferrum-contracts/` | adopted: `crates/ferrum-alloy-edge/tests/pairing.rs` compares the local bounds, key sets, bridged methods and reserved headers with the pinned vocabulary |
| ferrum-edge-git-forge-ops | Plugin catalog | `src/plugin_catalog.rs`; pinned copy at `contracts/ferrum-contracts/vocabularies/plugin-catalog.json` | adopted: `PIN` hashes the vocabulary and CI compares local names, priorities, retired names and reserved names |
| ferrum-edge-git-forge-ops | `provisioned-by` | `src/config/assembler.rs`; pinned copy at `contracts/ferrum-contracts/vocabularies/provisioned-by.json` | adopted: CI compares the local label and its usages with the pinned vocabulary |
| ferrum-edge-git-forge-ops | Plugin config sensitivity | `src/secrets/plugin_config.rs`; pinned copy at `contracts/ferrum-contracts/vocabularies/plugin-config-sensitivity.json` | adopted: `tests/unit/contracts_tests.rs` compares the local rule paths and the Kafka safe list with the pinned vocabulary in both directions; the extra credential-name rules that GitForgeOps declares are listed in the test |
| ferrum-edge-git-forge-ops | GitForgeOps envelope (owner) | Local `src/config/schema.rs` `Resource`; schema and valid/invalid envelope fixtures under `contracts/ferrum-contracts/` | adopted: the `PIN` hashes the shared envelope schema and fixtures; CI checks the top-level envelope against `Resource` and qualifies actual Alloy-generated trees |
| ferrum-nexus | Plugin catalog | `shared/src/plugins.ts`; pinned copy at `contracts/ferrum-contracts/vocabularies/plugin-catalog.json` | adopted: `PIN` hashes the vocabulary and CI checks local plugin names against it |
| ferrum-nexus | `provisioned-by` | `server/src/ferrum-admin/client.ts` and test double; pinned vocabulary at `contracts/ferrum-contracts/vocabularies/provisioned-by.json` | adopted: CI checks the header and value against the pin |
| ferrum-nexus | `service_manifest` | `server/src/service-manifest/`, authenticated route; pinned schema, all shared manifest fixtures and invalid expectations under `contracts/ferrum-contracts/` | consumer implemented and qualified in #519: bounded, namespace-authorized, redacted JSON preview; shared v1 is **EXISTING** in published 0.9.11; the single `PIN` pins the manifest set (ferrum-nexus#731 merged `SERVICE-MANIFEST-PIN` into it) |
| ferrum-nexus | Deployment snapshot and mutation acknowledgement | `server/src/ferrum-admin/deployment.ts`; pinned snapshot v1 and v2 and acknowledgement v1 schemas with their fixtures under `contracts/ferrum-contracts/` | adopted: `server/src/ferrum-admin/deployment.test.ts` runs every pinned v2 snapshot and acknowledgement fixture through the Nexus readers and refuses the valid v1 snapshots |
| ferrum-nexus | Backend egress policy | `server/src/ferrum-admin/egress-policy.ts`; pinned v1 and v2 schemas, their fixtures and the vocabulary under `contracts/ferrum-contracts/` | adopted: `server/src/ferrum-admin/egress-policy.test.ts` runs every pinned v2 fixture through the Nexus reader, compares the member names of the mock gateway's policy with the pinned v2 schema and refuses schema 1; the vocabulary is hash-checked only |
| ferrum-nexus | Gateway-owned headers | `shared/src/constants.ts` and `shared/src/plugins.ts`; pinned copy at `contracts/ferrum-contracts/vocabularies/gateway-headers.json` | adopted: `shared/src/ferrum-contracts.test.ts` requires the pin to list the two namespace headers Nexus uses and `X-Authenticated-Identity` as an exact gateway assertion; it does not check the `x-consumer-*` entries on their own |
| ferrum-nexus | Reserved header names | `CORRELATION_ID_RESERVED_HEADERS` in `shared/src/plugins.ts`; pinned copy at `contracts/ferrum-contracts/vocabularies/reserved-header-names.json` | adopted: `shared/src/ferrum-contracts.test.ts` requires the local list to equal the pinned `correlation_id.header_name` set |
| ferrum-nexus | Gateway error vocabulary | No local reader; pinned copy at `contracts/ferrum-contracts/vocabularies/gateway-errors.json` | pinned and hash-checked only: no Nexus test compares a local copy with it |
| ferrum-foundry | Plugin catalog | `src/lib/pluginConfigDefaults.ts`; pinned copy at `contracts/ferrum-contracts/vocabularies/plugin-catalog.json` | adopted: `PIN` hashes the vocabulary and CI checks local metadata and defaults against it |
| ferrum-foundry | `provisioned-by` | `server/proxy.ts`, `src/components/shared/ResourceLabels.tsx`, `scripts/mock-admin-gateway.mjs`; pinned vocabulary under `contracts/ferrum-contracts/` | adopted: CI checks header, value and label usage against the pin |
| ferrum-foundry | Plugin config sensitivity | `src/api/pluginSensitivity.ts`; pinned vocabulary and its schema under `contracts/ferrum-contracts/` | adopted: `scripts/ferrum-contracts.test.mjs` requires `PLUGIN_SENSITIVITY` and `KAFKA_SAFE_PRODUCER_PROPERTIES` to equal the pinned vocabulary |
| ferrum-foundry | `service_manifest` | `server/service-manifest.ts`, authenticated route and preview card; pinned schema and all shared manifest fixtures under `contracts/ferrum-contracts/` | consumer implemented and qualified in #540: bounded, namespace-authorized, redacted JSON preview; shared v1 is **EXISTING** in published 0.9.11 |

Each consumer's pinned tag is in the table at the top of this page.
A contract copy is **adopted** when the consumer pins an immutable
`contracts-edge-*` tag or its commit and CI fails when its local copy differs.
The Alloy consumer qualifications below additionally exercise actual reader
or validator paths. Their limits do not imply production deployment or a newly
released contracts tag. The accepted shared v1 freeze is root's separate
coordinated metadata decision, supported by the owner and consumer evidence.

## ferrum-alloy#27 checklist

[ferrum-alloy#27](https://github.com/ferrum-edge/ferrum-alloy/issues/27)
tracked consumers of Alloy's contracts and closed as completed on 2026-10-06.
Its checklist:

- [x] Anvil importer and cross-repository fixture/producer checks: #312.
- [x] GitForgeOps consumer validation of real generated files: #461.
- [x] Nexus and Foundry consumer-side manifest fixture tests and bounded
      presentation of the r2 fields, including agents: #519 and #540.
- [x] Foundry authenticated presentation ADR:
      [`docs/adr/0001-alloy-authenticated-presentation.md`](https://github.com/ferrum-edge/ferrum-foundry/blob/f7eaa96605e2183cec664eccbfee600f46e35f72/docs/adr/0001-alloy-authenticated-presentation.md).
- [x] Root accepted owner/consumer qualification against matching immutable
      producer sources and the unchanged shared v1 freeze; published 0.9.11 marks
      report and manifest shared status EXISTING/implemented.
- [x] Publish the canonical tag after final review, hosted validation and
      canonical merge/PUSH qualification: release 403239814 at
      `390edbd5b2485af0988e02f7827fde778d76ae0a`.

The accepted shared report EXISTING decision and manifest v1 freeze are
published in the canonical release. Current consumer pins are in the table at
the top of this page.

### Immutable hosted qualification

All four consumer PRs merged on 2026-10-04. The implementation evidence
describes merged source and hosted runs without claiming a new product release.
These are the final PR heads and their hosted evidence, distinct from the
`main` commits in the pin table:

| Consumer PR | Final head | Hosted evidence |
|---|---|---|
| [Anvil #312](https://github.com/ferrum-edge/ferrum-anvil/pull/312) | `591cb7343dc2cac3a3b540cdc7ba4dd7f2826c0d` | All 14 head checks passed: [CI](https://github.com/ferrum-edge/ferrum-anvil/actions/runs/37215403882), [Desktop E2E](https://github.com/ferrum-edge/ferrum-anvil/actions/runs/37215403895), [Lab](https://github.com/ferrum-edge/ferrum-anvil/actions/runs/37215403908). Main also passed 12 checks across its two push workflows. |
| [Foundry #540](https://github.com/ferrum-edge/ferrum-foundry/pull/540) | `ea322e9f584885c09e59fcbbbe255148754b476c` | [CI 37203276827](https://github.com/ferrum-edge/ferrum-foundry/actions/runs/37203276827): seven applicable gates passed; two publishing jobs skipped on the PR. |
| [GitForgeOps #461](https://github.com/ferrum-edge/ferrum-edge-git-forge-ops/pull/461) | `e06f986dfeabb9bcb0c546c74b646f01e1c2a932` | [Static Validation 37201275273](https://github.com/ferrum-edge/ferrum-edge-git-forge-ops/actions/runs/37201275273): required pairing and static gate passed; other applicable head checks passed. |
| [Nexus #519](https://github.com/ferrum-edge/ferrum-nexus/pull/519) | `77fdb767ec8ef04e88f13df9fb291bc77fbd0344` | All 11 head checks passed: [CI 37221116488](https://github.com/ferrum-edge/ferrum-nexus/actions/runs/37221116488) and [quickstart 37221116610](https://github.com/ferrum-edge/ferrum-nexus/actions/runs/37221116610). |

At the 2026-10-04 17:50 UTC API check, Nexus' main push
[CI 37221550909](https://github.com/ferrum-edge/ferrum-nexus/actions/runs/37221550909)
had completed successfully and all 10 main check runs had passed. This was
checked separately from the passed PR head.
Final Alloy owner main `81cbb410d34ff5fba1f3d54cfd2e7ebccaed397e` passed
all 18 checks and all 18 jobs in its sole applicable PUSH workflow,
[CI 37238543236](https://github.com/ferrum-edge/ferrum-alloy/actions/runs/37238543236).
Its first diagnostic producer existed, but Alloy was then pre-release and
unpublished. Alloy first released from Git as `v0.1.0` (a lightweight tag on
`c949978d7e90be33bac6a16e23744bcdd4ee3924`, the merge of ferrum-alloy#331,
2026-11-21), later released `v1.0.0` (`d95e7aecd526c8973be7b1369519c342b086b3bf`),
and from `v1.1.0` (`ed228498aac649a0c8ca92a7a3e0d53e8a4fe954`, 2026-12-07)
publishes its five library and CLI crates to crates.io (`ferrum-alloy#375`).
Qualification below binds to the specific producer commits exercised, not
arbitrary newer owner sources.

### Anvil diagnostic import boundary

[Anvil's import design and evidence](https://github.com/ferrum-edge/ferrum-anvil/blob/c19c0a6abba896bfec972b3e083179c55ef8e38c/docs/architecture/shared-diagnostics-import.md)
cover the report, standalone Finding, diagnostic reference and source-derived
CLI envelope. Native Linux/macOS/Windows
[run 37214333011](https://github.com/ferrum-edge/ferrum-anvil/actions/runs/37214333011),
at code commit `925e96253d36ea69a5f52a83a9c21602bb7557e4`, imports all 27
shared fixtures through the actual app and IPC. The real Alloy exporter golden
comes from producer `0c260f5379939ff46d681666bfbcd65b8518b08d`,
[run 37208769030](https://github.com/ferrum-edge/ferrum-alloy/actions/runs/37208769030),
artifact `11305688717`; its archive, report and source digests are pinned in
[`tests/fixtures/alloy/PIN`](https://github.com/ferrum-edge/ferrum-anvil/blob/c19c0a6abba896bfec972b3e083179c55ef8e38c/crates/anvil-diagnostics/tests/fixtures/alloy/PIN).
This is an actual exported report. CLI-envelope coverage wraps those facts
using the pinned CLI source; it is not a captured full CLI stdout golden.

The strict parser bounds input at 4 MiB, depth 32, 200,000 nodes, 2,048 decoded
UTF-8 bytes per string/key, 5,000 array entries and 128 object members, and
rejects duplicate keys. Schema and semantic validation precede redaction.
The preview is text-only, ephemeral, always unverified with unknown confidence;
reported trust and supplied findings remain claims and confer no authority.
It performs no apply, URL fetch, gateway lookup or persistence. Recognition
and credential-echo redaction are bounded: tiny credentials in arbitrary text
and unrecognized free-text secrets can remain. Importing Alloy's broader report
does not widen Anvil's standalone `DiagnosticFinding` contract.

### Manifest preview boundaries

[Foundry's preview](https://github.com/ferrum-edge/ferrum-foundry/blob/f7eaa96605e2183cec664eccbfee600f46e35f72/docs/alloy-manifest-preview.md)
authenticates and authorizes the namespace through its BFF, checks the pinned
r2 schema and all shared manifest fixtures, and returns bounded redacted
review output. Its hosted gateway test uses the real client and explicitly
submits two HTTP mappings, direct and active-health, to a disposable gateway.
That qualifies HTTP resource admission; the product preview has no production
apply, URL fetch or TLS-file read. The accepted ADR keeps Alloy out of the trace
store role. Diagnostic presentation, diagnostic import and trace queries remain
future work; the ADR does not supply implementation evidence for them.

[Nexus' preview](https://github.com/ferrum-edge/ferrum-nexus/blob/559c350a5370335791cdc3082225dce6056cf547/docs/service-manifest-preview.md)
uses the immutable r2 schema, all shared manifest fixtures and the canonical
invalid-expectations file, with checksum coverage. Tests exercise strict
schema/unknown/null checks, bounds, authentication, CSRF, namespace authorization
and redaction. Only allowlisted summary hints leave the preview. The pinned
asset is included in the production package; the real-Edge packaged acceptance
suite exercises preview. It performs no file or URL fetch, publication, apply,
diagnostic import or trace storage. Agents metadata is informational and cannot
install or select tools. Neither preview freezes the TOML producer or promises
production deployment semantics for every manifest field.

### Service manifest derived ID qualification

[`qualification/service-manifest/v1/derived-id-limit.json`](../qualification/service-manifest/v1/derived-id-limit.json)
records four schema-valid manifests and Alloy's outcome for each, read from
producer `db412da37564ffbe869e2b40530dbebf5afe7ac8` (ferrum-alloy#313), now
recorded at Alloy `v0.1.0` (`c949978d7e90be33bac6a16e23744bcdd4ee3924`), where
the rule is unchanged, and re-verified unchanged at Alloy `v1.1.0`
(`ed228498aac649a0c8ca92a7a3e0d53e8a4fe954`) and Alloy `main`
(`21b118c0a48f9fb54aaa28d5461e78557ac1cd8b`). Alloy always
generates the `<proxy_id>-otel-tracing` plugin, so with no health check and
correlation disabled a 241-character proxy ID exports and a 242-character one
does not, with or without `gateway.otel_endpoint` (#80). Passing the schema
does not establish that Alloy can export a manifest.

| Case | Alloy | Foundry preview | Nexus preview |
|---|---|---|---|
| `no-exporter-241` | exports | accepts | accepts |
| `no-exporter-242` | refuses | refuses (since ferrum-foundry#735) | refuses (since ferrum-nexus#746) |
| `explicit-exporter-241` (control) | exports | accepts | accepts |
| `explicit-exporter-242` (control) | refuses | refuses | refuses |

Foundry: up to `10287a1d689ff2849c8ce8c241749e3e9b001baf` its preview added
the `-otel-tracing` suffix only when `gateway.otel_endpoint` was set and
accepted `no-exporter-242` (ferrum-foundry#719). ferrum-foundry#735, merged as
`3bc816c916ce76762d9259ab92a5e1440a1ff2b3`, bounds `-otel-tracing` for every
manifest in `server/service-manifest.ts` (`derivedResourceIds`), and its route
tests cover both 241/242 pairs; that commit's
[CI run 44892880940](https://github.com/ferrum-edge/ferrum-foundry/actions/runs/44892880940)
passed. The Foundry column matches Alloy for all four cases. Foundry derives
its boundary inputs from its own pinned `plain-http.json` rather than reading
this case set.

Nexus: up to `c3fc0373b5cdf50a09404471a6cad98dbb0896fc` its preview also
added the suffix only with an exporter and accepted `no-exporter-242`
(ferrum-nexus#734). ferrum-nexus#746, merged as
`83c864b027dc16a6708ec5beb699590d6f06cac9`, bounds `-otel-tracing` for every
manifest in `server/src/service-manifest/service.ts`, and its tests cover
both 241/242 pairs; that commit's
[CI run 44889811691](https://github.com/ferrum-edge/ferrum-nexus/actions/runs/44889811691)
passed. The Nexus column matches Alloy for all four cases. Nexus derives its
boundary inputs from its own pinned `plain-http.json` rather than reading
this case set.

If a consumer's behaviour on these cases changes, update its row with the
commit and hosted run.

### GitForgeOps generated resource boundary

[GitForgeOps' consumer qualification](https://github.com/ferrum-edge/ferrum-edge-git-forge-ops/blob/76d76c796cafbaea9556e992381b6e2518ae4f69/docs/alloy-consumer.md)
pins Alloy producer `690aed7a9fa8458aeea4ac8416170c8daeb0470b` and its input,
source and lockfile hashes. The required `validator-pairing` job generates both
`orders-api.toml` and `plain-http.toml` resource trees with the actual pinned
CLI, then exercises GitForgeOps' strict loader, schema mirror, assembler,
released Edge validator and real `gitforgeops validate` CLI. Controls cover
unknown/null fields, unsafe paths, escaping symlinks and namespace associations.
This qualifies generated resource consumption, not service-manifest JSON
preview, gateway traffic, TLS handshakes or production apply. It supplies no
claim that human acceptance in GitForgeOps #266 passed.

## Historical drift found while seeding (2026-10-01)

- Anvil's `ferrum.rs` test list has eight tokens, matching the v0.9.9
  vocabulary and Edge v0.9.9, including `request_timeout`.
- Edge v0.9.9 released `diagnostic_ref`; the Anvil release-status follow-up
  is complete.
- Alloy's `diagnostic_report` Finding is a superset of Anvil's
  `DiagnosticFinding`: open enumerations, two more evidence sources
  (`gateway_telemetry`, `service_telemetry`), and two more properties
  (`supporting_observations`, `missing_evidence`). The fixture
  `fixtures/diagnostic-finding/invalid/alloy-only-evidence-source.json`
  records the difference.

## PIN format convergence

[consumer-pins.md](consumer-pins.md) defines one `PIN` format and the checks
every consumer drift test makes. Consumers move to it at their next
pin/copy/checksum PR; there is no flag day. Each consumer's test changes in
its own repository. The table records each consumer's `PIN` on `main` as
verified on 2026-11-27 and what it still differs in. A row's status changes
only when the consumer's own PR merges. The Nexus and Foundry re-pins to
`contracts-edge-0.9.20` (ferrum-nexus#706, merged in #716 as
`c3fc0373b5cdf50a09404471a6cad98dbb0896fc`; ferrum-foundry#686, merged in
#695 as `c20bd90b1bb548749f956076ab38ee0130674269`) kept their legacy `PIN`
formats and checks, so neither converged at that PR. Foundry converged
afterwards in ferrum-foundry#711, Nexus in ferrum-nexus#731, Anvil in
ferrum-anvil#598, GitForgeOps in ferrum-edge-git-forge-ops#782, and Alloy in
ferrum-alloy#345.

| Consumer (`main` read) | Current `PIN` | Differences from the canonical format and checks | Status |
|---|---|---|---|
| ferrum-anvil (`134cbf375f6d66431a01a63780a841809b5eab0f`) | canonical `tag X` / `commit X` / `<hash>  <path>`, `contracts-edge-0.9.20` (45 rows) | None. `crates/anvil-diagnostics/tests/contracts_adoption.rs` parses the canonical lines, refuses a carriage return, a byte order mark, a blank line, a missing final newline, unsorted or duplicate rows and a row naming `PIN`, refuses a symbolic link, and compares the rows with the files under the vendored directory. | converged in ferrum-anvil#598 (`3d9aa529c1d82ec2b2ffa951bb8d370c55a72020`) |
| ferrum-nexus (`0ebd7590d132878d67c5fb3b23fa2eb9a6787015`) | canonical `tag X` / `commit X` / `<hash>  <path>`, `contracts-edge-0.9.20`, one `PIN` (136 rows) | None. `SERVICE-MANIFEST-PIN` is merged into the one `PIN`. `shared/src/ferrum-contracts.test.ts` parses every line strictly by position, refuses unsorted or duplicate rows and a row naming `PIN`, compares the rows with the files under the vendored directory (refusing a symbolic link), and checks each hash; `.gitattributes` marks the directory `-text`. | converged in ferrum-nexus#731 (`ed9e4eb8b63bcf1e8820010bd27243477ba2e631`) |
| ferrum-foundry (`60cbfa770974ad4254d47471d81d7192814f795d`) | canonical `tag X` / `commit X` / `<hash>  <path>`, `contracts-edge-0.9.21` (37 rows) | None. `scripts/ferrum-contracts.test.mjs` parses every line strictly by position, refuses unsorted or duplicate rows and a row naming `PIN`, compares the rows with the files under the vendored directory, and checks each hash. | converged in ferrum-foundry#711 (`7d574c19074492612aef3a92f200613792180079`) |
| ferrum-alloy (`5de30bb2825f877edb3ccc8aa7fcaa2c1aeff431`) | canonical `tag X` / `commit X` / `edge_version X` / `<hash>  <path>`, `contracts-edge-0.9.21` (29 rows, the service-manifest v1 set included) | None. `crates/ferrum-alloy-edge/tests/pairing.rs` parses the canonical `PIN`, compares its rows, sorted by path and relative to the vendored directory, with the files under that directory (refusing a symbolic link and a row naming `PIN`), and checks each hash. | converged in ferrum-alloy#345 (`5de30bb2825f877edb3ccc8aa7fcaa2c1aeff431`) |
| ferrum-edge-git-forge-ops (`ee8f71417e8cfc6d5991cbf678a96ce78066bffb`) | canonical `tag X` / `commit X` / `edge_version X` / `<hash>  <path>`, `contracts-edge-0.9.21` (16 rows) | None. `tests/unit/contracts_tests.rs` parses the canonical lines strictly, refuses a missing final newline, unsorted or duplicate rows and a row naming `PIN`, and compares the rows with the files under the vendored directory. | converged in ferrum-edge-git-forge-ops#782 (`ee8f71417e8cfc6d5991cbf678a96ce78066bffb`) |

Ferrum Edge is the producer and vendors nothing. Every `commit` above is its
tag's commit (`contracts-edge-0.9.21` at
`92d8da5be93ea1ece9f47729b1f7aa10ae8a7c3f`, `contracts-edge-0.9.20` at
`39da322083044c2e92617209e62983c92387f0ad`).

## Completed follow-ups

- **Standalone plugin config schemas.** Edge publishes a config schema for
  every built-in plugin in `openapi.yaml` (`components.schemas.*Config`,
  applied per `plugin_name` in `PluginConfigBase`). `plugin-config-schemas/`
  now holds one self-contained JSON Schema 2020-12 document per plugin: the
  plugin's component and every component it references under `$defs`,
  generated by the standard-library script `ci/plugin_config_schemas.py`
  from the exact `openapi.yaml` the catalog pins. CI checks every document
  against the 2020-12 meta-schema and, with the pinned file, byte for byte
  against the generator, so consumers need not parse `openapi.yaml`.
- **Generated types are not part of this repository.** The repository stays
  data-only ([AGENTS.md](../AGENTS.md)): it ships schemas, vocabularies,
  fixtures and the CI that checks them, and no parser, client library,
  generated TypeScript types, Rust crate or `include_str!` entry point.
  Consumers generate or hand-write their own types from the pinned schemas
  and check them in their own CI, as their drift tests already do. This was
  decided on the owner's behalf on 2026-11-27 for the 1.0 release.
- Consumer drift checks compare their local copies with the pinned tag.

The Edge `main` early warning (#76) is complete as well: Foundry, Nexus,
GitForgeOps, Alloy and Anvil each run the weekly check that
[consumer-pins.md](consumer-pins.md#checking-against-edge-main) describes
(ferrum-foundry#716, ferrum-nexus#733, ferrum-edge-git-forge-ops#737,
ferrum-alloy#314, ferrum-anvil#578).

## Candidate contracts (decided 2026-11-27)

The 2026-10-01 audit listed three contract-like copies. Each was decided by
whether another repository reads the data across a repository boundary today
(owner repositories read at their `main` on 2026-11-27):

- **Plugin config sensitivity: now a contract.** Edge's
  `PLUGIN_SENSITIVITY_SCHEMAS` and `KAFKA_SAFE_PRODUCER_PROPERTIES`
  (`src/admin/plugin_config_projection.rs`) are transcribed by two other
  repositories: Foundry (`src/api/pluginSensitivity.ts`, checked against Edge
  source by `scripts/plugin-sensitivity-drift.mjs`) and GitForgeOps
  (`src/secrets/plugin_config.rs`). They are published as
  `vocabularies/plugin-config-sensitivity.json` from Edge `v0.9.21`. Each
  consumer tests its table against the pinned vocabulary: Foundry in
  `scripts/ferrum-contracts.test.mjs`, GitForgeOps in
  `tests/unit/contracts_tests.rs`.
- **Correlation ID reserved header names: now a contract.** Nexus copies
  Edge's closed `RESERVED_HEADER_NAMES` (`src/plugins/correlation_id.rs`) in
  `shared/src/plugins.ts`. It is published as
  `vocabularies/reserved-header-names.json` (set
  `correlation_id.header_name`) from Edge `v0.9.21`. Nexus tests its copy
  against the pinned vocabulary in `shared/src/ferrum-contracts.test.ts`.
- **MCP OpenAPI bridge admission: now a contract** (found by the same
  sweep). Alloy's agent-tool export (`crates/ferrum-alloy-edge/src/agents.rs`)
  copies Edge's `x-ferrum-mcp` key sets, bounds, annotation keys and reserved
  bridge request headers (`src/admin/api_specs/extractor.rs`,
  `src/plugins/mcp_openapi_bridge.rs`). They are published as
  `vocabularies/mcp-openapi-bridge.json` from Edge `v0.9.21`. Alloy tests its
  copies against the pinned vocabulary in
  `crates/ferrum-alloy-edge/tests/pairing.rs`.
- **Alloy's `gateway-diagnostic-ref` report fixture: not a contract.** It is
  an Alloy-owned diagnostic report (`contracts/fixtures/reports/gateway-diagnostic-ref.json`)
  read only by Alloy's own tests; no other repository reads it (Anvil's
  diagnostic import reads the shared `diagnostic-report` fixtures here, and its
  documents mention the gateway reference only in prose). The shared
  `diagnostic-report` v1 schema and fixtures already carry the contract.
