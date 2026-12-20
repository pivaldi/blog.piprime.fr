#!/usr/bin/env python3
"""Prépare le Markdown du livret à partir de l'article du blog.

Usage : prepare.py ARTICLE.md note.md liens.tsv [titre.txt] > build/livret.md

titre.txt : titre de couverture, une ligne du fichier par ligne du titre.
"""
import re
import subprocess
import sys
from html import escape
from pathlib import Path

AUTEUR = "Philippe IVALDI (assisté par IA)"
BLOG = "https://blog.piprime.fr/fr/arriere-monde/"  # adresse seule : elle est aussi encodée dans le QR-code
LINK_START = re.compile(r"\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\((?=https?://)")
FIGURE = re.compile(
    r'<a data-fancybox[^>]*?data-src="([^"]*)"[^>]*?data-caption="([^"]*)"[^>]*>'
    r"\s*<img[^>]*>\s*</a>")


def split_front_matter(text):
    """Renvoie (métadonnées simples clé → valeur, corps)."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if sep and re.fullmatch(r"\w+", k):
            meta[k] = v.strip().strip('"')
    return meta, text[m.end():]


def strip_note(body, note):
    """Retire la note du début du corps si elle y est encore."""
    body, note = body.lstrip(), note.strip()
    rest = body[len(note):]
    # La note doit finir sur une fin de ligne : sinon c'est une note modifiée.
    return rest if body.startswith(note) and rest[:1] in ("", "\n") else body


def blank_lines(note):
    """Chaque ligne vide au-delà de la première devient une ligne d'espace.

    Markdown fusionne les lignes vides ; ici on les respecte, pour aérer la note.
    """
    def repl(m):
        extra = m.group(0).count("\n") - 2
        return "\n\n" + '<div class="saut"></div>\n\n' * extra

    return re.sub(r"\n(?:[ \t]*\n){2,}", repl, note)


def _url_end(text, start):
    """Index de la parenthèse qui ferme l'adresse commençant à `start`."""
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c == "(":
            depth += 1
        elif c == ")":
            if depth == 0:
                return i
            depth -= 1
        elif c.isspace():
            break
    raise SystemExit(f"lien mal formé : {text[start:start + 80]!r}")


def number_links(body):
    """Ajoute [n] après chaque lien ; renvoie (corps, adresses distinctes)."""
    urls, out, pos = [], [], 0
    for m in LINK_START.finditer(body):
        end = _url_end(body, m.end())
        url = body[m.end():end]
        if url not in urls:
            urls.append(url)
        out.append(body[pos:end + 1])
        out.append(f'<span class="ref">[{urls.index(url) + 1}]</span>')
        pos = end + 1
    out.append(body[pos:])
    return "".join(out), urls


def convert_figures(body):
    """Remplace les liens fancybox par des <figure> ; renvoie (corps, images)."""
    srcs = []

    def repl(m):
        src, caption = m.groups()
        srcs.append(src)
        return (f'<figure><img src="{src}" alt="{caption}">'
                f"<figcaption>{caption}</figcaption></figure>")

    return FIGURE.sub(repl, body), srcs


def load_titles(path):
    """Lit liens.tsv : adresse<TAB>titre<TAB>site → {adresse: (titre, site)}."""
    titles = {}
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) != 3:
            raise SystemExit(f"{path}:{n} : 3 colonnes attendues (adresse, titre, site)")
        titles[parts[0]] = (parts[1].strip(), parts[2].strip())
    return titles


def check_titles(urls, titles):
    """S'arrête si l'article et liens.tsv ne décrivent pas les mêmes adresses."""
    missing = [u for u in urls if u not in titles]
    orphans = [u for u in titles if u not in urls]
    if missing or orphans:
        raise SystemExit("\n".join(
            [f"lien de l'article sans titre dans liens.tsv : {u}" for u in missing]
            + [f"titre de liens.tsv sans lien dans l'article : {u}" for u in orphans]))


def qr_svg(url):
    """QR-code de `url` en SVG d'une seule ligne, à insérer dans le HTML."""
    svg = subprocess.run(
        ["qrencode", "-t", "SVG", "--inline", "-l", "M", "-m", "1", "-o", "-", "--", url],
        check=True, capture_output=True, text=True).stdout
    return " ".join(svg.split())


def annex(urls, titles):
    """Grille des liens : un QR-code titré par adresse, dans l'ordre des numéros."""
    items = []
    for n, url in enumerate(urls, 1):
        titre, site = titles[url]
        items.append(
            f'<div class="lien">{qr_svg(url)}<p><span class="ref">[{n}]</span> '
            f'<strong>{escape(titre)}</strong><br><span class="site">{escape(site)}</span></p></div>')
    return ('<section class="annexe"><h2>Pour aller plus loin</h2>'
            '<p class="chapeau">Chaque numéro entre crochets du texte renvoie à l\'une de ces pages.</p>'
            f'<div class="liens">{"".join(items)}</div></section>')


def build(article, note, titles, titre=None):
    """Assemble le Markdown du livret : couverture, note, article, annexe.

    `titre` : titre de couverture, une ligne par ligne voulue (défaut : titre de l'article).
    """
    meta, body = split_front_matter(article)
    body = strip_note(body, note)
    if note.strip().splitlines()[0] in body:
        raise SystemExit("la note de l'article diffère de note.md : reporter la "
                         "modification dans note.md, ou retirer la note de l'article")
    body, srcs = convert_figures(body)
    if "data-fancybox" in body:
        raise SystemExit("illustration non reconnue : attributs attendus dans l'ordre "
                         "data-fancybox, data-src, data-caption")
    body = re.sub(r"<figure>.*?</figure>\n*", "", body, count=1, flags=re.S)  # → couverture
    body, urls = number_links(body)
    reste = body
    for url in urls:
        reste = reste.replace(f"]({url})", "")
    oubli = re.findall(r"https?://[^\s<>)\"]+", reste)
    if oubli:
        raise SystemExit("adresse hors d'un lien [texte](adresse), donc sans numéro ni "
                         "QR-code : " + ", ".join(oubli))
    check_titles(urls, titles)
    lignes = [l.strip() for l in (titre or meta["title"]).splitlines() if l.strip()]
    h1 = "<br>".join(escape(l, quote=False) for l in lignes)
    cover = (f'<section class="couverture"><h1>{h1}</h1>'
             f'<img src="{srcs[0]}" alt=""><p class="auteur">{AUTEUR}</p></section>')
    # Les lignes vides autour de la note laissent marked en rendre le Markdown.
    vierge = '<section class="vierge"></section>'  # verso de couverture, puis dos
    lien = f'<a href="{BLOG}">{BLOG.removeprefix("https://")}</a>'
    maj = (f'<div class="maj"><p>Les mises à jour de ce livret sont disponibles à l\'adresse {lien}</p>'
           f'{qr_svg(BLOG)}</div>')
    return "\n\n".join([cover, vierge, '<section class="note">', blank_lines(note.strip()), maj, "</section>",
                         body.strip(), annex(urls, titles), vierge]) + "\n"


def main():
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    article, note, titles = (Path(p) for p in sys.argv[1:4])
    titre = Path(sys.argv[4]).read_text() if len(sys.argv) == 5 else None
    sys.stdout.write(build(article.read_text(), note.read_text(), load_titles(titles), titre))


if __name__ == "__main__":
    main()
