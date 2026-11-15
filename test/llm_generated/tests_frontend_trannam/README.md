# Frontend white-box CFT test suite

## Scope discovered in `Frontend.zip`

The archive contains 22 files under `src/js`: 20 JavaScript/TypeScript source files and two PEG grammar files. It does **not** contain `package.json`, Jest/Babel/TypeScript configuration, lockfiles, installed dependencies, the `ducks` implementation, `components/ProxyApp`, or any other React component source. Consequently, these tests preserve the existing source tree and mock unavailable dependencies at module boundaries, but cannot be executed or type-checked against the repository configuration from this archive alone.

The supplied tests target runtime symbols in the included source. `flow.ts` and the interfaces/type aliases in the mode/backend files are compile-time-only declarations and are not independently executable. The generated PEG parser's internal `peg$parse*` functions are closure-private; tests exercise the public `parse()` API and grammar alternatives instead of exporting or reaching into those functions.

There are no React component implementations in the archive. `app.Spec.tsx` tests the entry-point bootstrap and DOMContentLoaded wiring only. A React Testing Library component suite cannot be authored without the missing component source; the current archive contains no component render tree to test.

## Test files

| Spec file | Source under test | Main coverage |
|---|---|---|
| `utils.Spec.ts` | `utils.ts` | formatters, URL-safe fetch wrappers, XSRF cookie path, diff recursion, clipboard fallbacks, string helpers |
| `flow/utils.Spec.ts` | `flow/utils.ts` | message/header helpers, URL parsing, time/size, resource classification, display helpers, sort functions |
| `flow/export.Spec.ts` | `flow/export.ts` | export command success/error/empty response and clipboard rejection |
| `modes.Spec.ts` | `modes/*.ts`, `backends/consts.ts` | listen address and spec parsing, validation, every mode serializer/parser/default factory, enums |
| `backends/static.Spec.ts` | `backends/static.tsx` | constructor/open, fetch chain, receive switch branches and unsupported values |
| `backends/websocket.Spec.ts` | `backends/websocket.tsx` | connection setup, open/fetch, filter sync, stale fetch, message routing, queue/send/receive, close/error |
| `urlState.Spec.ts` | `urlState.ts` | route parsing, query switches, conditional toggles, URL generation and subscription |
| `filt/command.Spec.ts` | `filt/command.js` | argument grammar, whitespace, quoting, escaping, parse failures/start-rule validation |
| `filt/filt.Spec.ts` | `filt/filt.js` | filter expression grammar, boolean operators, grouping, all declared filter forms and predicate paths |
| `app.Spec.tsx` | `app.tsx` | static/websocket selection, global error handler, DOMContentLoaded/root render wiring |

## Jest compatibility notes

All test filenames end in the requested `Spec.ts` / `Spec.tsx` form. Jest's default test discovery pattern is commonly lowercase `spec`; the repository must already configure a case-insensitive `Spec` pattern, or its existing `testRegex` must be extended to include `Spec`. The ZIP does not provide enough information to safely choose a transformer, environment, module aliases, or Jest version, so no speculative `jest.config` or package changes are included.

Browser-facing suites declare the `jsdom` environment locally. `fetch`, WebSocket, Redux action creators, and missing app dependencies are mocked. No test opens a real socket, calls a network endpoint, or contacts an external service. The tested source implementation itself is not mocked.

Suggested test discovery expression if the full repository does not already recognize the suffix:

```js
 testRegex: ".*Spec\\.[jt]sx?$"
```

The actual transform should remain whatever the full repository currently uses (for example, its existing Babel/Jest or ts-jest setup).

## Execution status

Not executed: Jest, React, React Testing Library, ts-jest, and babel-jest are not installed in the supplied runtime, and the archive contains no package/test configuration. Node.js and the global TypeScript compiler are present, so the files can be syntax-transpiled; this is not equivalent to a Jest run or coverage measurement. No measured C2/C3 percentages are claimed.
