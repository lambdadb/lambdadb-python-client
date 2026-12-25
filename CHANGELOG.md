# Changelog

## 0.19.0

Stable release without a release candidate. The owner approved skipping the
release candidate on 2026-12-25; this overrides the release-candidate-first
sequence in [RELEASING.md](RELEASING.md#stable-releases) for this release only.

- Aligned with the public OpenAPI contract 1.3.0, `reference/api/openapi.json`
  in [lambdadb/docs](https://github.com/lambdadb/docs) at commit
  [`0feec1bab1c86c4a895f08bc92748a3053d91937`](https://github.com/lambdadb/docs/commit/0feec1bab1c86c4a895f08bc92748a3053d91937)
  (SHA-256 `c3eac831b42bd6c82025145322c6cd3d8a3bf203ef5cbd2b5ca5445358fd9790`),
  synced from backend commit
  [`328491388618b8635c2abe5f2dadba67ecf45cbe`](https://github.com/lambdadb/lambdadb/commit/328491388618b8635c2abe5f2dadba67ecf45cbe).
  `API_CONTRACT_REVISION` now reports this docs commit; `OPENAPI_DOC_VERSION`
  stays `1.3.0` because the spec's `info.version` did not change. A source pin
  does not establish deployment.
- Add `include_subquery_scores` (`includeSubqueryScores`) to all sync and async
  query methods, `models.QueryCollectionRequestBody` and its TypedDict. It is
  sent only when supplied. With `True`, each result of a top-level hybrid query
  (`rrf`, `bayesian`, `mm`, or `l2`) carries `subquery_scores`
  (`subqueryScores`), the retrieval score of each subquery in request order,
  including in results downloaded through `docsUrl` and with native reranking.
  `None` entries mean that the document is outside that subquery's candidates
  and are kept when a result is serialized. The server returns HTTP 400 for
  other query types and for subquery scores that are not finite numbers; the
  SDK adds no client-side validation.

## 0.18.0

Stable release without a release candidate. The owner approved skipping the
release candidate on 2026-12-02; this overrides the release-candidate-first
sequence in [RELEASING.md](RELEASING.md#stable-releases) for this release only.

- Aligned with the public OpenAPI contract 1.3.0, `reference/api/openapi.json`
  in [lambdadb/docs](https://github.com/lambdadb/docs) at commit
  [`a94d851ce9842551dc82a875ad662137b0069884`](https://github.com/lambdadb/docs/commit/a94d851ce9842551dc82a875ad662137b0069884)
  (SHA-256 `1b7956ef580757a5d1a69e8d8dcd5cbfb756524814449811062c8fa9b714e469`),
  synced from backend commit
  [`5a95f52378b18108e81f95829d7d36ec7694af00`](https://github.com/lambdadb/lambdadb/commit/5a95f52378b18108e81f95829d7d36ec7694af00).
  `API_CONTRACT_REVISION` now reports this docs commit; `OPENAPI_DOC_VERSION`
  stays `1.3.0` because the spec's `info.version` did not change. A source pin
  does not establish deployment.
- Add `substring_index` (`substringIndex`, optional, `None` by default) to
  `models.IndexConfigsText` and its TypedDict. It builds an exact substring
  index for the `substring` filter clause and can be enabled only when the
  collection is created. `analyzers=[]` with `substring_index=True` indexes a
  text field for substring filters alone; the server rejects a new text field
  with `analyzers=[]` and without it. Collection creation sends it, and
  Collection, Branch, Tag and Alias reads return it. Previously the SDK dropped
  the key in both directions, so a collection or Branch update built from a
  read of a field with a substring index would have asked the server to remove
  it and failed with HTTP 400. `None` is not sent. Models of other field types
  still drop the key instead of sending it for the server to reject.
- The Qdrant compatibility `create_payload_index()` still treats an existing
  text field that has a substring index as the requested text index: it
  returns `True` without a request and leaves the field unchanged.
- Document the `substring` clause for queries, document list filters and filter
  deletes. Queries and filters stay free-form dictionaries, so the clause needs
  no new type and the SDK adds no client-side validation. A document list with
  a substring filter can return fewer than `size` documents, or none, while
  `next_page_token` is present; `docs.list_pages()` and `list_pages_async()`
  keep following the token until it is absent.
- Document that the server validates the fields inside `objectIndexConfigs` by
  the rules of their type at every depth and returns HTTP 400 for `analyzers`
  on a vector or object field and for `objectIndexConfigs` on a vector field.
  The SDK still sends nested field configurations unchanged.

## 0.17.1

- Fix Qdrant filters in query, scroll, and delete. A standalone `must_not`
  excludes matching documents, and `should` requires a match even alongside
  `must`. Each `MatchAny` or `HasIdCondition` matches any of its values, and
  `MatchText` requires all of its terms on an indexed scalar text field.
- Ambiguous or unsupported filters, including `MatchExcept`, empty `should`
  lists, and mixed match and range conditions, raise an error before sending a
  request. Delete accepts one ID selector or one supported filter.
  See the [supported Qdrant filters](docs/compatibility/qdrant.md#filter-support).
- This release continues to use public OpenAPI 1.3.0 at
  [`9a1f563b9b53bc29e5278105f8fc8c25a17e0cb8`](https://github.com/lambdadb/docs/blob/9a1f563b9b53bc29e5278105f8fc8c25a17e0cb8/reference/api/openapi.json).

## 0.17.0

- Aligned with the public OpenAPI contract 1.3.0, `reference/api/openapi.json`
  in [lambdadb/docs](https://github.com/lambdadb/docs) at commit
  [`9a1f563b9b53bc29e5278105f8fc8c25a17e0cb8`](https://github.com/lambdadb/docs/commit/9a1f563b9b53bc29e5278105f8fc8c25a17e0cb8)
  (SHA-256 `269590b8addc8e25785c222938b84e737a9f9dee0a5e8b45c0dde4779bde1b6d`),
  synced from backend commit
  [`16c6e46854b13cebd20c501e541bb030b33ca805`](https://github.com/lambdadb/lambdadb/commit/16c6e46854b13cebd20c501e541bb030b33ca805).
  `API_CONTRACT_REVISION` now reports this docs commit; `OPENAPI_DOC_VERSION`
  stays `1.3.0` because the spec's `info.version` did not change. A source pin
  does not establish deployment.
- Add `collection.branches.rollback(name, tag=...)` and `rollback_async` to
  restore a Branch's data and index schema from a Tag in the same collection.
  The body is validated by the new strict `models.RollbackBranchRequestBody`,
  and the result is `models.RollbackBranchResponse` with `branch_id` and
  `head_snapshot`. `head_snapshot` is always present and is `None` when the Tag
  had no published snapshot: the Branch head is then empty and the Branch
  inherits the Tag's captured writes. A repeated rollback can undo intervening
  writes, so the SDK never retries it automatically, including on 429, 5XX and
  connection errors; `options.retries` and the client `retry_config` are
  ignored for this call. A 409 raises `CatalogConflictError`.
- **Behaviour change:** a Tag can be created before its source's first
  snapshot. `TagDetails.snapshot_id`, `snapshot_committed_at` and
  `data_updated_at` are now `Optional` and `None` until the Tag's writes are
  published, when `num_docs` is 0; `snapshot_committed_at_dt` and
  `data_updated_at_dt` return `None` then. The fields must still be present in
  every Tag response. Check for `None` before using them.
- Document listing accepts `sort` (1 to 4 `{"field": "asc" | "desc"}` objects
  on keyword, long, double or datetime fields; ascending document ID breaks ties
  and is the default order) and `consistent_read` (include a Branch's pending
  ordinary writes) on `collection.docs.list()`, `list_pages()`, their async
  forms, and `Docs.list_docs_extended()`. Either one uses the extended list
  endpoint, as filters and field selectors do. An unset `sort` and an unset or
  false `consistent_read` are not sent, so existing request bodies are
  unchanged. A malformed `sort` raises a Pydantic `ValidationError`, and
  `consistent_read=True` with a Tag ref raises `ValueError`, before any request
  is sent; the server rejects an Alias that targets a Tag with HTTP 400.
- Listing a Tag, or an Alias that targets a Tag, now includes the Tag's pending
  ordinary writes, and each page reads the current data. A page token is a
  position in the requested order and is bound to the request conditions,
  including `size`; a changed condition returns HTTP 400.
  **Behaviour change:** `docs.list_pages()` and `list_pages_async()` therefore
  request the same `min(size, 1000)` documents on every request instead of only
  the number still missing from the current page. Pages keep the requested
  `size`.

## 0.16.0

- Aligned with the public OpenAPI contract 1.3.0, `reference/api/openapi.json`
  in [lambdadb/docs](https://github.com/lambdadb/docs) at commit
  [`7be299af9cac4195b75feb6e38b5cd7f8989f5a0`](https://github.com/lambdadb/docs/commit/7be299af9cac4195b75feb6e38b5cd7f8989f5a0)
  (SHA-256 `ec499bb6ad4fd7359c1854359e9ecfd4cd8609420f440f7dcbf75566ccda8f32`),
  synced from backend commit
  [`f9aa63c79cbac2ac477a76ec45e5015ce665afd1`](https://github.com/lambdadb/lambdadb/commit/f9aa63c79cbac2ac477a76ec45e5015ce665afd1).
  `API_CONTRACT_REVISION` now reports the docs commit and `OPENAPI_DOC_VERSION`
  is `1.3.0`. A source pin does not establish deployment.
- Add single reads `collection.branches.get(name)`, `collection.tags.get(name)`
  and `collection.aliases.get(name)`, with `get_async` forms. A dangling Alias
  is still returned, with `dangling=True` and `index_configs=None`.
- Add `collection.branches.update(name, index_configs=...)` and `update_async`
  to update the index schema of one Branch. The body carries `indexConfigs`
  only, validated by the new strict `models.UpdateBranchRequestBody`; an empty
  schema is rejected before any request is sent.
- `BranchDetails` gains `index_configs`, `num_docs` and `data_updated_at`
  (`None` for an empty Branch), `TagDetails` gains `index_configs`, `num_docs`
  and `data_updated_at`, and `AliasDetails` gains `index_configs` (`None` for a
  dangling Alias). `BranchDetails` and `TagDetails` add `data_updated_at_dt`.
  The contract requires these fields in every Branch, Tag and Alias response,
  so a response without them fails validation.
- The server now pages the Branch, Tag and Alias listings. `branches.list()`,
  `tags.list()` and `aliases.list()` keep their signatures and return types and
  still return the complete listing: they follow `nextPageToken` with the
  server's default page size until the last page, and a failure on any page
  raises. Add `list_page(size=..., page_token=...)` for one page (entries plus
  `next_page_token`, `None` on the last page) and the `list_pages(size=...)`
  page iterator, with `list_page_async` and `list_pages_async`. The list
  response models gain `next_page_token`.
- `size` and `page_token` are sent only when set, on the ref listings and on
  `collections.list()`. An empty `page_token` is never sent, because the server
  now rejects it with HTTP 400; it reads the first page. `collections.list()`
  maps HTTP 400 to `BadRequestError`.
- Branch creation accepts a Tag source, `RefSource.tag(name)`. `as_of` stays
  valid only for a Branch source, and `parent_branch` is `None` for a Branch
  created from a Tag. The local "Branch source must be a branch" `ValueError`
  is removed; an Alias source still fails validation before any request.
- **Behaviour change:** `collections.create()` returns the full collection
  shape. `CreateCollectionResponse.collection` is a `CollectionResponse`, and
  `CreatedCollection` and `CreatedCollectionTypedDict` are now aliases of
  `CollectionResponse` and `CollectionResponseTypedDict`.
- Deprecate `index_configs` on `collections.update()` and
  `UpdateCollectionRequestBody`. It still works and updates the default `main`
  Branch only; use `collection.branches.update("main", index_configs=...)`.
  No runtime warning is emitted.
- Docstrings and the Data Versioning guide follow the contract wording for
  what Branch and Tag creation capture, `as_of`, consistent reads, Tag reads
  and document listing.

## 0.15.0

- Aligned with the public OpenAPI contract, `reference/api/openapi.json` in
  [lambdadb/docs](https://github.com/lambdadb/docs) at commit
  [`1714009a2659a18b26cb68193dd7a071fd6efb42`](https://github.com/lambdadb/docs/commit/1714009a2659a18b26cb68193dd7a071fd6efb42)
  (SHA-256 `604e6fdcf0e0a5af2c9ac8714e60d282d0ebfb9847a49371ff0452fac48be070`).
  The contract is owned by the backend; the public reference copy is pinned by
  commit and SHA-256. `API_CONTRACT_REVISION` now reports this commit. A source
  pin does not establish deployment.
- Add an optional `description` (up to 255 characters) to every index field
  configuration model (`IndexConfigs`, `IndexConfigsText`, `IndexConfigsVector`,
  `IndexConfigsObject` and their TypedDicts), including nested object children.
  An omitted or `None` description is not sent, so existing payloads are
  unchanged. On `update`, omitting it keeps the stored description, `""` clears
  it, and a new value replaces it without reindexing; a description-only change
  on an existing field is allowed while its other settings stay immutable.
  Collection reads return `description` only when set. The server rejects a
  description on the server-managed `id` field.
- `consistent_read=True` now accepts an Alias ref in addition to a directly
  selected Branch; the server resolves the Alias and rejects one that targets a
  Tag with HTTP 400. Tag refs are still rejected locally before any request is
  sent; that `ValueError` now reads "requires a branch ref or an alias that
  targets a branch, not a tag".
- The publish workflow's deployed live smoke gate reads its project API key
  from the `LAMBDADB_PROJECT_API_KEY` secret of the `dev` or `prod` GitHub
  Environment, selected by the run mode, instead of AWS Secrets Manager through
  a GitHub OIDC role. The `live-smoke` job no longer receives an OIDC token.

## 0.14.1

- `LAMBDADB_DEBUG` enables the default debug logger only when it is `true` or
  `1` (case-insensitive, surrounding whitespace ignored). Previously every
  non-empty value, including `false` and `0`, enabled it, and the logger writes
  request headers, including the API key, to stderr.
- Development versions are derived from tags instead of being committed. `main`
  keeps the last released version until the next release pull request, and
  `scripts/version.py set` accepts only RC and stable versions. A `main` push
  whose version is already tagged on `origin` runs the dev live smoke gate; an
  untagged RC or stable version is verified against production. The manual
  development package workflow computes `X.Y.Z.devN` (after an RC) or
  `X.Y.(Z+1).devN` (after a stable release), where N counts first-parent
  commits since the newest stable tag. The workflow that opened the next
  development version pull request is removed.

## 0.14.0

Stable release of `0.14.0rc1` with no SDK changes. The release candidate
passed the deployed live suite against production, which runs backend
`1c3e7d453cca296a7b2af85a375b4c5016504101` including lambdadb/lambdadb#515.

## 0.14.0rc1

- Releases are trunk-based on `main`; `develop` is retired. `main` carries the
  next version as `X.Y.Z.dev0` (now `0.14.0.dev0`), and
  `scripts/version.py` updates both version sources. A `main` push that sets an
  RC or stable version runs the publish workflow's validation, tests, and build
  without publishing; its GitHub Release still publishes to PyPI. After
  publication, a workflow opens the next development version pull request.
  Development packages remain manual GitHub Actions artifacts.
- Follow the public OpenAPI now owned by `lambdadb/lambdadb`, pinned to `main`
  `1c3e7d453cca296a7b2af85a375b4c5016504101` (Cohere support from PR #483 and
  the server-managed `id` in `indexConfigs` from PR #515).
- Add `Provider.COHERE` and ordered `EmbeddingConfig.sources` with
  `EmbeddingSource` / `EmbeddingSourceType` (`text`, `image`). `source_field` is
  now optional; exactly one of `source_field` or `sources` must be non-null.
  Provider/model pairs, dimensions, duplicate paths and image limits stay server-side.
  Following the OpenAPI pattern, a blank `source_field` now raises a local
  validation error instead of a server HTTP 400.
- Add Cohere reranking models `rerank-v5.0-pro` and `rerank-v5.0-fast`. The SDK
  rejects mismatched provider/model pairs and Cohere `criteria`, and parses
  `criteriaVersion` `cohere-relevance-v1`.
- Document `knn.queryInputs`, direct vectors on native fields, and bulk upsert
  for native embedding collections with caller-supplied vectors. See
  [native embedding sources](docs/native-embedding-sources.md). A source pin
  does not establish deployment.
- Document that collection responses include the server-managed top-level `id`
  as `{"type": "keyword"}` in `index_configs`, and that create and update
  requests may omit it or send it back unchanged. The SDK has no local `id`
  check; an id-only schema is passed through.
- The publish workflow runs every deployed live test as a gate: development
  `main` pushes against the dev environment, release verification and GitHub
  Releases against production before PyPI publication. A skipped live test or
  missing configuration fails the gate.

## 0.13.0

- Align dense vector configuration with OpenAPI revision
  `94a7b71613a3bf217a370d5117b3ff6ddfbae851`: dimensions are 64-4096 and
  similarity is `cosine` or `euclidean`, for both caller-provided and native
  embedding fields. Remove `Similarity.DOT_PRODUCT` / `MAX_INNER_PRODUCT` and
  reject Qdrant `DOT` configurations. This also narrows collection response
  parsing; review [vector upgrade requirements](docs/vector-configuration.md).
- Add `ListDocsResponse.documents` for dictionary envelopes and legacy plain
  documents, including after automatic downloads; preserve response serialization
  and pagination metadata. Repair README error links and update upstream status.
- Support up to 1000 rerank candidates and returned documents. Preserve omitted
  candidate budgets, server defaults, and each retrieval leg's `knn.k`.
- Use up to 1000 documents per internal List request when a larger logical page
  is requested; retain the default page size of 100 and ref/filter propagation.
- Align Query, Fetch, and List limit descriptions and native embedding/reranking
  stored-path guidance with docs contract `94a7b71613a3bf217a370d5117b3ff6ddfbae851`
  and backend `0a54b6ecb483ce7df9677ba2071a491f9f9879c9`. See
  [read limits and stored text](docs/read-limits-and-stored-text.md) for scope,
  compatibility, and the public vector configuration rules.
- Refresh the locked development/test CA bundle to certifi 2026.10.23, including
  the GHSA-6q48-6c7w-9gw2 root-certificate fix. Published dependency ranges remain
  unchanged.

## 0.12.1

- Standardize feature terminology as native embedding and native reranking in
  documentation, SDK descriptions, examples, and internal test names.
- Rename the reranking guide and scoped schema files to `native-reranking` and
  update repository references. Explain the server's reranking and provider
  credential responsibilities directly.
- Preserve public symbols, `managedEmbedding` / `managed_embedding`, error
  strings, legacy behavior, and pinned external identifiers. No API behavior,
  validation, serialization, defaults, limits, or dependencies change.

## 0.12.0

- Support Bayesian hybrid search with optional `candidate_size` across sync/async
  query methods; preserve free-form queries, server validation, and rerank scores.
- Accept native `embedding` configuration without `managedEmbedding` on create
  and update; retain legacy true inputs and normalized response metadata. Omit
  unspecified embedding options on the wire; retain caller-vector defaults.
- Pin this scoped extension to backend `9072a1bc8925954369a887f558f1eaf387b7ea0e`.
  See [contract and examples](docs/bayesian-native-embeddings.md).

## 0.11.0

- Add optional per-query native reranking with `RerankConfig` / TypedDict and
  `RerankResponse` / TypedDict exports across sync/async query APIs. Preserve
  omitted/null behavior and leave defaults and `knn.k` to the server/caller.
- Preserve envelope `retrievalScore`, final `score` precision and top-level
  rerank metadata, including after automatic `docsUrl` downloads. No client
  reordering, provider credentials, fallback execution or billing rates are added.
- Pin the scoped reranking contract to backend develop
  `55d888299fee44466326a9db8016af9811ade13b`; document default/custom criteria,
  validation, score semantics and failure boundaries. This is source support,
  not publication or deployment evidence.

- Add 33 fixed text analyzer presets (49 total), pinned to backend PR #437
  merge `55d888299fee44466326a9db8016af9811ade13b`. Preserve the original 16
  values and ordering, lowercase SDK validation, omitted server default
  `["standard"]`, and serialization of empty and duplicate lists.
- Preserve explicit `analyzers` in Qdrant payload schema mappings; reject
  unsupported schema options instead of silently losing configuration.
  No custom pipelines or analyzer options are added.
- `keyword` remains a text analyzer, distinct from the keyword field type.
  Nepali/Tamil/Telugu are Lucene extensions. A compatible server is required;
  source revisions do not establish deployment in an API environment.

## 0.10.0

Stable release for multilingual text analyzers and keyword facets. Requires
Python 3.10 through 3.13 and a server deployment supporting these features.
The base Data Versioning contract remains pinned to
`c44180406c05b1a9043d8516e7c7f60df91fc9a7`; the scoped analyzer and facet
extensions are pinned separately below.

### Added

- Keyword facets in `Collection.query()` / `query_async()` and their low-level
  equivalents, with public `FacetRequest`, `FacetBucket`, `FacetResult`, and
  TypedDict exports. Omit `query` to match all documents; use `size=0` with at
  least one facet for counts only. Facets are preserved after `docsUrl` downloads.
- Pin keyword facets to [docs revision 8990924](https://github.com/lambdadb/docs/blob/899092420ff801cfcb3b693b1ba273be7ac1f1ef/reference/api/openapi.json)
  and backend commit `8da50bcd0b5a3c781ffccd7f01fb07ed0510dd30`.
  See [keyword facet semantics and index requirements](docs/keyword-facets.md).
- Support 12 additional text analyzers: `chinese`, `cjk`, `arabic`, `french`,
  `german`, `hindi`, `indonesian`, `italian`, `portuguese`, `russian`, `spanish`,
  and `turkish`. The existing four names and omitted `analyzers` behavior are
  unchanged; empty and duplicate lists remain pass-through values.
- Pin the analyzer extension to [docs revision 3bda642](https://github.com/lambdadb/docs/blob/3bda642f2e7f4f26432f1dfdcb076f656d50f873/reference/api/openapi.json)
  and [backend PR #417](https://github.com/lambdadb/lambdadb/pull/417).
  The [scoped schema and generation procedure](schemas/README.md) cover this
  extension only. Source revisions do not establish API deployment.

### Upgrade requirements

- The minimum supported Python version is now 3.10. Python 3.9 reached end of
  life, and the SDK's three-month upgrade grace period has elapsed. Python 3.9
  users should remain on `lambdadb==0.9.0` until they can upgrade Python.
- Keyword facets require the new server keyword index format. Rebuild existing
  data into a new Collection; partial updates or segment merging do not migrate
  old indexes, and old immutable Tags retain the old format.

### Development

- Promote the artifact-only `0.10.0.dev1` line to the `0.10.0` stable release.
- Require pytest 9.0.3 or newer for development tests, removing the vulnerable
  Python 3.9-only pytest 8.x lock entry. Runtime dependencies are unchanged.
- Refresh the development lock to AnyIO 4.15.1 (past the 4.14.2 security fixes)
  and its required typing-extensions version. Published dependency ranges are
  unchanged; the Poetry lock does not constrain downstream pip installations.
- Resolve the existing Pylint findings and make mypy and Pylint blocking CI
  checks. Qdrant-compatible optional arguments retain their signatures.
- Allow up to three minutes for an asynchronous main Branch snapshot to appear
  in the Data Versioning live smoke test.
- Add opt-in score contract smoke tests covering raw JSON types and finite parsed
  scores across sync/async, facets, omitted/empty queries, and `docsUrl` downloads.

## 0.9.0

First stable Data Versioning release. This includes the changes described
under `0.9.0rc1` through `0.9.0rc3` below, plus the Branch source and parent
metadata alignment in this entry. The implemented contract is pinned to docs
revision
[`c44180406c05b1a9043d8516e7c7f60df91fc9a7`](https://github.com/lambdadb/docs/commit/c44180406c05b1a9043d8516e7c7f60df91fc9a7)
and server [PR #405](https://github.com/lambdadb/lambdadb/pull/405).
A source revision or merged server PR is not by itself evidence of deployment
in a particular API environment.

### Upgrade from stable `0.8.2`

- Collection creation requires `index_configs`; cross-collection
  `source_*` creation arguments and response fields are removed. Branches and
  Tags are collection-scoped and are **not** a direct replacement for
  cross-collection source creation. Use an explicit copy/import workflow.
- Collection create responses now contain `CreatedCollection` rather than a
  full `CollectionResponse`. Collection creation/deletion use HTTP 201/200;
  document writes remain HTTP 202. Collection and ref timestamp integers are
  Unix epoch **milliseconds**, so update any direct timestamp conversions.
- Collection response fields, update semantics, metadata-tag validation, and
  strict request-field validation changed. In particular, omitted/`None`
  update fields are unchanged, `description=""` clears the description, and
  `tags={}` replaces/clears tags. Empty `index_configs` are rejected.
- Branch create/list now return `BranchDetails`, Tag create/list return
  `TagDetails`, and Branch responses require nullable `parentBranch`.
  `RefDetails` remains importable but is no longer the lifecycle response type.
  Branch creation permits only a Branch source; Tag creation still permits
  Branch or Tag sources. Replace any Tag-sourced Branch creation with an
  appropriate Branch source or an immutable Tag workflow.
- Query, Fetch, and List may select a Branch, Tag, or Alias. Writes select only
  a Branch. `consistent_read=True` requires a directly selected Branch;
  Tag/Alias refs are rejected locally. List page iterators retain the ref.
- Manual bulk uploads must forward the signed upload headers; the upload
  information response has additional required fields. The one-step helper
  supports a separate transfer client. Branch/Tag deletion can return HTTP 409
  when an Alias refers to the target.

See the detailed `0.9.0rc1` breaking-change and migration sections below for
individual removed fields and arguments, and the `0.9.0rc2`/`0.9.0rc3`
sections for later validation and response-model changes.

### Added

- `BranchSource` is a Branch-only helper for Branch creation, with optional
  epoch-millisecond `as_of`. Existing `RefSource.branch(...)` calls still work.
- Branch create/list responses expose nullable `parent_branch` containing the
  direct source Branch's fixed `branch_id` and `name`. It can be present even
  when both snapshot fields are null; `main` and Branches without recorded
  parent metadata return `None`.

### Changed

- Branch creation now rejects Tag and Alias sources locally before sending a
  request, matching server HTTP 400 behavior. Replace
  `branches.create(..., source=RefSource.tag(name))` with a Branch source, or
  create a Tag from that Tag when an immutable snapshot is intended. Omitted
  Branch source still selects `main`, and Branch `as_of` remains supported.
  Tag creation continues to accept Branch and Tag sources.
- `BranchDetails` now requires the `parentBranch` response field, which may be
  null. The parent is historical identity, not a live dependency or the Branch
  where the selected snapshot was committed.

## 0.9.0rc3

Aligned the SDK with LambdaDB docs contract revision
[`c8495bf47cd8918cfd546b4742823fd4cf3d0814`](https://github.com/lambdadb/docs/commit/c8495bf47cd8918cfd546b4742823fd4cf3d0814).
The source revision is a contract pin, not evidence that an environment has
deployed it.

### Added

- `SnapshotDetails`, `BranchDetails`, and `TagDetails` expose snapshot commit
  timestamps and distinguish a Branch's current head from its fixed fork
  point. Millisecond values have timezone-aware UTC datetime helpers.
- `RefDeleteConflictError` maps Branch/Tag deletion HTTP 409 responses,
  including when an Alias references the target.

### Changed

- Branch create/list responses now use `BranchDetails` with `head_snapshot` and
  `parent_snapshot`; the compatibility `snapshot_id` property returns the
  current head ID. Tag create/list responses now use `TagDetails` and require
  `snapshot_committed_at`. The legacy `RefDetails` model remains importable but
  is no longer used for lifecycle responses.
- Collection update documentation clarifies that `index_configs` must retain
  the complete existing schema and settings while allowing additions at any
  nested object depth.
- Deleting a Branch or Tag referenced by an Alias is blocked with HTTP 409;
  retarget or delete every referencing Alias before retrying.
- Fetch and Query request models reject `consistent_read=True` with Tag or
  Alias refs. Omitting the ref still selects the default Branch.
- Bulk completion does not require users to supply `type`; the SDK continues
  to send `application/json` by default, while upload requests retain their
  required `Content-Type` header.

## 0.9.0rc2

Aligned the SDK with the final Cloud SaaS user contract pinned to LambdaDB docs
revision
[`b171ff0a408bbeb024535941b83b861d205a829f`](https://github.com/lambdadb/docs/commit/b171ff0a408bbeb024535941b83b861d205a829f).
The source revision is a contract pin, not evidence that an environment has
deployed it.

### Added

- Typed `PayloadTooLargeError`, `BadGatewayError`,
  `ServiceUnavailableError`, `GatewayTimeoutError`, and
  `CatalogConflictError` mappings. Error response headers remain available on
  `error.headers`, including optional `Retry-After` on HTTP 429.

### Changed

- Collection create, update, and response models reject empty `index_configs`.
- Collection update treats omitted or `None` fields as unchanged, still
  requires at least one non-null update, sends an empty description to clear it,
  and sends `{}` to replace/clear all metadata tags.
- Metadata tag values must contain a non-whitespace character in addition to
  the existing length and character restrictions.
- Collection create/update and document List, Query, Fetch, Upsert, Update,
  Delete, and bulk-completion request models reject unknown fields instead of
  silently dropping them.
- Consistent-read documentation now describes the pending-write overlay,
  including its exclusion of bulk imports and possible HTTP 429 response.
- Document page tokens are documented as search positions rather than Snapshot
  pins; stable multi-page exports require an immutable Tag.
- `CollectionResponse.num_docs` and `data_updated_at` are explicitly documented
  as default-Branch committed-head statistics; `data_updated_at` remains
  optional before a committed head exists.

## 0.9.0rc1

This change implements the Data Versioning API contract pinned to LambdaDB
docs revision
[`a52ce19f5a1ce5ad3a30a55a5560e4591f0be9fa`](https://github.com/lambdadb/docs/commit/a52ce19f5a1ce5ad3a30a55a5560e4591f0be9fa).
A source revision records the implemented contract; it does not by itself show
that the API is deployed in a particular environment.

### Added

- Collection-scoped Branch, Tag, and Alias lifecycle APIs under
  `client.collection(name).branches`, `.tags`, and `.aliases`, with matching
  synchronous and asynchronous methods.
- `Ref`, `RefSource`, and `AliasTarget` helpers with early validation of ref
  kind, name, source, target, and branch-only `as_of` combinations.
- Early rejection of `consistent_read=True` with Tag or Alias refs; consistent
  reads require a directly selected Branch.
- Read refs for query, fetch, and list operations. List page iterators and
  all-document iterators retain the ref on every request.
- Typed read-ref errors: a missing ref raises `ResourceNotFoundError`, while a
  dangling Alias target raises `BadRequestError` until the Alias is retargeted.
- Write branches for upsert, update, delete, bulk-upload-info, bulk completion,
  and the one-step bulk helper.
- Collection `description`, metadata `tags`, `default_branch_name`, and
  `snapshot_retention_in_days` fields.
- Required signed bulk-upload `headers`. The one-step helper forwards them
  unchanged and accepts a separate `transfer_client` so object-storage traffic
  need not use the LambdaDB API client.
- Epoch-millisecond datetime helpers for collection, branch, tag, and alias
  creation timestamps.
- Runtime dependencies now exclude their next incompatible major versions.
  This keeps `pip install --pre --upgrade lambdadb` from selecting an
  incompatible `httpx` 1.0 development release while opting into the SDK RC.

### Breaking changes from `0.8.2`

- `Collections.create()` and `CreateCollectionRequest` now require
  `index_configs`. The removed `source_project_name`, `source_collection_name`,
  `source_datetime`, and `source_project_api_key` arguments/fields are no
  longer sent.
- The nested value in `CreateCollectionResponse.collection` is now
  `CreatedCollection`, matching the 201 response. It contains
  `collection_name`, `description`, `tags`, `default_branch_name`,
  `snapshot_retention_in_days`, and `created_at`; it is no longer a full
  `CollectionResponse`.
- `CollectionResponse` removes `collection_status`, `source_project_name`,
  `source_collection_name`, and `source_collection_version_id`. It adds
  `description`, `tags`, `default_branch_name`, and
  `snapshot_retention_in_days`. `data_updated_at` and `data_updated_at_dt` are
  now optional.
- `created_at`, `updated_at`, and `data_updated_at` integer values now mean Unix
  epoch **milliseconds**, not seconds. Datetime helpers were corrected
  accordingly.
- Collection creation now accepts HTTP 201 instead of 202. Collection deletion
  now accepts HTTP 200 instead of 202. Document write operations remain HTTP
  202.
- `GetBulkUpsertDocsResponse` now requires `type`, `http_method`,
  `size_limit_bytes`, and `headers`, as required by the signed-upload contract.
- `Collections.update()` / `update_async()` and
  `UpdateCollectionRequestBody.index_configs` no longer require an index
  update. They accept any non-empty combination of `index_configs`,
  `description`, `tags`, and `snapshot_retention_in_days`; an empty update is
  rejected locally. Direct model users will see `index_configs` change from a
  required mapping to a mapping-or-`Unset` field.

### Migration guidance

- Replace cross-collection source creation with an explicit data-copy or import
  workflow appropriate to the application. Data Versioning Branches and Tags
  are collection-scoped snapshots and are **not** a direct replacement for the
  removed cross-collection source feature.
- Create collections with explicit `index_configs`; set metadata and retention
  with `description=`, `tags=`, and `snapshot_retention_in_days=`.
- Replace uses of removed collection fields with the new metadata/versioning
  fields or a Branch/Tag/Alias lifecycle call.
- Treat all returned timestamp integers as milliseconds. Existing code that
  calls `datetime.fromtimestamp(value)` directly must divide by 1000, or use
  the SDK's `*_at_dt` properties.
- Scope reads with `ref=Ref.branch(...)`, `Ref.tag(...)`, or `Ref.alias(...)`.
  Scope writes only with `branch="..."`; tags and aliases are read-only refs.
- For manual bulk upload, forward every value in `info.headers` unchanged and
  use `info.type` as `Content-Type`. Pass the same branch to
  `get_bulk_upsert()` and `bulk_upsert()`.
