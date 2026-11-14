# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `web/src/js/ducks/flows/index.ts` (Redux Reducer, Actions & Thunks)
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing cho Redux/Jest.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Reducer / Thunk | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FL-CFT-01** | `flowsReducer` | Nhánh C2 `default`: Action type không nhận diện | `state = undefined`, action `{ type: "UNKNOWN" }` | Trả về `defaultState` | `should return initial state on unknown action` |
| **FL-CFT-02** | `flowsReducer` | C2: `FLOWS_RECEIVE`: Khởi tạo danh sách flows ban đầu | Nạp mảng 2 flows `[f1, f2]` | Cập nhật `list`, `byId`, `view`, giữ lại selection hợp lệ | `should handle FLOWS_RECEIVE and initialize view` |
| **FL-CFT-03** | `flowsReducer` | C2: `FLOWS_ADD` - C3: `state._listIndex.has(flow.id) == True` | Flow ID đã tồn tại trong state (WebSocket/HTTP race) | Bỏ qua không thêm lại, trả về `state` nguyên bản | `should ignore FLOWS_ADD if flow already exists` |
| **FL-CFT-04** | `flowsReducer` | C2: `FLOWS_ADD` - C3: Filter search `true` hoặc `undefined` | Thêm flow mới khi không lọc hoặc khớp tìm kiếm | Flow được thêm vào cả `list` và `view` | `should add flow to list and view when search filter matches` |
| **FL-CFT-05** | `flowsReducer` | C2: `FLOWS_ADD` - C3: Filter search `false` | Thêm flow mới không khớp bộ lọc tìm kiếm | Flow chỉ thêm vào `list`, KHÔNG vào `view` | `should add flow to list only when search filter fails` |
| **FL-CFT-06** | `flowsReducer` | C2: `FLOWS_ADD` - C2: `orderReversed == True` (Không sort) | `orderReversed=true`, thêm flow vào view | Flow mới được chèn vào đầu view (`index 0`) | `should insert at index 0 when orderReversed is true` |
| **FL-CFT-07** | `flowsReducer` | C2: `FLOWS_ADD` - C2: `orderReversed == False` | `orderReversed=false`, thêm flow vào view | Flow mới được chèn vào cuối view (`view.length`) | `should insert at end of view when orderReversed is false` |
| **FL-CFT-08** | `flowsReducer` | C2: `FLOWS_ADD` - C3: `matching_filters[Highlight] == True` | Thêm flow khớp filter highlight | `highlightedIds` thêm ID của flow mới | `should add flow id to highlightedIds on add` |
| **FL-CFT-09** | `flowsReducer` | C2: `FLOWS_UPDATE` - C2: `listPos !== undefined` vs `undefined` | Update flow đã có trong list vs flow mới (race) | Thay thế item tại vị trí cũ hoặc push vào cuối list | `should update existing flow in list or push on race` |
| **FL-CFT-10** | `flowsReducer` | C2: `FLOWS_UPDATE` - C3: `hasNewFlow && !hasOldFlow` (Vào view) | Flow cũ ngoài view nay khớp search filter | Gọi `insertViewItem`, flow xuất hiện trong view | `should insert into view when flow newly matches filter` |
| **FL-CFT-11** | `flowsReducer` | C2: `FLOWS_UPDATE` - C3: `!hasNewFlow && hasOldFlow` (Rời view) | Flow cũ trong view nay không còn khớp search filter | Gọi `removeViewItemAt`, loại flow khỏi view | `should remove from view when flow no longer matches filter` |
| **FL-CFT-12** | `flowsReducer` | C2: `FLOWS_UPDATE` - C3: `hasNewFlow && hasOldFlow` (Cập nhật) | Flow giữ nguyên trạng thái hiển thị trong view | Gọi `updateViewItem`, cập nhật nội dung flow trong view | `should update flow position/content within view` |
| **FL-CFT-13** | `flowsReducer` | C2: `FLOWS_UPDATE` - C2: `selectedIds.has(flow.id) == True` | Cập nhật flow đang được người dùng chọn | Cập nhật reference flow mới trong `selected` | `should update flow reference in selected array` |
| **FL-CFT-14** | `flowsReducer` | C2: `FLOWS_UPDATE` - C2: Toggle Highlight True vs False | Flow mất trạng thái highlight | Loại bỏ flow ID khỏi `highlightedIds` | `should remove flow from highlightedIds when highlight filter fails` |
| **FL-CFT-15** | `flowsReducer` | C2: `FLOWS_REMOVE` - C2: `listPos === undefined` | Xóa flow ID không tồn tại | Return `state` nguyên bản | `should ignore FLOWS_REMOVE if flow does not exist` |
| **FL-CFT-16** | `flowsReducer` | C2: `FLOWS_REMOVE` - C3: Flow đang được chọn duy nhất (`selected.length == 1`) | Xóa flow duy nhất đang chọn | Chọn flow liền kề kế tiếp làm fallback | `should select fallback adjacent flow when single selected is removed` |
| **FL-CFT-17** | `flowsReducer` | C2: `FLOWS_FILTER_UPDATE` - `FilterName.Search` (`matching_flow_ids == null`) | Reset search filter về `null` | Khôi phục toàn bộ `state.list` vào `view` | `should restore all flows to view when search filter is null` |
| **FL-CFT-18** | `flowsReducer` | C2: `FLOWS_FILTER_UPDATE` - `FilterName.Highlight` | Danh sách ID highlight `["flow1"]` | Gán `highlightedIds = new Set(["flow1"])` | `should update highlightedIds on FilterName.Highlight` |
| **FL-CFT-19** | `flowsReducer` | C2: `setSort` - C2: `sort.column` có giá trị vs không có | Sắp xếp theo column vs hủy sắp xếp (restore list order) | View được sắp xếp theo hàm sort hoặc trả về thứ tự ban đầu | `should sort view by column or restore list order` |
| **FL-CFT-20** | `flowsReducer` | C2: `OPTIONS_UPDATE` - C2: `view_order_reversed` | Option `view_order_reversed` thay đổi | Cập nhật cờ `orderReversed: boolean` | `should update orderReversed from options` |
| **FL-CFT-21** | `selectRelative` | C2: Chưa chọn item nào (`currentSelectionIndex === undefined`) | `shift = -1` (chọn đầu danh sách) vs `shift = 1` | Chọn index 0 khi `shift < 0` hoặc index cuối khi `shift > 0` | `should select minIndex or maxIndex when nothing is selected` |
| **FL-CFT-22** | `selectRelative` | C2: Đang chọn item, shift vượt biên | Đang chọn index 0, `shift = -5` | Clamp về index 0, không ra ngoài biên mảng | `should clamp selection index within bounds` |
| **FL-CFT-23** | `selectToggle` | C2: Flow đã chọn vs chưa chọn | Toggle flow đang chọn vs chưa chọn | Bỏ chọn nếu đã có; thêm vào `selected` nếu chưa có | `should toggle flow selection in and out of array` |
| **FL-CFT-24** | `selectRange` | C2: `thisIndex <= prevIndex` vs `thisIndex > prevIndex` | Shift-click ngược chiều vs xuôi chiều | Slice từ `thisIndex` đến `prevIndex` hoặc ngược lại | `should select range of flows forwards and backwards` |
