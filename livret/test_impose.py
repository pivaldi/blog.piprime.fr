import unittest

import tempfile
from pathlib import Path

from pypdf import PdfWriter

from impose import booklet_order, impose


class BookletOrder(unittest.TestCase):
    def test_ordre(self):
        cases = {
            "4 pages, une feuille": (4, [(4, 1), (2, 3)]),
            "8 pages, deux feuilles": (8, [(8, 1), (2, 7), (6, 3), (4, 5)]),
        }
        for name, (n, attendu) in cases.items():
            with self.subTest(name):
                self.assertEqual(booklet_order(n), attendu)

    def test_32_pages(self):
        order = booklet_order(32)
        with self.subTest("16 faces"):
            self.assertEqual(len(order), 16)
        with self.subTest("couverture à droite de la dernière page"):
            self.assertEqual(order[0], (32, 1))
        with self.subTest("double page centrale"):
            self.assertEqual(order[-1], (16, 17))
        with self.subTest("chaque page une fois"):
            self.assertEqual(sorted(p for face in order for p in face), list(range(1, 33)))

    def test_refuse_hors_multiple_de_4(self):
        for n in (0, 3, 30):
            with self.subTest(n):
                with self.assertRaises(SystemExit) as e:
                    booklet_order(n)
                self.assertIn("multiple de 4", str(e.exception))


class Impose(unittest.TestCase):
    def test_echec_ne_laisse_pas_un_ancien_pdf(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d, "in.pdf"), Path(d, "out.pdf")
            w = PdfWriter()
            for _ in range(3):
                w.add_blank_page(width=595, height=842)
            w.write(src)
            dst.write_bytes(b"ancien")
            with self.assertRaises(SystemExit):
                impose(src, dst)
            self.assertFalse(dst.exists())


if __name__ == "__main__":
    unittest.main()
