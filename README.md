# site-perso

Site personnel d'Alexis Emanuelli : recherche, projets, théâtre, CV, chantiers, et une page à part pour les cours particuliers.
En français, anglais, espagnol (d'Amérique latine) et italien : bouton FR/EN/ES/IT, choix mémorisé dans le navigateur, lien direct avec `?lang=es` (ou `fr`, `en`, `it`).
Pages statiques, sans serveur ni dépendance à installer. Dans `index.html`, les vues passent par l'ancre de l'adresse (`#recherche`, `#projets`, `#theatre`, `#cv`, `#chantiers`).

## Contenu

- `index.html` : le site. Les listes (articles, projets, chantiers) sont des tableaux au début du script.
- `cours.html` : la page des cours (ouverture sur l'IA, méthode, offre, tarifs, crédit d'impôt, ressources), hors du menu. Lien à donner aux familles : `https://aemanuelli.github.io/site-perso/cours.html`.
- `404.html` : la page affichée pour une adresse qui n'existe pas.
- `data/cv.json` : le CV dans les quatre langues. Source unique des CV PDF et du « CV sur mesure ».
- `cv/` : CV d'une page en PDF (français, anglais, espagnol, italien), sans numéro de téléphone.
- `img/` : photos (page Théâtre, photo du CV) ; `img/sig/` : spectrogrammes du jeu de test de DolphinWhistleExtractor ; `img/syn/` : formes et couleurs tirées des figures de GWT-Synesthesia ; `img/sites/` : aperçus des sites ; `img/cours/` : aperçus des fiches de cours ; `img/toninas.mp4` et `img/toninas.jpg` : vidéo (boucle muette, format 4:5) et image du compte rendu de Patagonie, à remplacer par d'autres fichiers du même nom ; `img/og.png` : image d'aperçu pour les liens partagés.
- `pdf/` : article soumis à Neural Networks ; brouillons des deux preprints de Patagonie.
- `tools/build_cv.py` : produit les PDF avec reportlab.
- `tools/build_site.py` : recopie `data/cv.json` dans `index.html`.
- `tools/i18n.py` et `.github/workflows/traductions.yml` : mise à jour des traductions.

## Traductions

Le français est la langue source. On modifie le texte français ; les autres langues suivent.

- À chaque envoi sur `main` qui touche `index.html`, `cours.html` ou `data/cv.json`, GitHub repère les textes français nouveaux ou modifiés, les fait traduire par Claude, reconstruit les CV et enregistre le résultat.
- Il faut pour cela une clé d'API Anthropic dans les secrets du dépôt : *Settings → Secrets and variables → Actions → New repository secret*, nom `ANTHROPIC_API_KEY`. Une mise à jour coûte quelques centimes. Sans la clé, le travail liste seulement les textes à traduire.
- En local : `python3 tools/i18n.py check` liste ce qui est à traduire ; `python3 tools/i18n.py update` traduit (avec `ANTHROPIC_API_KEY`) ; après une correction à la main, `python3 tools/i18n.py lock` enregistre l'état comme traduit.
- Sont suivis : les objets `{fr:…, en:…, es:…, it:…}` et le dictionnaire `T` des pages, et les champs `fr` de `data/cv.json`. Les mots-clés (`words`, `tags`, `tx`), les libellés (`labels`) et les compétences (`skills`) se modifient à la main dans chaque langue.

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

- Profil : un motif à la manière de PET (« ce poste demande un profil ___ ») et des verbaliseurs, c'est-à-dire des listes de mots par profil (`profiles` dans `data/cv.json`), en quatre langues, avec une racine de 6 lettres.
- Lignes : similarité TF-IDF entre l'annonce et chaque ligne, dans la langue de l'annonce, plus un bonus selon le profil (`prof` de chaque ligne).
- Langue : détectée par les mots outils (français, anglais, espagnol, italien), ou choisie à la main.
- PDF : jsPDF, chargé depuis cdnjs au premier clic.

## Page des cours

Les tarifs sont dans le tableau `rates` au début du script de `cours.html` (prix de l'heure et prix après crédit d'impôt) ; l'exemple chiffré du crédit d'impôt est dans le texte `tax_p`, à changer en même temps. À côté du crédit d'impôt, la loi demande le logo Services à la personne, la mention « Organisme déclaré », le numéro de déclaration NOVA et sa date de validité.
