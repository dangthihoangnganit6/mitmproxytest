/** CFT tests for ../utils.ts. No real network or clipboard service is used. */
/** @jest-environment jsdom */
import {
    assertNever,
    copyToClipboard,
    copyViewContentDataToClipboard,
    fetchApi,
    formatAddress,
    formatSize,
    formatTimeDelta,
    formatTimeStamp,
    getDiff,
    partition,
    reverseString,
    rpartition,
    runCommand,
} from "../utils";

const mockFetch = jest.fn();

describe("utils.ts – formatters and string helpers", () => {
    test("TC-U-001 formatSize covers zero, bytes and scaled units", () => {
        expect(formatSize(0)).toBe("0");
        expect(formatSize(1)).toBe("1b");
        expect(formatSize(1024)).toBe("1kb");
        expect(formatSize(1536)).toBe("1.5kb");
        expect(formatSize("1048576")).toBe("1mb");
        // Drives the prefix-loop termination boundary (the implementation has no tb+ suffix).
        expect(formatSize(1024 ** 6)).toContain("undefined");
    });

    test("TC-U-002 formatTimeDelta covers each unit and negative values", () => {
        expect(formatTimeDelta(42)).toBe("42ms");
        expect(formatTimeDelta(1000)).toBe("1s");
        expect(formatTimeDelta(60000)).toBe("1min");
        expect(formatTimeDelta(3600000)).toBe("1h");
        expect(formatTimeDelta(-1500)).toBe("-1s");
    });

    test("TC-U-003 formatTimeStamp includes or omits milliseconds", () => {
        expect(formatTimeStamp(1.234)).toMatch(/\.234$/);
        expect(formatTimeStamp(1.234, { includeMilliseconds: false })).not.toContain(".");
    });

    test("TC-U-004 formatAddress handles IPv4-like and IPv6-like hosts", () => {
        expect(formatAddress(["127.0.0.1", 80])).toBe("127.0.0.1:80");
        expect(formatAddress(["::1", 443])).toBe("[::1]:443");
    });

    test("TC-U-005 reverseString handles empty and non-empty strings", () => {
        expect(reverseString("")).toHaveLength(1);
        expect(reverseString("abc")).not.toBe("abc");
    });

    test("TC-U-006 partition covers separator present and absent", () => {
        expect(partition("a:b:c", ":")).toEqual(["a", "b:c"]);
        expect(partition("abc", ":")).toEqual(["abc", ""]);
    });

    test("TC-U-007 rpartition covers separator present and absent", () => {
        expect(rpartition("a:b:c", ":")).toEqual(["a:b", "c"]);
        expect(rpartition("abc", ":")).toEqual(["", "abc"]);
    });

    test("TC-U-008 assertNever throws for an unexpected runtime value", () => {
        expect(() => assertNever("unexpected" as never)).toThrow(/Unreachable/);
    });
});

describe("utils.ts – fetch wrappers", () => {
    beforeEach(() => {
        mockFetch.mockReset();
        (globalThis as any).fetch = mockFetch;
        document.cookie = "_mitmproxy_xsrf=csrf-token";
    });

    test("TC-U-009 fetchApi prefixes root paths and defaults credentials", async () => {
        mockFetch.mockResolvedValue({ ok: true });
        await fetchApi("/flows");
        expect(mockFetch).toHaveBeenCalledWith("./flows", expect.objectContaining({ credentials: "same-origin" }));
    });

    test("TC-U-010 fetchApi preserves relative paths and GET does not add XSRF header", async () => {
        mockFetch.mockResolvedValue({ ok: true });
        await fetchApi("./flows", { method: "GET" });
        const options = mockFetch.mock.calls[0][1];
        expect(mockFetch.mock.calls[0][0]).toBe("./flows");
        expect(new Headers(options.headers).has("X-XSRFToken")).toBe(false);
    });

    test("TC-U-011 fetchApi adds the XSRF header for a non-GET method when cookie exists", async () => {
        mockFetch.mockResolvedValue({ ok: true });
        await fetchApi("/flows", { method: "POST", headers: { "X-Test": "yes" } });
        const headers = new Headers(mockFetch.mock.calls[0][1].headers);
        expect(headers.get("X-XSRFToken")).toBe("csrf-token");
        expect(headers.get("X-Test")).toBe("yes");
    });

    test("TC-U-012 fetchApi handles non-GET with no XSRF cookie", async () => {
        jest.resetModules();
        document.cookie = "_mitmproxy_xsrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
        const fresh = require("../utils") as typeof import("../utils");
        mockFetch.mockResolvedValue({ ok: true });
        await fresh.fetchApi("/resource", { method: "DELETE" });
        expect(new Headers(mockFetch.mock.calls[0][1].headers).has("X-XSRFToken")).toBe(false);
    });

    test("TC-U-013 put/post wrappers serialize JSON and pass custom request options", async () => {
        mockFetch.mockResolvedValue({ ok: true });
        await fetchApi.put("/item", { n: 1 });
        await fetchApi.post("/item", [1, 2], { credentials: "include" });
        expect(mockFetch.mock.calls[0][1]).toEqual(expect.objectContaining({ method: "PUT", body: '{"n":1}' }));
        expect(mockFetch.mock.calls[1][1]).toEqual(expect.objectContaining({ method: "POST", body: "[1,2]", credentials: "include" }));
    });

    test("TC-U-014 runCommand posts command arguments and returns parsed JSON", async () => {
        mockFetch.mockResolvedValue({ json: jest.fn().mockResolvedValue({ value: "ok" }) });
        await expect(runCommand("export", "raw", "@flow-id")).resolves.toEqual({ value: "ok" });
        expect(mockFetch).toHaveBeenCalledWith("./commands/export", expect.objectContaining({ method: "POST", body: '{"arguments":["raw","@flow-id"]}' }));
    });
});

describe("utils.ts – object diff", () => {
    test("TC-U-015 getDiff marks equal fields, retains changed values and recurses into plain objects", () => {
        expect(getDiff({ nested: [1] }, { nested: { a: 1 } })).toEqual({ nested: { a: 1 } });
        expect(getDiff(
            { same: 1, changed: 1, nested: { a: 1, b: 2 }, array: [1] },
            { same: 1, changed: 2, nested: { a: 1, b: 3 }, array: [2] },
        )).toEqual({ same: undefined, changed: 2, nested: { a: undefined, b: 3 }, array: [2] });
    });

    test("TC-U-016 getDiff does not recurse into arrays, dates or null values", () => {
        const result = getDiff(
            { list: [1], date: new Date(0), nullable: { x: 1 } },
            { list: [2], date: new Date(1), nullable: null },
        );
        expect(result.list).toEqual([2]);
        expect(result.date).toEqual(new Date(1));
        expect(result.nullable).toBeNull();
    });
});

describe("utils.ts – clipboard fallback control flow", () => {
    const setupClipboard = (write: jest.Mock, writeText: jest.Mock) => {
        Object.defineProperty(navigator, "clipboard", { configurable: true, value: { write, writeText } });
        (globalThis as any).ClipboardItem = class ClipboardItem { constructor(public items: unknown) {} };
    };

    beforeEach(() => {
        jest.spyOn(console, "warn").mockImplementation(() => undefined);
        Object.defineProperty(document, "execCommand", { configurable: true, value: jest.fn().mockReturnValue(true) });
        document.body.innerHTML = "";
    });
    afterEach(() => jest.restoreAllMocks());

    test("TC-U-017 copyToClipboard returns after modern clipboard write succeeds", async () => {
        const write = jest.fn().mockResolvedValue(undefined);
        const writeText = jest.fn();
        setupClipboard(write, writeText);
        await expect(copyToClipboard(Promise.resolve("text"))).resolves.toBeUndefined();
        expect(writeText).not.toHaveBeenCalled();
    });

    test("TC-U-018 copyToClipboard falls back to writeText when clipboard.write rejects", async () => {
        const write = jest.fn().mockRejectedValue(new Error("blocked"));
        const writeText = jest.fn().mockResolvedValue(undefined);
        setupClipboard(write, writeText);
        await copyToClipboard(Promise.resolve("text"));
        expect(writeText).toHaveBeenCalledWith("text");
        expect(document.execCommand).not.toHaveBeenCalled();
    });

    test("TC-U-019 copyToClipboard falls back to textarea and execCommand when both clipboard APIs fail", async () => {
        const write = jest.fn().mockRejectedValue(new Error("blocked"));
        const writeText = jest.fn().mockRejectedValue(new Error("blocked"));
        setupClipboard(write, writeText);
        await copyToClipboard(Promise.resolve("fallback text"));
        expect(document.execCommand).toHaveBeenCalledWith("copy");
        expect(document.querySelector("textarea")).toBeNull();
    });

    test("TC-U-020 copyToClipboard alerts when execCommand returns false or throws", async () => {
        const write = jest.fn().mockRejectedValue(new Error("blocked"));
        const writeText = jest.fn().mockRejectedValue(new Error("blocked"));
        setupClipboard(write, writeText);
        const alertMock = jest.spyOn(window, "alert").mockImplementation(() => undefined);
        (document.execCommand as jest.Mock).mockReturnValue(false);
        await copyToClipboard(Promise.resolve("fallback"));
        expect(alertMock).toHaveBeenCalledWith("fallback");
        (document.execCommand as jest.Mock).mockImplementation(() => { throw new Error("not supported"); });
        await copyToClipboard(Promise.resolve("fallback 2"));
        expect(alertMock).toHaveBeenCalledWith("fallback 2");
    });

    test("TC-U-021 copyToClipboard propagates a rejected text promise after modern write fails", async () => {
        setupClipboard(jest.fn().mockRejectedValue(new Error("blocked")), jest.fn());
        await expect(copyToClipboard(Promise.reject(new Error("text rejected")))).rejects.toThrow("text rejected");
    });

    test("TC-U-022 copyViewContentDataToClipboard handles missing, empty and populated content", async () => {
        const write = jest.fn().mockResolvedValue(undefined);
        setupClipboard(write, jest.fn());
        await copyViewContentDataToClipboard(undefined);
        await copyViewContentDataToClipboard({ text: "" } as any);
        await copyViewContentDataToClipboard({ text: "view" } as any);
        expect(write).toHaveBeenCalledTimes(3);
    });
});
