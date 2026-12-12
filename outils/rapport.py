"""
Publie le rapport du matin à partir de docs/data/rapport.md :
  - docs/data/rapport.json (bandeau de l'accueil de la plateforme) ;
  - ~/media-ia/RAPPORT_DU_MATIN.html (copie autonome, lisible sans internet ni serveur).

    python outils/rapport.py
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MD = ROOT / "docs" / "data" / "rapport.md"
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def md_html(t: str) -> str:
    out, liste = [], None
    for l in t.splitlines():
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", l)
        if m:
            typ = "ol" if m.group(2)[0].isdigit() else "ul"
            if liste != typ:
                if liste:
                    out.append(f"</{liste}>")
                out.append(f"<{typ}>")
                liste = typ
            out.append(f"<li>{inline(m.group(3))}</li>")
            continue
        if liste and l.strip():
            out.append(f"</{liste}>")
            liste = None
        if l.startswith("### "):
            out.append(f"<h3>{inline(l[4:])}</h3>")
        elif l.startswith("## "):
            out.append(f"<h2>{inline(l[3:])}</h2>")
        elif l.startswith("# "):
            out.append(f"<h1>{inline(l[2:])}</h1>")
        elif l.startswith("> "):
            out.append(f"<blockquote>{inline(l[2:])}</blockquote>")
        elif l.strip():
            out.append(f"<p>{inline(l)}</p>")
    if liste:
        out.append(f"</{liste}>")
    return "\n".join(out)


def main() -> None:
    t = MD.read_text(encoding="utf-8")
    titre = next((l[2:] for l in t.splitlines() if l.startswith("# ")), "Rapport de la nuit")
    resume = next((re.sub(r"\*\*|`", "", l[2:]) for l in t.splitlines() if l.startswith("> ")), "")
    now = dt.datetime.now()
    date = f"{JOURS[now.weekday()]} {now.day} {MOIS[now.month - 1]} {now.year}, {now:%H:%M}"
    (ROOT / "docs" / "data" / "rapport.json").write_text(json.dumps(
        {"titre": titre, "resume_court": resume, "date": date}, ensure_ascii=False, indent=1), encoding="utf-8")
    fonts = (ROOT / "docs" / "assets" / "fonts").resolve()
    page = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>{html.escape(titre)}</title>
<style>
@font-face {{ font-family: BigShoulders; src: url("file://{fonts}/BigShoulders-VF.ttf"); font-weight: 100 900; }}
@font-face {{ font-family: Familjen; src: url("file://{fonts}/FamiljenGrotesk-VF.ttf"); font-weight: 400 700; }}
@font-face {{ font-family: Martian; src: url("file://{fonts}/MartianMono-VF.ttf"); font-weight: 100 800; }}
body {{ margin: 0; background: #10243F; color: #F2F1EC; font: 18px/1.6 Familjen, -apple-system, Arial, sans-serif; }}
main {{ max-width: 760px; margin: 0 auto; padding: 48px 24px 96px; }}
.sur {{ font: 500 13px/1.4 Martian, monospace; letter-spacing: .06em; text-transform: uppercase; color: #8FA3BF; }}
h1 {{ font: 850 56px/0.95 BigShoulders, Impact, sans-serif; text-transform: uppercase; margin: 10px 0 18px; }}
h2 {{ font: 800 32px/1.05 BigShoulders, Impact, sans-serif; text-transform: uppercase; margin: 44px 0 10px; border-top: 2px solid #F2F1EC33; padding-top: 16px; }}
h3 {{ font: 700 18px/1.3 Familjen, Arial, sans-serif; margin: 22px 0 6px; }}
blockquote {{ margin: 0 0 18px; padding-left: 16px; border-left: 4px solid #EEFF41; font: 500 20px/1.5 Familjen, Arial, sans-serif; color: #C9D3E0; }}
code {{ font-family: Martian, monospace; background: #0A1729; padding: 1px 6px; border-radius: 4px; font-size: .82em; }}
a {{ color: #F2F1EC; text-decoration-color: #EEFF41; text-decoration-thickness: 2px; }}
strong {{ color: #FFFFFF; }}
li {{ margin: 4px 0; }}
</style></head><body><main><div class="sur">Machinal · {html.escape(date)}</div>
{md_html(t)}
<p style="margin-top:48px;color:#8FA3BF;font-size:14px">Version en ligne : <a href="https://paolomtjn.github.io/redaction-ia/#/rapport">paolomtjn.github.io/redaction-ia/#/rapport</a></p>
</main></body></html>"""
    import sys
    nom = "RAPPORT_DU_SOIR.html" if "--soir" in sys.argv else "RAPPORT_DU_MATIN.html"
    (ROOT.parent / nom).write_text(page, encoding="utf-8")
    print(f"✓ Rapport publié ({date}) : docs/data/rapport.json + ~/media-ia/" + nom)


if __name__ == "__main__":
    main()
