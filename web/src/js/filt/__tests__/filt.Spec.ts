import FilterParser from "../../filt/filt";

const http = (overrides: any = {}): any => ({
    id: "h1", type: "http", comment: "release candidate", marked: "!urgent", is_replay: false,
    request: {
        scheme: "https", pretty_host: "api.example.test", host: "api.example.test", port: 443, path: "/v1/items",
        method: "GET", headers: [["Content-Type", "application/json"], ["X-Request", "present"]],
    },
    response: { status_code: 200, headers: [["Content-Type", "image/png"], ["X-Response", "present"]] },
    client_conn: { peername: ["127.0.0.1", 1234] },
    server_conn: { address: ["192.0.2.10", 443] },
    ...overrides,
});
const dns = (overrides: any = {}): any => ({
    type: "dns", request: { questions: [{ name: "www.example.test", type: "A" }] },
    client_conn: { peername: ["127.0.0.1", 53] }, server_conn: { address: ["192.0.2.53", 53] }, ...overrides,
});
const matches = (expression: string, flow: any) => (FilterParser.parse(expression) as (f: any) => any)(flow);

describe("filter PEG parser – grammar and boolean combinators", () => {
    test("TC-FP-001 parses standalone expressions and all-filter predicate", () => {
        expect(matches("~all", http())).toBe(true);
        expect(matches("~all", dns())).toBe(true);
    });

    test("TC-FP-002 parses OR and covers left-true short circuit and right evaluation", () => {
        expect(matches("~http | ~dns", http())).toBe(true);
        expect(matches("~http | ~dns", dns())).toBe(true);
        expect(matches("~http | ~dns", { type: "tcp" })).toBe(false);
    });

    test("TC-FP-003 parses explicit and implicit AND with true/false first operands", () => {
        expect(matches("~http & ~s", http())).toBe(true);
        expect(matches("~dns & ~http", dns())).toBe(false);
        expect(matches("~http ~s", http())).toBe(true);
        expect(matches("~http ~s", { type: "http", request: {}, response: undefined })).toBe(false);
    });

    test("TC-FP-004 parses NOT and grouped expressions", () => {
        expect(matches("!~dns", http())).toBe(true);
        expect(matches("!~dns", dns())).toBe(false);
        expect(matches("(~http | ~dns) & !~tcp", http())).toBe(true);
        expect(matches("(~http | ~dns) & !~tcp", { type: "tcp" })).toBe(false);
    });

    test("TC-FP-005 supports its start rule and rejects empty, unclosed and invalid grammar expressions", () => {
        expect((FilterParser.parse("~all", { startRule: "start" }) as any)(http())).toBe(true);
        expect(() => FilterParser.parse("", { startRule: "start" })).toThrow();
        expect(() => FilterParser.parse("(~http")).toThrow();
        expect(() => FilterParser.parse("~http && ~dns")).toThrow();
        expect(() => FilterParser.parse("~c nope")).toThrow();
        expect(() => FilterParser.parse("~http\r\n&& ~dns")).toThrow();
        expect(() => FilterParser.parse("~all", { startRule: "Missing" } as any)).toThrow(/Can't start parsing/);
    });

    test("TC-FP-006 parses and evaluates quoted and unquoted literal expressions", () => {
        expect(matches('"api.example.test"', http())).toBeTruthy();
        expect(matches("'api.example.test'", http())).toBeTruthy();
        expect(matches("~comment candidate", http())).toBeTruthy();
    });
});

describe("filter predicates – full expression catalog", () => {
    test("TC-FP-007 asset filter covers response present and absent plus matching/non-matching MIME", () => {
        expect(matches("~a", http())).toBe(true);
        expect(matches("~a", http({ response: { headers: [["Content-Type", "text/plain"]] } }))).toBe(false);
        expect(matches("~a", http({ response: undefined }))).toBe(false);
    });

    test.each(["~b phrase", "~bq phrase", "~bs phrase"]) (
        "TC-FP-008 body filter form %s creates an evaluable predicate",
        (expression) => expect(matches(expression, http())).toBe(true),
    );

    test("TC-FP-009 response-code filter covers response guard and equality", () => {
        expect(matches("~c 200", http())).toBeTruthy();
        expect(matches("~c 404", http())).toBeFalsy();
        expect(matches('~c "200"', http())).toBeTruthy();
        expect(matches("~c 200", http({ response: undefined }))).toBeFalsy();
    });

    test("TC-FP-010 comment filter covers regex match and mismatch", () => {
        expect(matches("~comment release", http())).toBe(true);
        expect(matches("~comment absent", http())).toBe(false);
        expect(matches('~comment "line\\nend"', http({ comment: "line\nend" }))).toBe(true);
    });

    test("TC-FP-011 domain filter covers missing request, host match, pretty-host fallback and mismatch", () => {
        expect(matches("~d api", http())).toBeTruthy();
        expect(matches("~d pretty", http({ request: { host: "other.test", pretty_host: "pretty.test" } }))).toBeTruthy();
        expect(matches("~d absent", http())).toBeFalsy();
        expect(matches("~d api", http({ request: undefined }))).toBeFalsy();
    });

    test("TC-FP-012 DNS/HTTP/TCP/UDP type filters cover true and false outcomes", () => {
        expect(matches("~dns", dns())).toBe(true);
        expect(matches("~dns", http())).toBe(false);
        expect(matches("~http", http())).toBe(true);
        expect(matches("~http", dns())).toBe(false);
        expect(matches("~tcp", { type: "tcp" })).toBe(true);
        expect(matches("~tcp", http())).toBe(false);
        expect(matches("~udp", { type: "udp" })).toBe(true);
        expect(matches("~udp", dns())).toBe(false);
    });

    test("TC-FP-013 destination filter covers address present, match, mismatch and absent", () => {
        expect(matches("~dst 192.0.2.10:443", http())).toBe(true);
        expect(matches("~dst 192.0.2.11", http())).toBe(false);
        expect(matches("~dst 192", http({ server_conn: { address: undefined } }))).toBe(false);
    });

    test("TC-FP-014 error, marked, marker, replay and response-state flags cover both outcomes", () => {
        expect(matches("~e", http({ error: { msg: "x" } }))).toBe(true);
        expect(matches("~e", http())).toBe(false);
        expect(matches("~marked", http({ marked: true }))).toBe(true);
        expect(matches("~marked", http({ marked: false }))).toBe(false);
        expect(matches("~marker urgent", http())).toBe(true);
        expect(matches("~marker absent", http())).toBe(false);
        expect(matches("~replayq", http({ is_replay: "request" }))).toBe(true);
        expect(matches("~replayq", http())).toBe(false);
        expect(matches("~replays", http({ is_replay: "response" }))).toBe(true);
        expect(matches("~replays", http())).toBe(false);
        expect(matches("~replay", http({ is_replay: "request" }))).toBe(true);
        expect(matches("~replay", http({ is_replay: false }))).toBe(false);
        expect(matches("~q", http({ response: undefined }))).toBeTruthy();
        expect(matches("~q", http())).toBeFalsy();
        expect(matches("~s", http())).toBe(true);
        expect(matches("~s", http({ response: undefined }))).toBe(false);
    });

    test("TC-FP-015 header filters cover request/response OR paths and no-match cases", () => {
        expect(matches("~h X-Request", http())).toBeTruthy();
        expect(matches("~h X-Response", http({ request: { headers: [] } }))).toBeTruthy();
        expect(matches("~h missing", http({ request: { headers: [] }, response: { headers: [] } }))).toBeFalsy();
        expect(matches("~hq X-Request", http())).toBeTruthy();
        expect(matches("~hq absent", http())).toBeFalsy();
        expect(matches("~hq X", http({ request: undefined }))).toBeFalsy();
        expect(matches("~hs X-Response", http())).toBeTruthy();
        expect(matches("~hs absent", http())).toBeFalsy();
        expect(matches("~hs X", http({ response: undefined }))).toBeFalsy();
    });

    test("TC-FP-016 method filter covers request guard and regex outcomes", () => {
        expect(matches("~m GET", http())).toBeTruthy();
        expect(matches("~m POST", http())).toBeFalsy();
        expect(matches("~m GET", http({ request: undefined }))).toBeFalsy();
    });

    test("TC-FP-017 source filter covers peer address present, match and false", () => {
        expect(matches("~src 127.0.0.1:1234", http())).toBe(true);
        expect(matches("~src 10.0.0.1", http())).toBe(false);
        expect(matches("~src 127", http({ client_conn: { peername: undefined } }))).toBe(false);
    });

    test("TC-FP-018 content-type predicates cover request/response paths and OR evaluation", () => {
        expect(matches("~tq application/json", http())).toBeTruthy();
        expect(matches("~tq image", http())).toBeFalsy();
        expect(matches("~tq json", http({ request: undefined }))).toBeFalsy();
        expect(matches("~ts image", http())).toBeTruthy();
        expect(matches("~ts json", http())).toBeFalsy();
        expect(matches("~ts image", http({ response: undefined }))).toBeFalsy();
        expect(matches("~t image", http())).toBeTruthy();
        expect(matches("~t image", http({ request: undefined }))).toBeTruthy();
        expect(matches("~t image", http({ request: undefined, response: undefined }))).toBeFalsy();
    });

    test("TC-FP-019 URL filter covers DNS question present/absent and HTTP request paths", () => {
        expect(matches("~u www.example", dns())).toBe(true);
        expect(matches("~u absent", dns())).toBe(false);
        expect(matches("~u www", dns({ request: { questions: [] } }))).toBeFalsy();
        expect(matches("~u api.example", http())).toBeTruthy();
        expect(matches("~u absent", http())).toBeFalsy();
        expect(matches("~u api", http({ request: undefined }))).toBeFalsy();
    });

    test("TC-FP-020 websocket predicate covers present and absent websocket state", () => {
        expect(matches("~websocket", http({ websocket: {} }))).toBe(true);
        expect(matches("~websocket", http())).toBe(false);
    });
});
