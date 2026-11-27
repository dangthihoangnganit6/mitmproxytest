import { includeListenAddress, parseSpec } from "../modes";
import * as dns from "../modes/dns";
import * as local from "../modes/local";
import * as regular from "../modes/regular";
import * as reverse from "../modes/reverse";
import * as socks from "../modes/socks";
import * as transparent from "../modes/transparent";
import * as upstream from "../modes/upstream";
import * as wireguard from "../modes/wireguard";
import { ReverseProxyProtocols, SyntaxHighlight } from "../backends/consts";

describe("mode specification parsing and listen-address formatting", () => {
    test("TC-M-001 includeListenAddress covers host+port, port-only and no-port branches", () => {
        expect(includeListenAddress("mode", { listen_host: "127.0.0.1", listen_port: 8080 })).toBe("mode@127.0.0.1:8080");
        expect(includeListenAddress("mode", { listen_host: "127.0.0.1", listen_port: 0 })).toBe("mode");
        expect(includeListenAddress("mode", { listen_host: "", listen_port: 8080 })).toBe("mode@8080");
        expect(includeListenAddress("mode", {})).toBe("mode");
    });

    test("TC-M-002 parseSpec parses a simple mode and mode data", () => {
        expect(parseSpec("regular")).toEqual({ full_spec: "regular", name: "regular", data: "", listen_host: undefined, listen_port: undefined });
        expect(parseSpec("reverse:https://example.test")).toEqual({ full_spec: "reverse:https://example.test", name: "reverse", data: "https://example.test", listen_host: undefined, listen_port: undefined });
    });

    test("TC-M-003 parseSpec parses port-only and host:port listen addresses", () => {
        expect(parseSpec("regular@8080")).toMatchObject({ name: "regular", listen_host: "", listen_port: 8080 });
        expect(parseSpec("regular@127.0.0.1:8080")).toMatchObject({ listen_host: "127.0.0.1", listen_port: 8080 });
    });

    test("TC-M-004 parseSpec handles a bare listen address by taking the fallback head", () => {
        expect(parseSpec("127.0.0.1:8080")).toMatchObject({ name: "127.0.0.1", data: "8080", listen_host: undefined, listen_port: undefined });
    });

    test("TC-M-005 parseSpec validates non-numeric, negative and too-large ports", () => {
        expect(() => parseSpec("regular@not-a-port")).toThrow(/invalid port/);
        expect(() => parseSpec("regular@-1")).toThrow(/invalid port/);
        expect(() => parseSpec("regular@65536")).toThrow(/invalid port/);
        expect(parseSpec("regular@65535").listen_port).toBe(65535);
        expect(parseSpec("regular@0").listen_port).toBe(0);
        expect(parseSpec("regular@").listen_port).toBeUndefined();
        expect(parseSpec("regular@host:").listen_host).toBe("host");
    });

    test("TC-M-006 parseSpec handles host strings containing multiple colons", () => {
        expect(parseSpec("mode@[::1]:8081")).toMatchObject({ listen_host: "[::1]", listen_port: 8081 });
    });
});

describe("individual mode getSpec/parseRaw functions", () => {
    test("TC-M-007 DNS mode serializes and parses listen values", () => {
        expect(dns.getSpec({ active: true, listen_host: "127.0.0.1", listen_port: 53 })).toBe("dns@127.0.0.1:53");
        expect(dns.parseRaw({ full_spec: "dns", name: "dns", listen_host: "127.0.0.1", listen_port: 53 })).toMatchObject({ active: true, listen_host: "127.0.0.1", listen_port: 53, ui_id: expect.any(Number) });
    });

    test("TC-M-008 local mode covers selectedProcesses present and absent", () => {
        expect(local.getSpec({ active: true, selectedProcesses: "chrome,firefox" })).toBe("local:chrome,firefox");
        expect(local.getSpec({ active: true })).toBe("local");
        expect(local.parseRaw({ full_spec: "local", name: "local", data: "chrome" })).toMatchObject({ active: true, selectedProcesses: "chrome", ui_id: expect.any(Number) });
        expect(local.parseRaw({ full_spec: "local", name: "local" }).selectedProcesses).toBeUndefined();
    });

    test("TC-M-009 regular mode uses shared listen formatter and parser", () => {
        expect(regular.getSpec({ active: true, listen_port: 8081 })).toBe("regular@8081");
        expect(regular.parseRaw({ full_spec: "regular", name: "regular" })).toMatchObject({ active: true, ui_id: expect.any(Number) });
    });

    test("TC-M-010 reverse defaults, serialization and both parseRaw destination branches", () => {
        expect(reverse.defaultReverseState()).toMatchObject({ active: false, protocol: ReverseProxyProtocols.HTTPS, destination: "", ui_id: expect.any(Number) });
        expect(reverse.getSpec({ active: true, protocol: ReverseProxyProtocols.HTTP, destination: "origin.test", listen_port: 8080 })).toBe("reverse:http://origin.test@8080");
        expect(reverse.parseRaw({ full_spec: "reverse", name: "reverse", data: "https://origin.test" })).toMatchObject({ protocol: "https", destination: "origin.test", active: true });
        expect(reverse.parseRaw({ full_spec: "reverse", name: "reverse", data: "origin.test" })).toMatchObject({ protocol: ReverseProxyProtocols.HTTPS, destination: "origin.test" });
    });

    test("TC-M-011 SOCKS mode serializes and parses values", () => {
        expect(socks.getSpec({ active: true, listen_host: "localhost", listen_port: 1080 })).toBe("socks5@localhost:1080");
        expect(socks.parseRaw({ full_spec: "socks5", name: "socks5", listen_port: 1080 })).toMatchObject({ active: true, listen_port: 1080 });
    });

    test("TC-M-012 transparent mode serializes and parses values", () => {
        expect(transparent.getSpec({ active: true, listen_port: 8082 })).toBe("transparent@8082");
        expect(transparent.parseRaw({ full_spec: "transparent", name: "transparent" })).toMatchObject({ active: true, listen_host: undefined, listen_port: undefined });
    });

    test("TC-M-013 upstream defaults, serialization and empty/non-empty data", () => {
        expect(upstream.defaultReverseState()).toMatchObject({ active: false, destination: "", ui_id: expect.any(Number) });
        expect(upstream.getSpec({ active: true, destination: "http://upstream.test", listen_port: 8083 })).toBe("upstream:http://upstream.test@8083");
        expect(upstream.parseRaw({ full_spec: "upstream", name: "upstream", data: "target" })).toMatchObject({ active: true, destination: "target" });
        expect(upstream.parseRaw({ full_spec: "upstream", name: "upstream", data: "" })).toMatchObject({ destination: "" });
        expect(upstream.parseRaw({ full_spec: "upstream", name: "upstream" })).toMatchObject({ destination: "" });
    });

    test("TC-M-014 wireguard getSpec covers file path present and absent", () => {
        expect(wireguard.getSpec({ active: true, file_path: "/tmp/wg.conf", listen_port: 51820 })).toBe("wireguard:/tmp/wg.conf@51820");
        expect(wireguard.getSpec({ active: true })).toBe("wireguard");
        expect(wireguard.parseRaw({ full_spec: "wireguard", name: "wireguard", data: "/tmp/wg.conf" })).toMatchObject({ active: true, file_path: "/tmp/wg.conf" });
        expect(wireguard.parseRaw({ full_spec: "wireguard", name: "wireguard" })).toMatchObject({ file_path: undefined });
    });
});

describe("backend enums", () => {
    test("TC-M-015 enums expose protocol and syntax highlight variants", () => {
        expect(Object.values(ReverseProxyProtocols)).toContain("http3");
        expect(Object.values(ReverseProxyProtocols)).toContain("quic");
        expect(Object.values(SyntaxHighlight)).toEqual(expect.arrayContaining(["css", "javascript", "xml", "yaml", "none", "error"]));
    });
});
