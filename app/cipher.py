"""
A4 Cipher — core encode / decode logic.

Operand   : A = 4  |  AA = 44  |  AAA = 444  (digit concatenation)
Operators : +  -  /  .  (multiply)  ^  (power, right-assoc)
            !  (factorial, postfix)  ?  (triangular n*(n+1)//2, postfix)
            √  (square root, prefix)  ()  (grouping)

Delimiter : single space between tokens
Alphabet  : case-insensitive (normalised to lowercase)
Default   : abcdefghijklmnopqrstuvwxyz0123456789<space>  (positions 1–37)
"""

import math
from typing import Optional

# ── Token table ───────────────────────────────────────────────────────────────
# Maps integer position 0–100 → A4 expression.
# All expressions use exactly four occurrences of the letter A.

TOKEN_TABLE: dict[int, str] = {
    0:   "AA-AA",
    1:   "AA/AA",
    2:   "A/A+A/A",
    3:   "(A.A-A)/A",
    4:   "(A-A)/A+A",
    5:   "(A.A+A)/A",
    6:   "A+(A+A)/A",
    7:   "AA/A-A",
    8:   "(A+A)/A.A",
    9:   "A+A+A/A",
    10:  "(AA-A)/A",
    11:  "A?+A^(A-A)",
    12:  "(AA+A)/A",
    13:  "A?+A-A/A",
    14:  "A!/A+A+A",
    15:  "A.A-A/A",
    16:  "A^(A/A).A",
    17:  "A.A+A/A",
    18:  "A?+A+√A+√A",
    19:  "A!-A-A/A",
    20:  "A?.(A+A)/A",
    21:  "A!-A+A/A",
    22:  "A!-(A+A)/A",
    23:  "A!-A^(A-A)",
    24:  "A.A+A+A",
    25:  "A!+A^(A-A)",
    26:  "A!+(A+A)/A",
    27:  "A!+A-A/A",
    28:  "(A+A).A-A",
    29:  "A!+A+A/A",
    30:  "(A-A/A).A?",
    31:  "(A?.A?+A!)/A",
    32:  "A.A+A.A",
    33:  "A?+A!-A/A",
    34:  "A?+A?+A?+A",
    35:  "A?+A!+A/A",
    36:  "AA-A-A",
    37:  "(A?)?-A!+A+√A",
    38:  "AA-A!/A",
    39:  "A?.A-A/A",
    40:  "A!+A!-A-A",
    41:  "A?.A+A/A",
    42:  "A!+A!-A-√A",
    43:  "AA-A/A",
    44:  "AA+A-A",
    45:  "AA+A/A",
    46:  "A!+A?+A?+√A",
    47:  "A!+A!-A/A",
    48:  "A!+A!+A-A",
    49:  "A!+A!+A/A",
    50:  "A!/A+AA",
    51:  "(A?)?-A!+A!-A",
    52:  "AA+A+A",
    53:  "(A?)?-√A-A+A",
    54:  "A!+A!+√A+A",
    55:  "(A?)?+A-√A-√A",
    56:  "A.A+A?.A",
    57:  "(A?)?+A-A+√A",
    58:  "(A?)?+A-A/A",
    59:  "(A?)?+A-A+A",
    60:  "A.A.A-A",
    61:  "(A?)?+A+A-√A",
    62:  "(A?.A?+A!)/√A",
    63:  "(A^A-A)/A",
    64:  "A^(A-A/A)",
    65:  "(A^A+A)/A",
    66:  "A.A.A+√A",
    67:  "(A?)?+A+A+A",
    68:  "A.A.A+A",
    69:  "(A?)?+A?+√A+√A",
    70:  "(A?.(A!+A))/A",
    71:  "(A?)?+√A.√A.A",
    72:  "√A.(A?+A!+√A)",
    73:  "(A?)?+A.A+√A",
    74:  "A.A.A+A?",
    75:  "(A?)?+A.A+A",
    76:  "A?.(A+A)-A",
    77:  "(A?)?+A?+A?+√A",
    78:  "A?.(A+A)-√A",
    79:  "(A?)?+A?+A?+A",
    80:  "A.A?+A.A?",
    81:  "(A-A/A)^A",
    82:  "A?.(A+A)+√A",
    83:  "(A?)?+A!+√A+√A",
    84:  "A?.A?-A.A",
    85:  "(A?)?+A?+A?+A?",
    86:  "A?.A?-A-A?",
    87:  "(A?)?+A.(A+A)",
    88:  "AA+AA",
    89:  "(A?)?+A!+(√A?)?+A",
    90:  "(A?)?+(A?)?-A?-A?",
    91:  "(A?)?+A?.A-A",
    92:  "A?.A?-A-A",
    93:  "(A?)?+A!+A!-A?",
    94:  "A?.A?-A-√A",
    95:  "A!.A-A/A",
    96:  "A!.A+A-A",
    97:  "A!.A+A/A",
    98:  "A?.A?-A+√A",
    99:  "A?.A?-A/A",
    100: "A?.A?+A-A",
}

DEFAULT_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789 "


# ── Expression evaluator ──────────────────────────────────────────────────────

class ParseError(ValueError):
    pass


class _Parser:
    """Recursive-descent parser for A4 expressions.

    Grammar (highest to lowest precedence):
      atom    ::= '(' expr ')' | 'A'+
      prefix  ::= '√' prefix | atom
      postfix ::= prefix ('!' | '?')*
      power   ::= postfix ('^' power)?        right-associative
      term    ::= power (('.' | '/') power)*
      expr    ::= term  (('+' | '-') term)*
    """

    def __init__(self, text: str) -> None:
        self._src = text
        self._pos = 0

    # ── helpers ───────────────────────────────────────────────────────────────

    def _peek(self) -> Optional[str]:
        return self._src[self._pos] if self._pos < len(self._src) else None

    def _consume(self, expected: Optional[str] = None) -> str:
        ch = self._peek()
        if ch is None:
            raise ParseError("Unexpected end of expression")
        if expected is not None and ch != expected:
            raise ParseError(
                f"Expected '{expected}' at position {self._pos}, got '{ch}'"
            )
        self._pos += 1
        return ch

    # ── public entry ──────────────────────────────────────────────────────────

    def parse(self) -> float:
        val = self._expr()
        if self._pos != len(self._src):
            raise ParseError(
                f"Unexpected character '{self._peek()}' at position {self._pos}"
            )
        return val

    # ── grammar rules ─────────────────────────────────────────────────────────

    def _expr(self) -> float:
        val = self._term()
        while (ch := self._peek()) in ("+", "-"):
            self._consume()
            right = self._term()
            val = val + right if ch == "+" else val - right
        return val

    def _term(self) -> float:
        val = self._power()
        while (ch := self._peek()) in (".", "/"):
            self._consume()
            right = self._power()
            if ch == ".":
                val *= right
            else:
                if right == 0:
                    raise ParseError("Division by zero")
                val /= right
        return val

    def _power(self) -> float:
        base = self._postfix()
        if self._peek() == "^":
            self._consume()
            return base ** self._power()   # right-associative recursion
        return base

    def _postfix(self) -> float:
        val = self._prefix()
        while (ch := self._peek()) in ("!", "?"):
            self._consume()
            n = int(round(val))
            if ch == "!":
                if n < 0:
                    raise ParseError(f"Factorial undefined for {n}")
                val = float(math.factorial(n))
            else:
                if n < 0:
                    raise ParseError(f"Triangular number undefined for {n}")
                val = float(n * (n + 1) // 2)
        return val

    def _prefix(self) -> float:
        if self._peek() == "√":
            self._consume()
            inner = self._prefix()
            if inner < 0:
                raise ParseError(f"Square root of negative number {inner}")
            return math.sqrt(inner)
        return self._atom()

    def _atom(self) -> float:
        ch = self._peek()
        if ch == "(":
            self._consume("(")
            val = self._expr()
            self._consume(")")
            return val
        if ch == "A":
            digits = ""
            while self._peek() == "A":
                self._consume()
                digits += "4"
            return float(int(digits))
        raise ParseError(
            f"Unexpected character '{ch}' at position {self._pos}"
            if ch else "Unexpected end of expression"
        )


def evaluate(expr: str) -> float:
    """Evaluate an A4 expression string, returning its numeric value."""
    return _Parser(expr.replace(" ", "")).parse()


# ── Cipher helpers ────────────────────────────────────────────────────────────

def _normalise_alphabet(alphabet: str) -> list[str]:
    """Lowercase, deduplicate (first-occurrence wins), validate length."""
    seen: set[str] = set()
    result: list[str] = []
    for ch in alphabet.lower():
        if ch not in seen:
            seen.add(ch)
            result.append(ch)
    if len(result) > 100:
        raise ValueError(
            f"Alphabet has {len(result)} unique characters (max 100)"
        )
    return result


def encode(message: str, alphabet: str = DEFAULT_ALPHABET) -> str:
    chars = _normalise_alphabet(alphabet)
    char_to_token: dict[str, str] = {
        ch: TOKEN_TABLE[i + 1] for i, ch in enumerate(chars)
    }
    tokens = [char_to_token[ch] for ch in message.lower() if ch in char_to_token]
    return " ".join(tokens)


def decode(ciphertext: str, alphabet: str = DEFAULT_ALPHABET) -> str:
    chars = _normalise_alphabet(alphabet)
    pos_to_char: dict[int, str] = {i + 1: ch for i, ch in enumerate(chars)}

    if not ciphertext.strip():
        return ""

    result: list[str] = []
    for token in ciphertext.split(" "):
        if not token:
            continue
        try:
            val = evaluate(token)
        except ValueError as exc:
            raise ValueError(f"Cannot evaluate token '{token}': {exc}") from exc

        pos = int(round(val))
        if pos not in pos_to_char:
            raise ValueError(
                f"Token '{token}' evaluates to {pos}, "
                f"outside alphabet range 1–{len(chars)}"
            )
        result.append(pos_to_char[pos])

    return "".join(result)
