import unittest
from pathlib import Path
from unittest import mock

from prepare import (AUTEUR, annex, blank_lines, build, check_titles, convert_figures, load_titles,
                     number_links, qr_svg, split_front_matter, strip_note)

HERE = Path(__file__).parent
ARTICLE = HERE.parent / "hexo/source/_posts/fr" / (
    "l-arriere-monde-ou-l-inconscient-neutre_physique-quantique-et-"
    "psychologie-des-profondeurs-selon-pauli-et-jung.md")
W = "https://fr.wikipedia.org/wiki/"
REF = '<span class="ref">[%d]</span>'


class NumberLinks(unittest.TestCase):
    def test_cases(self):
        cases = {
            "simple": ("un [mot](https://a.fr/x) ici",
                       "un [mot](https://a.fr/x)" + REF % 1 + " ici", ["https://a.fr/x"]),
            "parenthèses dans l'adresse": (
                f"[a]({W}Kalapa_(atomism)) fin",
                f"[a]({W}Kalapa_(atomism))" + REF % 1 + " fin", [f"{W}Kalapa_(atomism)"]),
            "lien en gras": ("**[P](https://a.fr/p)**",
                             "**[P](https://a.fr/p)" + REF % 1 + "**", ["https://a.fr/p"]),
            "gras dans le texte": ("[les **s**](https://a.fr/s)",
                                   "[les **s**](https://a.fr/s)" + REF % 1, ["https://a.fr/s"]),
            "adresse répétée": (
                "[a](https://a.fr) [b](https://b.fr) [c](https://a.fr)",
                "[a](https://a.fr)" + REF % 1 + " [b](https://b.fr)" + REF % 2
                + " [c](https://a.fr)" + REF % 1, ["https://a.fr", "https://b.fr"]),
        }
        for name, (src, out, urls) in cases.items():
            with self.subTest(name):
                self.assertEqual(number_links(src), (out, urls))

    def test_article_reel(self):
        _, body = split_front_matter(ARTICLE.read_text())
        out, urls = number_links(body)
        with self.subTest("43 renvois"):
            self.assertEqual(out.count('<span class="ref">'), 43)
        with self.subTest("40 adresses distinctes"):
            self.assertEqual(len(urls), 40)
        with self.subTest("parenthèses conservées"):
            self.assertIn(W + "Arch%C3%A9type_(psychologie_analytique)", urls)
            self.assertIn(W + "Loi_de_l'attraction_(Nouvelle_Pens%C3%A9e)", urls)


class Note(unittest.TestCase):
    def test_cases(self):
        note = "Bonjour\n\nBonne lecture"
        cases = {"note encore dans l'article": note + "\n\nSuite",
                 "note retirée de l'article": "Suite"}
        for name, body in cases.items():
            with self.subTest(name):
                self.assertEqual(strip_note(body, note).strip(), "Suite")


class Figures(unittest.TestCase):
    def test_article_reel(self):
        _, body = split_front_matter(ARTICLE.read_text())
        out, srcs = convert_figures(body)
        with self.subTest("12 figures"):
            self.assertEqual(len(srcs), 12)
            self.assertEqual(out.count("<figcaption>"), 12)
        with self.subTest("plus de fancybox"):
            self.assertNotIn("data-fancybox", out)
        with self.subTest("grande version de l'image"):
            self.assertTrue(srcs[0].endswith("l-arriere-monde-ou-l-inconscient-neutre-fs.webp"))


class FrontMatter(unittest.TestCase):
    def test_titre(self):
        meta, body = split_front_matter(ARTICLE.read_text())
        with self.subTest("titre"):
            self.assertEqual(meta["title"], "Exploration du lien fondamental entre l'esprit "
                             "et la matière d'après C.G. Jung et W. Pauli")
        with self.subTest("corps sans front matter"):
            self.assertFalse(body.lstrip().startswith("---"))


class Titles(unittest.TestCase):
    def test_fichier_reel_complet(self):
        _, body = split_front_matter(ARTICLE.read_text())
        _, urls = number_links(body)
        titles = load_titles(HERE / "liens.tsv")
        check_titles(urls, titles)  # ne lève rien
        with self.subTest("40 titres"):
            self.assertEqual(len(titles), 40)
        for url, (titre, site) in titles.items():
            with self.subTest(url):
                self.assertTrue(titre and site)

    def test_ecarts(self):
        t = {"https://a.fr": ("A", "a.fr")}
        cases = {"lien sans titre": (["https://a.fr", "https://b.fr"], "https://b.fr"),
                 "titre orphelin": ([], "https://a.fr")}
        for name, (urls, attendu) in cases.items():
            with self.subTest(name):
                with self.assertRaises(SystemExit) as e:
                    check_titles(urls, t)
                self.assertIn(attendu, str(e.exception))


class Annex(unittest.TestCase):
    def test_entrees(self):
        url = W + "Kalapa_(atomism)"
        html = annex(["https://a.fr", url],
                     {"https://a.fr": ("A", "a.fr"), url: ("Kalapa", "Wikipedia")})
        with self.subTest("deux QR"):
            self.assertEqual(html.count("<svg"), 2)
        with self.subTest("numéros"):
            self.assertIn(REF % 2 + " <strong>Kalapa</strong>", html)
        with self.subTest("titre de section"):
            self.assertIn("Pour aller plus loin", html)
        with self.subTest("pas de ligne vide (bloc HTML d'un seul tenant)"):
            self.assertNotIn("\n\n", html)

    def test_qr_recoit_l_adresse_exacte(self):
        url = W + "Kalapa_(atomism)"
        with mock.patch("prepare.subprocess.run") as run:
            run.return_value.stdout = "<svg/>"
            qr_svg(url)
        self.assertEqual(run.call_args.args[0][-1], url)


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = build(ARTICLE.read_text(), (HERE / "note.md").read_text(),
                        load_titles(HERE / "liens.tsv"))

    def test_ordre(self):
        marks = ['<section class="couverture">', '<section class="note">',
                 "> Votre vision ne deviendra claire", "## Repères chronologiques",
                 "## Glossaire", "## Bibliographie", '<section class="annexe">']
        pos = [self.out.find(m) for m in marks]
        for m, p in zip(marks, pos):
            with self.subTest(m):
                self.assertGreaterEqual(p, 0)
        with self.subTest("ordre"):
            self.assertEqual(pos, sorted(pos))

    def test_contenu(self):
        with self.subTest("note une seule fois"):
            self.assertEqual(self.out.count("J'espère que ce livret"), 1)
        with self.subTest("auteur"):
            self.assertIn(f'<p class="auteur">{AUTEUR}</p>', self.out)
        with self.subTest("40 QR dans l'annexe"):
            annexe = self.out[self.out.find('<section class="annexe">'):]
            self.assertEqual(annexe.count("<svg"), 40)
        with self.subTest("illustration d'ouverture en couverture seulement"):
            self.assertEqual(self.out.count("l-arriere-monde-ou-l-inconscient-neutre-fs.webp"), 1)
        with self.subTest("11 figures dans le corps"):
            self.assertEqual(self.out.count("<figcaption>"), 11)
        with self.subTest("pas de front matter"):
            self.assertFalse(self.out.startswith("---"))

    def test_pages_vierges(self):
        vierge = '<section class="vierge"></section>'
        with self.subTest("verso de couverture et dos"):
            self.assertEqual(self.out.count(vierge), 2)
        with self.subTest("verso de couverture avant la note"):
            self.assertLess(self.out.find(vierge), self.out.find('<section class="note">'))
        with self.subTest("dos vierge en dernier"):
            self.assertTrue(self.out.rstrip().endswith(vierge))

    def test_titre_de_couverture(self):
        args = (ARTICLE.read_text(), (HERE / "note.md").read_text(), load_titles(HERE / "liens.tsv"))
        cases = {
            "sans titre.txt : titre de l'article": (
                None, "<h1>Exploration du lien fondamental entre l'esprit et la matière "
                      "d'après C.G. Jung et W. Pauli</h1>"),
            "une ligne du fichier par ligne du titre": (
                "Ligne une\nLigne <deux>\n\n", "<h1>Ligne une<br>Ligne &lt;deux&gt;</h1>"),
        }
        for name, (titre, attendu) in cases.items():
            with self.subTest(name):
                self.assertIn(attendu, build(*args, titre=titre))

    def test_mises_a_jour(self):
        phrase = ("Les mises à jour de ce livret sont disponibles à l'adresse "
                  '<a href="https://blog.piprime.fr/fr/arriere-monde/">blog.piprime.fr/fr/arriere-monde/</a>')
        with self.subTest("phrase"):
            self.assertEqual(self.out.count(phrase), 1)
        with self.subTest("sous la note, dans sa page"):
            self.assertLess(self.out.find("Bonne lecture"), self.out.find(phrase))
            self.assertLess(self.out.find(phrase), self.out.find("</section>", self.out.find("Bonne lecture")))
        with self.subTest("un QR-code de plus que les 40 liens"):
            self.assertEqual(self.out.count("<svg"), 41)

    def test_qr_des_mises_a_jour(self):
        with mock.patch("prepare.qr_svg", return_value="<svg/>") as qr:
            build(ARTICLE.read_text(), (HERE / "note.md").read_text(), load_titles(HERE / "liens.tsv"))
        self.assertIn(mock.call("https://blog.piprime.fr/fr/arriere-monde/"), qr.call_args_list)

    def test_note_presente_ou_absente_de_l_article(self):
        note = (HERE / "note.md").read_text()
        sans = ARTICLE.read_text().replace(note.strip(), "", 1)
        avec = sans.replace("\n---\n", "\n---\n\n" + note.strip() + "\n", 1)
        for name, article in {"absente": sans, "présente à l'identique": avec}.items():
            with self.subTest(name):
                out = build(article, note, load_titles(HERE / "liens.tsv"))
                self.assertEqual(out.count("J'espère que ce livret"), 1)


class GardeFous(unittest.TestCase):
    """Une retouche de l'article que le livret ne sait pas traiter doit l'arrêter."""

    @classmethod
    def setUpClass(cls):
        cls.article = ARTICLE.read_text()
        cls.note = (HERE / "note.md").read_text()
        cls.titles = load_titles(HERE / "liens.tsv")

    def refuse(self, article, attendu):
        with self.assertRaises(SystemExit) as e:
            build(article, self.note, self.titles)
        self.assertIn(attendu, str(e.exception))

    def test_cas(self):
        fin = "\n\n## Repères chronologiques"
        cases = {
            "note modifiée dans l'article seulement": (
                self.article.replace("\n---\n", "\n---\n\n" + self.note.strip() + " (retouchée)\n", 1),
                "note.md"),
            "adresse nue": (
                self.article.replace(fin, "\n\nVoir https://a.fr/x" + fin, 1), "https://a.fr/x"),
            "adresse entre chevrons": (
                self.article.replace(fin, "\n\nVoir <https://a.fr/y>" + fin, 1), "https://a.fr/y"),
            "illustration dans un autre format": (
                self.article.replace(fin, '\n\n<a data-caption="c" data-fancybox="g" '
                                     'data-src="/media/x.webp"><img src="/media/x.webp"></a>' + fin, 1),
                "illustration"),
        }
        for name, (article, attendu) in cases.items():
            with self.subTest(name):
                self.refuse(article, attendu)


class BlankLines(unittest.TestCase):
    def test_cas(self):
        saut = '<div class="saut"></div>'
        cases = {
            "une ligne vide : paragraphe normal": ("A\n\nB", "A\n\nB"),
            "deux lignes vides : une ligne d'espace": ("A\n\n\nB", f"A\n\n{saut}\n\nB"),
            "lignes d'espaces comptées comme vides": ("A\n\n  \n  \n  \nB",
                                                      f"A\n\n{saut}\n\n{saut}\n\n{saut}\n\nB"),
            "retour forcé (deux espaces en fin de ligne) conservé": ("A  \nB", "A  \nB"),
        }
        for name, (src, attendu) in cases.items():
            with self.subTest(name):
                self.assertEqual(blank_lines(src), attendu)

    def test_note_reelle(self):
        out = build(ARTICLE.read_text(), "Bonjour\n\n\n\nBonne lecture", load_titles(HERE / "liens.tsv"))
        self.assertIn('Bonjour\n\n<div class="saut"></div>\n\n<div class="saut"></div>\n\nBonne lecture', out)


if __name__ == "__main__":
    unittest.main()
