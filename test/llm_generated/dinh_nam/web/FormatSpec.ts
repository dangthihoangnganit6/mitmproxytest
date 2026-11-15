/**
 * Frontend Unit Test Spec for Format Helpers (Vùng C - Đỗ Đình Nam)
 * Đường dẫn: web/src/js/components/helpers/__tests__/FormatSpec.ts
 * Quy tắc đặt tên: *Spec.ts
 */
import { formatSize, formatTimeDelta, formatAddress } from "../../../utils";

describe("Format Helpers (Vùng C - Đỗ Đình Nam)", () => {
    // -------------------------------------------------------------------------
    // BẢNG KIỂM TRA ĐIỀU KIỆN C3 CHO FORMAT KÍCH THƯỚC (BYTES):
    // C1: bytes === 0 -> "0"
    // C2: bytes < 1024 -> "b"
    // C3: bytes < 1024^2 -> "kb"
    // C4: bytes < 1024^3 -> "mb"
    // C5: bytes % 1024^i === 0 -> precision = 0, ngược lại precision = 1
    // -------------------------------------------------------------------------
    describe("formatSize", () => {
        it("TC-FMT-01: Định dạng 0 bytes (C1=1)", () => {
            expect(formatSize(0)).toBe("0");
        });

        it("TC-FMT-02: Định dạng dung lượng Byte (C2=1)", () => {
            expect(formatSize(512)).toBe("512b");
        });

        it("TC-FMT-03: Định dạng dung lượng Kilobyte chẵn và lẻ (C3=1, C5=1 / C5=0)", () => {
            expect(formatSize(1024)).toBe("1kb");
            expect(formatSize(1536)).toBe("1.5kb");
        });

        it("TC-FMT-04: Định dạng dung lượng Megabyte chẵn và lẻ (C4=1)", () => {
            expect(formatSize(1024 * 1024)).toBe("1mb");
            expect(formatSize(1.5 * 1024 * 1024)).toBe("1.5mb");
        });
    });

    describe("formatAddress", () => {
        it("TC-FMT-05: Định dạng host IPv4 và Port (C1: includes(':') is False)", () => {
            expect(formatAddress(["127.0.0.1", 8080])).toBe("127.0.0.1:8080");
        });

        it("TC-FMT-06: Định dạng IPv6 với dấu ngoặc vuông (C1: includes(':') is True)", () => {
            expect(formatAddress(["::1", 443])).toBe("[::1]:443");
        });
    });

    describe("formatTimeDelta", () => {
        it("TC-FMT-07: Định dạng đơn vị mili-giây (ms)", () => {
            expect(formatTimeDelta(500)).toBe("500ms");
        });

        it("TC-FMT-08: Định dạng đơn vị giây (s)", () => {
            expect(formatTimeDelta(2000)).toBe("2s");
        });

        it("TC-FMT-09: Định dạng đơn vị phút (min)", () => {
            expect(formatTimeDelta(120000)).toBe("2min");
        });

        it("TC-FMT-10: Định dạng đơn vị giờ (h)", () => {
            expect(formatTimeDelta(7200000)).toBe("2h");
        });
    });
});
