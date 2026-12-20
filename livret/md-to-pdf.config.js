const fs = require('fs');
const path = require('path');

// Feuille de style par défaut de md-to-pdf (le rendu de ~/bin/md2pdf.sh),
// retrouvée à côté de l'exécutable ; livret.css vient par-dessus.
const mdToPdfDir = path.resolve(path.dirname(fs.realpathSync(process.argv[1])), '..');

module.exports = {
  basedir: path.resolve(__dirname, '../hexo/source'),
  stylesheet: [path.join(mdToPdfDir, 'markdown.css'), path.resolve(__dirname, 'livret.css')],
  document_title:
    "Exploration du lien fondamental entre l'esprit et la matière d'après C.G. Jung et W. Pauli",
  // Document déclaré en français. La césure (hyphens: auto) n'opère que si
  // Chromium dispose d'un dictionnaire de césure, ce qui n'est pas le cas ici.
  script: [{ content: "document.documentElement.lang = 'fr';" }],
  // Le lanceur /usr/bin/chromium échoue sur cette machine : on vise le binaire.
  launch_options: {
    executablePath: '/usr/lib/chromium/chromium',
    args: ['--no-sandbox'],
  },
  // Marges et numéros de page sont réglés en CSS (@page) dans livret.css.
  pdf_options: {
    format: 'A4',
    printBackground: true,
    preferCSSPageSize: true,
    displayHeaderFooter: false,
  },
};
