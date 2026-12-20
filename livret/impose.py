#!/usr/bin/env python3
"""Impose un PDF A4 en un seul cahier A3 à plier et coudre dans le pli.

Usage : impose.py livret.pdf livret-imprimeur-A3.pdf

Imprimer en recto-verso, retournement sur le bord court.
(pdfjam/pdfbook2 feraient ce travail, mais le paquet LaTeX pdfpages manque
sur cette machine ; pypdf est déjà installé.)
"""
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter, Transformation


def booklet_order(n):
    """Paires (page gauche, page droite) de chaque face, feuille extérieure d'abord."""
    if n <= 0 or n % 4:
        raise SystemExit(f"le livret fait {n} pages : il faut un multiple de 4 "
                         "(ajuster font-size dans livret.css)")
    order = []
    for i in range(n // 4):
        order.append((n - 2 * i, 2 * i + 1))      # recto de la feuille
        order.append((2 * i + 2, n - 2 * i - 1))  # verso
    return order


def impose(src, dst):
    Path(dst).unlink(missing_ok=True)  # un échec ne doit pas laisser un ancien PDF
    reader = PdfReader(src)
    pages = reader.pages
    w, h = float(pages[0].mediabox.width), float(pages[0].mediabox.height)
    writer = PdfWriter()
    for left, right in booklet_order(len(pages)):
        sheet = writer.add_blank_page(width=2 * w, height=h)
        sheet.merge_page(pages[left - 1])
        sheet.merge_transformed_page(pages[right - 1], Transformation().translate(tx=w))
    writer.write(dst)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    impose(sys.argv[1], sys.argv[2])
