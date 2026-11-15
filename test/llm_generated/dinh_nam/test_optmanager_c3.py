"""
LLM Generated Test Suite for mitmproxy.optmanager (Vùng C - Đỗ Đình Nam)
Mục tiêu kiểm thử: Phân tích điều kiện phân nhánh C2 và điều kiện nguyên tử C3 cho Quản lý Cấu hình.
Quy tắc lưu: test/llm_generated/dinh_nam/test_optmanager_c3.py
"""
from collections.abc import Sequence
import pytest
from mitmproxy import exceptions
from mitmproxy import optmanager


class DummyOptions(optmanager.OptManager):
    def __init__(self):
        super().__init__()
        self.add_option("mode", str, "regular", "Proxy mode")
        self.add_option("port", int, 8080, "Proxy port")
        self.add_option("ssl_insecure", bool, False, "Bypass SSL verification")
        self.add_option("allowed_hosts", Sequence[str], [], "List of allowed domains")


class TestOptManagerC3:
    """
    Kiểm thử chuyên sâu C2 & C3 cho OptManager:
    - Điều kiện kiểm tra kiểu dữ liệu (Type checking condition matrix)
    - Cơ chế Rollback khi có lỗi cập nhật tùy chọn (Transaction rollback)
    - Cơ chế đăng ký và kích hoạt subscribe hook khi giá trị thay đổi
    """

    @pytest.fixture
    def opts(self):
        return DummyOptions()

    # -------------------------------------------------------------------------
    # 1. BẢNG KIỂM TRA ĐIỀU KIỆN C3: CẬP NHẬT GIÁ TRỊ VÀ KIỂM TRA KIỂU
    # Biểu thức kiểm tra hợp lệ:
    # C1: option_name in self._options (tên tùy chọn tồn tại)
    # C2: isinstance(value, expected_type) or can_coerce(value) (kiểu hợp lệ)
    # C3: value != old_value (giá trị có sự thay đổi để trigger event)
    # -------------------------------------------------------------------------
    @pytest.mark.parametrize(
        "opt_name, new_val, expect_success, test_id",
        [
            ("port", 9090, True, "TC-OPT-01: C1=1, C2=1, C3=1 (Đổi port int hợp lệ)"),
            ("port", 8080, True, "TC-OPT-02: C1=1, C2=1, C3=0 (Giá trị không đổi)"),
            ("port", "not_a_number", False, "TC-OPT-03: C1=1, C2=0 (Sai kiểu dữ liệu)"),
            ("non_existent_key", 123, False, "TC-OPT-04: C1=0 (Tùy chọn không tồn tại)"),
            ("ssl_insecure", True, True, "TC-OPT-05: C1=1, C2=1, C3=1 (Đổi boolean)"),
        ],
    )
    def test_option_update_conditions(self, opts, opt_name, new_val, expect_success, test_id):
        if expect_success:
            opts.update(**{opt_name: new_val})
            assert getattr(opts, opt_name) == new_val
        else:
            with pytest.raises((exceptions.OptionsError, KeyError, TypeError, ValueError)):
                opts.update(**{opt_name: new_val})

    # -------------------------------------------------------------------------
    # 2. KIỂM THỬ ROLLBACK KHI CẬP NHẬT NHIỀU TÙY CHỌN (ATOMIC UPDATE)
    # Nếu trong quá trình cập nhật có lỗi OptionsError, toàn bộ phải rollback về ban đầu
    # -------------------------------------------------------------------------
    def test_atomic_update_rollback(self, opts):
        """Đảm bảo tính nguyên tử: lỗi OptionsError kích hoạt rollback hoàn nguyên trạng thái."""
        initial_port = opts.port
        initial_mode = opts.mode

        def fail_on_transparent(*args, **kwargs):
            if getattr(opts, "mode", None) == "transparent":
                raise exceptions.OptionsError("Mode transparent không hợp lệ trong cấu hình hiện tại")

        opts.changed.connect(fail_on_transparent)

        with pytest.raises(exceptions.OptionsError):
            opts.update(mode="transparent")

        # Sau khi bắt ngoại lệ, mode phải được hoàn nguyên về ban đầu
        assert opts.mode == initial_mode, "Mode phải rollback khi có lỗi OptionsError"
        assert opts.port == initial_port, "Port không bị ảnh hưởng"

    # -------------------------------------------------------------------------
    # 3. KIỂM THỬ SUBSCRIBE HOOK KHI THAY ĐỔI TÙY CHỌN
    # -------------------------------------------------------------------------
    def test_subscribe_callback_triggered(self, opts):
        changed_options = []

        def on_change(*args, **kwargs):
            updated = kwargs.get("updated", set())
            changed_options.extend(updated)

        opts.changed.connect(on_change)
        opts.update(port=8888)

        assert "port" in changed_options, "Callback phải nhận diện được key vừa thay đổi"
