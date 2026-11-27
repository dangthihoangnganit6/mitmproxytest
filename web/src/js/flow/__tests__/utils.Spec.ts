import {
    MessageUtils,
    RequestUtils,
    ResponseUtils,
    canReplay,
    canResumeOrKill,
    canRevert,
    endTime,
    getMethod,
    getResourceType,
    getTotalSize,
    isValidColumnName,
    isValidHttpVersion,
    mainPath,
    parseUrl,
    sortFunctions,
    startTime,
    statusClass,
    statusCode,
    getVersion,
} from "../../flow/utils";

const httpFlow = (overrides: any = {}): any => ({
    id: "flow-1", type: "http", modified: false, intercepted: false, comment: "note", marked: "!", is_replay: false,
    request: { scheme: "https", pretty_host: "example.test", host: "example.test", port: 443, path: "/p", method: "GET", http_version: "HTTP/2", timestamp_start: 10, contentLength: 3, headers: [["Content-Type", "text/html; charset=utf-8"], ["X-Test", "yes"]] },
    response: { status_code: 200, timestamp_end: 20, contentLength: 4, headers: [["Content-Type", "text/html"]] },
    client_conn: { peername: ["127.0.0.1", 1234], tls_version: "TLSv1.3", tls_established: true },
    server_conn: { address: ["192.0.2.1", 443], timestamp_end: 30 },
    ...overrides,
});

const dnsFlow = (overrides: any = {}): any => ({
    id: "dns-1", type: "dns", modified: false, intercepted: false,
    request: { timestamp: 11, op_code: "QUERY", questions: [{ name: "example.test", type: "A" }] },
    response: { timestamp: 12, response_code: 0, size: 20, answers: [{ data: "192.0.2.1" }] },
    client_conn: { peername: ["127.0.0.1", 53], tls_version: "" },
    ...overrides,
});

describe("MessageUtils and subclasses", () => {
    test("TC-FU-001 get_first_header covers cache miss, hit, found and missing header", () => {
        const msg: any = { headers: [["X-A", "one"], ["Content-Type", "text/plain; x=y"]] };
        const regex = /^Content-Type$/i;
        expect(MessageUtils.get_first_header(msg, regex)).toBe("text/plain; x=y");
        expect(MessageUtils.get_first_header(msg, regex)).toBe("text/plain; x=y");
        const missing = /^Missing$/;
        expect(MessageUtils.get_first_header(msg, missing)).toBeUndefined();
        expect(MessageUtils.get_first_header(msg, missing)).toBeUndefined();
    });

    test("TC-FU-002 getContentType handles present and absent content-type", () => {
        expect(MessageUtils.getContentType({ headers: [["content-type", " text/html ; charset=utf-8"]] } as any)).toBe("text/html");
        expect(MessageUtils.getContentType({ headers: [] } as any)).toBeUndefined();
        expect(ResponseUtils.getContentType({ headers: [["Content-Type", "application/json"]] } as any)).toBe("application/json");
    });

    test("TC-FU-003 match_header covers missing headers, matching and non-matching entries", () => {
        expect(MessageUtils.match_header({ headers: undefined } as any, /x/i)).toBe(false);
        expect(MessageUtils.match_header({ headers: [["X-Token", "abc"]] } as any, /token/i)).toEqual(["X-Token", "abc"]);
        expect(MessageUtils.match_header({ headers: [["X-Token", "abc"]] } as any, /absent/i)).toBe(false);
    });

    test("TC-FU-004 getContentURL maps request/response identity and covers view/line options", () => {
        const f = httpFlow();
        expect(MessageUtils.getContentURL(f, f.request)).toBe("./flows/flow-1/request/content.data");
        expect(MessageUtils.getContentURL(f, f.response, "raw view", 5)).toBe("./flows/flow-1/response/content/raw%20view.json?lines=5");
        expect(MessageUtils.getContentURL(f, "messages", "json")).toBe("./flows/flow-1/messages/content/json.json");
        expect(MessageUtils.getContentURL({ id: "tcp", type: "tcp" } as any, "request", undefined, 0)).toBe("./flows/tcp/request/content.data");
    });

    test("TC-FU-005 RequestUtils.pretty_url omits default ports and includes non-default ports", () => {
        expect(RequestUtils.pretty_url({ scheme: "https", pretty_host: "a.test", port: 443, path: "/" } as any)).toBe("https://a.test/");
        expect(RequestUtils.pretty_url({ scheme: "https", pretty_host: "a.test", port: 444, path: "/" } as any)).toBe("https://a.test:444/");
        expect(RequestUtils.pretty_url({ scheme: "custom", pretty_host: "a.test", port: 90, path: "/" } as any)).toBe("custom://a.test/");
    });
});

describe("URL and protocol validation", () => {
    test("TC-FU-006 parseUrl covers invalid input and optional scheme/host/port/path groups", () => {
        expect(parseUrl("http://host.test:8080/path")).toEqual({ scheme: "http", host: "host.test", port: 8080, path: "/path" });
        expect(parseUrl("https://host.test")).toEqual({ scheme: "https", host: "host.test", port: 443 });
        expect(parseUrl("host.test:123/path")).toEqual({ host: "host.test", port: 123, path: "/path" });
        expect(parseUrl("/only-path")).toEqual({ path: "/only-path" });
        expect(parseUrl("http://host.test:0")).toEqual({ scheme: "http", host: "host.test", port: 80 });
        expect(parseUrl("host.test:0")).toEqual({ host: "host.test" });
        expect(parseUrl("bad host:port with spaces")).toBeUndefined();
    });

    test("TC-FU-007 isValidHttpVersion covers valid and invalid strings", () => {
        expect(isValidHttpVersion("HTTP/1.1")).toBe(true);
        expect(isValidHttpVersion("http/2.0.1")).toBe(true);
        expect(isValidHttpVersion("HTTPS/1.1")).toBe(false);
        expect(isValidHttpVersion("HTTP/x")).toBe(false);
    });
});

describe("flow time and size functions", () => {
    test("TC-FU-008 startTime covers HTTP, TCP, UDP and DNS", () => {
        expect(startTime(httpFlow())).toBe(10);
        expect(startTime({ type: "tcp", client_conn: { timestamp_start: 2 } } as any)).toBe(2);
        expect(startTime({ type: "udp", client_conn: { timestamp_start: 3 } } as any)).toBe(3);
        expect(startTime(dnsFlow())).toBe(11);
    });

    test("TC-FU-009 endTime covers websocket timestamp precedence and response fallback", () => {
        expect(endTime(httpFlow({ websocket: { timestamp_end: 30, messages_meta: { timestamp_last: 25 } } }))).toBe(30);
        expect(endTime(httpFlow({ websocket: { timestamp_end: 0, messages_meta: { timestamp_last: 25 } } }))).toBe(25);
        expect(endTime(httpFlow({ websocket: { timestamp_end: 0, messages_meta: { timestamp_last: 0 } } }))).toBe(20);
        expect(endTime(httpFlow({ websocket: undefined, response: undefined }))).toBeUndefined();
    });

    test("TC-FU-010 endTime covers TCP optional server connection, UDP and DNS optional response", () => {
        expect(endTime({ type: "tcp", server_conn: { timestamp_end: 7 } } as any)).toBe(7);
        expect(endTime({ type: "tcp", server_conn: undefined } as any)).toBeUndefined();
        expect(endTime({ type: "udp", messages_meta: { timestamp_last: 8 } } as any)).toBe(8);
        expect(endTime(dnsFlow({ response: undefined }))).toBeUndefined();
        expect(endTime(dnsFlow())).toBe(12);
    });

    test("TC-FU-011 getTotalSize covers HTTP optional response/websocket and TCP/UDP/DNS", () => {
        expect(getTotalSize(httpFlow({ websocket: { messages_meta: { contentLength: 5 } } }))).toBe(12);
        expect(getTotalSize(httpFlow({ response: undefined, websocket: undefined }))).toBe(3);
        expect(getTotalSize(httpFlow({ request: { contentLength: 0 }, response: { contentLength: 0 } }))).toBe(0);
        expect(getTotalSize(httpFlow({ request: { contentLength: 0 }, response: undefined, websocket: { messages_meta: { contentLength: 0 } } }))).toBe(0);
        expect(getTotalSize({ type: "tcp", messages_meta: { contentLength: 6 } } as any)).toBe(6);
        expect(getTotalSize({ type: "udp", messages_meta: { contentLength: 0 } } as any)).toBe(0);
        expect(getTotalSize(dnsFlow())).toBe(20);
        expect(getTotalSize(dnsFlow({ response: undefined }))).toBe(0);
    });

    test("TC-FU-012 replay, revert and resume predicates cover both boolean outcomes", () => {
        expect(canReplay(httpFlow())).toBe(true);
        expect(canReplay(httpFlow({ websocket: {} }))).toBe(false);
        expect(canReplay({ type: "tcp" } as any)).toBe(false);
        expect(canRevert(httpFlow({ modified: true }))).toBe(true);
        expect(canRevert(httpFlow())).toBe(false);
        expect(canResumeOrKill(httpFlow({ intercepted: true }))).toBe(true);
        expect(canResumeOrKill(httpFlow())).toBe(false);
    });
});

describe("flow classification and display helpers", () => {
    test("TC-FU-013 getResourceType covers non-HTTP QUIC/TCP, websocket, and no response", () => {
        expect(getResourceType({ type: "tcp", client_conn: { tls_version: "QUICv1" } } as any)).toBe("quic");
        expect(getResourceType({ type: "udp", client_conn: { tls_version: "TLS" } } as any)).toBe("udp");
        expect(getResourceType(httpFlow({ websocket: {} }))).toBe("websocket");
        expect(getResourceType(httpFlow({ response: undefined }))).toBe("plain");
    });

    test("TC-FU-014 getResourceType covers status and MIME classification branches", () => {
        const byStatus = (status_code: number, type = "text/plain") => httpFlow({ response: { status_code, headers: [["Content-Type", type]] } });
        expect(getResourceType(byStatus(304))).toBe("not-modified");
        expect(getResourceType(byStatus(302))).toBe("redirect");
        expect(getResourceType(byStatus(200))).toBe("plain");
        expect(getResourceType(byStatus(400))).toBe("plain");
        expect(getResourceType(byStatus(200, ""))).toBe("plain");
        expect(getResourceType(byStatus(200, "image/png"))).toBe("image");
        expect(getResourceType(byStatus(200, "application/javascript"))).toBe("js");
        expect(getResourceType(byStatus(200, "text/css"))).toBe("css");
        expect(getResourceType(byStatus(200, "text/html"))).toBe("html");
        expect(getResourceType(byStatus(200, "application/octet-stream"))).toBe("plain");
    });

    test("TC-FU-015 mainPath covers HTTP, TCP/UDP and DNS response/no-response paths", () => {
        expect(mainPath(httpFlow())).toBe("https://example.test/p");
        expect(mainPath({ type: "tcp", client_conn: { peername: ["a", 1] }, server_conn: { address: ["b", 2] } } as any)).toContain("a:1");
        expect(mainPath({ type: "udp", client_conn: { peername: ["a", 1] }, server_conn: undefined } as any)).toContain("a:1");
        expect(mainPath(dnsFlow())).toContain("192.0.2.1");
        expect(mainPath(dnsFlow({ response: undefined }))).toContain("...");
        expect(mainPath(dnsFlow({ response: { answers: [] } }))).toContain("?");
    });

    test("TC-FU-016 statusCode covers HTTP, DNS and unsupported flow types", () => {
        expect(statusCode(httpFlow())).toBe(200);
        expect(statusCode(dnsFlow())).toBe(0);
        expect(statusCode({ type: "tcp" } as any)).toBeUndefined();
    });

    test("TC-FU-017 statusClass covers NaN and all numeric ranges plus outside ranges", () => {
        expect(statusClass("x")).toBe("status-other");
        expect(statusClass(100)).toBe("status-1xx");
        expect(statusClass(200)).toBe("status-2xx");
        expect(statusClass(300)).toBe("status-3xx");
        expect(statusClass(400)).toBe("status-4xx");
        expect(statusClass(500)).toBe("status-5xx");
        expect(statusClass(99)).toBe("status-other");
        expect(statusClass(600)).toBe("status-other");
    });

    test("TC-FU-018 getMethod covers HTTP plain/websocket TLS, DNS and TCP/UDP", () => {
        expect(getMethod(httpFlow())).toBe("GET");
        expect(getMethod(httpFlow({ websocket: {} }))).toBe("WSS");
        expect(getMethod(httpFlow({ websocket: {}, client_conn: { tls_established: false } }))).toBe("WS");
        expect(getMethod(dnsFlow())).toBe("QUERY");
        expect(getMethod({ type: "tcp" } as any)).toBe("TCP");
        expect(getMethod({ type: "udp" } as any)).toBe("UDP");
    });

    test("TC-FU-019 getVersion covers HTTP and non-HTTP flow", () => {
        expect(getVersion(httpFlow())).toBe("HTTP/2");
        expect(getVersion({ type: "tcp" } as any)).toBe("");
    });

    test("TC-FU-020 sortFunctions delegates to the exported helpers and time conditions", () => {
        const f = httpFlow();
        expect(sortFunctions.tls(f)).toBe("https");
        expect(sortFunctions.tls({ type: "tcp" } as any)).toBe(false);
        expect(sortFunctions.index(f)).toBe(0);
        expect(sortFunctions.quickactions(f)).toBe(0);
        expect(sortFunctions.time(f)).toBe(10);
        expect(sortFunctions.time(httpFlow({ request: { timestamp_start: 0 }, response: { timestamp_end: 10 } }))).toBe(0);
        expect(sortFunctions.time(httpFlow({ request: { timestamp_start: 10 }, response: undefined }))).toBeUndefined();
        expect(sortFunctions.icon(f)).toBe("html");
        expect(sortFunctions.path(f)).toBe("https://example.test/p");
        expect(sortFunctions.method(f)).toBe("GET");
        expect(sortFunctions.version(f)).toBe("HTTP/2");
        expect(sortFunctions.status(f)).toBe(200);
        expect(sortFunctions.size(f)).toBe(7);
        expect(sortFunctions.timestamp(f)).toBe(10);
        expect(sortFunctions.comment(f)).toBe("note");
    });

    test("TC-FU-021 isValidColumnName covers known and unknown keys", () => {
        expect(isValidColumnName("tls")).toBe(true);
        expect(isValidColumnName("not-a-column")).toBe(false);
    });
});
