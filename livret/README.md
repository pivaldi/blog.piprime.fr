# Livret papier « L'arrière-monde ou l'inconscient neutre »

Fabrique, à partir de l'article du blog, un livret A4 de 36 pages à imprimer
sur feuilles A3, plier et coudre dans le pli.

## Régénérer

Depuis la racine du dépôt :

```bash
make -C livret pdf imprimeur
```

Résultat dans `livret/build/` (non versionné) :

| Fichier | Usage |
|---|---|
| `livret.pdf` | A4, pages dans l'ordre de lecture : pour relire à l'écran |
| `livret-imprimeur-A3.pdf` | A3 imposé en un seul cahier : pour l'imprimeur |

Autres cibles : `make -C livret test` (tests), `make -C livret clean` (supprime `build/`).

## Imprimer

- Fichier : `livret-imprimeur-A3.pdf` (18 faces, soit 9 feuilles A3).
- Recto-verso, **retournement sur le bord court**, sans mise à l'échelle.
- Plier les 9 feuilles ensemble, coudre ou agrafer dans le pli.
- Avant le tirage : imprimer une page de l'annexe et scanner quelques QR-codes.

## Ce qu'on peut modifier

| Pour changer… | Modifier |
|---|---|
| le texte, les liens, les illustrations | l'article du blog (chemin dans `Makefile`, variable `ARTICLE`) |
| la note personnelle (page 3) | `note.md` |
| le titre de couverture | `titre.txt` : une ligne du fichier par ligne du titre |
| le titre affiché sous un QR-code | `liens.tsv` : `adresse<TAB>titre<TAB>site` |
| l'auteur, l'adresse du blog sous la note | `prepare.py` : constantes `AUTEUR` et `BLOG` |
| police, corps, marges, sauts de page | `livret.css` |

Dans `note.md`, une ligne vide sépare deux paragraphes ; chaque ligne vide
supplémentaire ajoute une ligne d'espace.

## Quand la génération s'arrête

Elle refuse de produire un livret incomplet et dit pourquoi :

- **Lien sans titre** (ou titre sans lien) : ajouter ou retirer la ligne
  correspondante dans `liens.tsv`. Les liens sont numérotés dans leur ordre
  d'apparition ; une adresse citée plusieurs fois garde son numéro.
- **Adresse hors d'un lien** : l'écrire sous la forme `[texte](adresse)` dans
  l'article, sinon elle n'aurait ni numéro ni QR-code.
- **Illustration non reconnue** : la balise doit avoir ses attributs dans
  l'ordre `data-fancybox`, `data-src`, `data-caption`.
- **Note différente de `note.md`** : la note a été remise ou retouchée dans
  l'article ; la retirer de l'article ou reporter la modification dans `note.md`.
- **Nombre de pages non multiple de 4** (`make imprimeur`) : voir ci-dessous.

## Retomber sur un multiple de 4 pages

Un cahier plié exige un nombre de pages multiple de 4 (36 aujourd'hui, dont le
verso de couverture et le dos, laissés blancs). Après une retouche qui change
la longueur, ajuster dans `livret.css` :

- `font-size` du bloc `body` (ligne marquée `à ajuster`) ;
- le corps du glossaire (ligne marquée `glossaire`), réglé pour qu'il tienne
  sur une page ;
- les sauts de page avant « Repères chronologiques » et « Glossaire ».

Puis vérifier : `pdfinfo livret/build/livret.pdf | grep Pages`.

## Outils nécessaires

`python3` avec `pypdf`, `qrencode`, `md-to-pdf` (npm, installé globalement),
Chromium (`/usr/lib/chromium/chromium`, chemin dans `md-to-pdf.config.js`),
les polices Gentium Plus et `make`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `prepare.py` | article → `build/livret.md` (couverture, note, liens numérotés, annexe QR) |
| `impose.py` | `build/livret.pdf` → PDF A3 imposé |
| `livret.css`, `md-to-pdf.config.js` | mise en page et options du rendu |
| `test_prepare.py`, `test_impose.py` | tests |
