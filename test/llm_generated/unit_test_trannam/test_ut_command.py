"""LLM-generated unit tests: mitmproxy/command.py, command_lexer.py, types.py.

Scope: command processing core.
Run from repository root:
    uv run pytest -q test/llm_generated/unit_test_trannam/test_ut_command.py
"""
from __future__ import annotations

import io
import os
from collections.abc import Sequence

import pytest

import mitmproxy.types
from mitmproxy import command
from mitmproxy import command_lexer
from mitmproxy import exceptions
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# ---------------------------------------------------------------------------
# command_lexer.py
# ---------------------------------------------------------------------------


class TestCommandLexer:
    @pytest.mark.parametrize(
        ("val", "expected"),
        [
            ("abc", "abc"),
            ("a b", '"a b"'),
            ('a"b', "'a\"b'"),
            ('a"b\'c', '"a\\x22b\'c"'),
            ("", '""'),
        ],
    )
    def test_quote(self, val, expected):
        assert command_lexer.quote(val) == expected

    @pytest.mark.parametrize(
        ("val", "expected"),
        [
            ("abc", "abc"),
            ('"abc"', "abc"),
            ("'abc'", "abc"),
            ('"a', '"a'),  # unterminated quote is not unquoted
            ("x", "x"),
        ],
    )
    def test_unquote(self, val, expected):
        assert command_lexer.unquote(val) == expected

    def test_quote_unquote_roundtrip(self):
        for s in ["plain", "with space", 'with"quote', "with'quote"]:
            assert command_lexer.unquote(command_lexer.quote(s)) == s

    def test_expr_parses_tokens(self):
        parts = command_lexer.expr.parse_string('cmd "arg with space" tail', parse_all=True)
        assert [p for p in parts] == ["cmd", " ", '"arg with space"', " ", "tail"]


# ---------------------------------------------------------------------------
# types.py
# ---------------------------------------------------------------------------


def _tm():
    return mitmproxy.types.CommandTypes


class TestTypes:
    @pytest.mark.parametrize(
        ("typ", "raw", "expected"),
        [
            (bool, "true", True),
            (bool, "false", False),
            (str, "hello", "hello"),
            (str, "a\\nb", "a\nb"),
            (str, "\\x41", "A"),
            (int, "42", 42),
            (int, "-7", -7),
            (bytes, "abc", b"abc"),
        ],
    )
    def test_parse_scalars(self, typ, raw, expected):
        assert _tm().get(typ).parse(None, typ, raw) == expected

    def test_bool_parse_invalid(self):
        with pytest.raises(ValueError):
            _tm().get(bool).parse(None, bool, "yes")

    def test_int_parse_invalid(self):
        with pytest.raises(ValueError):
            _tm().get(int).parse(None, int, "abc")

    def test_str_is_valid(self):
        t = _tm().get(str)
        assert t.is_valid(None, str, "x") is True
        assert t.is_valid(None, str, 1) is False

    def test_unknown_type_not_registered(self):
        # _UnknownType exists but is intentionally not in CommandTypes.
        assert _tm().get(mitmproxy.types.Unknown) is None
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            with pytest.raises(exceptions.CommandError):
                command.parsearg(cm, "x", mitmproxy.types.Unknown)

    def test_path_type_parse_and_valid(self):
        t = _tm().get(mitmproxy.types.Path)
        assert t.parse(None, mitmproxy.types.Path, "~/x") == os.path.expanduser("~/x")
        assert t.is_valid(None, mitmproxy.types.Path, "x") is True
        assert t.is_valid(None, mitmproxy.types.Path, b"x") is False

    def test_path_completion(self, tmp_path):
        (tmp_path / "afile").write_text("x")
        (tmp_path / "adir").mkdir()
        t = _tm().get(mitmproxy.types.Path)
        comps = t.completion(None, mitmproxy.types.Path, str(tmp_path))
        assert any(c.endswith("afile") for c in comps)
        assert any(c.endswith("adir/") for c in comps)
        # non-matching prefix falls back to the input itself
        assert t.completion(None, mitmproxy.types.Path, str(tmp_path / "zzz")) == [
            str(tmp_path / "zzz")
        ]

    def test_strseq_parse_and_valid(self):
        t = _tm().get(Sequence[str])
        assert t.parse(None, None, "a, b ,c") == ["a", "b", "c"]
        assert t.is_valid(None, None, ["a", "b"]) is True
        assert t.is_valid(None, None, "a,b") is False
        assert t.is_valid(None, None, ["a", 1]) is False
        assert t.is_valid(None, None, 5) is False

    def test_cutspec_valid(self):
        t = _tm().get(mitmproxy.types.CutSpec)
        assert t.is_valid(None, None, "request.method,request.host") is True
        assert t.is_valid(None, None, "request.header[foo]") is True
        assert t.is_valid(None, None, "bogus.field") is False
        assert t.is_valid(None, None, 123) is False
        assert t.parse(None, None, "a,b") == ["a", "b"]

    def test_datatype_valid(self):
        t = _tm().get(mitmproxy.types.Data)
        assert t.is_valid(None, None, [["a", b"b"], ["c", "d"]]) is True
        assert t.is_valid(None, None, [["a", 1]]) is False
        # iterating a bare string yields str "cells", so it passes validation
        assert t.is_valid(None, None, "xy") is True
        assert t.is_valid(None, None, 5) is False

    def test_marker_parse(self):
        t = _tm().get(mitmproxy.types.Marker)
        assert t.parse(None, None, "true") == ":default:"
        assert t.parse(None, None, "false") == ""
        emoji = mitmproxy.types.ALL_MARKERS[2]
        assert t.parse(None, None, emoji) == emoji
        with pytest.raises(ValueError):
            t.parse(None, None, "not-a-marker")
        assert t.is_valid(None, None, "true") is True
        assert t.is_valid(None, None, "bogus") is False

    def test_cmdtype_parse_needs_registered_command(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)

            class A:
                @command.command("my.cmd")
                def my_cmd(self) -> None:
                    pass

            cm.collect_commands(A())
            t = _tm().get(mitmproxy.types.Cmd)
            assert t.parse(cm, mitmproxy.types.Cmd, "my.cmd") == "my.cmd"
            with pytest.raises(ValueError):
                t.parse(cm, mitmproxy.types.Cmd, "nope")
            assert t.is_valid(cm, None, "my.cmd") is True
            assert t.is_valid(cm, None, "nope") is False

    def test_flowtype_parse(self):
        import mitmproxy.flow

        f = tflow.tflow()

        class FakeManager:
            def call_strings(self, name, args):
                assert name == "view.flows.resolve"
                return [f]

            def execute(self, cmd):
                return ["a", "b"]

        ft = _tm().get(mitmproxy.flow.Flow)
        assert ft.parse(FakeManager(), None, "~all") is f
        assert ft.is_valid(FakeManager(), None, f) is True
        assert ft.is_valid(FakeManager(), None, "x") is False

        class EmptyManager(FakeManager):
            def call_strings(self, name, args):
                return []

        with pytest.raises(ValueError):
            ft.parse(EmptyManager(), None, "~all")

    def test_flowstype_parse(self):
        import mitmproxy.flow

        f = tflow.tflow()

        class FakeManager:
            def call_strings(self, name, args):
                return [f, f]

            def execute(self, cmd):
                return []

        ft = _tm().get(Sequence[mitmproxy.flow.Flow])
        assert ft.parse(FakeManager(), None, "~all") == [f, f]
        assert ft.is_valid(FakeManager(), None, [f]) is True
        assert ft.is_valid(FakeManager(), None, [f, "x"]) is False
        assert ft.is_valid(FakeManager(), None, "x") is False
        assert ft.is_valid(FakeManager(), None, 5) is False

    def test_choicetype(self):
        class FakeManager:
            def execute(self, cmd):
                return ["one", "two"]

        ch = mitmproxy.types.Choice("options.cmd")
        t = _tm().get(ch)
        assert t is not None
        assert t.parse(FakeManager(), ch, "one") == "one"
        with pytest.raises(ValueError):
            t.parse(FakeManager(), ch, "three")
        assert t.is_valid(FakeManager(), ch, "two") is True
        assert t.is_valid(FakeManager(), ch, "three") is False

        class BadManager:
            def execute(self, cmd):
                raise exceptions.CommandError("nope")

        assert t.is_valid(BadManager(), ch, "one") is False

    def test_typemanager_get(self):
        tm = _tm()
        assert isinstance(tm.get(bool), mitmproxy.types._BoolType)
        assert tm.get(None) is None
        assert tm.get(object) is None
        # instance lookup for Choice
        ch = mitmproxy.types.Choice("x")
        assert isinstance(tm.get(ch), mitmproxy.types._ChoiceType)


class TAddon:
    @command.command("cmd1")
    def cmd1(self, foo: str) -> str:
        """cmd1 help text"""
        return "ret " + foo

    @command.command("cmd2")
    def cmd2(self, foo: str) -> str:
        return 99  # type: ignore

    @command.command("cmd3")
    def cmd3(self, foo: int) -> int:
        return foo + 1

    @command.command("varargs")
    def varargs(self, one: str, *var: str) -> Sequence[str]:
        return [one, *var]

    @command.command("noret_ann")
    def noret_ann(self, x):
        return x


class Unsupported:
    pass


class TestCommandModule:
    def test_verify_arg_signature_ok_and_bad(self):
        def f(a: int, b: str = "x"):
            pass

        command.verify_arg_signature(f, [1], {})
        command.verify_arg_signature(f, [1, "y"], {})
        with pytest.raises(exceptions.CommandError, match="argument mismatch"):
            command.verify_arg_signature(f, [], {})
        with pytest.raises(exceptions.CommandError, match="argument mismatch"):
            command.verify_arg_signature(f, [1, "y"], {"b": "z"})

    def test_typename(self):
        assert command.typename(int) == "int"
        assert command.typename(str) == "str"
        with pytest.raises(exceptions.CommandError):
            command.typename(object)
        import inspect

        with pytest.raises(exceptions.CommandError):
            command.typename(inspect._empty)

    def test_command_parameter_str(self):
        import inspect

        p = command.CommandParameter("x", str)
        assert str(p) == "x"
        pv = command.CommandParameter("args", str, inspect.Parameter.VAR_POSITIONAL)
        assert str(pv) == "*args"

    def test_command_init_and_help(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            a = TAddon()
            c = command.Command(cm, "cmd1", a.cmd1)
            assert c.help == "cmd1 help text"
            assert c.signature_help() == "cmd1 foo -> str"
            assert [str(p) for p in c.parameters] == ["foo"]
            assert c.return_type is str
            c2 = command.Command(cm, "cmd2", a.cmd2)
            assert c2.help is None or isinstance(c2.help, str)

    def test_command_bad_annotation(self):
        class Bad:
            @command.command("bad")
            def bad(self, x: Unsupported) -> None:
                pass

        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            # unresolved string annotation -> unknown type -> CommandError
            with pytest.raises(exceptions.CommandError):
                command.Command(cm, "bad", Bad().bad)

    def test_command_call_and_prepare_args(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            a = TAddon()
            c = command.Command(cm, "cmd1", a.cmd1)
            assert c.call(["hello"]) == "ret hello"
            bound = c.prepare_args(["hi"])
            assert bound.arguments["foo"] == "hi"
            with pytest.raises(exceptions.CommandError):
                c.call([])
            with pytest.raises(exceptions.CommandError):
                c.call(["a", "b"])

    def test_command_call_return_type_mismatch(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            a = TAddon()
            c = command.Command(cm, "cmd2", a.cmd2)  # annotated -> str, returns int
            with pytest.raises(exceptions.CommandError, match="unexpected data"):
                c.call(["x"])

    def test_command_varargs(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            a = TAddon()
            c = command.Command(cm, "varargs", a.varargs)
            assert c.call(["one", "two", "three"]) == ["one", "two", "three"]

    def test_parse_result_namedtuple(self):
        pr = command.ParseResult("v", str, True)
        assert pr.value == "v" and pr.type is str and pr.valid is True

    def test_commandmanager_collect_and_call(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            a = TAddon()
            cm.collect_commands(a)
            assert "cmd1" in cm.commands
            assert "varargs" in cm.commands
            assert cm.call("cmd3", 5) == 6
            assert cm.call_strings("cmd1", ["yo"]) == "ret yo"
            with pytest.raises(exceptions.CommandError):
                cm.call("missing", )
            with pytest.raises(exceptions.CommandError):
                cm.call_strings("missing", [])

    def test_parse_partial_known_and_unknown(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            cm.collect_commands(TAddon())
            parts, next_params = cm.parse_partial("cmd1 foo")
            values = [(p.value, p.type, p.valid) for p in parts]
            assert ("cmd1", mitmproxy.types.Cmd, True) in values
            assert any(p.type == mitmproxy.types.Space for p in parts)
            # unknown command is still parsed as Cmd but invalid
            parts2, _ = cm.parse_partial("nope arg")
            assert parts2[0].type == mitmproxy.types.Cmd
            assert parts2[0].valid is False

    def test_execute(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            cm.collect_commands(TAddon())
            assert cm.execute("cmd1 hello") == "ret hello"
            assert cm.execute('cmd1 "a b"') == "ret a b"
            with pytest.raises(exceptions.CommandError):
                cm.execute("")
            with pytest.raises(exceptions.CommandError):
                cm.execute("missingcmd x")

    def test_dump(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            cm.collect_commands(TAddon())
            out = io.StringIO()
            cm.dump(out)
            text = out.getvalue()
            assert "cmd1" in text
            assert "# cmd1 help text" in text

    def test_parsearg(self):
        with taddons.context(loadcore=False) as tctx:
            cm = command.CommandManager(tctx.master)
            assert command.parsearg(cm, "true", bool) is True
            with pytest.raises(exceptions.CommandError):
                command.parsearg(cm, "maybe", bool)
            class Weird:  # unsupported annotation type
                pass

            with pytest.raises(exceptions.CommandError):
                command.parsearg(cm, "x", Weird)

    def test_command_decorator(self):
        @command.command()
        def my_func_name(x: int) -> int:
            return x

        assert my_func_name.__dict__["command_name"] == "my.func.name"
        assert my_func_name(3) == 3
        with pytest.raises(exceptions.CommandError):
            my_func_name()  # signature check enforced

        @command.command("custom.name")
        def other(x: int) -> int:
            return x

        assert other.__dict__["command_name"] == "custom.name"

    def test_argument_decorator(self):
        @command.argument("arg", type=mitmproxy.types.Choice("opts"))
        def f(arg: str) -> str:
            return arg

        assert isinstance(f.__annotations__["arg"], mitmproxy.types.Choice)
