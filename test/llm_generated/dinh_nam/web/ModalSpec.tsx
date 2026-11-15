/**
 * Frontend Unit Test Spec for Modal Component (Vùng C - Đỗ Đình Nam)
 * Đường dẫn: web/src/js/components/Modal/__tests__/ModalSpec.tsx
 * Quy tắc đặt tên: *Spec.tsx theo quy chuẩn dự án mitmproxy
 */
import * as React from "react";
import PureModal from "../Modal";
import ModalLayout from "../ModalLayout";
import { render, screen } from "../../../__tests__/test-utils";
import { TStore, testState } from "../../../__tests__/ducks/tutils";

describe("Modal Component (Vùng C - Đỗ Đình Nam)", () => {
    // -------------------------------------------------------------------------
    // BẢNG KIỂM TRA ĐIỀU KIỆN NGUYÊN TỬ C3:
    // C1: activeModal !== undefined (Có modal kích hoạt)
    // C2: isModalName(activeModal) === true (Tên modal hợp lệ trong ModalList)
    // C3: Modal component tồn tại (Render nội dung modal tương ứng)
    // -------------------------------------------------------------------------

    it("TC-MODAL-01: Render OptionModal khi activeModal='OptionModal' (C1=1, C2=1, C3=1)", () => {
        const store = TStore({
            ...testState,
            ui: {
                ...testState.ui,
                modal: {
                    activeModal: "OptionModal",
                },
            },
        });

        render(<PureModal />, { store });
        // OptionModal renders options
        expect(screen.getByText("anticache")).toBeInTheDocument();
    });

    it("TC-MODAL-02: Không render bất kỳ DOM nào khi activeModal=undefined (C1=0)", () => {
        const store = TStore({
            ...testState,
            ui: {
                ...testState.ui,
                modal: {
                    activeModal: undefined,
                },
            },
        });

        const { container } = render(<PureModal />, { store });
        expect(container).toBeEmptyDOMElement();
    });

    it("TC-MODAL-03: Không render DOM khi activeModal không tồn tại trong ModalList (C1=1, C2=0)", () => {
        const store = TStore({
            ...testState,
            ui: {
                ...testState.ui,
                modal: {
                    activeModal: "NonExistentModal" as any,
                },
            },
        });

        const { container } = render(<PureModal />, { store });
        expect(container).toBeEmptyDOMElement();
    });

    it("TC-MODAL-04: Render ModalLayout với dialog và children đầy đủ", () => {
        const { getByRole, getByText } = render(
            <ModalLayout>
                <div data-testid="modal-child">Nội dung xác nhận tùy chọn</div>
            </ModalLayout>
        );

        expect(getByRole("dialog")).toBeInTheDocument();
        expect(getByText("Nội dung xác nhận tùy chọn")).toBeInTheDocument();
    });
});
