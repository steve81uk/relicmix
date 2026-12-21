# relicmix

One interpreter, seven vintage dialects, one program. And a remixer that rewrites a program from one era into another, then proves it still behaves the same.

| Era | Dialect | Used for |
|---|---|---|
| 1951 | Assembly | one accumulator: LDA, ADA, SBA, STA, and JMP, JZ, JNZ jumps |
| 1955 | FLOW-MATIC | DISPLAY and ACCEPT (input and output) |
| 1957 | FORTRAN | numeric labels, GO TO, STOP, RETURN, DO and CONTINUE loops |
| 1958 | LISP | parenthesised lines: lists, grids, drawing |
| 1960 | COBOL | English verbs: MOVE, ADD, SUBTRACT, IF ... THEN ... ELSE, PERFORM, PERFORM UNTIL |
| 1960 | ALGOL | assignment with :=, and FOR ... STEP ... UNTIL ... DO |
| 1962 | APL | array maths evaluated right to left |

The dialect tags are a playful mapping, not a strict historical reconstruction.

## Remix

Take any program and rewrite its arithmetic statements into another era:

    python remix.py sums.rmx assembly --verify
    python remix.py sums.rmx lisp --verify
    python remix.py sums.rmx algol
    python remix.py sums.rmx cobol

The same line, ADD I TO TOTAL, comes out as:

- COBOL: ADD I TO TOTAL.
- ALGOL: TOTAL := TOTAL + (I);
- Assembly: LDA TOTAL. then ADA I. then STA TOTAL.
- LISP: (set total (+ total i))

With --verify, relicmix runs the original and the remix side by side and checks that every variable ends with the same value.

Current limits: it rewrites MOVE, ADD, SUBTRACT and := statements. Loops, labels and every other line pass through untouched. Expressions may use +, -, * and mod. The LISP target rejects division.

## Run

    python relicmix.py zelda1957.rmx --input S,D,D,D,D,W,A,A,W,W,D
    python relicmix.py doom1962.rmx --input W,W,W,W,W,W,D,W,W,W
    python relicmix.py snake1958.rmx --input D,D,D,D,S,S,A,A,A,A,A,W,W,W
    python relicmix.py oxo1952.rmx --input 1,2,4,9
    python relicmix.py zelda1957.rmx --trace

Without --input the game reads keys from stdin, one per line. After each run it prints an era mix: how many statements came from each dialect.

## Example programs

- ZELDA-1957: a dungeon with a sword, rupees, an octorok and a Triforce.
- DOOM-1962: a first-person corridor. Wall height shrinks with distance, computed with an APL vector and drawn with a DO loop.
- SNAKE-1958: turn-based snake. Nested DO loops draw the board and a PERFORM UNTIL block runs the game.
- OBSERVATORY: today's real Earth (see Playground).
- OXO-1952: noughts and crosses against a machine that blocks and wins. Assembly adds up each line, ALGOL assigns, FORTRAN loops, COBOL runs the turns. It is named after the 1952 EDSAC game.

## Loops

    DO 20 I = 1, 10
    ADD I TO TOTAL.
    20 CONTINUE

    PERFORM UNTIL N IS NOT LESS THAN 5.
    ADD 1 TO N.
    END-PERFORM.

    FOR I := 1 STEP 2 UNTIL 9 DO S := S + I;

DO loops nest. Each one ends at the CONTINUE that carries its label. GO TO may jump to a label on a CONTINUE or END-PERFORM line. The ALGOL FOR runs one plain statement per step.

## Language notes

- Variables are shared by every dialect, and names are case-insensitive.
- Strings use single or double quotes.
- Statements end with a full stop or a semicolon. A line that starts with the letter C and a space is a comment, as in FORTRAN, so do not name a variable C when you assign to it.
- IF cond THEN statement ELSE statement, where cond reads like IS GREATER THAN, IS NOT EQUAL TO, AND, OR.
- Expressions may call len, abs, min, max, str, int, rand and has.
- DISPLAY items are plain values or single function calls such as len(BODY).
- LISP lines add list helpers: list, grid, setcell, nth, put, append, dropfirst, rep, concat.
- Errors report the source line number.

## Playground

Run, remix and play every program in the browser, with no install: open `playground/index.html` from a web server
(for example `python -m http.server`, then visit http://localhost:8000/playground/), or from GitHub Pages once it is
turned on (Settings, Pages, Deploy from a branch, `main`, root folder): https://steve81uk.github.io/relicmix/playground/

![The playground](playground/screenshot.jpg)

- The editor colours every line by its era, using the interpreter's own rules.
- Output on a CRT, an era mix bar, and every variable at the end.
- Remix the whole program, statements only, or a seeded chimera, into any era. Each remix runs beside the original and
  shows a tick only if the final variables and output match.
- Chain: hop through a path of eras, with every hop checked.
- Play: the W A S D and digit buttons append an input and replay the game (random is seeded, so replays are stable).
- Share: the link carries the program and inputs in the URL fragment, so nothing is sent anywhere.
- Listen: hear the run, one note per executed statement, each era with its own voice (COBOL a low triangle,
  LISP bells, Assembly a square-wave bass).
- Live Earth: loads today's real planet from the [Yggdrasil observatory](https://github.com/steve81uk/yggdrasil-observatory)
  feeds as variables (KP, WIND, BZ, QUAKES, BIGGEST, BIGPLACE, CLOUD, FLIGHTS, SHIPS, FIRES, SUNSPOTS, NEONAME, NEOLD,
  FEEDTIME). Every program can read them, and remixes are verified against the same values.

### The Punched-Card Observatory

`observatory.rmx` reads that live Earth in all seven eras: COBOL judges the space weather, ALGOL scores the aurora,
APL takes the quake list as one vector, FORTRAN draws bars, Assembly counts what is moving, LISP reports the nearest
asteroid. On the command line it runs on a saved snapshot:

    python relicmix.py observatory.rmx --input Q --env playground/earth_sample.json

`--env FILE` loads any JSON object as starting variables. The data comes from NOAA SWPC, USGS, NASA JPL and FIRMS,
Open-Meteo and adsb.lol (ODbL), collected hourly by Yggdrasil.

It loads the real `relicmix.py`, `remix.py`, `loops.py`, `chain.py` and `chimera.py` into
[Pyodide](https://pyodide.org) (CPython compiled to WebAssembly, loaded from the jsDelivr CDN). `playground/bridge.py`
is the only glue, and `test_playground.py` tests it.

## Tests

    python -m unittest -v
