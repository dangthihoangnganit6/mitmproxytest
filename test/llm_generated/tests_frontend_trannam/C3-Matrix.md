# C3 – Atomic condition traceability matrix

**Legend:** `T` = the atomic condition is evaluated True by the listed test; `F` = evaluated False; `N/E` = not evaluated (normally because an earlier `&&`/`||` operand short-circuits, or because a value/state cannot be represented through the public API). Test IDs refer to `*.Spec.*` files in this directory. This is a source-level traceability plan, not a measured coverage report.

The PEG files are generated parsers. Their hundreds of generated cursor/position guards are intentionally not enumerated one-by-one: all externally reachable grammar alternatives are exercised through `parse()` and its returned predicates. The internal `peg$parse*` functions are private closures, not independently callable symbols.

## `utils.ts`

| Decision | Atomic condition | T | F | N/E |
|---|---|---|---|---|
| `formatSize` | `bytes === 0` | TC-U-001 | TC-U-001 | — |
| `formatSize` loop | `i < prefix.length` | TC-U-001 | TC-U-001 (large boundary) | — |
| `formatSize` loop body | `Math.pow(1024, i + 1) > bytes` | TC-U-001 | TC-U-001 | — |
| `formatSize` precision | `bytes % Math.pow(1024, i) === 0` | TC-U-001 | TC-U-001 | — |
| `formatTimeDelta` loop | `Math.abs(time) >= div[i]` | TC-U-002 | TC-U-002 | — |
| `formatTimeDelta` loop | `i < div.length` | TC-U-002 | — | TC-U-002 (the preceding comparison becomes false at `i === div.length`, so `&&` prevents evaluation) |
| `formatTimeStamp` | `includeMilliseconds` | TC-U-003 | TC-U-003 | — |
| `formatAddress` | `address[0].includes(":")` | TC-U-004 | TC-U-004 | — |
| `fetchApi` | `options.method` truthiness | TC-U-011 | TC-U-009 | — |
| `fetchApi` | `options.method !== "GET"` | TC-U-011 | TC-U-010 | N/E when `options.method` is absent (TC-U-009) |
| `fetchApi` | `if (token)` | TC-U-011 | TC-U-012 | — |
| `fetchApi` | `url.startsWith("/")` | TC-U-009 | TC-U-010 | — |
| `getDiff` | `isEqual(obj2[key], obj1[key])` | TC-U-015 | TC-U-015/016 | — |
| `getDiff` | `isPlainObject(obj2[key])` | TC-U-015 | TC-U-016 | — |
| `getDiff` | `isPlainObject(obj1[key])` (right side of `&&`) | TC-U-015 | TC-U-015 (plain/object mismatch) | N/E when `obj2[key]` is not plain (TC-U-016) |
| `copyToClipboard` | `clipboard.write` resolves/rejects (try path) | TC-U-017 | TC-U-018/019/020/021 | — |
| `copyToClipboard` | `clipboard.writeText` resolves/rejects | TC-U-018 | TC-U-019/020 | N/E when first write succeeds (TC-U-017) |
| `copyToClipboard` | `!document.execCommand("copy")` | TC-U-019 | TC-U-020 | N/E when `execCommand` throws (TC-U-020 second execution) |
| `copyToClipboard` | `textPromise` resolves/rejects | TC-U-017–020 | TC-U-021 | N/E when modern clipboard write succeeds (TC-U-017) |
| `partition` | `index === -1` | TC-U-006 | TC-U-006 | — |
| `rpartition` | `lastIndex === -1` | TC-U-007 | TC-U-007 | — |

## `flow/utils.ts`

| Decision | Atomic condition | T | F | N/E |
|---|---|---|---|---|
| `get_first_header` | cached `messageLookups` exists | TC-FU-001 | TC-FU-001 | — |
| `get_first_header` | `ret === undefined` (needs lookup) | TC-FU-001 | TC-FU-001 (cache hit) | — |
| `get_first_header` | `header` found | TC-FU-001/002 | TC-FU-001/002 | — |
| `getContentType` | `ct` is truthy | TC-FU-002 | TC-FU-002 | — |
| `match_header` | `!headers` | TC-FU-003 | TC-FU-003 | — |
| `match_header` loop | `i--` has remaining header | TC-FU-003 | TC-FU-003 | — |
| `match_header` | `regex.test(...)` | TC-FU-003 | TC-FU-003 | — |
| `getContentURL` | `flow.type === "http"` (request branch) | TC-FU-004 | TC-FU-004 | — |
| `getContentURL` | `part === flow.request` | TC-FU-004 | TC-FU-004 | N/E if the flow is non-HTTP (TC-FU-004) |
| `getContentURL` | `flow.type === "http"` (response branch) | TC-FU-004 | TC-FU-004 | — |
| `getContentURL` | `part === flow.response` | TC-FU-004 | TC-FU-004 | N/E if flow type is non-HTTP (TC-FU-004) |
| `getContentURL` | `lines` truthiness | TC-FU-004 | TC-FU-004 | — |
| `getContentURL` | `view` truthiness | TC-FU-004 | TC-FU-004 | — |
| `pretty_url` | `request.scheme in defaultPorts` | TC-FU-005 | TC-FU-005 | — |
| `pretty_url` | default port differs from request port | TC-FU-005 | TC-FU-005 | N/E when scheme is unsupported (TC-FU-005) |
| `parseUrl` | regex `parts` matched | TC-FU-006 | TC-FU-006 | — |
| `parseUrl` | `scheme` present | TC-FU-006 | TC-FU-006 | — |
| `parseUrl` | `host` present | TC-FU-006 | TC-FU-006 | — |
| `parseUrl` | `port` truthy | TC-FU-006 (explicit nonzero/defaulted port) | TC-FU-006 (scheme-less `host:0`) | — |
| `parseUrl` | `path` present | TC-FU-006 | TC-FU-006 | — |
| `parseUrl` | `optionalPort || defaultPorts[scheme]` | TC-FU-006 | TC-FU-006 | N/E only when the scheme is absent and this ternary arm is skipped |
| `isValidHttpVersion` | regex test | TC-FU-007 | TC-FU-007 | — |
| `endTime` HTTP | `flow.websocket` | TC-FU-009 | TC-FU-009 | — |
| `endTime` websocket | `timestamp_end` truthiness | TC-FU-009 | TC-FU-009 | — |
| `endTime` websocket | `messages_meta.timestamp_last` truthiness | TC-FU-009 | TC-FU-009 | N/E when `timestamp_end` is truthy (TC-FU-009 first case) |
| `endTime` HTTP | `flow.response` | TC-FU-009 | TC-FU-009 | N/E when websocket end/last timestamp returns early |
| `endTime` TCP | `server_conn` optional chain | TC-FU-010 | TC-FU-010 | — |
| `endTime` DNS | `response` optional chain | TC-FU-010 | TC-FU-010 | — |
| `getTotalSize` HTTP | `flow.response` | TC-FU-011 | TC-FU-011 | — |
| `getTotalSize` HTTP | request/response `contentLength || 0` | TC-FU-011 | TC-FU-011 | — |
| `getTotalSize` HTTP | `flow.websocket` | TC-FU-011 | TC-FU-011 | — |
| `getTotalSize` websocket | `contentLength || 0` | TC-FU-011 | TC-FU-011 | — |
| `getTotalSize` TCP/UDP | `contentLength || 0` | TC-FU-011 | TC-FU-011 | — |
| `getTotalSize` DNS | `response?.size ?? 0` | TC-FU-011 | TC-FU-011 (`response` absent) | — |
| `canReplay` | `flow.type === "http"` | TC-FU-012 | TC-FU-012 | — |
| `canReplay` | `!flow.websocket` | TC-FU-012 | TC-FU-012 | N/E for non-HTTP flows (TC-FU-012) |
| `getResourceType` | `flow.type !== "http"` | TC-FU-013 | TC-FU-013 | — |
| `getResourceType` non-HTTP | `tls_version === "QUICv1"` | TC-FU-013 | TC-FU-013 | — |
| `getResourceType` HTTP | `flow.websocket` | TC-FU-013 | TC-FU-013 | — |
| `getResourceType` HTTP | `!flow.response` | TC-FU-013 | TC-FU-014 | — |
| `getResourceType` HTTP | `status_code === 304` | TC-FU-014 | TC-FU-014 | — |
| `getResourceType` HTTP | `300 <= status_code` | TC-FU-014 | TC-FU-014 | — |
| `getResourceType` HTTP | `status_code < 400` | TC-FU-014 | TC-FU-014 | N/E when lower bound is false (TC-FU-014 for 200) |
| `getResourceType` HTTP | content type contains `image` | TC-FU-014 | TC-FU-014 | — |
| `getResourceType` HTTP | content type contains `javascript` | TC-FU-014 | TC-FU-014 | N/E when image match is true |
| `getResourceType` HTTP | content type contains `css` | TC-FU-014 | TC-FU-014 | N/E when an earlier MIME type matches |
| `getResourceType` HTTP | content type contains `html` | TC-FU-014 | TC-FU-014 | N/E when an earlier MIME type matches |
| `mainPath` DNS | response answers optional chain and `?? "..."` | TC-FU-015 | TC-FU-015 | — |
| `mainPath` DNS | answer-string `|| "?"` | TC-FU-015 | TC-FU-015 | — |
| `statusCode` | HTTP/DNS switch arms vs default | TC-FU-016 | TC-FU-016 | — |
| `statusClass` | `typeof code === "number"` | TC-FU-017 | TC-FU-017 | — |
| `statusClass` | `Number.isNaN(n)` | TC-FU-017 | TC-FU-017 | — |
| `statusClass` | each 1xx–5xx lower/upper bound | TC-FU-017 | TC-FU-017 | — |
| `getMethod` | HTTP `flow.websocket` | TC-FU-018 | TC-FU-018 | — |
| `getMethod` | websocket `tls_established` | TC-FU-018 | TC-FU-018 | N/E for non-websocket flow (TC-FU-018) |
| `getVersion` | HTTP switch arm vs default | TC-FU-019 | TC-FU-019 | — |
| `sortFunctions.tls` | `flow.type === "http"` and `flow.request.scheme` | TC-FU-020 | TC-FU-020 | N/E for non-HTTP flow after first operand false |
| `sortFunctions.time` | `start` truthiness | TC-FU-020 | TC-FU-020 | — |
| `sortFunctions.time` | `end` truthiness | TC-FU-020 | TC-FU-020 | N/E if `start` is falsy |
| `isValidColumnName` | `x in sortFunctions` | TC-FU-021 | TC-FU-021 | — |

## `modes/*.ts`

| Decision | Atomic condition | T | F | N/E |
|---|---|---|---|---|
| `includeListenAddress` | `state.listen_host` | TC-M-001 | TC-M-001 | — |
| `includeListenAddress` | `state.listen_port` (first compound arm) | TC-M-001 | TC-M-001 | N/E when host is falsy (second operand of `&&`) |
| `includeListenAddress` | `state.listen_port` (`else if`) | TC-M-001 | TC-M-001 | N/E when first arm succeeds |
| `parseSpec` | `!head` | TC-M-002/004 (specs without `@`) | TC-M-003 (spec includes `@`) | — |
| `parseSpec` | `listenAt` | TC-M-003 | TC-M-002 | — |
| `parseSpec` | `listenAt.includes(":")` | TC-M-003/006 | TC-M-003 | — |
| `parseSpec` | `port` truthiness | TC-M-003/005 | TC-M-005 | — |
| `parseSpec` | `isNaN(listen_port)` | TC-M-005 | TC-M-005 | — |
| `parseSpec` | `listen_port < 0` | TC-M-005 | TC-M-005 | N/E when `isNaN` is true |
| `parseSpec` | `listen_port > 65535` | TC-M-005 | TC-M-005 | N/E when either earlier invalidity condition is true |
| `Local.getSpec` | `selectedProcesses` truthiness | TC-M-008 | TC-M-008 | — |
| `Reverse.parseRaw` | `!destination` | TC-M-010 | TC-M-010 | — |
| `Upstream.parseRaw` | `data || ""` | TC-M-013 | TC-M-013 | — |
| `Wireguard.getSpec` | `s.file_path` | TC-M-014 | TC-M-014 | — |

## `backends/*.tsx`

| Decision | Atomic condition | T | F | N/E |
|---|---|---|---|---|
| `app.tsx` | `window.MITMWEB_STATIC` | TC-APP-001 | TC-APP-002 | — |
| `StaticBackend.receive` | resource switch: flows/options/state/events/default | TC-SB-003/004/005 | — | — |
| `WebsocketBackend.onStoreUpdate` | store filter reference equality | TC-WB-005A | TC-WB-006 | — |
| `WebsocketBackend.onStoreUpdate` | each `this.filterState[name] !== storeFilterState[name]` | TC-WB-006 | TC-WB-006 | — |
| `WebsocketBackend.fetchData` | active queue is still current (`=== queue`) | TC-WB-007 | TC-WB-007 | — |
| `WebsocketBackend.onMessage` | message type switch, each declared case | TC-WB-008/009 | — | — |
| `WebsocketBackend.onMessage` | unknown type default | TC-WB-010 | — | — |
| `WebsocketBackend.sendMessage` | socket ready state is `OPEN` | TC-WB-011 | TC-WB-012/013 | — |
| `WebsocketBackend.sendMessage` | socket ready state is `CONNECTING` | TC-WB-012 | TC-WB-013 | N/E if socket is OPEN (TC-WB-011) |
| `WebsocketBackend.queueOrDispatch` | queue `!== undefined` | TC-WB-014 | TC-WB-014 | — |
| `WebsocketBackend.receive` | resource switch: state/options/events/flows/default | TC-WB-015 | — | — |
| `WebsocketBackend.onOpen` | messageQueue loop: at least one message / empty | TC-WB-004 | TC-WB-003 | — |
| app DOM lifecycle | error and DOMContentLoaded callbacks | TC-APP-003/004 | — | — |

## `urlState.ts`

| Decision | Atomic condition | T | F | N/E |
|---|---|---|---|---|
| `updateStoreFromUrl` | first path component is `flows` | TC-URL-001/002/003 | TC-URL-004 | — |
| `updateStoreFromUrl` | path component count equals 3 | TC-URL-001/002 | TC-URL-003 | N/E when path is not flows |
| `selectFlowOnceAvailable` | flow lookup is not `undefined` | TC-URL-001/002 | TC-URL-002 | — |
| `updateStoreFromUrl` | first path component is `capture` | TC-URL-004 | TC-URL-001/003 | N/E when `flows` branch is taken |
| `updateStoreFromUrl` | query exists | TC-URL-005–008 | — | — |
| query switch | key is `s`, `h`, `e`, `c`, or default | TC-URL-005–008 | — | — |
| eventlog toggle | `!eventLog.visible` | TC-URL-006 | TC-URL-007 | — |
| commandbar toggle | `!commandBar.visible` | TC-URL-006 | TC-URL-007 | — |
| `updateUrlFromStore` | current tab is Capture | TC-URL-009 | TC-URL-010/011 | — |
| `updateUrlFromStore` | selected flow count `> 0` | TC-URL-010 | TC-URL-011 | N/E when Capture tab is selected (TC-URL-009) |
| query serialization | `query[k]` truthiness | TC-URL-009 | TC-URL-010/011 | — |
| `updateUrlFromStore` | `queryStr` truthiness | TC-URL-009 | TC-URL-010/011 | — |
| `updateUrlFromStore` | `pathname === "blank"` | — | TC-URL-009–011 | N/E: standard browser `Location.pathname` has a leading slash; the test-only sentinel cannot be represented by the provided jsdom Location without replacing browser globals |
| `updateUrlFromStore` | current hash differs from generated URL | TC-URL-009–011 | TC-URL-012 | — |

## PEG parsers

| Parser decision / grammar alternative | Test IDs | C2/C3 evidence and limitation |
|---|---|---|
| command: empty/whitespace, single/multiple args, string literal quoted/unquoted | TC-CP-001–004 | Both parse and fallback alternatives exercised |
| command: escaped characters, escape-sequence alternatives, whitespace/control chars | TC-CP-005/006 | Quote, slash, `n`, `r`, `t`, unsupported escape and control-character failure paths |
| command: unknown start rule, trailing input, syntax error builder | TC-CP-006/007 | Public parser error paths exercised |
| filter: OR, explicit AND, implicit AND, NOT and binding/grouping | TC-FP-002–005 | Returned combinator predicates evaluated with true and false operands |
| filter: each declared `Expr` alternative and fallback URL expression | TC-FP-001, TC-FP-006–020 | All filter forms in `filt.peg` are constructed and evaluated; conditional filter functions get positive and negative inputs where their source conditions permit |
| generated PEG cursor/position/cache/expected-token predicates | — | Private implementation details are not independently addressable; no claim of full generated-code C3 |

## C3 exceptions / infeasible or unavailable coverage

1. `formatTimeDelta` has `Math.abs(time) >= div[i] && i < div.length`. When `i === div.length`, `div[i]` is `undefined`, so the left operand becomes false and short-circuits the right operand. The right operand's False outcome is therefore not evaluated by this implementation; matrix records `N/E`.
2. `urlState` checks `window.location.pathname === "blank"`, a test-harness sentinel noted in source. Standard browser/jsdom Location objects normalize paths with a leading slash. The matrix records `N/E` rather than mutating global browser objects unsafely.
3. The archive omits React component source (including `components/ProxyApp`) and the full `ducks` tree. There are no component symbols to render with React Testing Library from the supplied files. The entry-point wiring is exercised with virtual module mocks.
4. There is no Jest config/package manifest/transformer. The suite is written for Jest and uses `jest.fn`/`jest.mock`; it was not executable in this supplied runtime because Jest, React, RTL and transformers are absent.
5. No line/branch coverage percentages are claimed. Those require running the suite with the repository's actual toolchain and instrumented source.
