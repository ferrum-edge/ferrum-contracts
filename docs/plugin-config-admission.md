# Edge plugin configuration admission

The plugin catalog (`vocabularies/plugin-catalog.json`) points each built-in
plugin at its config schema in Edge's `openapi.yaml` and pins that file by
commit and SHA-256. This page records admission changes in the pinned document
that a product generating plugin configs must follow. They are owner config
rules and runtime refusals, not new envelope fields, vocabulary values or
schema majors. Namespace-scoped material-reference rules are in
[admin-contracts.md](admin-contracts.md#admin-authorization-and-write-rules).

`contracts-edge-1.7.0` pins Edge `v1.7.0` `openapi.yaml`
(`866ca3b1bc55f23c66fda380393d06333cf0f3826022944eea4aeb750a712aa4`), which
ships every change below. The `v1.6.0`, `v1.5.0`, `v1.4.0`, `v1.3.0`, `v1.2.1`, `v1.2.0`, `v1.1.1`, `v1.1.0`, `v1.0.1`, `v1.0.0`, `v0.9.21`,
`v0.9.20` and `v0.9.19` rules below remain in force, except where a later release removes
deprecated keys or tightens bounds. Further plugin changes are in the pinned
OpenAPI and the owner's
[upgrade guide](https://github.com/ferrum-edge/ferrum-edge/blob/4b510626b22ca87b3625f7d3db5a550a617899a8/docs/upgrade_guide.md#upgrading-to-170).

## Edge v1.7.0 admission and config changes

Source: Edge `v1.7.0` (`4b510626b22ca87b3625f7d3db5a550a617899a8`), compared with `v1.6.0`
(`2c97e5870c91b6bef1e553496b6722a6fdb5f832`). Edge's
[upgrade guide](https://github.com/ferrum-edge/ferrum-edge/blob/4b510626b22ca87b3625f7d3db5a550a617899a8/docs/upgrade_guide.md#at-a-glance-170)
lists each change that can need an action. `v1.7.0` refuses no plugin configuration that
`v1.6.0` accepted, and it adds no environment variable. It changes only what AI plugins read
at runtime, so they can refuse requests and answers that `v1.6.0` let through.

### Compatible schema change and changed default

- **`ai_semantic_firewall` `extraction.response_json_paths`**, also in `PluginConfigCreate`,
  accepts `$.candidates[*].groundingMetadata`, the sources of a Gemini or Vertex answer. The
  path is also in the default list. An instance that lists the paths itself does not read
  these sources until the path is added. `v1.6.0` refuses the path.

The description of `ai_request_guard` `max_prompt_characters` names the additional text that
it counts.

### Runtime changes behind unchanged configs

A match in the additional text has the same effect as one in other text.

- **Answers.** `ai_response_guard` and `ai_semantic_firewall` read the `citations[]` of an
  Anthropic text block, `functionResponse.response`, `toolCall.args` and
  `toolResponse.response` of a Gemini part, `citationsContent` of a Bedrock Converse block,
  and the sources in `groundingMetadata` and `citationMetadata` of a Gemini candidate. The
  Gemini sources are read in buffered and streamed answers, the others in buffered answers.
- **`ai_response_guard` limits.** `max_completion_length` counts the cited parts of a Bedrock
  answer, but no source. With `action: redact`, a match in the HTML of the Gemini search
  suggestions empties `renderedContent`. In a buffered answer that is one JSON object,
  `scan_fields: all` still reads this field as HTML, without decoding character references,
  and replaces a match in place.
- **Requests.** `ai_prompt_shield`, `ai_semantic_firewall` and `ai_request_guard` read
  `citationsContent` and the Gemini `toolCall.args` and `toolResponse.response` in an earlier
  answer that a client sends back. The shield and the firewall also read the `citations[]` of
  an Anthropic text block; `ai_request_guard` does not count those.
- **Embedding provider.** `ai_semantic_firewall` sends all of this text to its embedding
  provider, also in `mode: dry_run`.
- **`ai_tool_governor` and custom tools.** A `custom_tool_call` item of the OpenAI Responses
  API follows the tool policy under its `name`. With `default_action: deny`, a call without a
  key is refused. The key `custom` is not enough. `required_args` and `json_schema` refuse an
  input that is not JSON.
- **`ai_tool_governor` and streams.** With `mode: enforce`, a call that gets more input after
  the event that ends it is refused. Streams that follow the APIs of the providers are not
  affected.
- **`ai_semantic_firewall` metadata.** `ai_semantic_firewall.roles` reports a message `role`
  that no supported API defines as `other`.

## Edge v1.6.0 admission and config changes

Source: Edge `v1.6.0` (`2c97e5870c91b6bef1e553496b6722a6fdb5f832`), compared with `v1.5.0`
(`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`). Edge's
[upgrade guide](https://github.com/ferrum-edge/ferrum-edge/blob/2c97e5870c91b6bef1e553496b6722a6fdb5f832/docs/upgrade_guide.md#at-a-glance-160)
lists each change that can need an action, and how to find the configurations and
requests that it affects. `v1.6.0` refuses more than `v1.5.0`. It adds no environment
variable.

### Breaking schema changes

**`mesh_authz` patterns are narrower**, also in `PluginConfigCreate`. Edge refuses the
same values when it loads a policy. `v1.5.0` refused only those of the last point, and
its schema did not say so. It accepted the others but compared them as plain text, so
they did not match what they seem to describe.

- `?`, `[` and `]` are refused in `from[]` `spiffe_id_pattern`, `namespace_pattern` and
  `trust_domain_pattern`, and in `source_negation` `not_spiffe_id_patterns`,
  `not_namespace_patterns` and `not_trust_domain_patterns`. `*` is the only wildcard. List
  the exact names instead.
- `to[]` `methods` and `not_methods` accept a method, `*`, `<prefix>*` or `*<suffix>`. An
  empty value, text that is not an HTTP method token (`GET POST`), a `*` in the middle
  and more than one `*` are refused.
- `to[]` `paths` and `not_paths` refuse the Istio path templates `{*}` and `{**}`. List
  the exact paths. `*` also matches `/`, so it covers more paths.
- In the three `from[]` patterns, `**` is accepted only as a whole segment between `/`.

### Compatible schema changes

- `a2a_gateway` `policy.methods` accepts the key `SetTaskPushNotificationConfig`, a name
  of `tasks/pushNotificationConfig/set`.
- `ProxyCreate` `upstream_subset` and `UpstreamCreate` `subsets[].name` accept 255
  characters, 128 before (Edge
  [#8325](https://github.com/ferrum-edge/ferrum-edge/issues/8325)). The limit in Edge was
  and is 255 UTF-8 bytes.
- `ProxyCreate` accepts a proxy with `listen_path` and `listen_port` without
  `backend_scheme` (Edge
  [#8323](https://github.com/ferrum-edge/ferrum-edge/issues/8323)). It gets `https`, like
  every other HTTP proxy. A proxy with a `listen_port` still needs `backend_scheme` when it
  has no `listen_path` or sets a field that only stream proxies use, such as
  `frontend_tls: true`. `v1.5.0` refuses such a proxy, so a product that also writes to
  `v1.5.0` keeps sending the field.

### Changed default

- **`ai_semantic_firewall` `streaming.max_window_bytes`** (Edge
  [#8470](https://github.com/ferrum-edge/ferrum-edge/issues/8470)). The default is `65536`
  for the windows `sentence`, `paragraph` and `tokens`, `4096` before. For `bytes` it stays
  `4096`. The schema has no static `default` any more, so an editor that fills in defaults
  takes it from `streaming.window`. Each inspected stream can hold up to 64 KiB. Set
  `4096` to keep the old behavior. Edge records the change as an exception to its support
  policy.

### Refused by Edge, not by the schema

- **FIPS mode.** With `FERRUM_FIPS_MODE=enforce`, an enabled instance is refused when it
  has `allow_plaintext: true` in `serverless_function`, `request_mirror`, `otel_tracing`,
  `opa` or `load_testing`, `approval.allow_plaintext: true` in `ai_tool_governor`,
  `provider.allow_plaintext: true` in `ai_semantic_firewall`, or
  `semantic_embedding_allow_plaintext: true` in `ai_semantic_cache` while
  `semantic_similarity_enabled` is on. It is refused also with an `https://` endpoint.
  Use an `https://` endpoint and remove the option.
- **`ai_tool_governor` with `inspect.a2a_methods: true`.** Two exact keys for one A2A
  method are refused, and `SetTaskPushNotificationConfig` now counts as a name of
  `tasks/pushNotificationConfig/set`. Keep one key.
- **`mesh_authz` conditions.** A `destination.port` value with a sign, such as `+443`, is
  refused. Write `443`.
- **Kubernetes resources.** Edge refuses more `HTTPRoute`, `AuthorizationPolicy`,
  `RequestAuthentication`, `VirtualService`, `DestinationRule` and `ServiceEntry` values
  that it cannot apply. A refused resource can close the workloads or hosts that it
  covers. The upgrade guide has the values and a command for each kind.

### Runtime changes behind unchanged configs

- **Mesh policies match more values.** `methods` and `not_methods` match `*`, `<prefix>*`
  and `*<suffix>`. A `destination.port` value is read as a number, so `0443` is port 443. A
  condition on the claims `scope` or `permission` matches each value of a
  space-delimited string. Some ALLOW policies grant more requests than before, and so do
  DENY policies with such a value in `not_methods` or `not_values`. Review them.
- **Mesh tunnels.** An HBONE CONNECT whose route names an upstream with no target to
  select answers `503`. On a NodeWaypoint, the relays of a peer that is trusted only
  through a configured `asserts` entry are judged as Layer-4 sessions, without HTTP-only
  fields.
- **Request trailers.** HTTP and gRPC request trailers lose every `x-forwarded-*` name. On
  a route with `grpc_web`, a translated request with such a trailer does not reach the
  backend. `v1.5.0` did this only for `x-forwarded-for`, `x-forwarded-proto` and
  `x-forwarded-host`. Headers are not affected.
- **`ai_tool_governor`.** A `server_tool_use` or `mcp_tool_use` block in an Anthropic
  answer follows the tool policy, so a policy with `default_action: deny` needs a key for
  each such tool. A glob key matches an A2A method by each of its names, and an exact key
  no longer governs a tool that is called like the method.
- **`ai_stream_router`** answers `400` for parameters that it cannot translate for
  Anthropic and Gemini, such as strict tools and `web_search_options` (Edge
  [#8440](https://github.com/ferrum-edge/ferrum-edge/issues/8440)). **`ai_federation`**
  refuses a message with a legacy `function_call` for providers that need a translation,
  and passes more OpenAI content parts and `custom` tools to OpenAI-compatible providers
  (Edge [#8431](https://github.com/ferrum-edge/ferrum-edge/issues/8431)).
- **AI answers.** `ai_response_guard` and `ai_semantic_firewall` read the results of tools
  that a provider runs itself. They cannot inspect a Gemini stream in which one part
  holds `text` and other known content, and an instance that refuses such streams refuses
  or cuts it. `ai_tool_governor` with `mode: enforce` refuses an Anthropic stream with two
  tool blocks at one index.
- **AI requests and usage.** `ai_prompt_shield` reads plain strings in content arrays.
  `ai_request_guard` and `ai_prompt_shield` read the input of `custom` tool calls.
  `ai_rate_limiter` no longer counts base64 images and files in tool results as prompt
  text (Edge [#8472](https://github.com/ferrum-edge/ferrum-edge/issues/8472)).
- **`ai_transcript_audit`** can have the key `unread_fields` in `redacted_body`, and
  `response_body_truncated` is `true` in more cases.
- **`udp_logging` with `dtls: true`** and without `dtls_ca_cert_path` trusts only the CA
  bundle of the gateway, when one is set. The public roots are not added.
- **`jwks_auth`** answers a rejected token with a `DPoP` challenge when every provider that
  could accept it sets `require_dpop` (Edge
  [#8458](https://github.com/ferrum-edge/ferrum-edge/issues/8458)).
- **HTTP/3 listeners** follow `FERRUM_TLS_PREFER_SERVER_CIPHER_ORDER` (Edge
  [#8331](https://github.com/ferrum-edge/ferrum-edge/issues/8331)).

## Edge v1.5.0 admission and config changes

Source: Edge `v1.5.0` (`bb0ac8d7ef7b4730503da236ac2ec4ede0a83366`), compared with `v1.4.0`
(`51db83be5d135b3d0351914a5555d52622a98865`). No plugin key, value, bound or description
changes, and `v1.5.0` refuses no configuration that `v1.4.0` accepted. It adds no
environment variable.

One plugin behaves differently without a config change:

- **`request_deduplication`** (Edge
  [#8266](https://github.com/ferrum-edge/ferrum-edge/issues/8266)). A periodic cleanup
  no longer drops the only stored response of a completed operation when active
  requests alone hold the cache over `max_entries`, and a released in-flight marker
  no longer counts during eviction. A repeated request gets the stored response more
  reliably. An in-flight lease no longer starts before a wait for a running cleanup.

## Edge v1.4.0 admission and config changes

Source: Edge `v1.4.0` (`51db83be5d135b3d0351914a5555d52622a98865`), compared with `v1.3.0`
(`31b54427a73511f4702121b35bbc8f4b194f2718`). No plugin key, value or bound changes.
Two descriptions change: `jwks_auth` `cache_verified_tokens`, which now says that
the cache applies to a token that is used repeatedly and that claims are freed up to
a minute after they stop being used, and a proxy's `allowed_ws_origins`. `v1.4.0`
adds no environment variable.

### What v1.4.0 refuses

Edge's [support policy](https://github.com/ferrum-edge/ferrum-edge/blob/51db83be5d135b3d0351914a5555d52622a98865/docs/support_policy.md#tighter-validation)
allows a minor release to refuse more in some cases. `v1.3.0` accepted these, and
Edge marks them **Breaking.** in its
[upgrade guide](https://github.com/ferrum-edge/ferrum-edge/blob/51db83be5d135b3d0351914a5555d52622a98865/docs/upgrade_guide.md#at-a-glance-140).
No plugin config key or value is among them. `ferrum-edge validate --backup` finds
only the attachment; the others depend on traffic, the database server or the build.

- **A restore with a proxy-scoped plugin on a proxy that does not support it** (Edge
  [#8251](https://github.com/ferrum-edge/ferrum-edge/pull/8251)), for example
  `tcp_connection_throttle` on a UDP proxy: `400`. See
  [admin-contracts.md](admin-contracts.md#edge-v140-admin-rules).
- **A value that is too long for its MySQL column** (Edge
  [#8252](https://github.com/ferrum-edge/ferrum-edge/pull/8252)), on a server without
  strict mode. It was cut before. See the same section.
- **An HTTP/3 backend response that does not match its `Content-Length`** (Edge
  #8252). The stream of an HTTP/3 client is reset. The body passed as complete
  before. Fix the header in the backend, or leave it out.
- **An uploaded file that the schema of `openapi_validator` does not allow** (Edge
  #8252). A multipart part with a file name is checked by its metadata, such as
  `size`, when the schema describes a file, also when the part has an `encoding`.
  Before, the schema was applied to the content of the file. A part whose schema
  names other members is read as a value, also when it has a file name. Try the
  schema with `enforcement_mode: log_only` first.
- **A custom plugin that writes out every field of `BackendTlsConfig`** (Edge
  [#8297](https://github.com/ferrum-edge/ferrum-edge/issues/8297)). It does not compile,
  because the struct has the new field `inline_key_components`. Take the remaining
  fields from a constructor, for example `..BackendTlsConfig::default_verify()`.

### Changed plugin behavior

- **`ai_semantic_cache` and `response_caching`** (Edge #8252). The cache keys now
  also include the destination and TLS fields of the proxy that a dispatch rule can
  inherit, and `pool_enable_http2`. An edit of one of them no longer serves an answer
  stored before it. After the upgrade, `ai_semantic_cache` entries in Redis are not
  used again, and gateways on `v1.3.0` and `v1.4.0` do not share entries.
- **`ai_semantic_cache` `redis_local_copy_max_bytes`** (Edge #8252). An integer in a
  decimal spelling, such as `1024.0`, is accepted, as the schema already said.
  `v1.3.0` refuses it, so write a plain integer as long as a `v1.3.0` gateway reads
  the config.
- **`ai_semantic_firewall` and `ai_response_guard`** (Edge #8251). They read the
  `message` of the `error` event of a Responses API stream. The firewall reads it
  through `$.output_text`; `max_completion_length` does not count it.
- **AI plugins on streams** (Edge #8252). Text beside the completion in a stream of
  JSON records no longer counts for `max_completion_length`. Redaction leaves the
  accepted values (`const`, `enum`) of a tool schema and its own placeholder alone.
  `ai_semantic_firewall` evaluates each cited source as a text of its own.
- **`waf` rule `FE-ENCODING-001`** (Edge #8251 and #8252). It finds a multipart
  `_charset_` field in more forms, and no longer matches a field whose name only
  ends in `_charset_`, an encoded file name or a second `=` in a form pair.

### Other runtime changes

- **Error classes** (see `vocabularies/gateway-errors.json`). No class or token is
  added. Alerts on a class can need the other one:
  - A native gRPC response that the gateway buffers and the backend cuts off with
    `RST_STREAM` or `GOAWAY` is `protocol_error`. It was `connection_reset` (Edge
    #8252).
  - A mesh sidecar's request that the peer refused with `REFUSED_STREAM`, or excluded
    from a graceful `GOAWAY`, is `connection_pool_error` when it has no body or the
    gateway still holds all of it. It was `protocol_error` (Edge
    [#8258](https://github.com/ferrum-edge/ferrum-edge/pull/8258)).
    `retry_on_connect_failure` alone then decides on a replay, whatever the method. A
    policy that turns it off and lists `502` in `retryable_status_codes` no longer
    replays such a request.
  - An HTTP/3 backend response that does not match its `Content-Length` is
    `protocol_error` when it is longer and `connection_closed` when it is shorter,
    for HTTP/3 clients (Edge #8252).
- **ServiceWaypoint tunnels** (Edge
  [#8254](https://github.com/ferrum-edge/ferrum-edge/issues/8254)).
  `ferrum_mesh_service_waypoint_l7_tunnel_terminations_total` has the new `reason`
  `response_failed` for a tunnel whose HTTP/1.1 response failed after its head. It was
  counted as `inner_protocol_error`. This is a metric label, not an error class.
- **Uploads without a declared length** (Edge
  [#8259](https://github.com/ferrum-edge/ferrum-edge/pull/8259)). An HTTP/2 upload without
  `Content-Length` whose first target does not resolve gets the `502` of that
  attempt. Before, the next target got the request without its body.
- **DTLS sessions** (Edge #8252). A DTLS client gets a `close_notify` when the gateway
  ends its session, except when the client's certificate is no longer trusted or its
  authorization has expired.

## Edge v1.3.0 admission and config changes

Source: Edge `v1.3.0` (`31b54427a73511f4702121b35bbc8f4b194f2718`), compared with `v1.2.1`
(`39f4422d16d24aac8e246648900b9c58b72f1d1d`). Two generated plugin schemas,
`jwks_auth` and `ai_semantic_cache`, and `PluginConfigCreate`, which includes
them, change their rules. Each gains one optional key. Edge `v1.2.1` refuses both
keys as unknown, so send them only to `v1.3.0` or later. For a disabled plugin
config it does so only when the config is enabled. No key, value or bound that
`v1.2.1` accepted is refused by the `v1.3.0` schemas.

### New plugin keys

- **`jwks_auth` `cache_verified_tokens`** (Edge
  [#8223](https://github.com/ferrum-edge/ferrum-edge/pull/8223)). Optional
  boolean, default `true`: requests can skip the signature check of a token this
  plugin has already verified twice. Key trust, `exp`, `nbf` and every
  request-specific check still run on each request. Verified claims are used for
  at most 15 minutes after the last signature check, and a sweep once a minute
  then frees them. `false` verifies every request in full and keeps no new
  claims; those already kept are freed the same way.
  `FERRUM_JWKS_VERIFIED_TOKEN_CACHE_MAX_BYTES=0` turns the cache off for every
  instance. That new variable is the memory limit of the process: 64 MiB by
  default, `0`, or 32 KiB to 1 GiB. Edge refuses another value at startup.
- **`ai_semantic_cache` `redis_local_copy_max_bytes`** (Edge
  [#8218](https://github.com/ferrum-edge/ferrum-edge/pull/8218)). Optional
  integer from `0` to `1073741824`, default `0` (off): a memory limit for
  in-memory copies of entries read from Redis, on top of `max_total_size_bytes`.
  It is validated in both sync modes and ignored in `local` mode.

### Changed cache behavior

- **`ai_semantic_cache` in `redis` mode** (Edge
  [#8210](https://github.com/ferrum-edge/ferrum-edge/pull/8210)). An exact
  lookup reads the gateway's own memory first and Redis only when it has no
  fresh entry. Deleting or replacing a key in Redis therefore does not change
  what the gateway that stored the entry serves until that entry expires or is
  evicted. With `redis_local_copy_max_bytes` above `0` the same holds for
  gateways that keep a copy. No config key or bound changes.
- **Cache keys of `ai_semantic_cache` and `response_caching`** (Edge
  [#8233](https://github.com/ferrum-edge/ferrum-edge/pull/8233)). The keys
  now include how the proxy reaches its backend, for example `dns_override`,
  `upstream_subset`, the backend TLS settings and, for `ai_semantic_cache`,
  `backend_path`. An edit of these no longer serves an answer stored before it.
  After the upgrade, `ai_semantic_cache` entries in Redis are not used again, so
  expect more provider calls until the cache is warm. No config key or bound
  changes.

### Messages that v1.3.0 refuses

Edge's [support policy](https://github.com/ferrum-edge/ferrum-edge/blob/31b54427a73511f4702121b35bbc8f4b194f2718/docs/support_policy.md#tighter-validation)
allows a minor release to refuse more in some cases. `v1.2.1` accepted these, and
Edge marks them **Breaking.** in its
[upgrade guide](https://github.com/ferrum-edge/ferrum-edge/blob/31b54427a73511f4702121b35bbc8f4b194f2718/docs/upgrade_guide.md#at-a-glance-130).
No plugin config key or value is among them. Only the stored attachment can be
found with `ferrum-edge validate`; the others depend on traffic.

- **A bare LF in an HTTP/1.1 chunked trailer section** (Edge
  [#8244](https://github.com/ferrum-edge/ferrum-edge/pull/8244)). A chunked
  body with such a line end is refused; it was read before. This affects clients
  and backends that write chunked trailers themselves and end a line with LF
  alone. End each line with CRLF.
- **HTTP/1.1 heads above 408 KiB** (Edge #8244): a response head from a backend, or
  a request head to the Admin API. Before, such a head could pass, depending on how
  it arrived. The limit has no setting. Send the data in the body, or use fewer and
  smaller headers.
- **`POST /batch` next to an invalid `udp_rate_limiting` attachment** (Edge
  [#8230](https://github.com/ferrum-edge/ferrum-edge/pull/8230)). It answers
  `409` when only its second check finds the attachment; see
  [admin-contracts.md](admin-contracts.md#edge-v130-admin-rules).
- **An HTTP/3 CORS preflight with a body behind an empty DATA frame** (Edge
  [#8236](https://github.com/ferrum-edge/ferrum-edge/issues/8236)). It counts as a
  preflight with a body, so a route with `grpc_method_router` answers `403`
  instead of the `cors` answer. Send the preflight without a body, as browsers do.
- **A DTLS 1.2 backend that picks a key exchange group the gateway did not
  offer** (Edge [#8243](https://github.com/ferrum-edge/ferrum-edge/pull/8243)). The
  handshake does not complete. Fix the backend, or add its group to
  `FERRUM_TLS_KEY_EXCHANGE_GROUPS` (default `X25519,secp256r1`), which applies to
  TLS as well.
- **Malformed DTLS handshake messages** (Edge #8243): extra bytes at the end of a
  message, or an empty or malformed list in an extension that the gateway reads,
  such as `supported_groups`, `ec_point_formats` or `use_srtp`. Such a message is
  dropped, so the handshake does not complete; both were ignored before. Update the
  DTLS library of the client or backend.

### Other runtime changes

- **Error classes** (Edge #8244). Two existing `ErrorClass` values cover more
  cases. `protocol_error`: a backend HTTP/2 reset or `GOAWAY` with `NO_ERROR`
  that cuts a response body short. The response now fails and counts against the
  target; it passed as complete before. An HTTP response that the gateway buffers
  answers `502`. A native gRPC response that the gateway buffers has the class
  `connection_reset` instead and answers `UNAVAILABLE` under HTTP `200`.
  `connection_pool_error`: a new HTTP/1.1 connection that the backend closes while
  the request still waits to be sent on it, on the reqwest path too, so
  `retry_on_connect_failure` applies whatever the method. A failed first write
  stays `connection_reset` or `connection_closed`. See
  `vocabularies/gateway-errors.json`.
- **HTTP/1.1 request heads** (Edge #8244). The size of the whole head, request
  line included, is checked more strictly against `FERRUM_MAX_HEADER_SIZE_BYTES`
  (at least 8 KiB). A head above it was already refused with `431` or `400` and
  is now more often the `431` without a body, for gRPC-Web too.
- **`Content-Length` next to `Transfer-Encoding`** (Edge #8244). When an HTTP/1.1
  backend sends both, the response is read as chunked and `Content-Length` is not
  passed on.
- **Empty HTTP/3 DATA frames** (Edge #8236). They no longer end a body or a
  tunnel, so uploads and responses that continue after one now work.
- **DTLS 1.3 sessions to a backend** (Edge #8243). They no longer end 40 seconds
  after the start.
- **Upstream changes that keep their `updated_at`** (Edge
  [#8224](https://github.com/ferrum-edge/ferrum-edge/issues/8224)) take effect through incremental polling and control-plane deltas
  too.
- **A TCP or UDP proxy edited into an HTTP proxy** (Edge
  [#8234](https://github.com/ferrum-edge/ferrum-edge/issues/8234)) closes its old
  port.

## Edge v1.2.1 admission and config changes

Source: Edge `v1.2.1` (`39f4422d16d24aac8e246648900b9c58b72f1d1d`), compared with `v1.2.0`
(`409d89d65fa3df52f014e669d43735337dbd9865`). There is no plugin configuration,
resource schema or admission change. `openapi.yaml` bumps only `info.version`
and five example version strings (`1.2.0` to `1.2.1`), and all 82
`plugin-config-schemas/` files and five `resource-schemas/` files update only
`$id`, top-level provenance `description` and `x-generated.source` metadata.
Runtime fixes in `v1.2.1`:

- **HTTP/2 and gRPC requests on a closing connection** (Edge
  [#8205](https://github.com/ferrum-edge/ferrum-edge/pull/8205)). A request that
  is handed to a backend HTTP/2 connection while that connection closes fails at
  once with the existing class `connection_pool_error`. It waited for
  `backend_read_timeout_ms` before, or without a limit when that is `0`. The
  request did not reach the backend, so `retry_on_connect_failure` applies when
  its body can be sent again. A native gRPC call whose request body is streamed
  cannot be sent again and has the class `connection_reset`.
- **Data plane `Subscribe` wait** (Edge #8205). A data plane waits at most 30
  seconds for a control plane to answer `Subscribe`; it waited 150 seconds
  before.
- **Mesh configuration clients** (Edge
  [#8206](https://github.com/ferrum-edge/ferrum-edge/pull/8206)). The connection
  as a whole, TLS handshake included, is limited to 20 seconds. The `xds` and
  `stock_xds` clients use `FERRUM_MESH_XDS_CONNECT_TIMEOUT_SECONDS` plus 10
  seconds when that is longer; the native `MeshSubscribe` client does not.
- **SPIRE agent client** (Edge #8206). The agent has 60 seconds to send its
  first message, and an HTTP/2 keepalive ends a stream that stopped answering. A
  failure increments `ferrum_mesh_cert_rotation_failures_total` and sets
  `ferrum_mesh_ca_health` to `0`. At startup a mesh process still exits when it
  has no identity after 30 seconds, before that limit is reached.
- **Sample `docker-compose.yml`** (Edge
  [#8204](https://github.com/ferrum-edge/ferrum-edge/pull/8204)). The `cp-dp`
  profile publishes the control plane's gRPC port on host loopback only.

## Edge v1.2.0 admission and config changes

Source: Edge `v1.2.0` (`409d89d65fa3df52f014e669d43735337dbd9865`), compared with `v1.1.1`
(`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`). Edge's
[upgrade guide](https://github.com/ferrum-edge/ferrum-edge/blob/409d89d65fa3df52f014e669d43735337dbd9865/docs/upgrade_guide.md#upgrading-to-120)
describes each change for operators.

### Breaking schema changes

- **`config` is required while enabled for ten more plugins** (Edge #7953):
  `a2a_gateway`, `api_chargeback`, `body_validator`, `cors`, `graphql`,
  `grpc_deadline`, `grpc_method_router`, `mesh_outbound_registry`,
  `request_transformer` and `response_transformer`. 57 plugins require it, 47 at
  `v1.1.1`. Edge already refused the omission when it built the plugin; the
  schema now says so. For every other plugin an omitted `config` is stored and
  validated as `{}` instead of `null`, and an explicit `null` is kept. Always
  send `config` for these plugins.
- **`ai_transcript_audit` `redaction.builtins` has `uniqueItems: true`**
  (Edge #8138). Remove duplicate names.

### Compatible schema changes

- `proxy_alerts` accepts channel types `pagerduty` and `opsgenie` (Edge #7613).
  Their `api_url`, `routing_key` and `api_key` have new rules in
  `vocabularies/plugin-config-sensitivity.json`: a product that displays or
  stores plugin configs withholds them before it accepts the new channels.
- `jwks_auth` `providers[]` accepts `allow_id_tokens`, `required_token_types`
  and `required_claims` (Edge #8033). A token that identifies itself as an
  OpenID Connect ID token is refused unless `allow_id_tokens` is `true`, so a
  deployment that sends ID tokens sets it.
- `ai_rate_limiter` and `ai_token_metrics` accept `provider: ollama`
  (Edge #8169), and `ai_request_guard` accepts `supported_schema: ollama`
  (Edge #8178).
- `ai_semantic_firewall` `extraction.request_json_paths` has eight new values
  (Edge #8193, #8184) and `extraction.response_json_paths` has twenty
  (Edge #8176, #8192, #8194). They are also in the defaults. A config that lists
  its paths keeps exactly those paths, so an editor that writes the defaults
  into a config takes the new lists.
- `mesh_authz` and `workload_metrics` accept `local_trust_domain`
  (Edge #8158). `trust_domain_aliases` now names a set of equivalent trust
  domains, and both the peer's and the asserted domain must be in it. A config
  written by hand sets `local_trust_domain` or lists every member; one alias
  alone joins nothing.
- `ErrorClass`, which `proxy_alerts` rules name, has `request_header_too_large`
  and `backend_protocol_mismatch` (Edge #8082, #8170).
- `UpstreamCreate` passive health checks accept `min_health_percent`,
  `consecutive_gateway_errors`, `consecutive_local_origin_failures` and
  `split_external_local_origin_errors` (Edge #7609).

### Refused by Edge, not by the schema

- A proxy `backend_path` or an upstream target `path` with `?`, `#` or
  whitespace, on every operator entry point (Edge #7894). Rows that are already
  stored keep loading with a warning, and the next write of such a row must
  correct the path.
- A configured regular expression, or the patterns of one plugin config or one
  namespace together, above Edge's size limits (Edge #8138). `~regex` listen
  paths and patterns inside configured JSON Schemas count too. Ordinary patterns
  are far below the limits; Edge names the limit in its error.
- `mcp_gateway` `servers.*.headers` that name a hop-by-hop, framing or session
  header in an underscore spelling, or two headers that differ only in `_` and
  `-` (Edge #8065, #8113), and a `policy.resources` deny key with more than eight
  levels of nested percent-encoding (Edge #8139).
- `api_chargeback_sink` `spool.dir` that starts with a `.` component or contains
  a `..` component, unless `spool.enabled` is `false` (Edge #7885). A query or
  fragment in `clickhouse.url` logs a deprecation warning; use
  `clickhouse.insert_query_params`.
- A new or changed explicit `redis_key_prefix` from a namespace-bounded
  `operator` token, unless it is the addressed namespace or starts with
  `<namespace>:` (Edge #7976).
- `prometheus_metrics` and mesh telemetry `tag_overrides` that name `reporter`,
  which is a label of the mesh metrics now (Edge #8080).
- `MeshOutlierDetection` consecutive thresholds above `16777215` (Edge #7609),
  and `Workload` and `MeshEndpoint` weights above `65535` (Edge #7618).

A TCP, UDP or DTLS proxy whose upstream uses `service_discovery.provider: mesh`
still loads, with a warning. It serves only targets that a plain socket can
reach (Edge #8201).

### Runtime changes behind unchanged configs

- **Routes with a plugin that cannot run on a protocol.** WebSocket upgrades
  answer `403` on routes with `serverless_function` or `ai_request_guard`
  (Edge #8149). An enforcing `ai_response_guard`, and an `ai_transcript_audit`
  with `on_buffer_full: reject` or `on_sink_error: reject`, refuse native gRPC
  and WebSocket requests that they cannot read (Edge #8132). The rejection phase
  is `route_protocol_admission`.
- **Request bodies.** `graphql` accepts only a UTF-8 JSON body and refuses GraphQL
  parameters in the URL of a `POST` (Edge #8127). `request_transformer` body
  rules answer `400` for a JSON body they cannot read (Edge #8128).
  `openapi_validator` accepts one reading of a multipart or form body
  (Edge #8136, #8172). Validators refuse a body in an encoding they cannot read
  (Edge #8145). AI and MCP request policies judge JSON by its bytes and charset,
  not by its label (Edge #8159), and refuse member names in another letter case
  (Edge #8191).
- **Header names.** Request rules of `request_transformer` and the credential
  removal of the authentication plugins cover every `_` and `-` spelling of a
  name (Edge #8144, #8113). In `pre_proxy` mode, `serverless_function` answers
  with code `ambiguous_header_spelling` when the request carries a spelling of a
  forwarded header that `forward_headers` does not list (Edge #8144).
- **AI output limits.** `ai_request_guard` and `ai_rate_limiter` read more
  output-cap fields, Ollama `options.num_predict` included (Edge #8178, #8184).
- **AI tool policies.** `ai_tool_governor` checks every name in a tool definition.
  A policy with `default_action: deny` may need keys for the tools in a
  namespace, for provider tool types and for Gemini built-in tools (Edge #8196).
- **AI responses.** `ai_response_guard`, `ai_semantic_firewall` and
  `ai_tool_governor` read more provider response shapes and streams, and an
  enforcing one answers `502` for a completion it cannot read (Edge #8148).
- **`a2a_gateway`** decides gRPC methods on the backend path (Edge #8131), and
  **`mcp_gateway`** resource denies cover every spelling of a resource
  (Edge #8139).
- **Backends on cloud metadata addresses.** The default block covers more exact
  hosts outside link-local, `168.63.129.16` among them (Edge #8143). An exact
  entry in `FERRUM_BACKEND_ALLOW_CIDRS` permits one.
- **Logs and billing.** A log record above the size limit is shortened and lists
  the cut fields in `truncated_fields` instead of being dropped, unless fewer
  than 256 bytes are left for it (Edge #8152). For `kafka_logging` the partition
  key counts against `max_entry_bytes`. A
  non-gRPC answer to a gRPC request is billed at its HTTP status and carries
  `metadata.non_grpc_response` (Edge #8132). `api_chargeback_sink` sends
  `received_at` as a string of decimal Unix seconds (Edge #7730).
  `ai_transcript_audit` hashes the decoded text of a compressed response and has
  new `response_hash_scope`, `response_body_omitted_reason` and call `result`
  values (Edge #8186).

## Edge v1.1.1 admission and config changes

Source: Edge `v1.1.1` (`ff9cd8e0fc4a1456505d378d922773e9b3fbdb13`). Zero plugin
configuration, resource schema or admission changes relative to `v1.1.0`:
`openapi.yaml` bumps only `info.version` and five example version strings
(`1.1.0` to `1.1.1`), and all 82 `plugin-config-schemas/` files and five
`resource-schemas/` files update only `$id`, top-level provenance `description`
and `x-generated.source` metadata. Two runtime/security fixes ship in `v1.1.1`:

- **Native HTTP/3 backend `Host` synthesis and deduplication** (Edge #7590,
  #7594): both H3-to-H3 (`build_h3_backend_headers`) and H1/H2-to-H3
  (`build_http3_backend_headers`) backend dispatch match `host` and `:authority`
  case-insensitively, emit at most one `Host` header (exact lowercase `host`
  winning over other spellings and `:authority` when
  `preserve_host_header: true`), synthesize the selected backend target's
  normalized authority (default HTTPS port `443` omitted, IPv6 literals
  bracketed) whenever `preserve_host_header` is `false` or no authority
  survives request transforms (for example, a request plugin removes or renames
  `Host`), and propagate mixed-case `Host` headers consistently to
  `X-Forwarded-Host` and `Forwarded`.
- **`serde_json` updated to `1.0.157`** (Edge #7599): resolves
  `RUSTSEC-2026-0649`, `RUSTSEC-2026-0650` and `RUSTSEC-2026-0659` with no
  configuration or admission changes.

## Edge v1.1.0 admission and config changes

Source: Edge `v1.1.0` (`2835498fa6b0f270ea3e1110553fed55e2fc3c0c`). Zero plugin configuration or
resource schema changes relative to `v1.0.1`: every `config_schema.pointer`,
`config_required_when_enabled` and `scope_constraint` conditional in
`PluginConfigBase` is unchanged, and the regenerated `plugin-config-schemas/`
and `resource-schemas/` files differ from `v1.0.1` only in `description` text
(`ai_rate_limiter`, `ai_federation` `providers[].base_url`, and, in
`resource-schemas/`, `ProxyCreate` `backend_path`, `ConsumerCreate` credentials
and the copies in `PluginConfigCreate`) plus `$id`, provenance and
`x-generated.source`. A config that `v1.0.1` admits is admitted unchanged.
These runtime refusals and request-shaping rules change:

- **Repeated query credentials are refused.** When `key_auth`
  (`query:<name>`), `jwt_auth` (`token_lookup: query:<name>`), `jwks_auth` or
  `oauth2_introspection` (`from_params`) is configured with a query credential
  name that occurs in more than one `&`-separated pair of a request (matched by
  raw spelling or any percent/form decoding, including a valueless or
  same-value repeat), the authentication phase refuses the whole request with
  that plugin's `401` (`Ambiguous API key query parameter` or
  `Ambiguous token query parameter`) before any mechanism runs, in either
  `auth_mode`, even when the owning instance is skipped by its execution
  trigger; no other mechanism can authenticate the request or supersede the
  refusal. A skipped owner's challenge is left out of `WWW-Authenticate`. Like every authentication refusal, it is normalized by protocol: ordinary HTTP gets the `401`, native gRPC gets `UNAUTHENTICATED` in an HTTP `200` response, and gRPC-Web gets HTTP `200` with `UNAUTHENTICATED` in its trailer frame.
  `oidc_relying_party` refuses a callback that repeats `state`, `code` or
  `error` with `400` (`Repeated callback parameter`) before it consumes the
  pending login. A product that builds requests or test traffic must send each
  configured query credential once.
- **`ai_rate_limiter` refuses an oversized request with `400`** (Edge #7568).
  A request whose own reservation (the estimate for the configured
  `count_mode`, by default the prompt estimate plus an output cap such as
  `max_tokens`) is larger than the effective ceiling (`token_limit`, or the
  matching `consumer_limits` / `model_limits` entry) is refused before the
  budget is consulted with a non-retryable `400`, no `Retry-After`, and a body
  naming the estimate and the ceiling; with `expose_headers: true` it carries
  only `x-ai-ratelimit-limit` and `x-ai-ratelimit-window`. `v1.0.1` answered it
  with a budget `429` and `Retry-After`. Ordinary budget `429`s keep their status
  and `Retry-After`; their body now names the reservation when it is nonzero,
  and with `expose_headers: true` `x-ai-ratelimit-remaining` reports the budget
  actually left (`0` when a centralized rollback cannot be confirmed). A compressed request whose decoded
  body is first readable at the final request-body stage is checked there
  against the window it is charged to. The `400` still counts in
  `ferrum_rate_limit_exceeded_total`.
- **`backend_path` and target `path` join with one slash** (Edge #7567). A
  base path ending in `/` joined to a forwarded path starting with `/` drops
  one slash (`/base/` + `/x` forwards `/base/x`, not `/base//x`); a fully
  stripped request still forwards the base path with its trailing slash. This
  changes no admission rule, only the forwarded path.
- **`ai_federation` `providers[].base_url`** is documented as the complete
  request URL (Edge issue #7570, PR #7579): the plugin appends no provider path or model, so an
  override must include the provider API path, and for `google_gemini`,
  `google_vertex` and `aws_bedrock` it pins the entry to the model in the URL.
  The schema, pattern and admission are unchanged.

## Edge v1.0.1 admission and config changes

Source: Edge `v1.0.1` (`a2974b9f1594de32fec3722612f899946486a8ab`). Zero
plugin configuration, resource schema or runtime admission changes relative to
`v1.0.0`: no Rust source files under `src/` changed, and `openapi.yaml` bumps
only `info.version` and five example version strings (`1.0.0` to `1.0.1`). All
82 `plugin-config-schemas/` files and five `resource-schemas/` files update
only `$id`, `description` provenance text and `x-generated.source` metadata.

## Edge v1.0.0 admission and config changes

Source: Edge `v1.0.0` (`300d8d064e2ebf2e1d729978f696b0d132884576`), including
Edge PRs #7487, #7491, #7499, #7511–#7517, #7520, #7524, #7531 and #7538.
Every `config_schema.pointer`, `config_required_when_enabled` and
`scope_constraint` conditional in `PluginConfigBase` is unchanged from
`v0.9.21`.

- **Closed `PluginConfigBase` and resource objects** (Edge #7520, #7524):
  `PluginConfigBase` adds `additionalProperties: false` in `openapi.yaml`,
  matching the existing runtime refusal of unknown top-level plugin config
  keys. Every nested proxy, upstream, trust-bundle and native mesh resource
  object, along with the Admin API request bodies `CreateNamespaceRequest`
  (`POST /namespaces`), `UpdateNamespaceRequest` (`PUT /namespaces/{name}`),
  `AcmeCertificateRequest`, `AcmeOrderRequest`, `AcmeOrderFinalizeRequest`,
  `AcmeRenewRequest`, `ManagedTlsCertificateRequest`,
  `ManagedTlsCaBundleRequest`, `ManagedTlsCrlRequest`,
  `ManagedTlsOcspResponseRequest`, `ManagedTlsJwksRequest`,
  `TlsValidateRequest` (`POST /admin/tls/validate`) and the inline
  `POST /mesh/egress-scope/test` body, is also closed with
  `additionalProperties: false` (`ConsumerCreate` was already closed at its top
  level with `unevaluatedProperties: false`, and `POST /api-specs` continues to
  accept an OpenAPI document object), and `PassiveHealthCheck` removes
  `gateway_error_codes` and `split_external_local_origin_errors`. Free-form
  maps (`labels`, plugin `config`, consumer `credentials`) stay open; built-in
  plugin configs remain closed by each plugin's own schema.
- **Mesh route dispatch and authorization additions** (Edge #7499, #7538):
  `MeshAuthzConfig` adds optional read-only
  `node_waypoint_route_destination_workloads` and
  `node_waypoint_route_destination_policies` for ReferenceGrant-authorized
  cross-namespace VirtualService destinations. `MeshRouteDispatchConfig` adds
  optional `rules[].fault.secondary_abort` (with its own optional `body`;
  `rules[].fault.abort.body` was already in `v0.9.21`) and explicit
  `rules[].fault` `allOf` rules requiring at least one of `delay` or `abort`
  when non-null and requiring `abort` when `secondary_abort` is non-null.
  `AiSemanticCacheConfig` updates description text only (Edge #7531).
- **Runtime timestamp bounds off `chrono`** (issue #7419; Edge #7511–#7517):
  parsed timestamps are UTC instants in years `-9999..=9999` and leap seconds
  (`:60`) normalize to the following second. `transaction_debugger` refuses an
  out-of-range `capture_expires_at`, `response_caching` treats an out-of-range
  HTTP date as unparseable, and `soap_ws_security` refuses out-of-range
  instants (including `9999-12-31T23:59:60Z`).
- **Duplicate JSON keys and API-spec extensions** (Edge #7487, #7491, #7539):
  file-mode JSON configs, offline config backups and config migration refuse
  repeated JSON object keys; `POST`/`PUT /api-specs` and `POST /restore`
  reject positional `x-ferrum-plugins` entries, `$serde_json::private::RawValue`
  keys in plugin config subtrees, and unknown keys inside `x-ferrum-proxy` and
  `x-ferrum-upstream`.

## Edge v0.9.21 admission and config changes

Source: Edge `v0.9.21` (`f9915358c8032214f4034a17c28cdf72d14006c3`), including
Edge PRs #7080, #7081, #7086, #7245, #7340, #7369, #7373, #7378, #7384, #7389,
#7410, #7412, #7417, #7464, #7465, #7466, #7467, #7468 and #7469. Every
`config_schema.pointer`, config-required and scope conditional in
`PluginConfigBase` is unchanged.

- **Removed keys and aliases** (rejected as unknown keys by closed configs):
  `HmacAuthConfig` removes `ferrum-hmac-v1` and `allow_unsafe_replayable_v1`
  (`replay_scope` is required for every profile); `IpRestrictionConfig` removes
  `mode`; `JwksAuthConfig` removes `providers[].audience` (use `audiences`);
  `McpGatewayConfig` removes `discovery.hide_denied_items`, the
  `allow_immediately` and `expose` enum aliases, and the `startup` alias;
  `ResponseCachingConfig` removes `cache_key_include_query` and
  `cache_key_include_consumer`; `TcpConnectionThrottleConfig` removes
  `cleanup_interval_seconds`; `WorkloadMetricsConfig` removes
  `disable_span_reporting`, `disableSpanReporting` and `accessTokenEnv`;
  `AiSemanticFirewallConfig` removes `log_raw_text`.
- **Log-sink failure policies** (Edge #7369): `http_logging`, `udp_logging`,
  `statsd_logging`, `loki_logging` and `ws_frame_logging` move from
  `optional_fail_open` to `keep_last_known_good`, so every log sink rejects an
  invalid enabled candidate while keeping the prior generation serving.
- **Managed JWKS references** (Edge #7373, #7378): `JwksAuthConfig` and
  `OidcRelyingPartyConfig` gain `providers[].jwks_source` (`^managed://`) as a
  distinct provider `oneOf` branch. Enabled configs require a present, usable
  record (`400` on plugin/batch/restore, `422` on API-spec import); disabled
  configs may stage before the record exists. Registered as TLS material
  ([admin-contracts.md](admin-contracts.md#admin-authorization-and-write-rules)).
- **Loopback IP-literal cleartext and transport rules** (Edge #7080, #7340):
  gateway-dialed cleartext URLs in `JwksAuthConfig`, `Oauth2IntrospectionConfig`,
  `OidcRelyingPartyConfig` and `AiTranscriptAuditConfig` admit `http://` only
  for loopback IP literals (`127.0.0.0/8` or `[::1]`), not `localhost`; under
  `client_auth.method: none`, OIDC and OAuth2 introspection require a loopback
  IP-literal endpoint regardless of scheme. `RequestMirrorConfig` gains
  `allow_plaintext` (default `false`), without which cleartext mirrors are
  admitted only to a loopback IP literal. `ApiChargebackSinkConfig`
  `clickhouse.tls` refuses `verify_hostname: false` without `ca_file` or
  `insecure_skip_verify: true`.
- **NodeWaypoint routing and weighted splits** (Edge #7384, #7389):
  `MeshRouteDispatchConfig` gains `weighted_splits` (up to 64 closed entries,
  1–32 legs with `upstream_id`, `weight`, optional `originate_tls`); `rules`
  may be empty when `weighted_splits` is non-empty, and enabled configs check
  every split and leg `upstream_id`. `MeshAuthzConfig` gains read-only,
  mesh-populated `node_waypoint_route_branches` (with `weighted_split` and
  `own_is_weighted_split` flags). `MeshAuthzConfig` and `WorkloadMetricsConfig`
  share `MeshTrustedHboneAssertors`, and SPIFFE trust domains follow SPIFFE-ID
  section 2.1 (`^[a-z0-9._-]+$`, max 255).
- **Triggers, external-identity authority and mapped-Consumer isolation** (Edge
  #7417, #7465, #7466): `PluginTriggerMatch` adds `external_identity` and
  `external_identity_authority` (`^[0-9A-Fa-f]{64}$`), and `consumer` matches
  mapped Consumers only. Consumer-name lists in `waf`, `openapi_validator`,
  `rate_limiting` and `ai_rate_limiter` match mapped Consumers only; limiter
  and chargeback keys separate mapped Consumers from realm-qualified external
  principals (`external:<mechanism>:<authority>:<identity>`).
  `AccessControlConfig` external-identity allow/deny entries gain optional
  `authority` (`^[0-9A-Fa-f]{64}$`) to bind the verifying authority.
- **Additional bounds and hardening**: `AiResponseGuardConfig` caps
  `grpc.max_messages` at `1024` and `grpc.max_message_bytes` at `67108864`
  (Edge #7081); `OidcRelyingPartyConfig` emits canonical post-login redirects
  and rejects ASCII control characters, backslashes or whitespace-only values
  in `post_login_default_path` (Edge #7467), rejects non-string
  `private_key_jwt_alg`/`private_key_jwt_kid` (Edge #7086) and refuses
  `${NAME}` in `client_secret` (with `Oauth2IntrospectionConfig`);
  `ApiChargebackConfig` and `ApiChargebackSinkConfig` spell price bounds
  `1.0e+288` for YAML 1.1 compatibility (Edge #7412); `McpGatewayOpenApiOperation`
  paths must stay under the proxy listen path and outside `endpoint.path`
  (Edge #7410); `A2aGatewayConfig` fails JSON-RPC classification closed while
  `discovery.rewrite_agent_card_urls` is on (Edge #7468); `request_transformer`
  and `response_transformer` refuse duplicate-member JSON and strip a leading
  UTF-8 BOM in body rules (Edge #7469); `AccessLogFilterExpression` adds
  `latency_above_ms` (Edge #7245); `OpenapiValidatorConfig.error_truncate_chars`
  defaults to `256`; and Redis-backed plugins drop static OpenAPI key-prefix
  defaults and classify `redis_url` in sensitivity schemas (Edge #7460).

## Closed nested plugin configs

Source: Edge PRs
[#6967](https://github.com/ferrum-edge/ferrum-edge/pull/6967) owner commit
[`ac8190eb27a707103380f386a183e178eaa417d1`](https://github.com/ferrum-edge/ferrum-edge/commit/ac8190eb27a707103380f386a183e178eaa417d1)
and [#6972](https://github.com/ferrum-edge/ferrum-edge/pull/6972) owner commit
[`85921720bf8b0fdf2b1a8d02379e52a6e6316cac`](https://github.com/ferrum-edge/ferrum-edge/commit/85921720bf8b0fdf2b1a8d02379e52a6e6316cac),
issue #6616.

Plugin configs were already closed at their root. Edge `v0.9.19` and earlier
ignore unknown keys in some nested objects; from `v0.9.20` every built-in
plugin config rejects an unknown key at every depth, at admission and when
stored configuration is loaded. Operator-named maps, such as header maps, are
unchanged. Every `config_schema.pointer`, registration, failure policy and
`PluginConfigBase` conditional is unchanged. The pinned OpenAPI publishes the
closure in these referenced components:

- `WorkloadMetricsConfig` (`workload_metrics`): `metrics`, each
  `tag_overrides` entry and its `operation`, `direction_emit`, and each
  tracing `provider` envelope and its `config` gain
  `additionalProperties: false`. An `operation` carries only its own type's
  members: `remove` none, `rename` `new_name`, `set` `value`, and `set_expr`
  exactly one of `expression` and `cel` (`v0.9.19` accepted either or both).
- `MeshAuthzPolicyScope` (`mesh_authz` policy `scope`): every `kind`
  variant is closed, including `mesh_wide`. Each `target_refs` attachment is
  closed and requires `kind` and `name`; `namespace` is required for the
  `service` and `gateway` kinds and refused for `gateway_class`.
- `MeshAuthzConfig` (`mesh_authz`): `node_waypoint_route_upstreams` entries
  and their targets are closed. The description states that the embedded
  `mesh_slice` root and `ext_authz_providers` entries, with their header and
  body objects, are closed too; the runtime deserializer enforces that, not a
  schema keyword.

The owner changelog lists further runtime-only closures in `mesh_authz`: the
`custom` action, `request_authentications` and their JWT rules,
`peer_authentications`, and `multi_cluster` with its remote-cluster and
east-west-gateway entries. Mesh inventory objects (`workloads`, `services`)
stay tolerant of unknown fields. Mesh Telemetry documents on native, file and
Ferrum xDS slices are closed at every level in the same release. From
`v0.9.20` a data plane refuses a mesh slice from a newer control plane that
adds a closed member and keeps serving its last-good slice, so the owner
upgrades mesh control and data planes together.

A product that generates these plugin configs or mesh policies should remove
misspelled or obsolete nested keys and send `name`, plus `namespace` where
required, on every `targetRefs` attachment before targeting Edge `v0.9.20`.
There are no new envelope fields or vocabulary values.

## Native Kafka producer keys

Source: Edge PR
[#6551](https://github.com/ferrum-edge/ferrum-edge/pull/6551), issue #6539,
owner commit
[`803d0f972383521a116022ad70b3b56d6f9dacf9`](https://github.com/ferrum-edge/ferrum-edge/commit/803d0f972383521a116022ad70b3b56d6f9dacf9).

Edge `v0.9.17` and earlier admit these keys. From `v0.9.19`, `kafka_logging`
`producer_config` keys that load native code, run a host command, or make
librdkafka read or write a gateway file are refused for **every** token,
`admin` included (`400` on a direct plugin-config write, `422` on an API-spec
import or replacement through `x-ferrum-plugins`; config loads and snapshot
publication reject the generation): `plugin.library.paths`, `ssl.engine.location`,
`ssl.engine.id`, `ssl.providers`, `sasl.kerberos.kinit.cmd`,
`sasl.kerberos.keytab`, `sasl.oauthbearer.assertion.private.key.file`,
`sasl.oauthbearer.assertion.file`,
`sasl.oauthbearer.assertion.jwt.template.file`, `https.ca.location` and
`offset.store.path`. Matching ignores case and a `topic.` prefix, and applies
to disabled rows, API-spec imports and every node's snapshot publication. A node that
sets `FERRUM_KAFKA_ALLOW_NATIVE_CONFIG=true` admits them for unconfined
tokens; an `ns`-claimed `operator` still cannot introduce or change them. The
owner keeps the list as `KAFKA_NATIVE_PRODUCER_KEYS` in
[`src/admin/crud/scoped_references.rs`](https://github.com/ferrum-edge/ferrum-edge/blob/803d0f972383521a116022ad70b3b56d6f9dacf9/src/admin/crud/scoped_references.rs). This is an owner runtime refusal and
OpenAPI description text, not a new envelope field or vocabulary value.

## Allow-lists, claim-header bounds and LDAP group cache

Source: Edge PRs
[#6635](https://github.com/ferrum-edge/ferrum-edge/pull/6635), owner commit
[`6f78ca1868d82aea7de74fd3738ca84720d7858b`](https://github.com/ferrum-edge/ferrum-edge/commit/6f78ca1868d82aea7de74fd3738ca84720d7858b),
[#6645](https://github.com/ferrum-edge/ferrum-edge/pull/6645), owner commit
[`7e5225af4d2b21f167a916afb17707091ab19804`](https://github.com/ferrum-edge/ferrum-edge/commit/7e5225af4d2b21f167a916afb17707091ab19804),
and [#6637](https://github.com/ferrum-edge/ferrum-edge/pull/6637), owner commit
[`fed841c6cbcb0d2e16f6ccbcc9df4447ad00b054`](https://github.com/ferrum-edge/ferrum-edge/commit/fed841c6cbcb0d2e16f6ccbcc9df4447ad00b054);
issues #6607, #6610, #6609, #6620 and #6611.

Edge `v0.9.19`
`openapi.yaml` enforces the changes below and admits the new
`ldap_auth` field. Edge `v0.9.17` admitted empty `access_control` allow-lists
and the older `claim_headers` objects, and rejected `group_cache_ttl_seconds`
as an unknown property. Every `config_schema.pointer` is unchanged.
From Edge `v0.9.19`:

- `AccessControlConfig`: `allowed_consumers` and `allowed_groups` gain
  `minItems: 1` and lose `default: []`. A present but empty allow-list is
  refused at config validation instead of meaning "no allow restriction";
  omit the key for that. Empty deny-lists stay valid.
- `IpRestrictionConfig`: `mode` is marked `deprecated: true`. It never changed
  the admission decision and still loads; it only selects the rejection reason
  for an address that is both outside `allow` and on `deny`.
- `JwksAuthConfig` (global and per-provider),
  `Oauth2IntrospectionConfig` and `OidcRelyingPartyConfig` `claim_headers`:
  `maxProperties: 16`. The runtime
  also refuses claim paths over 256 bytes or containing whitespace/control
  characters, header names over 128 bytes, two mappings naming one header, and
  the strict reserved-destination list `output_claim_headers` already used
  (stated in the property descriptions, not as schema keywords). A resolved
  claim value that is not a valid header value or exceeds 8192 bytes leaves
  the destination absent.
- `Oauth2IntrospectionConfig` description: a JSON `null` `exp`,
  `active_until` or `expires_in` in an introspection response reads as
  omitted (Edge PR #6637, issue #6611).
- `LdapAuthConfig`: new optional `group_cache_ttl_seconds` (integer, default
  `60`, `0`–`86400`) bounding how long a cached credential is admitted without
  re-checking `required_groups`. The `v0.9.19` pin admits this field; the earlier
  `v0.9.17` schema rejects it (`additionalProperties: false`).

A product that generates these plugin configs should stop emitting empty
`access_control` allow-lists and `claim_headers` objects outside those bounds
before targeting Edge `v0.9.19`.

## Validator bypass, mirror allowlist, JWKS providers and CORS

Source: Edge PRs
[#6631](https://github.com/ferrum-edge/ferrum-edge/pull/6631) owner commit
[`bf43642fa30aef69acd6a4e904b9cb92551f39de`](https://github.com/ferrum-edge/ferrum-edge/commit/bf43642fa30aef69acd6a4e904b9cb92551f39de),
[#6634](https://github.com/ferrum-edge/ferrum-edge/pull/6634) owner commit
[`0be964e7b04d51a7b94e4b1430c8fadc68af7c2e`](https://github.com/ferrum-edge/ferrum-edge/commit/0be964e7b04d51a7b94e4b1430c8fadc68af7c2e),
[#6639](https://github.com/ferrum-edge/ferrum-edge/pull/6639) owner commit
[`7466d819cd93c9046865393bd9882235b3e07001`](https://github.com/ferrum-edge/ferrum-edge/commit/7466d819cd93c9046865393bd9882235b3e07001)
and [#6644](https://github.com/ferrum-edge/ferrum-edge/pull/6644) owner commit
[`b862d25f6872aea17b3c2740edae17a6836459d2`](https://github.com/ferrum-edge/ferrum-edge/commit/b862d25f6872aea17b3c2740edae17a6836459d2).

Edge `v0.9.19` `openapi.yaml` enforces the changes
below; `v0.9.17` admitted the older configurations. Every
`config_schema.pointer` is unchanged. From Edge `v0.9.19`:

- `OpenapiValidatorConfig` `bypass.header_present`: each value must be a
  secret string of 16–4096 visible ASCII characters
  (`pattern: "^[!-~]+$(?![\\s\\S])"`, `minLength: 16`, `maxLength: 4096`). A
  `null` (presence-only) value is refused at construction.
- `RequestMirrorConfig` `forward_sensitive_query_allowlist` items: the
  pattern now admits only visible ASCII without `% + = & ? # / @ ;` or
  surrounding whitespace (brackets such as `filter[key]` are allowed). Entries
  that are not credential-shaped names, built-in or by operator pattern, are
  still refused at construction (runtime-only rule). The description of
  credential-shaped header and query names that are stripped by default widens
  accordingly.
- `JwksAuthConfig` `providers`: `maxItems: 64`. The runtime also refuses a
  set where the providers sharing one `issuer`, plus those without an
  `issuer`, exceed 8, and at most 8 providers may omit `issuer` (stated in
  the description, not as schema keywords).
- `CorsConfig` descriptions: with `allow_credentials`, a `*.suffix` origin
  over a single label, a numeric label, a public suffix or a domain with
  Public Suffix List rules beneath it is refused. A credentialed `regex`
  origin must provably pin the host (runtime-only rule).

A product that generates these plugin configs should stop emitting
presence-only `bypass.header_present` entries and `jwks_auth` provider sets
outside those bounds before targeting Edge `v0.9.19`.

## Hard resource bounds

Source: Edge PRs
[#6638](https://github.com/ferrum-edge/ferrum-edge/pull/6638) and
[#6640](https://github.com/ferrum-edge/ferrum-edge/pull/6640), issues #6612
and #6608; owner commits
[`ea18b5afa98ced1cdd733f0fd0c828d3c5f7f84b`](https://github.com/ferrum-edge/ferrum-edge/commit/ea18b5afa98ced1cdd733f0fd0c828d3c5f7f84b)
and
[`fab77df069598065acb64a98bff1020645f4d546`](https://github.com/ferrum-edge/ferrum-edge/commit/fab77df069598065acb64a98bff1020645f4d546).

Edge `v0.9.17` and earlier admit the larger values. The bounds ship in
`v0.9.19` and are published in
[`openapi.yaml`](https://github.com/ferrum-edge/ferrum-edge/blob/fab77df069598065acb64a98bff1020645f4d546/openapi.yaml)
and enforced by the plugin constructors. From Edge `v0.9.19` the
referenced plugin config components publish, and admission enforces, these
hard bounds:
- `response_caching` `max_entries` is at most `10000000`.
- `openapi_validator` `max_body_bytes` is at most `67108864`.
- `body_validator` `grpc_max_decompressed_size_bytes` is at most `67108864`. An inherited `FERRUM_MAX_REQUEST_BODY_SIZE_BYTES` default above that is clamped to it.
- `ai_prompt_shield` has `max_scan_bytes` at most `67108864`, `custom_patterns` at most 256 entries, and `patterns` at most 8 unique built-in names (a repeated name is refused).
- `ai_response_guard` has `max_scan_bytes` at most `67108864`, `pii_patterns` at most 8 unique built-in names (a repeated name is refused), `custom_pii_patterns` and `blocked_patterns` at most 256 entries each, and `blocked_phrases` at most 1024. Pattern `name` values are at most 128 characters, a custom `regex` that matches the empty string is refused, and each rendered `redaction_placeholder` is at most 512 UTF-8 bytes.

Catalog `config_schema` pointers are unchanged. There are no new envelope fields or vocabulary values.

## Telemetry redaction, mirror provenance and claim-header names

Source: Edge PRs
[#6654](https://github.com/ferrum-edge/ferrum-edge/pull/6654) owner commit
[`6535d61c58bd1102f3157ddee38f0aa334abd1b4`](https://github.com/ferrum-edge/ferrum-edge/commit/6535d61c58bd1102f3157ddee38f0aa334abd1b4),
[#6667](https://github.com/ferrum-edge/ferrum-edge/pull/6667) owner commit
[`4fa865c3bae0343655f279a9fddb3a31c2e8b72f`](https://github.com/ferrum-edge/ferrum-edge/commit/4fa865c3bae0343655f279a9fddb3a31c2e8b72f)
and [#6668](https://github.com/ferrum-edge/ferrum-edge/pull/6668) owner commit
[`1aeb94815087f23d0b8e55a32f38164b28daaa0e`](https://github.com/ferrum-edge/ferrum-edge/commit/1aeb94815087f23d0b8e55a32f38164b28daaa0e);
issues #6619, #6658 and #6656.

Edge `v0.9.19`
`openapi.yaml` admits the two new fields below and enforces the
claim-header rules. The earlier `v0.9.17` schemas rejected those fields
(`additionalProperties: false`) and admitted the older claim-header spellings.
Every `config_schema.pointer` is unchanged. From Edge `v0.9.19`:

- `TransactionDebuggerConfig`: new optional `safe_text_fields` (array of
  strings, each matching `^\s*[A-Za-z0-9_.-]{1,128}\s*$`). A nonempty list
  requires `log_request_body` or `log_response_body` to be `true` (a new
  `if`/`then` rule). In captured `text/plain` bodies a `name=value` /
  `name: value` line is kept only when every field name parses cleanly and is
  listed there. Credential-shaped entries are refused at construction
  (runtime-only rule).
- `WorkloadMetricsConfig`: new optional `safe_tag_sources` (at most 64
  strings of 1–256 characters). A `custom_header_tags` or `custom_env_tags`
  source not declared there is copied as `[REDACTED]`; credential-shaped
  entries are refused at construction. The `custom_header_tags` and
  `custom_env_tags` descriptions now state that fail-closed copy, and
  `custom_env_tags` names the credential classes it rejects as sources.
- `SummaryLogSchema` description and its `static_fields` description:
  `rename` targets, `static_fields` keys and `derived_fields` names that match
  a credential-class name (for example `session_id`, `client_assertion`,
  `gpg_passphrase`) are refused at compile time, beside the existing
  sensitive-substring rule.
- `RequestMirrorConfig` description: credentials keep provenance through
  `request_transformer` renames, and a header or query value equal to a
  credential value seen on the request is withheld under whatever name it
  now has.
- `McpGatewayConfig` `sessions.upstream_session_header` description: both
  configured session header names are registered as credential headers for
  the route (redacted from diagnostics and policy calls, withheld from
  `request_mirror`, bound into replay partitions).
- `JwksAuthConfig` `output_claim_headers` and the `claim_headers`
  descriptions on `JwksAuthConfig`, `Oauth2IntrospectionConfig` and
  `OidcRelyingPartyConfig`: in both forms, reserved names and duplicate
  destinations are compared case-insensitively with `_` treated as `-`
  (`X_Real_IP` is reserved, `X_Tenant_Id` duplicates `X-Tenant-Id`).

The metadata allowlist itself is runtime behavior, not a schema keyword:
transaction-log metadata values are emitted only under the owner's exact
built-in keys or names an operator lists in `FERRUM_LOG_SAFE_METADATA_KEYS`,
and every other value is written as `[REDACTED]`. Trace spans apply the same
allowlist to gateway-set `mesh.*` attributes but omit a disallowed attribute
instead of emitting a placeholder. Custom tags declared on `workload_metrics`
(`custom_tags`, `custom_header_tags`, `custom_env_tags`) reach spans without
the global allowlist: a header or environment tag whose source is not listed in
`safe_tag_sources` carries `[REDACTED]`, and a tag name that matches the
sensitive-name rules is dropped. A Kubernetes RequestAuthentication that
Ferrum refuses now makes its selected workloads answer inbound HTTP requests
with `503` instead of being dropped. A product that generates these plugin configs should stop
emitting credential-shaped log-schema names and underscore spellings of
reserved or duplicate claim-header destinations before targeting Edge
`v0.9.19`. These changes add no envelope fields or vocabulary values.

## `security_headers` tokens

Source: Edge PRs
[#6685](https://github.com/ferrum-edge/ferrum-edge/pull/6685) owner commit
[`63cb25bab81c765b3a6dd243f8a0bdc722b1d68c`](https://github.com/ferrum-edge/ferrum-edge/commit/63cb25bab81c765b3a6dd243f8a0bdc722b1d68c)
and [#6705](https://github.com/ferrum-edge/ferrum-edge/pull/6705) owner commit
[`3e69a2d2f765f4a27d8d3aa5a1d4865f9f4c2e6a`](https://github.com/ferrum-edge/ferrum-edge/commit/3e69a2d2f765f4a27d8d3aa5a1d4865f9f4c2e6a),
issue #6617.

Edge `v0.9.17` and earlier admit any printable string.
From `v0.9.19`, `SecurityHeadersConfig`
publishes, and admission enforces:
- `content_type_options`, `frame_options` and `referrer_policy` strings must be
  `nosniff`; `DENY` or `SAMEORIGIN`; or a comma-separated list of
  Referrer-Policy tokens (`no-referrer`, `no-referrer-when-downgrade`,
  `origin`, `origin-when-cross-origin`, `same-origin`, `strict-origin`,
  `strict-origin-when-cross-origin`, `unsafe-url`). Matching is ASCII
  case-insensitive with optional surrounding spaces and tabs; `""` still
  disables the header.
- `set` gains `patternProperties` for `X-Content-Type-Options`,
  `X-Frame-Options` and `Referrer-Policy` (case-insensitive names) holding
  their values to the same tokens, with an empty value refused.

A product that generates `security_headers` configs should stop emitting other
values (for example `ALLOW-FROM`) before targeting Edge `v0.9.19`.
Catalog `config_schema` pointers are unchanged. There are no new envelope
fields or vocabulary values.
