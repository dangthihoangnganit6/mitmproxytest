import CommandParser from "../../filt/command";

describe("command PEG parser", () => {
    test("TC-CP-001 parses empty input and whitespace-only input", () => {
        expect(CommandParser.parse("")).toBe("");
        expect(CommandParser.parse(" \t\n")).toBe("");
    });

    test("TC-CP-002 parses a single unquoted or quoted argument", () => {
        expect(CommandParser.parse("plain")).toEqual(["plain"]);
        expect(CommandParser.parse('"two words"')).toEqual(["two words"]);
        expect(CommandParser.parse("'single quoted'")).toEqual(["single quoted"]);
    });

    test("TC-CP-003 parses multiple arguments separated by whitespace", () => {
        expect(CommandParser.parse('one "two words" three')).toEqual(["one", "two words", "three"]);
        expect(CommandParser.parse("one\ttwo\nthree")).toEqual(["one", "two", "three"]);
    });

    test("TC-CP-004 covers empty quotes and unmatched quote inputs", () => {
        expect(CommandParser.parse('""')).toEqual([""]);
        expect(CommandParser.parse("''")).toEqual([""]);
        expect(CommandParser.parse('"unfinished')).toEqual(["unfinished"]);
        // Apostrophe is not in the grammar's cc set, so this input follows the unquoted alternative.
        expect(CommandParser.parse("'unfinished")).toEqual(["'unfinished"]);
    });

    test("TC-CP-005 parses escaped quote, slash and control-letter escapes", () => {
        expect(CommandParser.parse('"a\\\"b"')).toEqual(['a"b']);
        expect(CommandParser.parse("'a\\\\b'")).toEqual(["a\\b"]);
        expect(CommandParser.parse('"a\\nb\\rc\\td"')).toEqual(["a\nb\rc\td"]);
    });

    test("TC-CP-006 rejects unsupported escapes and forbidden leading control characters", () => {
        expect(() => CommandParser.parse('"bad\\q"')).toThrow();
        expect(() => CommandParser.parse("|arg")).toThrow();
        expect(() => CommandParser.parse("&arg")).toThrow();
    });

    test("TC-CP-007 supports its declared start rule and rejects unknown rules/trailing input", () => {
        expect(CommandParser.parse("x", { startRule: "Expr" })).toEqual(["x"]);
        expect(() => CommandParser.parse("x", { startRule: "Missing" } as any)).toThrow(/Can't start parsing/);
        expect(() => CommandParser.parse("one |two")).toThrow();
        expect(() => CommandParser.parse("one\r\n|two")).toThrow();
    });

    test("TC-CP-008 parser errors use the exported PEG SyntaxError type", () => {
        try {
            CommandParser.parse("|arg");
            throw new Error("Expected parser to reject the input");
        } catch (error) {
            expect(error).toBeInstanceOf(CommandParser.SyntaxError);
        }
    });
});
