import flowsReducer, {
    defaultState,
    FLOWS_ADD,
    FLOWS_FILTER_UPDATE,
    FLOWS_RECEIVE,
    FLOWS_REMOVE,
    FLOWS_UPDATE,
    select,
    selectRange,
    selectRelative,
    selectToggle,
    setSort,
} from "../ducks/flows";
import { FilterName } from "../ducks/ui/filter";
import { OPTIONS_UPDATE } from "../ducks/options";
import type { Flow } from "../../flow";

function makeFlow(id: string, path = "/test"): Flow {
    return {
        id,
        request: {
            method: "GET",
            scheme: "http",
            host: "example.com",
            port: 80,
            path,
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
            contentLength: 0,
            timestamp_start: 3,
            timestamp_end: 4,
        },
        intercepted: false,
        is_replay: false,
        modified: false,
        marked: "",
        comment: "",
        timestamp_created: 1,
    } as unknown as Flow;
}

describe("flowsReducer - Control Flow Testing (CFT)", () => {
    // FL-CFT-01: default branch returns defaultState
    test("should return initial state on unknown action", () => {
        const state = flowsReducer(undefined, { type: "@@INIT" });
        expect(state).toEqual(defaultState);
    });

    // FL-CFT-02: FLOWS_RECEIVE initializes list, byId, view, and filters selection
    test("should handle FLOWS_RECEIVE and initialize view", () => {
        const f1 = makeFlow("1");
        const f2 = makeFlow("2");
        const prevSelected = makeFlow("1");
        const initialState = {
            ...defaultState,
            selected: [prevSelected, makeFlow("deleted")],
        };

        const state = flowsReducer(initialState, FLOWS_RECEIVE([f1, f2]));
        expect(state.list).toEqual([f1, f2]);
        expect(state.byId.get("1")).toBe(f1);
        expect(state.view.length).toBe(2);
        expect(state.selected).toEqual([f1]); // "deleted" filtered out
        expect(state.selectedIds.has("1")).toBe(true);
        expect(state.selectedIds.has("deleted")).toBe(false);
    });

    // FL-CFT-03: FLOWS_ADD - race condition when flow already in listIndex
    test("should ignore FLOWS_ADD if flow already exists", () => {
        const f1 = makeFlow("1");
        const stateWithF1 = flowsReducer(defaultState, FLOWS_RECEIVE([f1]));
        const stateAgain = flowsReducer(
            stateWithF1,
            FLOWS_ADD({ flow: f1, matching_filters: {} }),
        );
        expect(stateAgain).toBe(stateWithF1); // returns unchanged reference
    });

    // FL-CFT-04: FLOWS_ADD - search filter matches (true or undefined)
    test("should add flow to list and view when search filter matches", () => {
        const f1 = makeFlow("1");
        const state = flowsReducer(
            defaultState,
            FLOWS_ADD({
                flow: f1,
                matching_filters: { [FilterName.Search]: true },
            }),
        );
        expect(state.list).toContain(f1);
        expect(state.view).toContain(f1);
    });

    // FL-CFT-05: FLOWS_ADD - search filter is false (list only, not view)
    test("should add flow to list only when search filter fails", () => {
        const f1 = makeFlow("1");
        const state = flowsReducer(
            defaultState,
            FLOWS_ADD({
                flow: f1,
                matching_filters: { [FilterName.Search]: false },
            }),
        );
        expect(state.list).toContain(f1);
        expect(state.view).not.toContain(f1);
    });

    // FL-CFT-06: FLOWS_ADD - orderReversed is true (insert at index 0)
    test("should insert at index 0 when orderReversed is true", () => {
        const f1 = makeFlow("1");
        const f2 = makeFlow("2");
        const state1 = flowsReducer(
            { ...defaultState, orderReversed: true },
            FLOWS_ADD({ flow: f1, matching_filters: {} }),
        );
        const state2 = flowsReducer(
            state1,
            FLOWS_ADD({ flow: f2, matching_filters: {} }),
        );
        expect(state2.view[0]).toBe(f2);
        expect(state2.view[1]).toBe(f1);
    });

    // FL-CFT-07: FLOWS_ADD - orderReversed is false (insert at end)
    test("should insert at end of view when orderReversed is false", () => {
        const f1 = makeFlow("1");
        const f2 = makeFlow("2");
        const state1 = flowsReducer(
            { ...defaultState, orderReversed: false },
            FLOWS_ADD({ flow: f1, matching_filters: {} }),
        );
        const state2 = flowsReducer(
            state1,
            FLOWS_ADD({ flow: f2, matching_filters: {} }),
        );
        expect(state2.view[0]).toBe(f1);
        expect(state2.view[1]).toBe(f2);
    });

    // FL-CFT-08: FLOWS_ADD - matching_filters[Highlight] === true
    test("should add flow id to highlightedIds on add", () => {
        const f1 = makeFlow("1");
        const state = flowsReducer(
            defaultState,
            FLOWS_ADD({
                flow: f1,
                matching_filters: { [FilterName.Highlight]: true },
            }),
        );
        expect(state.highlightedIds.has("1")).toBe(true);
    });

    // FL-CFT-09: FLOWS_UPDATE - updates existing flow or pushes on race
    test("should update existing flow in list or push on race", () => {
        const f1 = makeFlow("1", "/original");
        const f1Updated = makeFlow("1", "/updated");
        const f2Race = makeFlow("2", "/race");

        const stateWithF1 = flowsReducer(defaultState, FLOWS_RECEIVE([f1]));
        const stateUpdated = flowsReducer(
            stateWithF1,
            FLOWS_UPDATE({ flow: f1Updated, matching_filters: {} }),
        );
        expect(stateUpdated.list[0].request.path).toBe("/updated");

        const stateRaced = flowsReducer(
            stateWithF1,
            FLOWS_UPDATE({ flow: f2Race, matching_filters: {} }),
        );
        expect(stateRaced.list).toContain(f2Race);
    });

    // FL-CFT-10: FLOWS_UPDATE - enters view (hasNewFlow && !hasOldFlow)
    test("should insert into view when flow newly matches filter", () => {
        const f1 = makeFlow("1");
        // Start with f1 outside view
        const initial = flowsReducer(
            defaultState,
            FLOWS_ADD({
                flow: f1,
                matching_filters: { [FilterName.Search]: false },
            }),
        );
        expect(initial.view.length).toBe(0);

        // Update with filter true
        const updated = flowsReducer(
            initial,
            FLOWS_UPDATE({
                flow: f1,
                matching_filters: { [FilterName.Search]: true },
            }),
        );
        expect(updated.view).toContain(f1);
    });

    // FL-CFT-11: FLOWS_UPDATE - leaves view (!hasNewFlow && hasOldFlow)
    test("should remove from view when flow no longer matches filter", () => {
        const f1 = makeFlow("1");
        // Start with f1 in view
        const initial = flowsReducer(
            defaultState,
            FLOWS_ADD({
                flow: f1,
                matching_filters: { [FilterName.Search]: true },
            }),
        );
        expect(initial.view.length).toBe(1);

        // Update with filter false
        const updated = flowsReducer(
            initial,
            FLOWS_UPDATE({
                flow: f1,
                matching_filters: { [FilterName.Search]: false },
            }),
        );
        expect(updated.view.length).toBe(0);
    });

    // FL-CFT-12: FLOWS_UPDATE - updates item in view (hasNewFlow && hasOldFlow)
    test("should update flow position/content within view", () => {
        const f1 = makeFlow("1", "/path1");
        const f1New = makeFlow("1", "/path1_modified");
        const initial = flowsReducer(
            defaultState,
            FLOWS_ADD({ flow: f1, matching_filters: {} }),
        );
        const updated = flowsReducer(
            initial,
            FLOWS_UPDATE({ flow: f1New, matching_filters: {} }),
        );
        expect(updated.view[0].request.path).toBe("/path1_modified");
    });

    // FL-CFT-13: FLOWS_UPDATE - updates flow in selected array
    test("should update flow reference in selected array", () => {
        const f1 = makeFlow("1");
        const f1Updated = makeFlow("1");
        const stateSelected = flowsReducer(
            { ...defaultState, selected: [f1], selectedIds: new Set(["1"]) },
            FLOWS_UPDATE({ flow: f1Updated, matching_filters: {} }),
        );
        expect(stateSelected.selected[0]).toBe(f1Updated);
    });

    // FL-CFT-14: FLOWS_UPDATE - removes flow from highlightedIds when false
    test("should remove flow from highlightedIds when highlight filter fails", () => {
        const f1 = makeFlow("1");
        const initial = {
            ...defaultState,
            highlightedIds: new Set(["1", "2"]),
        };
        const updated = flowsReducer(
            initial,
            FLOWS_UPDATE({
                flow: f1,
                matching_filters: { [FilterName.Highlight]: false },
            }),
        );
        expect(updated.highlightedIds.has("1")).toBe(false);
        expect(updated.highlightedIds.has("2")).toBe(true);
    });

    // FL-CFT-15: FLOWS_REMOVE - returns state if flow does not exist
    test("should ignore FLOWS_REMOVE if flow does not exist", () => {
        const state = flowsReducer(defaultState, FLOWS_REMOVE("nonexistent"));
        expect(state).toBe(defaultState);
    });

    // FL-CFT-16: FLOWS_REMOVE - fallback adjacent selection when single flow removed
    test("should select fallback adjacent flow when single selected is removed", () => {
        const f1 = makeFlow("1");
        const f2 = makeFlow("2");
        const stateWithFlows = flowsReducer(
            defaultState,
            FLOWS_RECEIVE([f1, f2]),
        );
        const stateSelected = flowsReducer(stateWithFlows, select([f1]));

        const removedState = flowsReducer(stateSelected, FLOWS_REMOVE("1"));
        expect(removedState.selected).toEqual([f2]);
        expect(removedState.selectedIds.has("2")).toBe(true);
    });

    // FL-CFT-17: FLOWS_FILTER_UPDATE - Search with null restores all list flows
    test("should restore all flows to view when search filter is null", () => {
        const f1 = makeFlow("1");
        const f2 = makeFlow("2");
        const stateWithList = flowsReducer(
            defaultState,
            FLOWS_RECEIVE([f1, f2]),
        );
        const filteredState = flowsReducer(
            stateWithList,
            FLOWS_FILTER_UPDATE({
                name: FilterName.Search,
                matching_flow_ids: ["1"],
            }),
        );
        expect(filteredState.view.length).toBe(1);

        const restoredState = flowsReducer(
            filteredState,
            FLOWS_FILTER_UPDATE({
                name: FilterName.Search,
                matching_flow_ids: null,
            }),
        );
        expect(restoredState.view.length).toBe(2);
    });

    // FL-CFT-18: FLOWS_FILTER_UPDATE - Highlight updates set
    test("should update highlightedIds on FilterName.Highlight", () => {
        const state = flowsReducer(
            defaultState,
            FLOWS_FILTER_UPDATE({
                name: FilterName.Highlight,
                matching_flow_ids: ["10", "20"],
            }),
        );
        expect(state.highlightedIds.has("10")).toBe(true);
        expect(state.highlightedIds.has("20")).toBe(true);
    });

    // FL-CFT-19: setSort - sort by column or restore list order
    test("should sort view by column or restore list order", () => {
        const f1 = makeFlow("1", "/bbb");
        const f2 = makeFlow("2", "/aaa");
        const stateReceived = flowsReducer(
            defaultState,
            FLOWS_RECEIVE([f1, f2]),
        );

        const sorted = flowsReducer(
            stateReceived,
            setSort({ column: "path", desc: false }),
        );
        expect(sorted.view[0].request.path).toBe("/aaa");

        const restored = flowsReducer(
            sorted,
            setSort({ column: undefined, desc: false }),
        );
        expect(restored.view[0].request.path).toBe("/bbb");
    });

    // FL-CFT-20: OPTIONS_UPDATE - updates orderReversed
    test("should update orderReversed from options", () => {
        const state = flowsReducer(
            defaultState,
            OPTIONS_UPDATE({
                view_order_reversed: { value: true } as any,
            }),
        );
        expect(state.orderReversed).toBe(true);
    });

    // FL-CFT-21: selectRelative - selects minIndex or maxIndex when nothing selected
    test("should select minIndex or maxIndex when nothing is selected", () => {
        const f1 = makeFlow("1");
        const f2 = makeFlow("2");
        const state = flowsReducer(defaultState, FLOWS_RECEIVE([f1, f2]));

        const selectFirstAction = selectRelative(state, -1);
        expect(selectFirstAction.payload).toEqual([f1]);

        const selectLastAction = selectRelative(state, 1);
        expect(selectLastAction.payload).toEqual([f2]);
    });

    // FL-CFT-22: selectRelative - clamps selection within bounds
    test("should clamp selection index within bounds", () => {
        const f1 = makeFlow("1");
        const f2 = makeFlow("2");
        let state = flowsReducer(defaultState, FLOWS_RECEIVE([f1, f2]));
        state = flowsReducer(state, select([f1]));

        const clampedAction = selectRelative(state, -10);
        expect(clampedAction.payload).toEqual([f1]); // clamps to minIndex 0
    });

    // FL-CFT-23: selectToggle - toggles flow selection in/out
    test("should toggle flow selection in and out of array", () => {
        const f1 = makeFlow("1");
        const dispatch = jest.fn();
        let currentFlows = {
            ...defaultState,
            selected: [f1],
            selectedIds: new Set(["1"]),
        };
        const getState = () => ({ flows: currentFlows } as any);

        // Toggle existing -> unselect
        selectToggle(f1)(dispatch, getState);
        expect(dispatch).toHaveBeenCalledWith(select([]));

        // Toggle non-existing -> select
        currentFlows = defaultState;
        selectToggle(f1)(dispatch, getState);
        expect(dispatch).toHaveBeenCalledWith(select([f1]));
    });

    // FL-CFT-24: selectRange - selects range forwards and backwards
    test("should select range of flows forwards and backwards", () => {
        const f1 = makeFlow("1");
        const f2 = makeFlow("2");
        const f3 = makeFlow("3");
        const flowsState = flowsReducer(
            defaultState,
            FLOWS_RECEIVE([f1, f2, f3]),
        );

        const dispatch = jest.fn();
        // Previous selection was f1, shift-click f3 (forwards)
        const stateSelectedF1 = {
            flows: { ...flowsState, selected: [f1], selectedIds: new Set(["1"]) },
        };
        selectRange(f3)(dispatch, () => stateSelectedF1 as any);
        expect(dispatch).toHaveBeenCalledWith(select([f2, f3, f1]));

        // Previous selection was f3, shift-click f1 (backwards)
        const stateSelectedF3 = {
            flows: { ...flowsState, selected: [f3], selectedIds: new Set(["3"]) },
        };
        selectRange(f1)(dispatch, () => stateSelectedF3 as any);
        expect(dispatch).toHaveBeenCalledWith(select([f1, f2, f3]));
    });
});
