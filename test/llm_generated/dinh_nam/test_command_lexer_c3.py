"""
LLM Generated Test Suite for mitmproxy.command_lexer (Vùng C - Đỗ Đình Nam)
Mục tiêu kiểm thử: Phân tích điều kiện nguyên tử C3 và nhánh C2 cho Lexer tách lệnh.
Quy tắc lưu: test/llm_generated/dinh_nam/test_command_lexer_c3.py
"""
import pyparsing
import pytest
from mitmproxy import command_lexer


class TestCommandLexerC3:
    """
    Kiểm thử chuyên sâu C2 & C3 cho module command_lexer:
    - Hàm quote(): Bao phủ 100% nhánh C2 và các điều kiện nguyên tử Boolean
    - Hàm unquote(): Ma trận chân trị đầy đủ C3 cho 3 điều kiện nguyên tử
    - expr: Phân tích cú pháp ZeroOrMore cho token, quoted strings và khoảng trắng
    - PartialQuotedString: Phân tích cú pháp chuỗi nháy đơn/kép kết thúc hoặc EOF
    """

    # -------------------------------------------------------------------------
    # 1. BẢNG KIỂM TRA ĐIỀU KIỆN NGUYÊN TỬ C3 CHO HÀM quote()
    # Nhánh 1: if val and all(char not in val for char in "'\" \\r\\n\\t"):
    # Nhánh 2: if '"' not in val:
    # Nhánh 3: if "'" not in val:
    # Nhánh 4: return '"' + val.replace('"', r"\\x22") + '"'
    # -------------------------------------------------------------------------
    @pytest.mark.parametrize(
        "val, expected, test_id, description",
        [
            # Case 1: Chuỗi rỗng (val=False) -> Rẽ sang nhánh 2 -> '"' not in val -> bọc ""
            ("", '""', "TC-QUOTE-01", "Chuỗi rỗng (val falsy)"),
            # Case 2: Chuỗi ký tự an toàn không chứa ký tự đặc biệt -> Nhánh 1 True -> trả về nguyên mẫu
            ("regular_command", "regular_command", "TC-QUOTE-02", "Chuỗi thường không dấu cách/nháy"),
            # Case 3: Chứa dấu cách -> Nhánh 1 False, Nhánh 2 True ('"' not in val) -> bọc ""
            ("hello world", '"hello world"', "TC-QUOTE-03", "Chứa dấu cách -> bọc dấu nháy kép"),
            # Case 4: Chứa tab / newline -> Nhánh 1 False, Nhánh 2 True -> bọc ""
            ("line1\nline2", '"line1\nline2"', "TC-QUOTE-04", "Chứa newline -> bọc dấu nháy kép"),
            # Case 5: Chứa dấu nháy kép, không có nháy đơn -> Nhánh 1 False, Nhánh 2 False, Nhánh 3 True -> bọc ''
            ('say "hello"', "'say \"hello\"'", "TC-QUOTE-05", "Chứa nháy kép -> bọc dấu nháy đơn"),
            # Case 6: Chứa cả nháy kép và nháy đơn -> Nhánh 1,2,3 đều False -> Nhánh 4 (escape \\x22)
            ("""it's a "test" """, '"it\'s a \\x22test\\x22 "', "TC-QUOTE-06", "Chứa cả 2 loại nháy -> escape \\x22"),
        ],
    )
    def test_quote_atomic_conditions(self, val, expected, test_id, description):
        """Kiểm thử độ bao phủ nhánh C2 và điều kiện C3 cho command_lexer.quote()."""
        result = command_lexer.quote(val)
        assert result == expected, f"{test_id} ({description}): Kỳ vọng {expected}, nhận {result}"

    # -------------------------------------------------------------------------
    # 2. MA TRẬN ĐIỀU KIỆN NGUYÊN TỬ C3 CHO HÀM unquote()
    # Biểu thức: if len(x) > 1 and x[0] in "'\"" and x[0] == x[-1]:
    # Điều kiện nguyên tử:
    #   C1: len(x) > 1
    #   C2: x[0] in "'\""
    #   C3: x[0] == x[-1]
    # -------------------------------------------------------------------------
    @pytest.mark.parametrize(
        "input_str, expected, test_id, c1, c2, c3",
        [
            # Case 1: len <= 1 (C1=False)
            ("", "", "TC-UNQ-01", False, False, False),
            ("'", "'", "TC-UNQ-02", False, True, True),
            ('"', '"', "TC-UNQ-03", False, True, True),
            ("a", "a", "TC-UNQ-04", False, False, False),
            # Case 2: len > 1 nhưng không bắt đầu bằng nháy (C1=True, C2=False)
            ("hello", "hello", "TC-UNQ-05", True, False, False),
            ("hello'", "hello'", "TC-UNQ-06", True, False, False),
            # Case 3: len > 1, bắt đầu bằng nháy nhưng kết thúc khác loại nháy (C1=True, C2=True, C3=False)
            ("'hello\"", "'hello\"", "TC-UNQ-07", True, True, False),
            ('"hello\'', '"hello\'', "TC-UNQ-08", True, True, False),
            ("'hello", "'hello", "TC-UNQ-09", True, True, False),
            # Case 4: Cả 3 điều kiện đều True với nháy đơn (C1=True, C2=True, C3=True)
            ("'hello'", "hello", "TC-UNQ-10", True, True, True),
            ("''", "", "TC-UNQ-11", True, True, True),
            # Case 5: Cả 3 điều kiện đều True với nháy kép (C1=True, C2=True, C3=True)
            ('"mitmproxy"', "mitmproxy", "TC-UNQ-12", True, True, True),
            ('""', "", "TC-UNQ-13", True, True, True),
        ],
    )
    def test_unquote_atomic_conditions(self, input_str, expected, test_id, c1, c2, c3):
        """Kiểm thử bảng chân trị nguyên tử C3 cho command_lexer.unquote()."""
        result = command_lexer.unquote(input_str)
        assert result == expected, f"{test_id} [C1={c1}, C2={c2}, C3={c3}]: Kỳ vọng {expected}, nhận {result}"

    # -------------------------------------------------------------------------
    # 3. KIỂM THỬ PHÂN TÍCH CÚ PHÁP VỚI expr VÀ PartialQuotedString
    # -------------------------------------------------------------------------
    def test_expr_parse_string(self):
        """Kiểm thử việc bóc tách câu lệnh thành chuỗi token qua expr."""
        res = list(command_lexer.expr.parse_string("set mode transparent", parse_all=True))
        assert res == ["set", " ", "mode", " ", "transparent"]

        res_quoted = list(command_lexer.expr.parse_string('set title "my proxy"', parse_all=True))
        assert res_quoted == ["set", " ", "title", " ", '"my proxy"']

    def test_partial_quoted_string_edge_cases(self):
        """Kiểm tra biên cho chuỗi trích dẫn dở dang / chưa đóng nháy."""
        # Unclosed double quote
        res = command_lexer.PartialQuotedString.parse_string('"unclosed string', parse_all=True)[0]
        assert res == '"unclosed string'

        # Unclosed single quote
        res_single = command_lexer.PartialQuotedString.parse_string("'unclosed single", parse_all=True)[0]
        assert res_single == "'unclosed single"
