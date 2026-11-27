/** @jest-environment jsdom */
jest.mock("../ducks/ui/filter", () => ({
    FilterName: { Search: "search", Highlight: "highlight" },
    setFilter: jest.fn((value) => ({ type: "filter/search", payload: value })),
    setHighlight: jest.fn((value) => ({ type: "filter/highlight", payload: value })),
}), { virtual: true });
jest.mock("../ducks/flows", () => ({ select: jest.fn((flows) => ({ type: "flows/select", payload: flows })) }), { virtual: true });
jest.mock("../ducks/ui/flow", () => ({ selectTab: jest.fn((tab) => ({ type: "flow/tab", payload: tab })) }), { virtual: true });
jest.mock("../ducks/eventLog", () => ({ toggleVisibility: jest.fn(() => ({ type: "eventlog/toggle" })) }), { virtual: true });
jest.mock("../ducks/commandBar", () => ({ toggleVisibility: jest.fn(() => ({ type: "commandbar/toggle" })) }), { virtual: true });
jest.mock("../ducks/ui/tabs", () => ({
    Tab: { Capture: "capture", Flows: "flows" },
    setCurrent: jest.fn((tab) => ({ type: "tabs/current", payload: tab })),
}), { virtual: true });

import { initialize, updateStoreFromUrl, updateUrlFromStore } from "../urlState";
import * as filterActions from "../ducks/ui/filter";
import * as flowActions from "../ducks/flows";
import * as flowUiActions from "../ducks/ui/flow";
import * as eventActions from "../ducks/eventLog";
import * as commandActions from "../ducks/commandBar";
import * as tabActions from "../ducks/ui/tabs";

const state = (overrides: any = {}) => ({
    ui: { filter: { search: "", highlight: "" }, tabs: { current: "flows" }, flow: { tab: "details" } },
    flows: { selected: [], byId: new Map() },
    eventLog: { visible: false },
    commandBar: { visible: false },
    ...overrides,
});

const mockStore = (initial: any = state()) => {
    let snapshot = initial;
    const callbacks: Function[] = [];
    const store: any = {
        dispatch: jest.fn(),
        getState: jest.fn(() => snapshot),
        subscribe: jest.fn((callback: Function) => { callbacks.push(callback); return jest.fn(); }),
        setState(next: any) { snapshot = next; },
        notify() { callbacks.forEach((callback) => callback()); },
    };
    return store;
};

beforeEach(() => {
    jest.clearAllMocks();
    window.history.replaceState({}, "", "/");
    window.location.hash = "";
});

describe("updateStoreFromUrl", () => {
    test("TC-URL-001 selects a flow tab and immediately selects an available flow", () => {
        const flow = { id: "f-1" };
        const store = mockStore(state({ flows: { selected: [], byId: new Map([["f-1", flow]]) } }));
        window.location.hash = "#/flows/f-1/response";
        updateStoreFromUrl(store);
        expect(flowUiActions.selectTab).toHaveBeenCalledWith("response");
        expect(flowActions.select).toHaveBeenCalledWith([flow]);
        expect(store.dispatch).toHaveBeenCalledWith({ type: "flows/select", payload: [flow] });
    });

    test("TC-URL-002 subscribes until the requested flow becomes available", () => {
        const store = mockStore(state());
        const unsubscribe = jest.fn();
        store.subscribe.mockImplementation((callback: Function) => { store.pending = callback; return unsubscribe; });
        window.location.hash = "#/flows/later/request";
        updateStoreFromUrl(store);
        expect(flowActions.select).not.toHaveBeenCalled();
        store.setState(state({ flows: { selected: [], byId: new Map([["later", { id: "later" }]]) } }));
        store.pending();
        expect(unsubscribe).toHaveBeenCalled();
        expect(flowActions.select).toHaveBeenCalledWith([{ id: "later" }]);
    });

    test("TC-URL-003 flows path with a non-three-part path does not subscribe/select", () => {
        const store = mockStore();
        window.location.hash = "#/flows";
        updateStoreFromUrl(store);
        expect(store.subscribe).not.toHaveBeenCalled();
        expect(flowActions.selectTab).not.toHaveBeenCalled();
    });

    test("TC-URL-004 capture path dispatches the Capture tab", () => {
        const store = mockStore();
        window.location.hash = "#/capture";
        updateStoreFromUrl(store);
        expect(tabActions.setCurrent).toHaveBeenCalledWith("capture");
    });

    test("TC-URL-005 search/highlight query values are decoded and dispatched", () => {
        const store = mockStore();
        window.location.hash = "#/flows?s=hello%20world&h=two%2Fwords";
        updateStoreFromUrl(store);
        expect(filterActions.setFilter).toHaveBeenCalledWith("hello world");
        expect(filterActions.setHighlight).toHaveBeenCalledWith("two/words");
    });

    test("TC-URL-006 event log and command bar toggle only when currently hidden", () => {
        const store = mockStore(state({ eventLog: { visible: false }, commandBar: { visible: false } }));
        window.location.hash = "#/flows?e=1&c=1";
        updateStoreFromUrl(store);
        expect(eventActions.toggleVisibility).toHaveBeenCalledTimes(1);
        expect(commandActions.toggleVisibility).toHaveBeenCalledTimes(1);
    });

    test("TC-URL-007 event log and command bar do not toggle when already visible", () => {
        const store = mockStore(state({ eventLog: { visible: true }, commandBar: { visible: true } }));
        window.location.hash = "#/flows?e=1&c=1";
        updateStoreFromUrl(store);
        expect(eventActions.toggleVisibility).not.toHaveBeenCalled();
        expect(commandActions.toggleVisibility).not.toHaveBeenCalled();
    });

    test("TC-URL-008 unknown query arguments are logged", () => {
        const log = jest.spyOn(console, "error").mockImplementation(() => undefined);
        const store = mockStore();
        window.location.hash = "#/flows?unknown=value";
        updateStoreFromUrl(store);
        expect(log).toHaveBeenCalledWith("unimplemented query arg: unknown=value");
        log.mockRestore();
    });
});

describe("updateUrlFromStore", () => {
    test("TC-URL-009 selects capture path and includes truthy query parameters", () => {
        const store = mockStore(state({
            ui: { filter: { search: "a b", highlight: "x/y" }, tabs: { current: "capture" }, flow: { tab: "details" } },
            eventLog: { visible: true }, commandBar: { visible: false },
        }));
        window.history.replaceState({}, "", "/proxy");
        updateUrlFromStore(store);
        expect(window.location.hash).toBe("#/capture?s=a%20b&h=x%2Fy&e=true");
    });

    test("TC-URL-010 selects selected-flow path when not in capture tab", () => {
        const store = mockStore(state({
            ui: { filter: { search: "", highlight: "" }, tabs: { current: "flows" }, flow: { tab: "request" } },
            flows: { selected: [{ id: "f-2" }], byId: new Map() },
        }));
        updateUrlFromStore(store);
        expect(window.location.hash).toBe("#/flows/f-2/request");
    });

    test("TC-URL-011 falls back to the flows path when no flow is selected", () => {
        const store = mockStore();
        window.history.replaceState({}, "", "/proxy");
        updateUrlFromStore(store);
        expect(window.location.hash).toBe("#/flows");
    });

    test("TC-URL-012 does not replace history if generated hash already matches", () => {
        const store = mockStore();
        window.location.hash = "#/flows";
        const replace = jest.spyOn(window.history, "replaceState").mockImplementation(() => undefined);
        updateUrlFromStore(store);
        expect(replace).not.toHaveBeenCalled();
        replace.mockRestore();
    });
});

test("TC-URL-013 initialize reads current URL and subscribes for subsequent updates", () => {
    const store = mockStore();
    const subscribeSpy = jest.spyOn(store, "subscribe");
    initialize(store);
    expect(subscribeSpy).toHaveBeenCalledWith(expect.any(Function));
});
