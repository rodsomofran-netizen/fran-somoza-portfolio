# Portfolio de Fran Somoza

- `index.html` (desktop) and `m/index.html` (mobile) are the English pages and the only ones to edit by hand.
- `es/index.html` and `es/m/index.html` are GENERATED. After any change to the two pages above, run
  `python3 tools/es/build.py` and commit the result together with it. Spanish texts live in `tools/es/textos.py`;
  the script stops and lists any English text that has no Spanish yet.
- `/` is always English and `/es` always Spanish, whatever the browser's language. `/en` (shared earlier) redirects to `/`.
- Phones get the mobile site (`m/`). To show them the "best viewed on a desktop" notice instead: `MOBILE_BLOCKED = true` in both English pages
  (then run the build); `?mobile` opens the mobile site meanwhile.
- Work goes to `dev`. `main` is production: only when Fran asks.
- What Google reads (titles, descriptions, alt text and names of the pictures, address of each project such as `/suarez` and `/es/suarez`) is in
  `tools/es/imagenes.py`; the build writes it into the pages, `sitemap.xml`, `robots.txt` and the `Link` headers and project rewrites of `vercel.json`: don't edit those by hand.
  A new picture is named `project-what-is-seen-fran-somoza`, goes in `assets/img` (and its light copy in `assets/img/m`) and needs a line there.
- The address Google must keep is https://fransomoza.com; the other domains show the same site.
