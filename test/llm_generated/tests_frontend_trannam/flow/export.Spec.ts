/** @jest-environment jsdom */
jest.mock("../../utils", () => ({
    copyToClipboard: jest.fn(),
    runCommand: jest.fn(),
}));

import { copy } from "../../flow/export";
import * as utils from "../../utils";

describe("flow/export.copy control flow", () => {
    const flow = { id: "flow-123", type: "http" } as any;

    beforeEach(() => jest.clearAllMocks());

    test("TC-FE-001 copy passes export format and flow selector to command and clipboard", async () => {
        (utils.runCommand as jest.Mock).mockResolvedValue({ value: "curl ..." });
        (utils.copyToClipboard as jest.Mock).mockResolvedValue(undefined);
        await copy(flow, "curl");
        expect(utils.runCommand).toHaveBeenCalledWith("export", "curl", "@flow-123");
        expect(utils.copyToClipboard).toHaveBeenCalledWith(expect.any(Promise));
    });

    test("TC-FE-002 copy throws returned error when command result has error", async () => {
        (utils.runCommand as jest.Mock).mockResolvedValue({ error: "unsupported format" });
        (utils.copyToClipboard as jest.Mock).mockImplementation(async (value: Promise<string>) => value);
        const alertMock = jest.spyOn(globalThis, "alert").mockImplementation(() => undefined);
        await copy(flow, "unknown");
        expect(alertMock).toHaveBeenCalledWith("unsupported format");
    });

    test("TC-FE-003 copy rejects raw result when neither value nor error is present", async () => {
        const response = { status: "empty" };
        (utils.runCommand as jest.Mock).mockResolvedValue(response);
        (utils.copyToClipboard as jest.Mock).mockImplementation(async (value: Promise<string>) => value);
        const alertMock = jest.spyOn(globalThis, "alert").mockImplementation(() => undefined);
        await copy(flow, "raw");
        expect(alertMock).toHaveBeenCalledWith(response);
    });

    test("TC-FE-004 copy catches clipboard failure and alerts", async () => {
        (utils.runCommand as jest.Mock).mockResolvedValue({ value: "payload" });
        (utils.copyToClipboard as jest.Mock).mockRejectedValue("clipboard failed");
        const alertMock = jest.spyOn(globalThis, "alert").mockImplementation(() => undefined);
        await copy(flow, "raw");
        expect(alertMock).toHaveBeenCalledWith("clipboard failed");
    });
});
