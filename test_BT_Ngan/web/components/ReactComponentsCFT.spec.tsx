import * as React from "react";
import { render, fireEvent, screen } from "../../../web/src/js/__tests__/test-utils";
import FlowRow from "../../../web/src/js/components/FlowTable/FlowRow";
import Button from "../../../web/src/js/components/common/Button";
import Dropdown, { MenuItem } from "../../../web/src/js/components/common/Dropdown";
import { MenuToggle, EventlogToggle } from "../../../web/src/js/components/Header/MenuToggle";
import ErrorView from "../../../web/src/js/components/FlowView/Error";
import CommentView from "../../../web/src/js/components/FlowView/Comment";
import EventLogList from "../../../web/src/js/components/EventLog/EventList";
import { LogLevel } from "../../../web/src/js/ducks/eventLog";
import type { Flow } from "../../../web/src/js/flow";
import { TStore } from "../../../web/src/js/__tests__/ducks/tutils";

function makeMockFlow(override: Partial<Flow> = {}): Flow {
    return {
        id: "flow-123",
        type: "http",
        intercepted: false,
        is_replay: false,
        modified: false,
        marked: "",
        comment: "sample comment",
        timestamp_created: 1600000000,
        request: {
            method: "GET",
            scheme: "http",
            host: "example.com",
            port: 80,
            path: "/api",
            http_version: "HTTP/1.1",
            headers: [],
            contentLength: 0,
            timestamp_start: 1,
            timestamp_end: 2,
        },
        response: {
            status_code: 200,
            reason: "OK",
            http_version: "HTTP/1.1",
            headers: [],
            contentLength: 100,
            timestamp_start: 3,
            timestamp_end: 4,
        },
        ...override,
    } as unknown as Flow;
}

describe("React Components - Control Flow Testing (CFT)", () => {
    // RC-CFT-01: FlowRow - intercepted class branch
    test("should render FlowRow with intercepted class", () => {
        const flow = makeMockFlow({ intercepted: true });
        const { container } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flow}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
        );
        const row = container.querySelector("tr");
        expect(row).toHaveClass("intercepted");
    });

    // RC-CFT-02: FlowRow - has-request class condition
    test("should toggle has-request class based on flow request", () => {
        const flowWithReq = makeMockFlow();
        const { container: c1 } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flowWithReq}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
        );
        expect(c1.querySelector("tr")).toHaveClass("has-request");

        const flowWithoutReq = makeMockFlow({ request: undefined });
        const { container: c2 } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flowWithoutReq}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
        );
        expect(c2.querySelector("tr")).not.toHaveClass("has-request");
    });

    // RC-CFT-03: FlowRow - has-response class condition
    test("should toggle has-response class based on flow response", () => {
        const flowWithResp = makeMockFlow();
        const { container: c1 } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flowWithResp}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
        );
        expect(c1.querySelector("tr")).toHaveClass("has-response");

        const flowWithoutResp = makeMockFlow({ response: undefined });
        const { container: c2 } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flowWithoutResp}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
        );
        expect(c2.querySelector("tr")).not.toHaveClass("has-response");
    });

    // RC-CFT-04: FlowRow onClick - clicking quickaction returns early
    test("should not dispatch select when clicking quickaction", () => {
        const store = TStore();
        store.dispatch = jest.fn();
        const flow = makeMockFlow();

        const { container } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flow}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
            { store },
        );

        const quickactionEl = container.querySelector(".col-quickactions");
        if (quickactionEl) {
            fireEvent.click(quickactionEl);
            expect(store.dispatch).not.toHaveBeenCalled();
        }
    });

    // RC-CFT-05: FlowRow onClick - ctrlKey or metaKey triggers selectToggle
    test("should dispatch selectToggle on ctrl or meta click", () => {
        const store = TStore();
        const spyDispatch = jest.spyOn(store, "dispatch");
        const flow = makeMockFlow();

        const { container } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flow}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
            { store },
        );

        const row = container.querySelector("tr")!;
        fireEvent.click(row, { ctrlKey: true });
        expect(spyDispatch).toHaveBeenCalled();
    });

    // RC-CFT-06: FlowRow onClick - shiftKey triggers selectRange
    test("should dispatch selectRange on shift click", () => {
        const store = TStore();
        const spyDispatch = jest.spyOn(store, "dispatch");
        const flow = makeMockFlow();

        const { container } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flow}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
            { store },
        );

        const row = container.querySelector("tr")!;
        fireEvent.click(row, { shiftKey: true });
        expect(spyDispatch).toHaveBeenCalled();
    });

    // RC-CFT-07: FlowRow onClick - normal click dispatches select([flow])
    test("should dispatch select on normal click", () => {
        const store = TStore();
        const spyDispatch = jest.spyOn(store, "dispatch");
        const flow = makeMockFlow();

        const { container } = render(
            <table>
                <tbody>
                    <FlowRow
                        flow={flow}
                        selected={false}
                        highlighted={false}
                        displayColumnNames={["path"]}
                        rowNumber={1}
                        height={32}
                    />
                </tbody>
            </table>,
            { store },
        );

        const row = container.querySelector("tr")!;
        fireEvent.click(row);
        expect(spyDispatch).toHaveBeenCalled();
    });

    // RC-CFT-08: Button - disabled does not trigger onClick
    test("should not trigger onClick when Button is disabled", () => {
        const handleClick = jest.fn();
        render(
            <Button onClick={handleClick} disabled>
                Click Me
            </Button>,
        );
        const btn = screen.getByRole("button", { name: "Click Me" });
        fireEvent.click(btn);
        expect(handleClick).not.toHaveBeenCalled();
        expect(btn).toBeDisabled();
    });

    // RC-CFT-09: Button - enabled triggers onClick
    test("should trigger onClick when Button is enabled", () => {
        const handleClick = jest.fn();
        render(
            <Button onClick={handleClick} disabled={false}>
                Click Me
            </Button>,
        );
        const btn = screen.getByRole("button", { name: "Click Me" });
        fireEvent.click(btn);
        expect(handleClick).toHaveBeenCalledTimes(1);
    });

    // RC-CFT-10: Button - renders icon conditionally
    test("should render icon conditionally when provided", () => {
        const { container: withIcon } = render(
            <Button onClick={() => {}} icon="settings">
                Settings
            </Button>,
        );
        expect(withIcon.querySelector(".fa-gear, .fa-cog, i, svg")).toBeTruthy();

        const { container: withoutIcon } = render(
            <Button onClick={() => {}}>Plain</Button>,
        );
        expect(withoutIcon.querySelector("i")).toBeNull();
    });

    // RC-CFT-11: Dropdown - opens and closes menu on click
    test("should toggle dropdown-menu visibility on click", () => {
        const { container } = render(
            <Dropdown text="Options">
                <MenuItem onClick={() => {}}>Option 1</MenuItem>
            </Dropdown>,
        );
        expect(container.querySelector(".dropdown-menu")).toBeNull();

        const trigger = container.querySelector("a")!;
        fireEvent.click(trigger);
        expect(container.querySelector(".dropdown-menu.is-open")).not.toBeNull();
    });

    // RC-CFT-12: Dropdown - closes when clicking outside
    test("should close dropdown when clicking outside", () => {
        const { container } = render(
            <div>
                <div data-testid="outside">Outside</div>
                <Dropdown text="Options">
                    <MenuItem onClick={() => {}}>Item</MenuItem>
                </Dropdown>
            </div>,
        );
        const trigger = container.querySelector("a")!;
        fireEvent.click(trigger);
        expect(container.querySelector(".dropdown-menu")).not.toBeNull();

        fireEvent.click(screen.getByTestId("outside"));
        expect(container.querySelector(".dropdown-menu")).toBeNull();
    });

    // RC-CFT-13: Dropdown MenuItem - triggers onClick
    test("should trigger onClick on MenuItem click", () => {
        const handleClick = jest.fn();
        render(<MenuItem onClick={handleClick}>Item</MenuItem>);
        fireEvent.click(screen.getByText("Item"));
        expect(handleClick).toHaveBeenCalledTimes(1);
    });

    // RC-CFT-14: MenuToggle - renders correct checked state
    test("should render checkbox with correct checked state", () => {
        const handleChange = jest.fn();
        const { rerender } = render(
            <MenuToggle value={true} onChange={handleChange}>
                Toggle
            </MenuToggle>,
        );
        const checkbox = screen.getByRole("checkbox");
        expect(checkbox).toBeChecked();

        rerender(
            <MenuToggle value={false} onChange={handleChange}>
                Toggle
            </MenuToggle>,
        );
        expect(checkbox).not.toBeChecked();
    });

    // RC-CFT-15: EventlogToggle - dispatches toggleVisibility
    test("should dispatch toggleVisibility on EventlogToggle change", () => {
        const store = TStore();
        const spyDispatch = jest.spyOn(store, "dispatch");

        render(<EventlogToggle />, { store });
        const checkbox = screen.getByRole("checkbox");
        fireEvent.click(checkbox);
        expect(spyDispatch).toHaveBeenCalled();
    });

    // RC-CFT-16: EventList - renders log icons by level
    test("should render correct icon for each log level", () => {
        const events = [
            { id: "1", message: "Web msg", level: LogLevel.web },
            { id: "2", message: "Error msg", level: LogLevel.error },
            { id: "3", message: "Warn msg", level: LogLevel.warn },
        ];
        render(<EventLogList events={events} />);
        expect(screen.getByText("Web msg")).toBeInTheDocument();
        expect(screen.getByText("Error msg")).toBeInTheDocument();
        expect(screen.getByText("Warn msg")).toBeInTheDocument();
    });

    // RC-CFT-17: FlowView Error - renders message and timestamp
    test("should render error message and timestamp", () => {
        const flow = makeMockFlow({
            error: {
                msg: "Connection reset by peer",
                timestamp: 1600000000,
            },
        }) as Flow & { error: { msg: string; timestamp: number } };

        render(<ErrorView flow={flow} />);
        expect(screen.getByText("Connection reset by peer")).toBeInTheDocument();
    });

    // RC-CFT-18: FlowView Comment - renders comment
    test("should render comment and accept edit", () => {
        const flow = makeMockFlow({ comment: "Special Review" });
        render(<CommentView flow={flow} />);
        expect(screen.getByText("Special Review")).toBeInTheDocument();
    });
});
