/** @jest-environment jsdom */
jest.mock("../components/ProxyApp", () => ({ __esModule: true, default: () => null }), { virtual: true });
jest.mock("../ducks/eventLog", () => ({ add: jest.fn((value) => ({ type: "eventlog/add", payload: value })) }), { virtual: true });
jest.mock("../ducks", () => ({ store: { dispatch: jest.fn() } }), { virtual: true });
jest.mock("../urlState", () => ({ __esModule: true, default: jest.fn() }), { virtual: true });
jest.mock("../backends/websocket", () => ({ __esModule: true, default: jest.fn() }));
jest.mock("../backends/static", () => ({ __esModule: true, default: jest.fn() }));
jest.mock("react-redux", () => ({ Provider: ({ children }: any) => children }));
jest.mock("react-dom/client", () => ({ createRoot: jest.fn(() => ({ render: jest.fn() })) }));


describe("app.tsx browser bootstrap", () => {
    beforeEach(() => {
        jest.resetModules();
        (window as any).MITMWEB_STATIC = false;
        document.body.innerHTML = '<div id="mitmproxy"></div>';
    });

    test("TC-APP-001 selects the static backend when MITMWEB_STATIC is true", async () => {
        (window as any).MITMWEB_STATIC = true;
        await import("../app");
        const StaticBackend = require("../backends/static").default;
        expect(StaticBackend).toHaveBeenCalledTimes(1);
    });

    test("TC-APP-002 selects the websocket backend when MITMWEB_STATIC is false", async () => {
        (window as any).MITMWEB_STATIC = false;
        await import("../app");
        const WebsocketBackend = require("../backends/websocket").default;
        expect(WebsocketBackend).toHaveBeenCalledTimes(1);
    });

    test("TC-APP-003 initializes URL state and registers the global error listener", async () => {
        const addListener = jest.spyOn(window, "addEventListener");
        await import("../app");
        const initialize = require("../urlState").default;
        const { store } = require("../ducks");
        expect(initialize).toHaveBeenCalledWith(store);
        const errorRegistration = addListener.mock.calls.find(([type]) => type === "error");
        expect(errorRegistration).toBeDefined();
        const handler = errorRegistration![1] as (event: any) => void;
        handler({ message: "uncaught", error: { stack: "stack" } });
        expect(store.dispatch).toHaveBeenCalledWith({ type: "eventlog/add", payload: "uncaught\nstack" });
        addListener.mockRestore();
    });

    test("TC-APP-004 DOMContentLoaded creates the root and renders Provider/ProxyApp", async () => {
        const createRoot = require("react-dom/client").createRoot;
        const add = jest.spyOn(document, "addEventListener");
        await import("../app");
        const registration = add.mock.calls.find(([type]) => type === "DOMContentLoaded");
        expect(registration).toBeDefined();
        const callback = registration![1] as EventListener;
        callback(new Event("DOMContentLoaded"));
        expect(createRoot).toHaveBeenCalled();
        expect(createRoot.mock.results[0].value.render).toHaveBeenCalled();
        add.mockRestore();
    });
});
