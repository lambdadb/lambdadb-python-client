# LambdaDB Python SDK

Developer-friendly & type-safe Python SDK specifically catered to leverage *LambdaDB* API.

<div align="left">
    <a href="https://www.speakeasy.com/?utm_source=lambdadb&utm_campaign=python"><img src="https://custom-icon-badges.demolab.com/badge/-Built%20By%20Speakeasy-212015?style=for-the-badge&logoColor=FBE331&logo=speakeasy&labelColor=545454" /></a>
    <a href="https://opensource.org/licenses/MIT">
        <img src="https://img.shields.io/badge/License-MIT-blue.svg" style="width: 100px; height: 28px;" />
    </a>
</div>

<!-- Start Summary [summary] -->
## Summary

LambdaDB API: LambdaDB Open API Spec
<!-- End Summary [summary] -->

<!-- Start Table of Contents [toc] -->
## Table of Contents
<!-- $toc-max-depth=2 -->
* [LambdaDB Python SDK](#lambdadb-python-sdk)
  * [SDK Installation](#sdk-installation)
  * [Qdrant Compatibility](#qdrant-compatibility)
  * [IDE Support](#ide-support)
  * [SDK Example Usage](#sdk-example-usage)
  * [Authentication](#authentication)
  * [Available Resources and Operations](#available-resources-and-operations)
  * [Retries](#retries)
  * [Error Handling](#error-handling)
  * [Server Selection](#server-selection)
  * [Custom HTTP Client](#custom-http-client)
  * [Resource Management](#resource-management)
  * [Debugging](#debugging)
* [Development](#development)
  * [Maturity](#maturity)
  * [Contributions](#contributions)

<!-- End Table of Contents [toc] -->

<!-- Start SDK Installation [installation] -->
## SDK Installation

> [!NOTE]
> **Python version upgrade policy**
>
> Once a Python version reaches its [official end of life date](https://devguide.python.org/versions/), a 3-month grace period is provided for users to upgrade. Following this grace period, the minimum python version supported in the SDK will be updated.

The SDK currently supports Python `>=3.10,<3.14`. Python 3.9 users can remain
on the stable `0.9.0` release until they upgrade their interpreter.

The SDK can be installed with *uv*, *pip*, or *poetry* package managers.

Before upgrading to `0.13.0`, review the
[vector configuration migration requirements](docs/vector-configuration.md).
Dense vectors now follow the public OpenAPI: 64-4096 dimensions and
`cosine`/`euclidean` similarity, including collection response parsing.
Collections outside that contract must be migrated before upgrading.

### uv

*uv* is a fast Python package installer and resolver, designed as a drop-in replacement for pip and pip-tools. It's recommended for its speed and modern Python tooling capabilities.

```bash
uv add lambdadb
```

### PIP

*PIP* is the default package installer for Python, enabling easy installation and management of packages from PyPI via the command line.

```bash
pip install lambdadb
```

### Poetry

*Poetry* is a modern tool that simplifies dependency management and package publishing by using a single `pyproject.toml` file to handle project metadata and dependencies.

```bash
poetry add lambdadb
```

### Shell and script usage with `uv`

You can use this SDK in a Python shell with [uv](https://docs.astral.sh/uv/) and the `uvx` command that comes with it like so:

```shell
uvx --from lambdadb python
```

It's also possible to write a standalone Python script without needing to set up a whole project like so:

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = [
#     "lambdadb",
# ]
# ///

from lambdadb import LambdaDB

client = LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
)

# Rest of script here...
```

Once that is saved to a file, you can run it with `uv run script.py` where
`script.py` can be replaced with the actual file name.
<!-- End SDK Installation [installation] -->

## Qdrant Compatibility

LambdaDB includes explicit compatibility clients for migrating common vector
database workflows with minimal application changes. The first supported
compatibility layer is Qdrant:

```python
from lambdadb.compat.qdrant import QdrantCompatClient, models

client = QdrantCompatClient(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
)
```

See [Qdrant compatibility](docs/compatibility/qdrant.md) for supported APIs,
payload index behavior, data mapping, limitations, and live test setup.

<!-- Start IDE Support [idesupport] -->
## IDE Support

### PyCharm

Generally, the SDK will work well with most IDEs out of the box. However, when using PyCharm, you can enjoy much better integration with Pydantic by installing an additional plugin.

- [PyCharm Pydantic Plugin](https://docs.pydantic.dev/latest/integrations/pycharm/)
<!-- End IDE Support [idesupport] -->

<!-- Start SDK Example Usage [usage] -->
## SDK Example Usage

### Recommended: collection-scoped API

Use `base_url` and `project_name` (defaults: `https://api.lambdadb.ai`, `playground`) and the collection-scoped API for the best experience:

```python
from lambdadb import LambdaDB

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",  # optional, this is the default
    project_name="playground",            # optional, this is the default
) as client:
    # Collection-scoped: no need to pass collection_name to every call
    coll = client.collection("my_collection")
    list_res = coll.docs.list()
    items = list_res.results          # or list_res.documents for doc bodies only
    res = coll.query(query={"queryString": {"query": "some text"}})
    docs_only = res.documents         # document bodies; use res.results for score/metadata
    coll.docs.upsert(docs=[{"id": "1", "text": "hello"}])
```

### Data Versioning

Use typed helpers to scope reads, writes, and collection-local snapshots:

```python
from lambdadb import AliasTarget, BranchSource, Ref, RefSource

branch = coll.branches.create("experiment", source=BranchSource.branch("main"))
direct_parent = branch.branch.parent_branch  # fixed branch_id/name, or None
schema = coll.branches.get("experiment").branch.index_configs  # a Branch owns its schema
coll.tags.create("validated-2026-09", source=RefSource.branch("experiment"))
coll.aliases.create(
    "production-read", target=AliasTarget.tag("validated-2026-09")
)

results = coll.query(
    query={"queryString": {"query": "text:hello"}},
    ref=Ref.alias("production-read"),
)
coll.docs.upsert(docs=[{"id": "2", "text": "draft"}], branch="experiment")
pending = coll.docs.list(
    sort=[{"category": "asc"}], consistent_read=True, ref=Ref.branch("experiment")
)
# Restore a Branch from a Tag; never retried automatically.
coll.branches.rollback("experiment", tag="validated-2026-09")
```

See the [Data Versioning SDK guide](docs/sdks/versioning/README.md) for sync and
async lifecycle, pagination, and signed bulk-upload examples.
If upgrading from stable `0.8.2`, review the
[0.9.0 migration notes](CHANGELOG.md#090) for changed Collection models,
timestamp units, and HTTP statuses before upgrading. Later entries supersede two
of its notes: a Branch can be created from a Tag again, and Collection creation
returns the full `CollectionResponse`.

### Create a collection with native embeddings

Provide `embedding` to enable native embeddings on a compatible server. The legacy
`managedEmbedding=True` flag remains supported. Put native dimensions/similarity
inside `embedding`; caller-provided vectors keep top-level `dimensions`. See the
[native embedding and Bayesian guide](docs/bayesian-native-embeddings.md) for the
pinned contract, update examples, and server requirements. Cohere embeddings,
ordered text/image `sources`, `knn.queryInputs`, and direct vectors on native
fields are described in [native embedding sources](docs/native-embedding-sources.md).
Any field, including nested object children, accepts an optional `description`
(up to 255 characters) that collection reads return when set. It never affects
indexing: on `update`, omitting it keeps the stored description, `""` clears it,
and a new value replaces it without reindexing.

```python
from lambdadb import LambdaDB, models

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    client.collections.create(
        collection_name="articles",
        index_configs={
            "body": {
                "type": models.TypeText.TEXT,
                "analyzers": [models.Analyzer.ENGLISH],
                "description": "Article body as published",
            },
            "bodyEmbedding": {
                "type": models.TypeVector.VECTOR,
                "embedding": {
                    "provider": models.Provider.OPENAI,
                    "model": "text-embedding-3-small",
                    "sourceField": "body",
                },
            },
        },
    )
```

### Bayesian hybrid search

Use exactly two unboosted signals and an explicit candidate budget:

```python
response = client.collection("articles").query(
    query={"bayesian": [
        {"queryString": {"query": "body:restore"}},
        {"knn": {"field": "bodyEmbedding", "queryText": "Restore a saved version", "k": 30}},
    ]},
    size=10,
    candidate_size=30,
)
```

With native reranking, omit top-level `candidate_size` and use the rerank budget.
See [Bayesian search](docs/bayesian-native-embeddings.md) for limits and examples.

### Hybrid subquery scores

Set `include_subquery_scores=True` on a top-level hybrid query (`rrf`,
`bayesian`, `mm`, or `l2`) to see how each subquery scored every result:

```python
response = client.collection("articles").query(
    query={"rrf": [
        {"queryString": {"query": "body:restore"}},
        {"knn": {"field": "bodyEmbedding", "queryText": "Restore a saved version", "k": 30}},
    ]},
    size=10,
    include_subquery_scores=True,
)
for item in response.results:
    text_score, vector_score = item.subquery_scores or [None, None]
    print(item.score, text_score, vector_score)
```

`subquery_scores` has one entry per subquery, in request order. Each entry is
the score before fusion normalized, weighted, or ranked it, so the subquery's
own boost is not applied. `None` means that the document is outside the
candidates retrieved for that subquery, not that it does not match; `0.0` is a
computed score. Scales differ between subqueries: `knn` scores are from 0 to 1,
while text and sparse vector scores have no fixed upper bound and are not
comparable between queries.

The option does not change which documents are returned, their order, or their
other scores, and it also works with native reranking. The server returns HTTP
400 (`BadRequestError`) for any other query type and when a subquery score is
not a finite number. Without the option, `subquery_scores` is `None`.

### Choose text analyzers

Text fields in this source checkout accept the 49 names in the [Analyzer reference](docs/models/analyzer.md).
For example, select Chinese word segmentation when creating a collection:

```python
client.collections.create(
    collection_name="chinese-articles",
    index_configs={
        "content": models.IndexConfigsText(
            type=models.TypeText.TEXT,
            analyzers=[models.Analyzer.CHINESE],
        ),
    },
)
```

`CHINESE` uses Simplified Chinese word segmentation; `CJK` uses overlapping
two-character tokens. Each selected analyzer processes the field independently;
language detection is not automatic. Omit `analyzers` to use the server default
`["standard"]`. An empty list is sent as-is and does not select that default;
duplicates are also passed through, though selecting each name once is recommended.
The server rejects a new text field with an empty list unless it also sets
`substring_index=True` (see [Substring filters](#substring-filters)); fields
stored earlier with an empty list stay valid.
See [Choose text analyzers](https://github.com/lambdadb/docs/blob/3bda642f2e7f4f26432f1dfdcb076f656d50f873/guides/collections/choose-text-analyzers.mdx)
for selection tradeoffs for the original 16 names shipped in `0.10.0`.
The `0.11.0` release adds 33 presets, pinned to
[backend PR #437](https://github.com/lambdadb/lambdadb/pull/437), merge
`55d888299fee44466326a9db8016af9811ade13b`; using them requires a compatible
server. This source revision does not establish deployment in any environment.

Use lowercase string values or uppercase enum members, for example
`models.Analyzer.WHITESPACE` or `models.Analyzer.NEPALI`. The SDK's existing
case-sensitive validation is unchanged; it does not rewrite configured names.
All 49 names are fixed presets for **text** fields. `models.Analyzer.KEYWORD`
keeps the field type `text` and does not enable keyword-field sorting or facets.
Custom pipelines and analyzer options are unsupported. `NEPALI`, `TAMIL`, and
`TELUGU` are Lucene extensions, not common Elasticsearch/OpenSearch analyzers.

### Native reranking

This source checkout supports optional native reranking on each query. The server
runs reranking and handles provider credentials:

```python
response = client.collection("articles").query(
    query={"queryString": {"query": "body:restore"}},
    size=10,
    rerank=models.RerankConfig(
        provider="typesafe",
        model="jev-1.13.0",
        query_text="How do I restore a previous collection version?",
        fields=["title", "body"],
    ),
)
for item in response.results:
    print(item.score, item.retrieval_score, item.doc)
```

Cohere `rerank-v5.0-pro` and `rerank-v5.0-fast` are also supported without
`criteria`. No provider API key is required. Omitted/null reranking preserves existing search
behavior. Check `response.rerank.status`: applied scores are evaluation values
in `[0, 1]`, while fallback keeps search scores. The `0.11.0` release requires a compatible server. See [native reranking](docs/native-reranking.md)
for custom criteria, candidate limits, response metadata and failure handling.

### Count keyword facets

The `0.10.0` release supports keyword facets on a compatible server with
newly built keyword indexes:

```python
result = client.collection("items").query(size=0, facets={"tags": {"size": 5}})
for bucket in result.facets["tags"].buckets:
    print(bucket.value, bucket.count)
```

Counts cover all matching documents; `total` remains the number of returned
documents. `query_async()` accepts the same arguments. Existing data must be
rebuilt into a new Collection before using this index format. See
[keyword facets](docs/keyword-facets.md) for query support, limits, and migration.

### Substring filters

A `substring` clause matches documents whose text field contains a literal
value exactly, including spaces, punctuation, and line breaks. The field needs
`substring_index=True`, which can be set only when the collection is created;
with `analyzers=[]` it indexes the field for substring filters alone.

```python
from typing import Dict

index_configs: Dict[str, models.IndexConfigsUnion] = {
    "body": models.IndexConfigsText(
        type=models.TypeText.TEXT,
        analyzers=[models.Analyzer.ENGLISH],
        substring_index=True,
    ),
    "sku": models.IndexConfigsText(
        type=models.TypeText.TEXT, analyzers=[], substring_index=True
    ),
    "status": models.IndexConfigs(type=models.Type.KEYWORD),
}
client.collections.create(collection_name="tickets", index_configs=index_configs)

tickets = client.collection("tickets")
refund = {"substring": {"field": "body", "value": "refund", "ignoreCase": True}}
result = tickets.query(
    query={"bool": [
        {"queryString": {"query": "status:open"}, "occur": "must"},
        {**refund, "occur": "filter"},
    ]},
)
for page in tickets.docs.list_pages(filter_=refund):
    print(len(page))
```

The clause is accepted in any query or filter position, including `bool`
clauses, `knn` filters, fusion subqueries, queries with facets, document list
filters, and filter deletes, and it never contributes to the score. `value` is
a nonempty string of at most 8192 UTF-8 bytes. `ignoreCase: True` compares both
sides after Unicode 16.0.0 simple case folding, without normalization; omitted
or `None` compares code points as they are. Nested fields use a dotted path.
The SDK passes the clause through unchanged; the server validates it.

A read that would expand too many index terms or verify too many documents
raises `BadRequestError` (HTTP 400) without partial results; add more selective
filters or use a longer value. A document list ends the page early instead of
failing when document verification reaches the server's limit, so a response
can hold fewer than `size` documents, or none, while `next_page_token` is
present. A list still raises `BadRequestError` for the index-term limit, and
when the read has to verify a filter delete with a substring filter that is not
yet built into the index and that verification reaches the limit.
`docs.list_pages()` and `list_pages_async()` follow the token until it is absent.

`substring_index` cannot be added, changed, or removed on an existing field.
Collection, Branch, Tag, and Alias reads return it, so an `index_configs`
mapping read from the server can be sent back unchanged in an update. Only
text fields take it. The SDK's models for other top-level field types ignore
unknown keys, so `substringIndex` on such a field is dropped before the request
instead of being rejected by the server; inside `objectIndexConfigs` it is
sent unchanged and the server rejects it with HTTP 400.

### List collections, one page (sync / async)

```python
# Synchronous
from lambdadb import LambdaDB

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.list()
    print(res)
```

```python
# Asynchronous
import asyncio
from lambdadb import LambdaDB

async def main():
    async with LambdaDB(
        project_api_key="<YOUR_PROJECT_API_KEY>",
        base_url="https://api.lambdadb.ai",
        project_name="playground",
    ) as client:
        res = await client.collections.list_async()
        print(res)

asyncio.run(main())
```
<!-- End SDK Example Usage [usage] -->

<!-- Start Authentication [security] -->
## Authentication

### Per-Client Security Schemes

This SDK supports the following security scheme globally:

| Name              | Type   | Scheme  | Environment Variable       |
| ----------------- | ------ | ------- | -------------------------- |
| `project_api_key` | apiKey | API key | `LAMBDADB_PROJECT_API_KEY` |

To authenticate with the API the `project_api_key` parameter must be set when initializing the SDK client instance. Use `base_url` and `project_name` for the API endpoint (defaults: `https://api.lambdadb.ai`, `playground`). For example:
```python
from lambdadb import LambdaDB

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.list()
    print(res)
```
<!-- End Authentication [security] -->

<!-- Start Available Resources and Operations [operations] -->
## Vector configuration

Dense vector fields require dimensions 64-4096 and `cosine` or `euclidean`
similarity, following the [public OpenAPI contract](docs/vector-configuration.md).
These constraints also apply to native embedding configuration and collection
response parsing. Review the linked upgrade requirements for legacy schemas.

## Available Resources and Operations

**Recommended:** Use the collection-scoped API: `client.collection("name").docs.list()`, `.docs.fetch()`, `.docs.upsert()`, etc., and `client.collection("name").query()` for search. This matches the REST API structure and avoids repeating the collection name.

* **Response access:** List, query, and fetch responses expose `.results` (full result items, with score/metadata when applicable) and `.documents` (document bodies only). When the API returns `is_docs_inline: false` with a presigned `docs_url`, the SDK automatically fetches from that URL so `response.results` and `response.documents` are always populated when using `coll.query()` and `coll.docs.fetch()`.
* **Pagination:** Use `coll.docs.list_pages(size=10, ref=...)` to iterate pages of up to `size` documents, or `coll.docs.iter_all(page_size=100, ref=...)` to iterate over all documents. Async variants preserve the same ref on every request. Listing is in ascending document ID order unless `sort=[{"field": "asc" | "desc"}, ...]` is given, and `consistent_read=True` includes a Branch's pending writes. A page token is bound to the request, so continue with the same arguments, including `size`. Internal document requests support up to 1000 items; the default page size remains 100. See [read limits and stored text](docs/read-limits-and-stored-text.md) for Query/Fetch/List limits, unindexed native inputs, and result downloads.
* **Advanced options:** Pass `options=RequestOptions(timeout_ms=..., http_headers=...)` to any docs or query call; import with `from lambdadb import RequestOptions`. For delete by filter, prefer `query_filter=...` over `filter_=...`. Response types such as `ListDocsResponse`, `QueryCollectionResponse`, and `FetchDocsResponse` are also exported from `lambdadb` for type hints.

<details open>
<summary>Available methods</summary>

### [Collections](docs/sdks/collections/README.md)

* [list](docs/sdks/collections/README.md#list) - List one page of collections in an existing project.
* [create](docs/sdks/collections/README.md#create) - Create a collection.
* [delete](docs/sdks/collections/README.md#delete) - Delete an existing collection.
* [get](docs/sdks/collections/README.md#get) - Get metadata of an existing collection.
* [update](docs/sdks/collections/README.md#update) - Configure a collection: description, metadata tags and snapshot retention.
* [query](docs/sdks/collections/README.md#query) - Search a collection with a query and return the most similar documents.

#### [Collections.Docs](docs/sdks/docs/README.md)

* [list_docs](docs/sdks/docs/README.md#list_docs) - List documents in a collection.
* [list_pages](docs/sdks/docs/README.md#list_pages) - Iterate pages of up to `size` documents each.
* [iter_all](docs/sdks/docs/README.md#iter_all) - Iterate over all documents (handles pagination).
* [upsert](docs/sdks/docs/README.md#upsert) - Upsert documents into a collection. Note that the maximum supported payload size is 6MB.
* [get_bulk_upsert](docs/sdks/docs/README.md#get_bulk_upsert) - Request required info to upload documents.
* [bulk_upsert](docs/sdks/docs/README.md#bulk_upsert) - Bulk upsert documents into a collection. Note that the maximum supported object size is 200MB.
* [bulk_upsert_docs](docs/sdks/docs/README.md#bulk_upsert_docs) - One-step bulk upsert: upload a list of documents without handling presigned URL or S3 yourself.
* [update](docs/sdks/docs/README.md#update) - Update documents in a collection. Note that the maximum supported payload size is 6MB.
* [delete](docs/sdks/docs/README.md#delete) - Delete documents by document IDs or query filter from a collection.
* [fetch](docs/sdks/docs/README.md#fetch) - Lookup and return documents by document IDs from a collection.

#### [Data Versioning](docs/sdks/versioning/README.md)

* Collection-scoped Branch, Tag, and Alias lifecycle operations, single reads, Branch rollback to a Tag, and complete or page-by-page listings.
* Branch-scoped index schema updates.
* Ref-scoped Query, Fetch, List, and pagination helpers.
* Branch-scoped document writes and signed bulk uploads.

</details>
<!-- End Available Resources and Operations [operations] -->

<!-- Start Retries [retries] -->
## Retries

Some of the endpoints in this SDK support retries. If you use the SDK without any configuration, it will fall back to the default retry strategy provided by the API. However, the default retry strategy can be overridden on a per-operation basis, or across the entire SDK.

To change the default retry strategy for a single API call, simply provide a `RetryConfig` object to the call:
```python
from lambdadb import LambdaDB
from lambdadb.utils import BackoffStrategy, RetryConfig

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.list(
        retries=RetryConfig("backoff", BackoffStrategy(1, 50, 1.1, 100), False)
    )
    print(res)
```

If you'd like to override the default retry strategy for all operations that support retries, you can use the `retry_config` optional parameter when initializing the SDK:
```python
from lambdadb import LambdaDB
from lambdadb.utils import BackoffStrategy, RetryConfig

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
    retry_config=RetryConfig("backoff", BackoffStrategy(1, 50, 1.1, 100), False),
) as client:
    res = client.collections.list()
    print(res)
```
<!-- End Retries [retries] -->

<!-- Start Error Handling [errors] -->
## Error Handling

[`LambdaDBError`](./src/lambdadb/errors/lambdadberror.py) is the base class for all HTTP error responses. It has the following properties:

| Property           | Type             | Description                                                                             |
| ------------------ | ---------------- | --------------------------------------------------------------------------------------- |
| `err.message`      | `str`            | Error message                                                                           |
| `err.status_code`  | `int`            | HTTP response status code eg `404`                                                      |
| `err.headers`      | `httpx.Headers`  | HTTP response headers                                                                   |
| `err.body`         | `str`            | HTTP body. Can be empty string if no body is returned.                                  |
| `err.raw_response` | `httpx.Response` | Raw HTTP response                                                                       |
| `err.data`         |                  | Optional. Some errors may contain structured data. [See Error Classes](#error-classes). |

### Example
```python
from lambdadb import LambdaDB, errors

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = None
    try:
        res = client.collections.list()
        print(res)
    except errors.LambdaDBError as e:
        # The base class for HTTP error responses
        print(e.message)
        print(e.status_code)
        print(e.body)
        print(e.headers)
        print(e.raw_response)

        # Depending on the method different errors may be thrown
        if isinstance(e, errors.UnauthenticatedError):
            print(e.data.message)  # Optional[str]
```

### Error Classes
**Primary errors:**
* [`LambdaDBError`](./src/lambdadb/errors/lambdadberror.py): The base class for HTTP error responses.
  * [`UnauthenticatedError`](./src/lambdadb/errors/unauthenticated_error.py): Unauthenticated. Status code `401`.
  * [`TooManyRequestsError`](./src/lambdadb/errors/toomanyrequests_error.py): Too many requests. Status code `429`.
  * [`InternalServerError`](./src/lambdadb/errors/internalservererror.py): Internal server error. Status code `500`.
  * [`BadGatewayError`](./src/lambdadb/errors/contract_errors.py): Unexpected downstream failure. Status code `502`.
  * [`ServiceUnavailableError`](./src/lambdadb/errors/contract_errors.py): Transient catalog or storage dependency failure. Status code `503`.
  * [`GatewayTimeoutError`](./src/lambdadb/errors/contract_errors.py): Gateway deadline exceeded; write outcome may be uncertain. Status code `504`.
  * [`ResourceNotFoundError`](./src/lambdadb/errors/resourcenotfound_error.py): Resource not found. Status code `404`. *

<details><summary>Less common errors</summary>

<br />

**Network errors:**
* [`httpx.RequestError`](https://www.python-httpx.org/exceptions/#httpx.RequestError): Base class for request errors.
    * [`httpx.ConnectError`](https://www.python-httpx.org/exceptions/#httpx.ConnectError): HTTP client was unable to make a request to a server.
    * [`httpx.TimeoutException`](https://www.python-httpx.org/exceptions/#httpx.TimeoutException): HTTP request timed out.


**Inherit from [`LambdaDBError`](./src/lambdadb/errors/lambdadberror.py)**:
* [`BadRequestError`](./src/lambdadb/errors/badrequest_error.py): Bad request. Status code `400`.
* [`ResourceAlreadyExistsError`](./src/lambdadb/errors/resourcealreadyexists_error.py): Resource already exists. Status code `409`.
* [`CatalogConflictError`](./src/lambdadb/errors/contract_errors.py): Conditional catalog conflict. Status code `409`.
* [`RefDeleteConflictError`](./src/lambdadb/errors/contract_errors.py): Branch or Tag deletion conflict, including a target referenced by an Alias. Status code `409`.
* [`PayloadTooLargeError`](./src/lambdadb/errors/contract_errors.py): Request exceeds the Gateway transport limit. Status code `413`.
* [`ResponseValidationError`](./src/lambdadb/errors/responsevalidationerror.py): Type mismatch between the response data and the expected Pydantic model. Provides access to the Pydantic validation error via the `cause` attribute.

</details>

\* Check [the method documentation](#available-resources-and-operations) to see if the error is applicable.
<!-- End Error Handling [errors] -->

<!-- Start Server Selection [server] -->
## Server Selection

### Recommended: base_url and project_name

Use `base_url` and `project_name` so the client uses the REST path `{base_url}/projects/{project_name}` (e.g. `https://api.lambdadb.ai/projects/playground`).

| Parameter         | Default                     | Description                    |
| ----------------- | --------------------------- | ------------------------------ |
| `base_url: str`   | `"https://api.lambdadb.ai"` | API base URL.                  |
| `project_name: str` | `"playground"`             | Project name (path segment).   |

```python
from lambdadb import LambdaDB

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.list()
    print(res)
```

### Legacy (deprecated)

`server_url` and `project_host` are deprecated and will be removed in the next major version. Prefer `base_url` and `project_name` above.

| Variable      | Parameter           | Default (legacy)                    | Description                |
| ------------- | ------------------- | ----------------------------------- | -------------------------- |
| `projectHost` | `project_host: str` | `"api.lambdadb.com/projects/default"` | The project URL of the API |

```python
# Deprecated: use base_url + project_name instead
with LambdaDB(
    project_host="api.lambdadb.com/projects/default",
    project_api_key="<YOUR_PROJECT_API_KEY>",
) as lambda_db:
    res = lambda_db.collections.list()
```

```python
# Deprecated: use base_url + project_name instead
with LambdaDB(
    server_url="https://api.lambdadb.com/projects/default",
    project_api_key="<YOUR_PROJECT_API_KEY>",
) as lambda_db:
    res = lambda_db.collections.list()
```
<!-- End Server Selection [server] -->

<!-- Start Custom HTTP Client [http-client] -->
## Custom HTTP Client

The Python SDK makes API calls using the [httpx](https://www.python-httpx.org/) HTTP library.  In order to provide a convenient way to configure timeouts, cookies, proxies, custom headers, and other low-level configuration, you can initialize the SDK client with your own HTTP client instance.
Depending on whether you are using the sync or async version of the SDK, you can pass an instance of `HttpClient` or `AsyncHttpClient` respectively, which are Protocol's ensuring that the client has the necessary methods to make API calls.
This allows you to wrap the client with your own custom logic, such as adding custom headers, logging, or error handling, or you can just pass an instance of `httpx.Client` or `httpx.AsyncClient` directly.

For example, you could specify a header for every request that this sdk makes as follows:
```python
from lambdadb import LambdaDB
import httpx

http_client = httpx.Client(headers={"x-custom-header": "someValue"})
client = LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
    client=http_client,
)
```

or you could wrap the client with your own custom logic:
```python
from lambdadb import LambdaDB
from lambdadb.httpclient import AsyncHttpClient
import httpx

class CustomClient(AsyncHttpClient):
    client: AsyncHttpClient

    def __init__(self, client: AsyncHttpClient):
        self.client = client

    async def send(
        self,
        request: httpx.Request,
        *,
        stream: bool = False,
        auth: Union[
            httpx._types.AuthTypes, httpx._client.UseClientDefault, None
        ] = httpx.USE_CLIENT_DEFAULT,
        follow_redirects: Union[
            bool, httpx._client.UseClientDefault
        ] = httpx.USE_CLIENT_DEFAULT,
    ) -> httpx.Response:
        request.headers["Client-Level-Header"] = "added by client"

        return await self.client.send(
            request, stream=stream, auth=auth, follow_redirects=follow_redirects
        )

    def build_request(
        self,
        method: str,
        url: httpx._types.URLTypes,
        *,
        content: Optional[httpx._types.RequestContent] = None,
        data: Optional[httpx._types.RequestData] = None,
        files: Optional[httpx._types.RequestFiles] = None,
        json: Optional[Any] = None,
        params: Optional[httpx._types.QueryParamTypes] = None,
        headers: Optional[httpx._types.HeaderTypes] = None,
        cookies: Optional[httpx._types.CookieTypes] = None,
        timeout: Union[
            httpx._types.TimeoutTypes, httpx._client.UseClientDefault
        ] = httpx.USE_CLIENT_DEFAULT,
        extensions: Optional[httpx._types.RequestExtensions] = None,
    ) -> httpx.Request:
        return self.client.build_request(
            method,
            url,
            content=content,
            data=data,
            files=files,
            json=json,
            params=params,
            headers=headers,
            cookies=cookies,
            timeout=timeout,
            extensions=extensions,
        )

client = LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
    async_client=CustomClient(httpx.AsyncClient()),
)
```
<!-- End Custom HTTP Client [http-client] -->

<!-- Start Resource Management [resource-management] -->
## Resource Management

The `LambdaDB` class implements the context manager protocol and registers a finalizer function to close the underlying sync and async HTTPX clients it uses under the hood. This will close HTTP connections, release memory and free up other resources held by the SDK. In short-lived Python programs and notebooks that make a few SDK method calls, resource management may not be a concern. However, in longer-lived programs, it is beneficial to create a single SDK instance via a [context manager][context-manager] and reuse it across the application.

[context-manager]: https://docs.python.org/3/reference/datamodel.html#context-managers

```python
from lambdadb import LambdaDB

def main():
    with LambdaDB(
        project_api_key="<YOUR_PROJECT_API_KEY>",
        base_url="https://api.lambdadb.ai",
        project_name="playground",
    ) as client:
        # Rest of application here...
        coll = client.collection("my_collection")
        coll.docs.list()

# Or when using async:
async def amain():
    async with LambdaDB(
        project_api_key="<YOUR_PROJECT_API_KEY>",
        base_url="https://api.lambdadb.ai",
        project_name="playground",
    ) as client:
        # Rest of application here...
```
<!-- End Resource Management [resource-management] -->

<!-- Start Debugging [debug] -->
## Debugging

You can setup your SDK to emit debug logs for SDK requests and responses.

You can pass your own logger class directly into your SDK.
```python
from lambdadb import LambdaDB
import logging

logging.basicConfig(level=logging.DEBUG)
client = LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
    debug_logger=logging.getLogger("lambdadb"),
)
```

You can also enable a default debug logger by setting an environment variable `LAMBDADB_DEBUG` to `true` or `1` (case-insensitive). Any other value, including `false` and `0`, leaves it disabled.
<!-- End Debugging [debug] -->

<!-- Placeholder for Future Speakeasy SDK Sections -->

# Development

## Maturity

This SDK is in beta, and there may be breaking changes between versions without a major version update. Therefore, we recommend pinning usage
to a specific package version. This way, you can install the same version each time without breaking changes unless you are intentionally
looking for the latest version.

## Contributions

We welcome contributions. This SDK is maintained manually; open pull requests
against `main` as described in [CONTRIBUTING.md](CONTRIBUTING.md), or open an
issue.
