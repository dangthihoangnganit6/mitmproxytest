# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: React Components (`EventLog`, `FlowTable`, `FlowView`, `Header`, `common`)
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa cho logic render UI và Event Handlers.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing bằng Jest & `@testing-library/react`.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Component / Handler | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock Props | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **RC-CFT-01** | `FlowRow.classnames` | C3: `flow.intercepted == True` | `flow.intercepted = true` | `<tr>` có class `intercepted` | `should render FlowRow with intercepted class` |
| **RC-CFT-02** | `FlowRow.classnames` | C3: `flow.type === "http" && flow.request` vs `!flow.request` | HTTP flow có request vs không có request | Thêm class `has-request` khi True; không có khi False | `should toggle has-request class based on flow request` |
| **RC-CFT-03** | `FlowRow.classnames` | C3: `flow.type === "http" && flow.response` vs `!flow.response` | HTTP flow có response vs response rỗng | Thêm class `has-response` khi True; không có khi False | `should toggle has-response class based on flow response` |
| **RC-CFT-04** | `FlowRow.onClick` | C2: Click vào button quickaction (`closest(".quickaction")`) | Target element nằm trong `.quickaction` | Return sớm, KHÔNG dispatch action chọn flow | `should not dispatch select when clicking quickaction` |
| **RC-CFT-05** | `FlowRow.onClick` | C2: Phím bổ trợ `e.ctrlKey == True` hoặc `e.metaKey == True` | Click chuột kèm giữ phím Ctrl / Meta | Dispatch `selectToggle(flow)` | `should dispatch selectToggle on ctrl or meta click` |
| **RC-CFT-06** | `FlowRow.onClick` | C2: Phím bổ trợ `e.shiftKey == True` | Click chuột kèm giữ phím Shift | Dispatch `selectRange(flow)` | `should dispatch selectRange on shift click` |
| **RC-CFT-07** | `FlowRow.onClick` | C2: Click thông thường (Không giữ Ctrl / Shift / Meta) | Click chuột trái thông thường | Dispatch `select([flow])` | `should dispatch select on normal click` |
| **RC-CFT-08** | `Button` | C2: `disabled == True` (Vô hiệu hóa button) | `disabled={true}`, user bấm click | `onClick` KHÔNG được gọi; thuộc tính disabled hiện diện | `should not trigger onClick when Button is disabled` |
| **RC-CFT-09** | `Button` | C2: `disabled == False` (Button kích hoạt) | `disabled={false}`, user bấm click | `onClick` được gọi chính xác 1 lần | `should trigger onClick when Button is enabled` |
| **RC-CFT-10** | `Button` | C2: `icon` có giá trị vs `icon` rỗng | Truyền `icon="settings"` vs không truyền icon | Render icon SVG/glyph khi có; không render khi rỗng | `should render icon conditionally when provided` |
| **RC-CFT-11** | `Dropdown` | C2: Trạng thái `open == False` vs `open == True` | Click mở dropdown | Khi đóng không có `dropdown-menu`; khi mở xuất hiện `ul.is-open` | `should toggle dropdown-menu visibility on click` |
| **RC-CFT-12** | `Dropdown` | C2: Bấm click ngoài dropdown (`document.click`) | Click ngoài phần tử dropdown | Đóng dropdown, loại bỏ `ul.is-open` | `should close dropdown when clicking outside` |
| **RC-CFT-13** | `Dropdown.MenuItem` | C2: Click vào menu item | Click thẻ `<a>` MenuItem | Gọi `e.preventDefault()` và kích hoạt callback `onClick` | `should trigger onClick on MenuItem click` |
| **RC-CFT-14** | `MenuToggle` | C2: `checked={value}` (True vs False) | Checkbox toggle với `value={true}` vs `false` | Input checkbox có thuộc tính `checked` tương ứng | `should render checkbox with correct checked state` |
| **RC-CFT-15** | `EventlogToggle` | C2: Click thay đổi trạng thái event log | User tick/untick checkbox Event Log | Dispatch `toggleVisibility()` từ `eventLogActions` | `should dispatch toggleVisibility on EventlogToggle change` |
| **RC-CFT-16** | `EventList.LogIcon` | C2: Phân nhánh icon theo `event.level` | Log level `web`, `warn`, `error`, `debug`, `info` | Render đúng icon tương ứng (`browser`, `warning`, `error`, `debug`, `info`) | `should render correct icon for each log level` |
| **RC-CFT-17** | `FlowView.Error` | C2: Hiển thị error message và formatted timestamp | Flow có thuộc tính `error = { msg: "Connection killed", timestamp: 1600000000 }` | Hiển thị thông điệp lỗi và ngày giờ | `should render error message and timestamp` |
| **RC-CFT-18** | `FlowView.Comment` | C2: Chỉnh sửa comment qua `onEditDone` | User sửa comment thành `"New review note"` | Dispatch `flowActions.update(flow, { comment: "New review note" })` | `should dispatch flow update on comment edit done` |
