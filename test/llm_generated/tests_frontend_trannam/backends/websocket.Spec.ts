jest.mock("../../utils", () => ({
    assertNever: jest.fn((value: unknown) => { throw new Error(`unreachable:${String(value)}`); }),
    fetchApi: jest.fn(),
}));
jest.mock("../../ducks/connection", () => ({
    startFetching: jest.fn(() => ({ type: "connection/start" })),
    finishFetching: jest.fn(() => ({ type: "connection/finish" })),
    connectionError: jest.fn((payload) => ({ type: "connection/error", payload })),
}), { virtual: true });
jest.mock("../../ducks/backendState", () => ({
    STATE_RECEIVE: jest.fn((payload) => ({ type: "state/receive", payload })),
    STATE_UPDATE: jest.fn((payload) => ({ type: "state/update", payload })),
}), { virtual: true });
jest.mock("../../ducks/eventLog", () => ({
    EVENTS_ADD: jest.fn((payload) => ({ type: "events/add", payload })),
    EVENTS_RECEIVE: jest.fn((payload) => ({ type: "events/receive", payload })),
}), { virtual: true });
jest.mock("../../ducks/options", () => ({
    OPTIONS_RECEIVE: jest.fn((payload) => ({ type: "options/receive", payload })),
    OPTIONS_UPDATE: jest.fn((payload) => ({ type: "options/update", payload })),
}), { virtual: true });
jest.mock("../../ducks/flows", () => ({
    FLOWS_ADD: jest.fn((payload) => ({ type: "flows/add", payload })),
    FLOWS_FILTER_UPDATE: jest.fn((payload) => ({ type: "flows/filterUpdate", payload })),
    FLOWS_RECEIVE: jest.fn((payload) => ({ type: "flows/receive", payload })),
    FLOWS_REMOVE: jest.fn((payload) => ({ type: "flows/remove", payload })),
    FLOWS_UPDATE: jest.fn((payload) => ({ type: "flows/update", payload })),
}), { virtual: true });
jest.mock("../../ducks/ui/filter", () => ({
    FilterName: { Search: "search", Highlight: "highlight" },
    initialState: { search: "", highlight: "" },
}), { virtual: true });

import WebsocketBackend, { Resource } from "../../backends/websocket";
import * as utils from "../../utils";
import * as connectionActions from "../../ducks/connection";
import * as stateActions from "../../ducks/backendState";
import * as eventActions from "../../ducks/eventLog";
import * as optionActions from "../../ducks/options";
import * as flowActions from "../../ducks/flows";

class FakeWebSocket {
    static CONNECTING = 0;
    static OPEN = 1;
    static CLOSING = 2;
    static CLOSED = 3;
    readyState = FakeWebSocket.CONNECTING;
    listeners: Record<string, Function> = {};
    sent: string[] = [];
    constructor(public url: string) {}
    addEventListener(name: string, callback: Function) { this.listeners[name] = callback; }
    send(payload: string) { this.sent.push(payload); }
}

const makeStore = (filter = { search: "", highlight: "" }) => ({
    dispatch: jest.fn(),
    getState: jest.fn(() => ({ ui: { filter } })),
    subscribe: jest.fn(() => jest.fn()),
});

const jsonResponse = (data: unknown) => ({ json: jest.fn().mockResolvedValue(data) });

describe("WebsocketBackend resource enum", () => {
    test("TC-WB-000 Resource exposes each snapshot channel", () => {
        expect(Object.values(Resource)).toEqual(expect.arrayContaining(["state", "flows", "events", "options"]));
    });
});

describe("WebsocketBackend connection lifecycle", () => {
    let store: any;
    let backend: WebsocketBackend;

    beforeEach(() => {
        jest.clearAllMocks();
        (globalThis as any).WebSocket = FakeWebSocket;
        store = makeStore();
        (utils.fetchApi as jest.Mock).mockImplementation(() => Promise.resolve(jsonResponse({}))); 
        backend = new WebsocketBackend(store);
    });

    test("TC-WB-001 constructor connects, registers listeners and subscribes to store", () => {
        expect((backend.socket as any).url).toBe(location.origin.replace("http", "ws") + location.pathname.replace(/\/$/, "") + "/updates");
        expect(store.subscribe).toHaveBeenCalledWith(expect.any(Function));
        expect(Object.keys((backend.socket as any).listeners)).toEqual(expect.arrayContaining(["open", "close", "message", "error"]));
    });

    test("TC-WB-002 socket message listener parses JSON and delegates to onMessage", () => {
        const onMessage = jest.spyOn(backend, "onMessage").mockImplementation(() => undefined);
        (backend.socket as any).listeners.message({ data: '{"type":"flows/reset"}' });
        expect(onMessage).toHaveBeenCalledWith({ type: "flows/reset" });
    });

    test("TC-WB-003 onOpen with an empty queue fetches each resource", async () => {
        await backend.onOpen();
        expect((backend.socket as any).sent).toHaveLength(0);
        expect(utils.fetchApi).toHaveBeenCalledTimes(4);
    });

    test("TC-WB-004 onOpen flushes queued messages, fetches each resource and brackets loading state", async () => {
        backend.messageQueue = [{ type: "queued/one" } as any, { type: "queued/two" } as any];
        (backend.socket as any).readyState = FakeWebSocket.OPEN;
        await backend.onOpen();
        expect((backend.socket as any).sent).toEqual(['{"type":"queued/one"}', '{"type":"queued/two"}']);
        expect(backend.messageQueue).toEqual([]);
        expect(utils.fetchApi).toHaveBeenCalledTimes(4);
        expect(store.dispatch).toHaveBeenCalledWith(connectionActions.startFetching());
        expect(store.dispatch).toHaveBeenCalledWith(connectionActions.finishFetching());
    });

    test("TC-WB-005A onStoreUpdate returns for identical filter reference", () => {
        store.getState.mockReturnValue({ ui: { filter: backend.filterState } });
        backend.onStoreUpdate();
        expect((backend.socket as any).sent).toHaveLength(0);
    });

    test("TC-WB-006 onStoreUpdate evaluates changed and unchanged filter fields", () => {
        const sameValuesNewReference = { ...backend.filterState };
        store.getState.mockReturnValue({ ui: { filter: sameValuesNewReference } });
        backend.onStoreUpdate();
        expect((backend.socket as any).sent).toHaveLength(0);
        const next = { search: "~http", highlight: "" };
        store.getState.mockReturnValue({ ui: { filter: next } });
        (backend.socket as any).readyState = FakeWebSocket.OPEN;
        backend.onStoreUpdate();
        expect((backend.socket as any).sent).toHaveLength(1);
        expect(backend.filterState).toBe(next);
        store.getState.mockReturnValue({ ui: { filter: next } });
        backend.onStoreUpdate();
        expect((backend.socket as any).sent).toHaveLength(1);
    });

    test("TC-WB-007 fetchData receives the latest response but ignores superseded response", async () => {
        let resolveFirst!: (value: any) => void;
        let resolveSecond!: (value: any) => void;
        (utils.fetchApi as jest.Mock)
            .mockReturnValueOnce(new Promise((resolve) => { resolveFirst = resolve; }))
            .mockReturnValueOnce(new Promise((resolve) => { resolveSecond = resolve; }));
        const receive = jest.spyOn(backend, "receive");
        const first = backend.fetchData(Resource.Flows);
        const second = backend.fetchData(Resource.Flows);
        resolveFirst(jsonResponse({ old: true }));
        await first;
        expect(receive).not.toHaveBeenCalled();
        resolveSecond(jsonResponse({ current: true }));
        await second;
        expect(receive).toHaveBeenCalledWith(Resource.Flows, { current: true });
    });
});

describe("WebsocketBackend message routing", () => {
    let store: any;
    let backend: WebsocketBackend;
    beforeEach(() => {
        jest.clearAllMocks();
        (globalThis as any).WebSocket = FakeWebSocket;
        store = makeStore();
        (utils.fetchApi as jest.Mock).mockImplementation(() => Promise.resolve(jsonResponse({}))); 
        backend = new WebsocketBackend(store);
    });

    test.each([
        ["flows/add", Resource.Flows, flowActions.FLOWS_ADD],
        ["flows/update", Resource.Flows, flowActions.FLOWS_UPDATE],
        ["flows/filterUpdate", Resource.Flows, flowActions.FLOWS_FILTER_UPDATE],
        ["flows/remove", Resource.Flows, flowActions.FLOWS_REMOVE],
        ["events/add", Resource.Events, eventActions.EVENTS_ADD],
        ["options/update", Resource.Options, optionActions.OPTIONS_UPDATE],
        ["state/update", Resource.State, stateActions.STATE_UPDATE],
    ] as const)("TC-WB-008 onMessage routes %s through queueOrDispatch", (type, resource, actionCreator) => {
        const route = jest.spyOn(backend, "queueOrDispatch");
        backend.onMessage({ type, payload: { item: 1 } } as any);
        expect(route).toHaveBeenCalledWith(resource, actionCreator({ item: 1 }));
    });

    test.each([["flows/reset", Resource.Flows], ["events/reset", Resource.Events]] as const)(
        "TC-WB-009 onMessage refreshes resource after %s",
        (type, resource) => {
            const fetch = jest.spyOn(backend, "fetchData").mockResolvedValue(undefined);
            backend.onMessage({ type } as any);
            expect(fetch).toHaveBeenCalledWith(resource);
        },
    );

    test("TC-WB-010 onMessage sends an unknown message to assertNever", () => {
        expect(() => backend.onMessage({ type: "invalid" } as any)).toThrow("unreachable:invalid");
    });

    test("TC-WB-011 sendMessage sends immediately when OPEN", () => {
        (backend.socket as any).readyState = FakeWebSocket.OPEN;
        backend.sendMessage({ type: "a" } as any);
        expect((backend.socket as any).sent).toEqual(['{"type":"a"}']);
        expect(backend.messageQueue).toHaveLength(0);
    });

    test("TC-WB-012 sendMessage queues while CONNECTING", () => {
        (backend.socket as any).readyState = FakeWebSocket.CONNECTING;
        backend.sendMessage({ type: "b" } as any);
        expect(backend.messageQueue).toEqual([{ type: "b" }]);
    });

    test("TC-WB-013 sendMessage logs and does not queue when socket is CLOSING/CLOSED", () => {
        const log = jest.spyOn(console, "error").mockImplementation(() => undefined);
        (backend.socket as any).readyState = FakeWebSocket.CLOSED;
        backend.sendMessage({ type: "c" } as any);
        expect(log).toHaveBeenCalled();
        expect(backend.messageQueue).toHaveLength(0);
        log.mockRestore();
    });

    test("TC-WB-014 queueOrDispatch queues during an active fetch and dispatches otherwise", () => {
        const queued: any[] = [];
        backend.activeFetches[Resource.Flows] = queued;
        backend.queueOrDispatch(Resource.Flows, { type: "queued" } as any);
        expect(queued).toEqual([{ type: "queued" }]);
        delete backend.activeFetches[Resource.Flows];
        backend.queueOrDispatch(Resource.Flows, { type: "direct" } as any);
        expect(store.dispatch).toHaveBeenCalledWith({ type: "direct" });
    });

    test.each([
        [Resource.State, stateActions.STATE_RECEIVE],
        [Resource.Options, optionActions.OPTIONS_RECEIVE],
        [Resource.Events, eventActions.EVENTS_RECEIVE],
        [Resource.Flows, flowActions.FLOWS_RECEIVE],
    ] as const)("TC-WB-015 receive dispatches snapshot and replays queued actions for %s", (resource, actionCreator) => {
        const queued = [{ type: "replayed" } as any];
        backend.activeFetches[resource] = queued as any;
        backend.receive(resource, { snapshot: resource });
        expect(actionCreator).toHaveBeenCalledWith({ snapshot: resource });
        expect(store.dispatch).toHaveBeenCalledWith({ type: "replayed" });
        expect(backend.activeFetches[resource]).toBeUndefined();
    });

    test("TC-WB-016 onClose dispatches a connection error and logs; onError logs", () => {
        const log = jest.spyOn(console, "error").mockImplementation(() => undefined);
        backend.onClose({ code: 1006 } as CloseEvent);
        backend.onError("socket-error");
        expect(connectionActions.connectionError).toHaveBeenCalledWith(expect.stringContaining("1006"));
        expect(log).toHaveBeenCalledTimes(2);
        log.mockRestore();
    });
});
