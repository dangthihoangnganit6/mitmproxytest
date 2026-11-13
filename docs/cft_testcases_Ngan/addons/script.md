# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.script.Script` & `mitmproxy.script.concurrent`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SC-CFT-01** | `load_script` | C2: Script hợp lệ, nạp thành công | File script `.py` hợp lệ trên đĩa | Trả về module `m` có thuộc tính `name` | `test_load_script_success` |
| **SC-CFT-02** | `load_script` | C2: `except ImportError` (Môi trường binary `sys.frozen == True`) | File import module không tồn tại, mock `sys.frozen=True` | Thêm ghi chú hướng dẫn cài đặt từ PyPI vào `e.msg`, log error, trả về `None` | `test_load_script_import_error_frozen` |
| **SC-CFT-03** | `load_script` | C2: `except Exception` (Lỗi cú pháp `SyntaxError`) | File script chứa cú pháp Python sai | Bắt exception qua `script_error_handler`, log error, trả về `None` | `test_load_script_syntax_error` |
| **SC-CFT-04** | `Script.__init__` | C2: File không tồn tại `not os.path.isfile(fullpath)` | Đường dẫn script không tồn tại | Ném ngoại lệ `exceptions.OptionsError("No such script")` | `test_script_init_file_not_found` |
| **SC-CFT-05** | `Script.__init__` | C2: `reload == True` (Khởi tạo watcher async) | Khởi tạo với cờ `reload=True` | Tạo task `self.reloadtask` chạy watcher | `test_script_init_with_reload_watcher` |
| **SC-CFT-06** | `Script.__init__` | C2: `reload == False` (Nạp trực tiếp một lần) | Khởi tạo với cờ `reload=False` | `reloadtask = None`, gọi trực tiếp `self.loadscript()` | `test_script_init_without_reload` |
| **SC-CFT-07** | `Script.done` | C2: `if self.reloadtask:` có task chạy | Task watcher đang chạy trong background | Hủy bỏ task watcher (`self.reloadtask.cancel()`) | `test_script_done_cancels_watcher` |
| **SC-CFT-08** | `Script.loadscript` | C2: `if self.ns:` đã có addon nạp trước đó | Reload script đã có module cũ `self.ns` | Hủy đăng ký addon cũ khỏi master trước khi nạp mới | `test_script_loadscript_unregisters_old_module` |
| **SC-CFT-09** | `Script.loadscript` | C2: Lỗi runtime trong hook `configure` của script | Script ném ngoại lệ trong hàm `configure()` | Gọi `script_error_handler`, không làm crash master | `test_script_loadscript_configure_error_handled` |
| **SC-CFT-10** | `Script.loadscript` | C2: `if self.is_running:` (Script được nạp khi mitmproxy đang chạy) | `self.is_running = True` khi reload script | Kích hoạt sự kiện `RunningHook` lên script mới | `test_script_loadscript_invokes_running_hook_if_active` |
| **SC-CFT-11** | `Script.watcher` | C2: File script bị xóa `except FileNotFoundError` | Xóa file script trên đĩa trong khi watcher đang chạy | Log info loại bỏ script, tự động xóa script khỏi `ctx.options.scripts` và kết thúc loop | `test_script_watcher_removes_deleted_script` |
| **SC-CFT-12** | `Script.watcher` | C2: `mtime > last_mtime` (File được chỉnh sửa) | Cập nhật `mtime` của file script | Gọi `self.loadscript()`, cập nhật `last_mtime` mới | `test_script_watcher_reloads_on_mtime_increase` |
| **SC-CFT-13** | `ScriptLoader.script_run` | C2: `not os.path.isfile(path)` | Đường dẫn script không tồn tại | Ghi log error, kết thúc không chạy | `test_script_loader_run_missing_file` |
| **SC-CFT-14** | `ScriptLoader.script_run` | C2: Script hợp lệ, mô phỏng event sequence | Chạy script trên 1 `HTTPFlow` | Kích hoạt đầy đủ chuỗi lifecycle (`ConfigureHook`, `RunningHook`, `request`, `response`) | `test_script_loader_run_simulates_events` |
| **SC-CFT-15** | `ScriptLoader.configure` | C2: Trùng lặp script `scripts.count(s) > 1` | `ctx.options.scripts = ["addon.py", "addon.py"]` | Ném ngoại lệ `exceptions.OptionsError("Duplicate script")` | `test_script_loader_configure_duplicate_raises` |
| **SC-CFT-16** | `ScriptLoader.configure` | C2: Script bị loại bỏ khỏi cấu hình | Danh sách mới loại bỏ `script_old.py` | Hủy đăng ký addon khỏi master, loại bỏ khỏi `self.addons` | `test_script_loader_configure_unloads_removed` |
| **SC-CFT-17** | `ScriptLoader.configure` | C2: Thay đổi thứ tự script có sẵn (Không khởi tạo lại) | Đổi vị trí `[s1, s2]` sang `[s2, s1]` | Giữ nguyên đối tượng `Script` cũ, chỉ sắp xếp lại thứ tự | `test_script_loader_configure_reorders_existing` |
| **SC-CFT-18** | `concurrent` | C2: Decorator trên method bị cấm (`load` / `configure`) | Đánh dấu `@concurrent` trên hàm `load` | Ném ngoại lệ `NotImplementedError` | `test_concurrent_forbidden_hook_raises` |
| **SC-CFT-19** | `concurrent` | C2: Decorator trên hàm đồng bộ (`sync function`) | Hàm xử lý flow thông thường (synchronous) | Chạy song song trong thread executor | `test_concurrent_sync_function_execution` |
| **SC-CFT-20** | `concurrent` | C2: Decorator trên hàm bất đồng bộ (`async def coroutine`) | Hàm xử lý flow dạng async coroutine | Tạo event loop độc lập và chạy hoàn thành coroutine | `test_concurrent_async_function_execution` |
