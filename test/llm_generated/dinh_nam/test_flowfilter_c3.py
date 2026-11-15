"""
LLM Generated Test Suite for mitmproxy.flowfilter (Vùng C - Đỗ Đình Nam)
Mục tiêu kiểm thử: Đạt độ bao phủ phân nhánh C2 (Branch Coverage) và bao phủ điều kiện nguyên tử C3 (Condition Coverage).
Quy tắc lưu: test/llm_generated/dinh_nam/test_flowfilter_c3.py
"""
import pytest
from mitmproxy import flowfilter
from mitmproxy.test import tflow


class TestFlowFilterC3:
    """
    Kiểm thử chuyên sâu C2 & C3 cho module flowfilter.
    Tập trung vào phân rã các biểu thức logic phức tạp:
    - AND logic: expr1 & expr2 (hoặc chuỗi phân cách space)
    - OR logic: expr1 | expr2
    - NOT logic: !expr
    - Regex matching, status codes, methods, domain filters.
    """

    @pytest.fixture
    def sample_http_flow(self):
        f = tflow.tflow(resp=True)
        f.request.method = "POST"
        f.request.host = "api.example.com"
        f.request.path = "/v1/users/login"
        f.response.status_code = 200
        f.response.headers["content-type"] = "application/json"
        return f

    # -------------------------------------------------------------------------
    # 1. KIỂM THỬ ĐIỀU KIỆN NGUYÊN TỬ C3 CHO TOÁN TỬ LOGIC (AND / OR / NOT)
    # -------------------------------------------------------------------------
    @pytest.mark.parametrize(
        "filter_str, expected_match, test_id, truth_values",
        [
            # Biểu thức: ~m POST & ~c 200
            # Condition A: method == POST
            # Condition B: status_code == 200
            # A=True, B=True => Match=True
            ("~m POST ~c 200", True, "TC-C3-AND-01", "A=1, B=1"),
            # A=True, B=False (~c 404) => Match=False
            ("~m POST ~c 404", False, "TC-C3-AND-02", "A=1, B=0"),
            # A=False (~m GET), B=True => Match=False
            ("~m GET ~c 200", False, "TC-C3-AND-03", "A=0, B=1"),
            # A=False (~m GET), B=False (~c 500) => Match=False
            ("~m GET ~c 500", False, "TC-C3-AND-04", "A=0, B=0"),

            # Biểu thức OR: ~m GET | ~c 200
            # Condition A: method == GET
            # Condition B: status_code == 200
            # A=False, B=True => Match=True
            ("~m GET | ~c 200", True, "TC-C3-OR-01", "A=0, B=1"),
            # A=True (~m POST), B=False (~c 404) => Match=True
            ("~m POST | ~c 404", True, "TC-C3-OR-02", "A=1, B=0"),
            # A=False (~m PUT), B=False (~c 500) => Match=False
            ("~m PUT | ~c 500", False, "TC-C3-OR-03", "A=0, B=0"),
            # A=True (~m POST), B=True (~c 200) => Match=True
            ("~m POST | ~c 200", True, "TC-C3-OR-04", "A=1, B=1"),

            # Biểu thức NOT kết hợp: ! (~m GET) & ~d "api.example.com"
            # C1: !(method == GET) -> True
            # C2: domain matches api.example.com -> True
            ("!~m GET ~d api.example.com", True, "TC-C3-NOT-01", "C1=1, C2=1"),
            ("!~m POST ~d api.example.com", False, "TC-C3-NOT-02", "C1=0, C2=1"),
        ],
    )
    def test_flowfilter_atomic_conditions(self, sample_http_flow, filter_str, expected_match, test_id, truth_values):
        filt = flowfilter.parse(filter_str)
        assert filt is not None, f"Không thể parse filter: {filter_str} ({test_id})"
        actual_match = flowfilter.match(filt, sample_http_flow)
        assert actual_match == expected_match, (
            f"Lỗi tại {test_id} [{truth_values}]: Kỳ vọng {expected_match} nhưng nhận {actual_match}"
        )

    # -------------------------------------------------------------------------
    # 2. KIỂM THỬ CÁC ĐIỀU KIỆN BIÊN VÀ TRƯỜNG HỢP NGOẠI LỆ (EDGE & ERROR CASES)
    # -------------------------------------------------------------------------
    def test_filter_none_and_empty_string(self, sample_http_flow):
        """Khi flt là None, match() phải trả về True (match all). Khi chuỗi rỗng parse() ném ValueError."""
        assert flowfilter.match(None, sample_http_flow) is True
        with pytest.raises(ValueError, match="Empty filter"):
            flowfilter.parse("")

    def test_filter_syntax_error(self):
        """Cú pháp sai phải ném ngoại lệ ValueError rõ ràng."""
        invalid_patterns = ["~", "~b", "(unclosed parenthesis", "~h ["]
        for p in invalid_patterns:
            with pytest.raises(ValueError):
                flowfilter.parse(p)

    def test_filter_flow_without_response(self):
        """Kiểm tra điều kiện khi flow chưa có response (~s không được crash)."""
        f_no_resp = tflow.tflow(resp=False)
        filt = flowfilter.parse("~s")  # ~s: has response
        assert flowfilter.match(filt, f_no_resp) is False

        filt_no_resp = flowfilter.parse("!~s")
        assert flowfilter.match(filt_no_resp, f_no_resp) is True

    def test_filter_domain_and_path_regex(self, sample_http_flow):
        """Bao phủ regex biên cho domain và path."""
        filt = flowfilter.parse(r"~u /v1/users/.*")
        assert flowfilter.match(filt, sample_http_flow) is True

        filt_neg = flowfilter.parse(r"~u /v2/.*")
        assert flowfilter.match(filt_neg, sample_http_flow) is False
