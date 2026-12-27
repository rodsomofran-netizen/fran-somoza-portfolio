# Portfolio de Fran Somoza

- `index.html` (desktop) and `m/index.html` (mobile) are the English pages and the only ones to edit by hand.
- `es/index.html` and `es/m/index.html` are GENERATED. After any change to the two pages above, run
  `python3 tools/es/build.py` and commit the result together with it. Spanish texts live in `tools/es/textos.py`;
  the script stops and lists any English text that has no Spanish yet.
- `/` is always English and `/es` always Spanish, whatever the browser's language. `/en` (shared earlier) redirects to `/`.
- Work goes to `dev`. `main` is production: only when Fran asks.
