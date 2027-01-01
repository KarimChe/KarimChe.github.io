"""Find OpenAlex publications missing from assets/site.js and list them in pending-publications.md."""
import html
import pathlib
import re
import sys

import requests

AUTHOR = "A5063128644"
URL = f"https://api.openalex.org/works?filter=author.id:{AUTHOR}&per-page=200&select=title,publication_year,authorships,primary_location,doi"
ROOT = pathlib.Path(__file__).resolve().parents[2]


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", html.unescape(text).lower()).strip()


def fetch_entries():
    resp = requests.get(URL, headers={"User-Agent": "karimcherifi-site-check (mailto:karim.cherifi@femto-st.fr)"}, timeout=30)
    resp.raise_for_status()
    works = resp.json().get("results", [])
    if not works:
        sys.exit("No publications returned by OpenAlex.")
    entries = []
    for w in works:
        source = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        entries.append({
            "title": re.sub(r"<.*?>", "", w.get("title") or "").strip(),
            "authors": ", ".join(a["author"]["display_name"] for a in w.get("authorships", [])),
            "venue": " - ".join(x for x in (source, w.get("doi") or "") if x),
            "year": str(w.get("publication_year") or ""),
        })
    return entries

def main():
    known = norm((ROOT / "assets" / "site.js").read_text(encoding="utf-8"))
    new = []
    for e in fetch_entries():
        key = norm(re.sub(r"[…\s.]+$", "", e["title"]))
        if key and key[:60] not in known:
            new.append(e)

    out = ROOT / "pending-publications.md"
    if not new:
        if out.exists():
            out.unlink()
        print("No new publications.")
        return
    lines = [
        "# Pending publications",
        "",
        "New on OpenAlex. Check each entry, then add it to `PUBS` in `assets/site.js` and delete this file.",
        "",
    ]
    for e in new:
        lines.append(f"- **{e['title']}** ({e['year']})  \n  {e['authors']}  \n  {e['venue']}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(new)} new publication(s) found.")


if __name__ == "__main__":
    main()
