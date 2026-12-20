# relicmix

One interpreter, five vintage dialects, one program.

| Era | Dialect | Used for |
|---|---|---|
| 1955 | FLOW-MATIC | DISPLAY and ACCEPT (input and output) |
| 1957 | FORTRAN | numeric labels, GO TO, STOP, RETURN |
| 1958 | LISP | parenthesised lines: lists, grids, drawing |
| 1960 | COBOL | English verbs: MOVE, ADD, SUBTRACT, IF ... THEN, PERFORM |
| 1962 | APL | array maths evaluated right to left |

The dialect tags are a playful mapping, not a strict historical reconstruction.

## Run

    python relicmix.py zelda1957.rmx --input S,D,D,D,D,W,A,A,W,W,D
    python relicmix.py doom1962.rmx --input W,W,W,W,W,W,D,W,W,W
    python relicmix.py zelda1957.rmx --trace

Without --input the game reads keys from stdin, one per line. After each run it prints an era mix: how many statements came from each dialect.

## The games

- ZELDA-1957: a dungeon with a sword, rupees, an octorok and a Triforce.
- DOOM-1962: a first-person corridor. Wall height shrinks with distance, computed with an APL vector.

## Language notes

- Variables are shared by every dialect, and names are case-insensitive.
- Strings use single or double quotes.
- Statements end with a full stop. Comment lines start with C.
- IF cond THEN statement, where cond reads like IS GREATER THAN, IS NOT EQUAL TO, AND, OR.
- DISPLAY takes plain items only. Use a LISP line for function calls.
- Errors report the source line number.

## Tests

    python -m unittest -v
