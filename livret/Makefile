ARTICLE = ../hexo/source/_posts/fr/l-arriere-monde-ou-l-inconscient-neutre_physique-quantique-et-psychologie-des-profondeurs-selon-pauli-et-jung.md

.PHONY: pdf imprimeur test clean

pdf: build/livret.pdf

test:
	python3 -m unittest

build/livret.md: $(ARTICLE) prepare.py note.md liens.tsv titre.txt
	mkdir -p build
	python3 prepare.py $(ARTICLE) note.md liens.tsv titre.txt > $@.tmp
	mv $@.tmp $@

build/livret.pdf: build/livret.md livret.css md-to-pdf.config.js
	# stdin fermé : sinon md-to-pdf attend sur stdin hors terminal
	md-to-pdf --config-file md-to-pdf.config.js build/livret.md < /dev/null

# PDF A3 imposé en un seul cahier : imprimer en recto-verso (retournement sur
# le bord court), plier les feuilles ensemble, coudre dans le pli.
imprimeur: build/livret-imprimeur-A3.pdf

build/livret-imprimeur-A3.pdf: build/livret.pdf impose.py
	python3 impose.py $< $@

clean:
	rm -rf build
