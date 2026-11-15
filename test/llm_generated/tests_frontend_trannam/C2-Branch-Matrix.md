# C2 – Branch coverage plan

This matrix identifies the decision points in the supplied handwritten runtime and maps both outcomes / switch alternatives to test IDs. `T` and `F` denote true and false outcomes for Boolean decisions; for `switch`, they denote the selected case. The table is a test plan derived from source inspection, **not** a measured Jest coverage report.

| Source / symbol | Decision and branch alternatives | Test IDs |
|---|---|---|
| `app.tsx` | static backend branch / websocket backend branch | TC-APP-001, TC-APP-002 |
| `app.tsx` | global error callback / DOMContentLoaded render callback | TC-APP-003, TC-APP-004 |
| `StaticBackend.onOpen` | flows request / options request | TC-SB-001 |
| `StaticBackend.fetchData` | fetch → JSON → receive continuation | TC-SB-002 |
| `StaticBackend.receive` | `Flows` / `Options` / `State` / `Events` / unknown default | TC-SB-003, TC-SB-004, TC-SB-005 |
| `WebsocketBackend.connect` | URL construction and open/close/message/error listener registration; message JSON callback | TC-WB-001, TC-WB-002 |
| `WebsocketBackend.onOpen` | empty queue / non-empty queue; all four initial resource fetches | TC-WB-003, TC-WB-004 |
| `WebsocketBackend.onStoreUpdate` | identical state reference / changed reference; changed and unchanged individual filter values | TC-WB-005A, TC-WB-006 |
| `WebsocketBackend.fetchData` | current request response accepted / stale response ignored | TC-WB-007 |
| `WebsocketBackend.onMessage` | all 7 incremental message types / 2 reset types / invalid default | TC-WB-008, TC-WB-009, TC-WB-010 |
| `WebsocketBackend.sendMessage` | OPEN sends / CONNECTING queues / other states log and drop | TC-WB-011, TC-WB-012, TC-WB-013 |
| `WebsocketBackend.queueOrDispatch` | active queue push / direct dispatch | TC-WB-014 |
| `WebsocketBackend.receive` | State / Options / Events / Flows receive and queued action replay | TC-WB-015 |
| `WebsocketBackend.onClose`, `onError` | close dispatch+log / error log | TC-WB-016 |
| `utils.formatSize` | zero/nonzero; prefix loop enter/exit; exact/fractional precision | TC-U-001 |
| `utils.formatTimeDelta` | while enter/exit; millisecond/second/minute/hour paths | TC-U-002 |
| `utils.formatTimeStamp` | milliseconds appended / omitted | TC-U-003 |
| `utils.formatAddress` | colon-containing / non-colon host | TC-U-004 |
| `utils.fetchApi` | method absent / GET / non-GET; XSRF token present / absent; absolute-root / relative URL | TC-U-009–TC-U-012 |
| `utils.fetchApi.put`, `.post`, `runCommand` | PUT/POST wrapper paths; command POST + JSON parse | TC-U-013, TC-U-014 |
| `utils.getDiff` | equal vs changed; nested plain-object recursion vs array/date/null/non-plain replacement | TC-U-015, TC-U-016 |
| `utils.copyToClipboard` | modern write succeeds / fails; writeText succeeds / fails; execCommand true / false / throws; text promise resolves / rejects | TC-U-017–TC-U-021 |
| `utils.copyViewContentDataToClipboard` | undefined / empty / populated text | TC-U-022 |
| `utils.partition`, `rpartition` | separator found / not found | TC-U-006, TC-U-007 |
| `MessageUtils.get_first_header` | weak-map cache absent / present; cache miss / hit; header found / absent | TC-FU-001 |
| `MessageUtils.getContentType` | content-type present / absent | TC-FU-002 |
| `MessageUtils.match_header` | headers falsy / present; regex hit / miss; loop hit / exhaust | TC-FU-003 |
| `MessageUtils.getContentURL` | HTTP request identity / HTTP response identity / non-HTTP or other part; view present / absent; lines positive / zero | TC-FU-004 |
| `RequestUtils.pretty_url` | supported scheme / unsupported scheme; default port / non-default port | TC-FU-005 |
| `parseUrl` | parse success / failure; optional scheme, host, port and path present / absent; port fallback | TC-FU-006 |
| `isValidHttpVersion` | accepted / rejected format | TC-FU-007 |
| `startTime` | HTTP / TCP / UDP / DNS switch alternatives | TC-FU-008 |
| `endTime` | HTTP websocket and response fallbacks; TCP connection present/absent; UDP; DNS response present/absent | TC-FU-009, TC-FU-010 |
| `getTotalSize` | HTTP response and websocket present/absent; content lengths truthy/falsy; TCP/UDP/DNS alternatives | TC-FU-011 |
| `canReplay`, `canRevert`, `canResumeOrKill` | predicate true / false | TC-FU-012 |
| `getResourceType` | non-HTTP QUIC / transport type; websocket / plain HTTP; no response; 304 / redirect / MIME image, JS, CSS, HTML, plain | TC-FU-013, TC-FU-014 |
| `mainPath` | HTTP / TCP / UDP / DNS; DNS answers present / empty / response absent | TC-FU-015 |
| `statusCode` | HTTP / DNS / unsupported flow type | TC-FU-016 |
| `statusClass` | NaN / 1xx / 2xx / 3xx / 4xx / 5xx / outside all ranges | TC-FU-017 |
| `getMethod` | HTTP ordinary / websocket with TLS / websocket without TLS / DNS / TCP / UDP | TC-FU-018 |
| `getVersion` | HTTP / other flow type | TC-FU-019 |
| `sortFunctions` | every member invoked, including time values with start/end truthy and falsy | TC-FU-020 |
| `isValidColumnName` | known / unknown key | TC-FU-021 |
| `includeListenAddress` | host+port / port-only / no port | TC-M-001 |
| `parseSpec` | no `@` head normalization / listen address; host:port / port-only; no port; valid, nonnumeric, negative, too-large port | TC-M-002–TC-M-006 |
| each mode `getSpec` / `parseRaw` | DNS, local, regular, reverse, SOCKS, transparent, upstream, WireGuard variants; mode-specific optional values | TC-M-007–TC-M-014 |
| backend enums | all protocol and syntax-highlight enum values | TC-M-015 |
| `updateStoreFromUrl` | flow path length 3 / other length; flow available immediately / later; capture / non-capture; no query / query; each query key and default | TC-URL-001–TC-URL-008 |
| `updateUrlFromStore` | Capture / selected flow / default flows path; non-empty / empty query; pathname normal / test sentinel; hash mismatch / match | TC-URL-009–TC-URL-012 |
| `initialize` | initial URL read and subscription registration | TC-URL-013 |
| command parser | expression recursion vs single argument vs whitespace-only; quoted/unquoted strings; escapes; syntax failures | TC-CP-001–TC-CP-008 |
| filter parser | OR / AND / implicit AND / NOT / grouping; each `Expr` alternative and predicate true/false paths | TC-FP-001–TC-FP-020 |

## Known exclusions

- `formatTimeDelta`'s second while operand (`i < div.length`) is short-circuited before it can become false because `div[i]` is already `undefined` when `i === div.length`.

- The urlState pathname test sentinel is not exercised: normal browser Location objects normalize pathnames with a leading slash, and changing global Location semantics would make the suite less portable.
- PEG-generated internal helper branches are not individually enumerated because they are private code-generation artifacts; the user-facing grammar rules and predicates are tested through the public parse API.
- No C2 percentage is stated until Jest runs against the complete repository.
