# Visualizing the Collatz conjecture

[![Collatz conjecture paths](collatz-1mln-16x9.png)](collatz-1mln-16x9.png?raw=true)

The [Collatz conjecture](https://en.wikipedia.org/wiki/Collatz_conjecture) says that every positive integer eventually reaches 1 if one keeps halving it when it is even, and tripling it and adding 1 when it is odd. The figure shows the resulting paths for all starting numbers below 1 million.

## Usage

With `uv` installed, run

```
uv run collatz.py
```

This takes under a minute and produces two files: `collatz-1mln.pdf` (A4 landscape, paths rasterized to 600dpi) and `collatz-1mln-16x9.png` (16:9, 2400px wide). The first run downloads the [Source Serif 4](https://fonts.google.com/specimen/Source+Serif+4) font.

## Credits

Inspired by https://mathematica.stackexchange.com/a/85731 (Patrick Scheibe, 2015) which was in turn inspired by https://www.reddit.com/r/math/comments/38cg9r/a_beautiful_picture_related_to_collatz_conjecture/ (code at https://github.com/abogatskiy/collatz;  Alexander Bogatskiy, 2015).

## Change history

* The initial version was written by me in March 2025 and only showed paths from 5000 random starting numbers:

  ![Initial version, 5000 random starting numbers](https://raw.githubusercontent.com/dkobak/collatz-viz/89a478c341d4bd06cfeb89b34ddee53b0f58e1d6/collatz-1mln-5000.png)

* The current version was refactored and optimized for efficiency in December 2026 using Claude Opus 5.5 and 5.6. It shows all starting numbers below 1 million.
