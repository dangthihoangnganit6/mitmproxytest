# Runtime symbol inventory and test traceability

This inventory is based only on the files present in `Frontend.zip`. It lists every independently callable runtime symbol found in the included handwritten source, plus generated parser entry points and predicate closures reachable through the parser API. A TypeScript interface/type alias is not a JavaScript runtime symbol and is therefore not given a fake runtime unit test.

## `src/js/app.tsx`

- Module initialization / backend choice (`window.MITMWEB_STATIC` true vs false) — `TC-APP-001`, `TC-APP-002`.
- Global `error` event callback — `TC-APP-003`.
- `DOMContentLoaded` callback (container lookup, `createRoot`, React-Redux provider render) — `TC-APP-004`.
- `ProxyApp` itself is imported from a missing file and is not present in this archive; no component behavior is claimed as tested.

## `src/js/backends/consts.ts`

- `ReverseProxyProtocols` enum — `TC-M-015`.
- `SyntaxHighlight` enum — `TC-M-015`.

## `src/js/backends/static.tsx`

`StaticBackend`:
- `constructor` — `TC-SB-001`.
- `onOpen` — `TC-SB-001`.
- `fetchData` — `TC-SB-002`.
- `receive` — `TC-SB-003`, `TC-SB-004`, `TC-SB-005` (flows, options, explicit unsupported resources, runtime default).

## `src/js/backends/websocket.tsx`

- `Resource` enum — `TC-WB-000`.
- `WebsocketBackend.constructor` — `TC-WB-001`.
- `connect` — `TC-WB-001`, `TC-WB-002` (socket URL/listeners/message callback).
- `onOpen` — `TC-WB-003`, `TC-WB-004`.
- `onStoreUpdate` — `TC-WB-005A`, `TC-WB-006`.
- `fetchData` — `TC-WB-007`.
- `onMessage` — `TC-WB-008`, `TC-WB-009`, `TC-WB-010`.
- `sendMessage` — `TC-WB-011`, `TC-WB-012`, `TC-WB-013`.
- `queueOrDispatch` — `TC-WB-014`.
- `receive` — `TC-WB-015`.
- `onClose`, `onError` — `TC-WB-016`.
- `WebsocketMessageType` is a TypeScript union erased at runtime.

## `src/js/filt/command.js` and `src/js/filt/command.peg`

- Public parser API `parse()` and exported `SyntaxError` constructor — `TC-CP-001` through `TC-CP-008`.
- Grammar rules reachable via `parse()`: `Expr`, `StringLiteral`, `DoubleStringChar`, `SingleStringChar`, `UnquotedStringChar`, `EscapeSequence`, `ws`, `cc`, `__` — `TC-CP-001` through `TC-CP-008`.
- PEG-generated internal `peg$parse*`, `peg$computeLocation`, `peg$buildException`, and cursor/cache helpers are closure-private and not individually importable.

## `src/js/filt/filt.js` and `src/js/filt/filt.peg`

Public parser API `parse()` and exported `SyntaxError` constructor. `parse()` constructs and returns these predicate closures, which are evaluated by the tests:

- Combinators: `or`, `and`, `not`, `binding` — `TC-FP-002` through `TC-FP-004`.
- Predicates: `allFilter`, `assetFilter`, `body`, `requestBody`, `responseBody`, `responseCode`, `comment`, `domain`, `dnsFilter`, `destination`, `errorFilter`, `header`, `requestHeader`, `responseHeader`, `httpFilter`, `markedFilter`, `marker`, `method`, `noResponseFilter`, `clientReplayFilter`, `serverReplayFilter`, `replayFilter`, `source`, `responseFilter`, `tcpFilter`, `udpFilter`, `requestContentType`, `responseContentType`, `contentType`, `url`, `websocketFilter` — `TC-FP-001`, `TC-FP-006` through `TC-FP-020`.
- Grammar rules exercised through the public API: `start`, `OrExpr`, `AndExpr`, `NotExpr`, `BindingExpr`, `Expr`, `IntegerLiteral`, `StringLiteral`, `DoubleStringChar`, `SingleStringChar`, `UnquotedStringChar`, `EscapeSequence`, `ws`, `cc`, `__`.
- All these grammar alternatives are in `filt.Spec.ts`; internal generated parser cursor/position routines are not independently exported.

## `src/js/flow.ts`

Compile-time-only declarations (not runtime-testable symbols): `_Flow`, `Flow`, `HTTPFlow`, `TCPFlow`, `UDPFlow`, `Error`, `Address`, `Connection`, `Client`, `Server`, `Certificate`, `HTTPHeader`, `HTTPHeaders`, `HTTPMessage`, `HTTPRequest`, `HTTPResponse`, `MessagesMeta`, `WebSocketData`, `DNSQuestion`, `DNSResourceRecord`, `DNSMessage`, `DNSFlow`.

## `src/js/flow/export.ts`

- `copy` — `TC-FE-001` through `TC-FE-004`.

## `src/js/flow/utils.ts`

- `MessageUtils.getContentType`, `MessageUtils.get_first_header`, `MessageUtils.match_header`, `MessageUtils.getContentURL` — `TC-FU-001` through `TC-FU-004`.
- `RequestUtils.pretty_url` — `TC-FU-005`.
- `ResponseUtils` inherits the tested `MessageUtils` static utilities; direct content-type lookup is included in `TC-FU-002`.
- `parseUrl`, `isValidHttpVersion` — `TC-FU-006`, `TC-FU-007`.
- `startTime`, `endTime`, `getTotalSize` — `TC-FU-008` through `TC-FU-011`.
- `canReplay`, `canRevert`, `canResumeOrKill` — `TC-FU-012`.
- `getResourceType` — `TC-FU-013`, `TC-FU-014`.
- `mainPath`, `statusCode`, `statusClass`, `getMethod`, `getVersion` — `TC-FU-015` through `TC-FU-019`.
- All members of `sortFunctions`: `tls`, `icon`, `index`, `path`, `method`, `version`, `status`, `size`, `time`, `timestamp`, `quickactions`, `comment` — `TC-FU-020`.
- `isValidColumnName` — `TC-FU-021`.

## `src/js/modes/index.ts` and `src/js/modes/*.ts`

- `includeListenAddress`, `parseSpec` — `TC-M-001` through `TC-M-006`.
- DNS: `getSpec`, `parseRaw` — `TC-M-007`.
- Local: `getSpec`, `parseRaw` — `TC-M-008`.
- Regular: `getSpec`, `parseRaw` — `TC-M-009`.
- Reverse: `defaultReverseState`, `getSpec`, `parseRaw` — `TC-M-010`.
- SOCKS: `getSpec`, `parseRaw` — `TC-M-011`.
- Transparent: `getSpec`, `parseRaw` — `TC-M-012`.
- Upstream: `defaultReverseState`, `getSpec`, `parseRaw` — `TC-M-013`.
- WireGuard: `getSpec`, `parseRaw` — `TC-M-014`.
- Mode state interfaces are compile-time-only.

## `src/js/urlState.ts`

- `updateStoreFromUrl` — `TC-URL-001` through `TC-URL-008`.
- `updateUrlFromStore` — `TC-URL-009` through `TC-URL-012`.
- `initialize` — `TC-URL-013`.
- Private `Query` values are exercised through both public functions.

## `src/js/utils.ts`

- `formatSize`, `formatTimeDelta`, `formatTimeStamp`, `formatAddress`, `reverseString` — `TC-U-001` through `TC-U-005`.
- `partition`, `rpartition` — `TC-U-006`, `TC-U-007`.
- `assertNever` — `TC-U-008`.
- `fetchApi`, `fetchApi.put`, `fetchApi.post`, `runCommand` — `TC-U-009` through `TC-U-014`.
- `getDiff` — `TC-U-015`, `TC-U-016`.
- `copyToClipboard`, `copyViewContentDataToClipboard` — `TC-U-017` through `TC-U-022`.
- Private `getCookie`, lazy `xsrf` closure and `isPlainObject` are reached indirectly through `fetchApi` / `getDiff` — `TC-U-011`, `TC-U-012`, `TC-U-015`, `TC-U-016`.

## Not present in the archive

- `src/js/components/ProxyApp` and all React component implementation files.
- `src/js/ducks/**` modules imported by backends and URL state.
- project metadata and test configuration (`package.json`, lockfile, Jest/Babel/TypeScript config).

No symbols from these missing files are fabricated or claimed as covered.
