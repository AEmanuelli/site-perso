# site-perso

Site personnel d'Alexis Emanuelli : recherche, projets, théâtre, CV, chantiers. En français et en anglais (bouton FR/EN, mémorisé dans le navigateur).
Une seule page (`index.html`), sans serveur ni dépendance à installer. Les vues passent par l'ancre de l'adresse (`#recherche`, `#projets`, `#theatre`, `#cv`, `#chantiers`).

## Contenu

- `index.html` : la page. Les listes (articles, projets, chantiers) sont des tableaux au début du script.
- `data/cv.json` : le CV, en français et en anglais. Source unique du CV PDF et du générateur « CV sur mesure ».
- `cv/` : CV d'une page en PDF (français et anglais), sans numéro de téléphone.
- `img/` : photos (page Théâtre, photo du CV) ; `img/sig/` : spectrogrammes du jeu de test de DolphinWhistleExtractor ; `img/syn/` : formes et couleurs tirées des figures de GWT-Synesthesia ; `img/og.png` : image d'aperçu pour les liens partagés.
- `pdf/` : article soumis à Neural Networks ; brouillons des deux preprints de Patagonie.
- `tools/build_cv.py` : produit les PDF avec reportlab.
- `tools/build_site.py` : recopie `data/cv.json` dans `index.html`.

## Modifier le CV

```bash
# 1. éditer data/cv.json
python3 tools/build_cv.py      # reportlab, pypdf, polices Carlito, rsvg-convert
python3 tools/build_site.py
```

Version personnelle avec téléphone, à garder hors du dépôt :

```bash
python3 tools/build_cv.py --phone "+33 …" --out /tmp/cv
```

## CV sur mesure

On colle une annonce, la page choisit le profil et les lignes du CV, puis produit un PDF.

- Profil : un motif à la manière de PET (« ce poste demande un profil ___ ») et des verbaliseurs, c'est-à-dire des listes de mots par profil (`profiles` dans `data/cv.json`), avec une racine de 6 lettres pour réunir le français et l'anglais.
- Lignes : similarité TF-IDF entre l'annonce et chaque ligne, plus un bonus selon le profil (`prof` de chaque ligne).
- Langue : détectée par les mots outils, ou choisie à la main.
- PDF : jsPDF, chargé depuis cdnjs au premier clic.
