// Checks that text is JSON as Python's json module reads it by default, the way
// twinrover_eval's course.load does. Newtonsoft is lenient: it accepts comments,
// trailing commas, single quotes, unquoted keys, 0x1 and .6. Without this check,
// a hand-edited course with one of those builds in the sim and then fails the
// gate runner. Like Python, this accepts NaN, Infinity and -Infinity, and the
// value checks refuse them afterwards. Unlike Python, it refuses nesting deeper
// than Newtonsoft's limit of 64, which also keeps the recursion here from
// overflowing the stack.
namespace TwinRover.Sim.Core.World
{
    public static class StrictJson
    {
        public const int MaxDepth = 64;

        /// <summary>Null if the text is strict JSON, else what's wrong and where.</summary>
        public static string Problem(string text)
        {
            var p = new Parser(text);
            try
            {
                p.Space();
                p.Value();
                p.Space();
                if (p.Pos != text.Length) p.Fail("extra text after the JSON value");
                return null;
            }
            catch (SyntaxError e)
            {
                return e.Message;
            }
        }

        sealed class SyntaxError : System.Exception
        {
            public SyntaxError(string message) : base(message) { }
        }

        sealed class Parser
        {
            readonly string s;
            public int Pos;
            int depth;
            public Parser(string text) { s = text; }

            void Enter()
            {
                if (++depth > MaxDepth) Fail($"nested more than {MaxDepth} deep");
                Pos++;
            }

            char Peek => Pos < s.Length ? s[Pos] : '\0';
            bool AtEnd => Pos >= s.Length;

            public void Fail(string what)
            {
                // Report the line and column, as Python's json does.
                int line = 1, column = 1;
                for (var i = 0; i < Pos && i < s.Length; i++)
                {
                    if (s[i] == '\n') { line++; column = 1; }
                    else column++;
                }
                throw new SyntaxError($"{what} at line {line} column {column}");
            }

            public void Space()
            {
                while (!AtEnd && (Peek == ' ' || Peek == '\t' || Peek == '\n' || Peek == '\r')) Pos++;
            }

            bool Take(string word)
            {
                if (string.CompareOrdinal(s, Pos, word, 0, word.Length) != 0) return false;
                Pos += word.Length;
                return true;
            }

            public void Value()
            {
                if (AtEnd) Fail("expected a value");
                switch (Peek)
                {
                    case '{': Object(); return;
                    case '[': Array(); return;
                    case '"': String(); return;
                }
                if (Take("true") || Take("false") || Take("null") || Take("NaN") || Take("Infinity") || Take("-Infinity")) return;
                if (Peek == '-' || (Peek >= '0' && Peek <= '9')) { Number(); return; }
                Fail($"unexpected '{Peek}'");
            }

            void Object()
            {
                Enter();
                Space();
                if (Peek == '}') { Pos++; depth--; return; }
                while (true)
                {
                    if (Peek != '"') Fail("expected a key in double quotes");
                    String();
                    Space();
                    if (Peek != ':') Fail("expected ':'");
                    Pos++;
                    Space();
                    Value();
                    Space();
                    if (Peek == '}') { Pos++; depth--; return; }
                    if (Peek != ',') Fail("expected ',' or '}'");
                    Pos++;
                    Space();
                }
            }

            void Array()
            {
                Enter();
                Space();
                if (Peek == ']') { Pos++; depth--; return; }
                while (true)
                {
                    Value();
                    Space();
                    if (Peek == ']') { Pos++; depth--; return; }
                    if (Peek != ',') Fail("expected ',' or ']'");
                    Pos++;
                    Space();
                }
            }

            void String()
            {
                Pos++;
                while (true)
                {
                    if (AtEnd) Fail("unterminated string");
                    var c = s[Pos];
                    if (c == '"') { Pos++; return; }
                    if (c < 0x20) Fail("control character in a string");
                    if (c != '\\') { Pos++; continue; }
                    Pos++;
                    if (AtEnd) Fail("unterminated string");
                    if ("\"\\/bfnrt".IndexOf(s[Pos]) >= 0) { Pos++; continue; }
                    if (s[Pos] != 'u') Fail("bad escape in a string");
                    Pos++;
                    for (var i = 0; i < 4; i++, Pos++)
                        if (AtEnd || !System.Uri.IsHexDigit(s[Pos])) Fail("bad \\u escape in a string");
                }
            }

            void Digits()
            {
                if (!(Peek >= '0' && Peek <= '9')) Fail("expected a digit");
                while (Peek >= '0' && Peek <= '9') Pos++;
            }

            void Number()
            {
                if (Peek == '-') Pos++;
                // One 0, or a digit 1 to 9 and more digits. Python refuses 01.
                if (Peek == '0') Pos++;
                else Digits();
                if (Peek == '.') { Pos++; Digits(); }
                if (Peek == 'e' || Peek == 'E')
                {
                    Pos++;
                    if (Peek == '+' || Peek == '-') Pos++;
                    Digits();
                }
            }
        }
    }
}
