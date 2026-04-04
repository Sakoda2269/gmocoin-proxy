# GMO Coin FastAPI Proxy API Spec

## Purpose

This document describes the local FastAPI proxy implemented in this repository.

- Proxy target for public API: `https://api.coin.z.com/public`
- Proxy target for private API: `https://api.coin.z.com/private`
- Official GMO Coin API docs reference: `https://api.coin.z.com/docs/en/`
- Verified against GMO Coin docs on `2026-04-04`

This document is intended to be usable without opening the GMO docs for common REST usage.
It includes:

- the local proxy contract
- the upstream path mapping
- the authentication rules actually implemented
- a practical catalog of the main GMO REST endpoints exposed through this proxy

This proxy still forwards upstream responses with minimal transformation.
It does not redefine every field of every GMO response.

## Official Reference

Primary official reference URL:

- `https://api.coin.z.com/docs/en/`

Use this document as the main working spec for this proxy.
Use the official GMO docs above when you need:

- endpoint coverage beyond the catalog in this file
- newly added GMO fields or endpoints
- official business-rule details that this proxy does not enforce

## Runtime Configuration

Environment variables are loaded from `.env` using `python-dotenv`.

| Name | Required | Default | Description |
| --- | --- | --- | --- |
| `GMO_API_KEY` | private only | none | API key for GMO private API |
| `GMO_API_SECRET` | private only | none | Secret key for GMO private API |
| `APP_HOST` | no | `127.0.0.1` | Host for local server |
| `APP_PORT` | no | `8000` | Port for local server |
| `GMO_PUBLIC_BASE_URL` | no | `https://api.coin.z.com/public` | Upstream public API base URL |
| `GMO_PRIVATE_BASE_URL` | no | `https://api.coin.z.com/private` | Upstream private API base URL |
| `GMO_TIMEOUT_SECONDS` | no | `30` | Upstream request timeout in seconds |

## Base Behavior

- Local framework: FastAPI
- Version: `0.1.0`
- All proxied upstream paths are prefixed with `/v1/`
- Query parameters are forwarded as received
- Request body is forwarded as received
- Response body is returned as received
- Upstream HTTP status code is preserved
- The proxy is REST-only
- WebSocket endpoints are not proxied

## Standard Response Envelope

Most GMO REST responses use this envelope:

```json
{
  "status": 0,
  "data": {},
  "responsetime": "2019-03-19T02:15:06.001Z"
}
```

Typical meaning:

- `status`: `0` means success
- `data`: endpoint-specific payload
- `responsetime`: upstream response time in ISO-8601-like string format

In some endpoints, `data` is an object.
In some endpoints, `data` is an array.

## Routes Overview

| Method | Local Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Service metadata |
| `GET` | `/healthz` | Health check |
| `GET,POST,PUT,DELETE,PATCH` | `/public/{path}` | Public GMO API proxy |
| `GET,POST,PUT,DELETE,PATCH` | `/private/{path}` | Private GMO API proxy with GMO auth headers |

## Route Details

### `GET /`

Returns proxy metadata.

Example response:

```json
{
  "name": "GMO Coin API Proxy",
  "public_base_url": "https://api.coin.z.com/public",
  "private_base_url": "https://api.coin.z.com/private",
  "routes": {
    "health": "/healthz",
    "public_proxy": "/public/{path}",
    "private_proxy": "/private/{path}"
  }
}
```

### `GET /healthz`

Returns service health.

Example response:

```json
{
  "status": "ok"
}
```

### `ANY /public/{path}`

Supported methods:

- `GET`
- `POST`
- `PUT`
- `DELETE`
- `PATCH`

Path mapping rule:

- Local: `/public/{path}`
- Upstream: `https://api.coin.z.com/public/v1/{path}`

Examples:

- `/public/ticker?symbol=BTC_JPY` -> `https://api.coin.z.com/public/v1/ticker?symbol=BTC_JPY`
- `/public/orderbooks?symbol=BTC_JPY` -> `https://api.coin.z.com/public/v1/orderbooks?symbol=BTC_JPY`

Authentication:

- None added by this proxy

Request forwarding rules:

- Query string is forwarded
- Body is forwarded
- Most incoming headers are forwarded
- Hop-by-hop headers are removed

Response rules:

- Upstream response body is returned as-is
- Upstream status code is preserved
- Upstream content type is preserved when available

### `ANY /private/{path}`

Supported methods:

- `GET`
- `POST`
- `PUT`
- `DELETE`
- `PATCH`

Path mapping rule:

- Local: `/private/{path}`
- Upstream: `https://api.coin.z.com/private/v1/{path}`

Examples:

- `/private/account/assets` -> `https://api.coin.z.com/private/v1/account/assets`
- `/private/activeOrders?symbol=BTC_JPY` -> `https://api.coin.z.com/private/v1/activeOrders?symbol=BTC_JPY`

Authentication:

- Requires `GMO_API_KEY`
- Requires `GMO_API_SECRET`
- Proxy adds these headers to the upstream request:
  - `API-KEY`
  - `API-TIMESTAMP`
  - `API-SIGN`

If `GMO_API_KEY` or `GMO_API_SECRET` is missing, the proxy returns:

```json
{
  "detail": "GMO_API_KEY and GMO_API_SECRET must be set for private routes."
}
```

Status code:

- `500 Internal Server Error`

## Upstream Endpoint Catalog

The proxy is generic, so any valid GMO REST path can be reached through `/public/...` or `/private/...`.
The following catalog lists the major upstream REST endpoints confirmed in the GMO docs and how to call them through this proxy.

### Public REST Endpoints

| Purpose | Local Route | Upstream Route | Method | Typical Parameters |
| --- | --- | --- | --- | --- |
| Service status | `/public/status` | `/public/v1/status` | `GET` | none |
| Ticker | `/public/ticker` | `/public/v1/ticker` | `GET` | `symbol` |
| Order books | `/public/orderbooks` | `/public/v1/orderbooks` | `GET` | `symbol` |
| Trade history | `/public/trades` | `/public/v1/trades` | `GET` | `symbol`, `page`, `count` |
| KLine data | `/public/klines` | `/public/v1/klines` | `GET` | `symbol`, `interval`, `date` |
| Symbols / trade rules | `/public/symbols` | `/public/v1/symbols` | `GET` | none |

Typical examples:

- `GET /public/status`
- `GET /public/ticker?symbol=BTC`
- `GET /public/orderbooks?symbol=BTC`
- `GET /public/trades?symbol=BTC&page=1&count=10`
- `GET /public/klines?symbol=BTC&interval=1min&date=20210417`
- `GET /public/symbols`

### Private REST Endpoints

| Purpose | Local Route | Upstream Route | Method | Typical Parameters / Body |
| --- | --- | --- | --- | --- |
| Margin | `/private/account/margin` | `/private/v1/account/margin` | `GET` | none |
| Assets | `/private/account/assets` | `/private/v1/account/assets` | `GET` | none |
| Trading volume | `/private/account/tradingVolume` | `/private/v1/account/tradingVolume` | `GET` | none |
| Fiat deposit history | `/private/depositHistory` | `/private/v1/depositHistory` | `GET` | pagination and filter params |
| Fiat withdrawal history | `/private/withdrawalHistory` | `/private/v1/withdrawalHistory` | `GET` | pagination and filter params |
| Crypto deposit history | `/private/depositCryptoHistory` | `/private/v1/depositCryptoHistory` | `GET` | pagination and filter params |
| Crypto withdrawal history | `/private/withdrawalCryptoHistory` | `/private/v1/withdrawalCryptoHistory` | `GET` | pagination and filter params |
| Orders | `/private/orders` | `/private/v1/orders` | `GET` | `orderId` or filters |
| Active orders | `/private/activeOrders` | `/private/v1/activeOrders` | `GET` | `symbol`, `page`, `count` |
| Executions | `/private/executions` | `/private/v1/executions` | `GET` | `executionId` or filters |
| Latest executions | `/private/latestExecutions` | `/private/v1/latestExecutions` | `GET` | `symbol`, `page`, `count` |
| Open positions | `/private/openPositions` | `/private/v1/openPositions` | `GET` | `symbol`, `page`, `count` |
| Position summary | `/private/positionSummary` | `/private/v1/positionSummary` | `GET` | `symbol` |
| Transfer | `/private/account/transfer` | `/private/v1/account/transfer` | `POST` | `amount`, `transferType` |
| Create order | `/private/order` | `/private/v1/order` | `POST` | order request body |
| Change order | `/private/changeOrder` | `/private/v1/changeOrder` | `POST` | `orderId` plus updated fields |
| Cancel order | `/private/cancelOrder` | `/private/v1/cancelOrder` | `POST` | `orderId` |
| Cancel orders | `/private/cancelOrders` | `/private/v1/cancelOrders` | `POST` | symbol or order list body |
| Cancel bulk order | `/private/cancelBulkOrder` | `/private/v1/cancelBulkOrder` | `POST` | bulk cancel body |
| Close order | `/private/closeOrder` | `/private/v1/closeOrder` | `POST` | close request body |
| Close bulk order | `/private/closeBulkOrder` | `/private/v1/closeBulkOrder` | `POST` | bulk close body |
| Change margin liquidation | `/private/changeMarginLiquidation` | `/private/v1/changeMarginLiquidation` | `POST` | liquidation change body |

Practical examples:

- `GET /private/account/assets`
- `GET /private/activeOrders?symbol=BTC&page=1&count=10`
- `GET /private/executions?executionId=72123911,92123912`
- `GET /private/latestExecutions?symbol=BTC&page=1&count=100`
- `GET /private/openPositions?symbol=BTC_JPY&page=1&count=100`
- `GET /private/positionSummary?symbol=BTC_JPY`
- `POST /private/account/transfer`
- `POST /private/order`
- `POST /private/changeOrder`
- `POST /private/cancelOrder`

## Typical Request Bodies

These are practical examples based on GMO's published request samples and are sufficient to call the proxy without opening GMO docs for common cases.

### Create order

`POST /private/order`

```json
{
  "symbol": "BTC_JPY",
  "side": "BUY",
  "executionType": "LIMIT",
  "timeInForce": "FAS",
  "price": "430001",
  "losscutPrice": "30012",
  "size": "0.02"
}
```

### Change order

`POST /private/changeOrder`

```json
{
  "orderId": 2,
  "price": "1201",
  "losscutPrice": "1000"
}
```

### Cancel order

`POST /private/cancelOrder`

```json
{
  "orderId": 2
}
```

### Account transfer

`POST /private/account/transfer`

```json
{
  "amount": "100000",
  "transferType": "WITHDRAWAL"
}
```

## Typical Success Payloads

Representative examples of upstream `data` payloads:

### `GET /public/status`

```json
{
  "status": "OPEN"
}
```

### `GET /public/ticker?symbol=BTC`

```json
[
  {
    "ask": "750760",
    "bid": "750600",
    "high": "762302",
    "last": "756662",
    "low": "704874",
    "symbol": "BTC",
    "timestamp": "2018-03-30T12:34:56.789Z",
    "volume": "194785.8484"
  }
]
```

### `GET /public/orderbooks?symbol=BTC`

```json
{
  "asks": [
    {
      "price": "455659",
      "size": "0.1"
    }
  ],
  "bids": [
    {
      "price": "455659",
      "size": "0.1"
    }
  ],
  "symbol": "BTC"
}
```

### `GET /public/trades?symbol=BTC&page=1&count=10`

```json
{
  "pagination": {
    "currentPage": 1,
    "count": 30
  },
  "list": [
    {
      "price": "750760",
      "side": "BUY",
      "size": "0.1",
      "timestamp": "2018-03-30T12:34:56.789Z"
    }
  ]
}
```

### `GET /public/klines?symbol=BTC&interval=1min&date=20210417`

```json
[
  {
    "openTime": "1618588800000",
    "open": "6418255",
    "high": "6518250",
    "low": "6318250",
    "close": "6418253",
    "volume": "0.0001"
  }
]
```

### `GET /public/symbols`

```json
[
  {
    "symbol": "BTC",
    "minOrderSize": "0.0001",
    "maxOrderSize": "5",
    "sizeStep": "0.0001",
    "tickSize": "1",
    "takerFee": "0.0005",
    "makerFee": "-0.0001"
  }
]
```

### `GET /private/account/assets`

```json
[
  {
    "amount": "993982448",
    "available": "993982448",
    "conversionRate": "1",
    "symbol": "JPY"
  },
  {
    "amount": "4.0002",
    "available": "4.0002",
    "conversionRate": "859614",
    "symbol": "BTC"
  }
]
```

### `GET /private/orders`

```json
{
  "list": [
    {
      "orderId": 223456789,
      "rootOrderId": 223456789,
      "symbol": "BTC_JPY",
      "side": "BUY",
      "orderType": "NORMAL",
      "executionType": "LIMIT",
      "settleType": "OPEN",
      "size": "0.02",
      "executedSize": "0.02",
      "price": "1430001",
      "losscutPrice": "0",
      "status": "EXECUTED",
      "timeInForce": "FAS"
    }
  ]
}
```

### `GET /private/account/tradingVolume`

```json
{
  "jpyVolume": "9988888",
  "tierLevel": 1,
  "limit": [
    {
      "symbol": "BTC/JPY",
      "todayLimitOpenSize": "10000",
      "takerFee": "0",
      "makerFee": "0"
    }
  ]
}
```

## GMO Signature Rules Implemented

Timestamp generation:

- Milliseconds since Unix epoch as a decimal string

Signature algorithm:

- HMAC-SHA256

Signature text format:

```text
{timestamp}{HTTP_METHOD}{path}
```

For `POST` requests with a non-empty body, the body is appended:

```text
{timestamp}{HTTP_METHOD}{path}{raw_request_body}
```

Current implementation detail:

- Body is included in the signature only for `POST`
- Body is not included for `GET`
- Body is not included for `PUT`
- Body is not included for `DELETE`
- Body is not included for `PATCH`

Path used for signature:

- `/v1/{path}`

Example:

- Local route: `/private/account/assets`
- Signature path: `/v1/account/assets`

## Header Handling

Incoming headers are mostly forwarded to upstream.

Removed headers:

- `connection`
- `keep-alive`
- `proxy-authenticate`
- `proxy-authorization`
- `te`
- `trailers`
- `transfer-encoding`
- `upgrade`
- `host`
- `content-length`

Default headers added when missing:

- `Accept: application/json`
- `Content-Type: application/json` when request has a body and no content type was supplied

## Error Handling

### Upstream HTTP error

If GMO returns an HTTP error response, the proxy returns:

- Same status code as upstream
- Same body as upstream

### Upstream connectivity error

If the proxy cannot reach GMO upstream, it returns:

- Status: `502 Bad Gateway`
- Body shape:

```json
{
  "detail": "Upstream request failed: <reason>"
}
```

## AI Usage Guidance

When using this proxy from an AI agent, assume the following:

- Use `/public/...` for non-authenticated GMO endpoints
- Use `/private/...` for authenticated GMO endpoints
- Never send raw GMO API secrets in request payloads
- Secrets are expected to exist only in the server `.env`
- For common REST operations, this file is the primary contract
- If an endpoint is not listed here but exists on GMO, call it by applying the same path mapping rule

## Canonical Examples

### Public ticker

Request:

```http
GET /public/ticker?symbol=BTC_JPY HTTP/1.1
Host: localhost:8000
```

Proxy target:

```text
GET https://api.coin.z.com/public/v1/ticker?symbol=BTC_JPY
```

### Private asset balance

Request:

```http
GET /private/account/assets HTTP/1.1
Host: localhost:8000
```

Proxy target:

```text
GET https://api.coin.z.com/private/v1/account/assets
```

Proxy-added upstream headers:

```text
API-KEY: <from env>
API-TIMESTAMP: <generated at request time>
API-SIGN: <generated HMAC-SHA256>
```

## Non-Goals

- This proxy does not validate GMO endpoint-specific parameters
- This proxy does not normalize GMO response formats
- This proxy does not implement rate limiting
- This proxy does not implement retries
- This proxy does not implement WebSocket proxying
