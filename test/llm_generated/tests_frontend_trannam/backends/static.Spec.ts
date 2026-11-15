jest.mock("../../utils", () => ({
    assertNever: jest.fn((value: unknown) => { throw new Error(`unreachable:${String(value)}`); }),
    fetchApi: jest.fn(),
}));
jest.mock("../../ducks/flows", () => ({ FLOWS_RECEIVE: jest.fn((payload) => ({ type: "flows/receive", payload })) }), { virtual: true });
jest.mock("../../ducks/options", () => ({ OPTIONS_RECEIVE: jest.fn((payload) => ({ type: "options/receive", payload })) }), { virtual: true });
jest.mock("../../backends/websocket", () => ({ Resource: { State: "state", Flows: "flows", Events: "events", Options: "options" } }));

import StaticBackend from "../../backends/static";
import * as utils from "../../utils";
import { FLOWS_RECEIVE } from "../../ducks/flows";
import { OPTIONS_RECEIVE } from "../../ducks/options";

describe("StaticBackend", () => {
    let store: any;
    beforeEach(() => {
        jest.clearAllMocks();
        store = { dispatch: jest.fn() };
        (utils.fetchApi as jest.Mock).mockResolvedValue({ json: jest.fn().mockResolvedValue({ data: true }) });
    });

    test("TC-SB-001 constructor and onOpen request flows and options", async () => {
        const backend = new StaticBackend(store);
        expect(utils.fetchApi).toHaveBeenCalledWith("./flows");
        expect(utils.fetchApi).toHaveBeenCalledWith("./options");
        await Promise.resolve();
        await Promise.resolve();
        expect(store.dispatch).toHaveBeenCalled();
        expect(backend.store).toBe(store);
    });

    test("TC-SB-002 fetchData parses fetched JSON and delegates to receive", async () => {
        const backend = Object.create(StaticBackend.prototype) as StaticBackend;
        backend.store = store;
        const receive = jest.spyOn(backend, "receive");
        await backend.fetchData("flows" as any);
        expect(receive).toHaveBeenCalledWith("flows", { data: true });
    });

    test("TC-SB-003 receive dispatches flows and options actions", () => {
        const backend = Object.create(StaticBackend.prototype) as StaticBackend;
        backend.store = store;
        backend.receive("flows" as any, [1]);
        backend.receive("options" as any, { x: 1 });
        expect(FLOWS_RECEIVE).toHaveBeenCalledWith([1]);
        expect(OPTIONS_RECEIVE).toHaveBeenCalledWith({ x: 1 });
        expect(store.dispatch).toHaveBeenCalledTimes(2);
    });

    test.each(["state", "events"]) (
        "TC-SB-004 receive identifies unsupported static resource %s",
        (resource) => {
            const backend = Object.create(StaticBackend.prototype) as StaticBackend;
            backend.store = store;
            expect(() => backend.receive(resource as any, {})).toThrow("unreachable");
        },
    );

    test("TC-SB-005 receive routes an unknown value to assertNever", () => {
        const backend = Object.create(StaticBackend.prototype) as StaticBackend;
        backend.store = store;
        expect(() => backend.receive("unexpected" as any, {})).toThrow("unreachable:unexpected");
    });
});
