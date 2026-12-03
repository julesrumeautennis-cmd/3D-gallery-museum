# Les Nymphéas en 3D

Une visite à la première personne des deux salles ovales du musée de l’Orangerie, à Paris. Les huit compositions de Claude Monet suivent le plan d’accrochage du musée. Les dimensions des tableaux viennent de sa documentation. L’architecture, les bancs et l’éclairage ont été reconstitués d’après les photographies des salles.

![La première salle de la visite](outputs/Apercu-de-la-visite.jpg)

## Visiter

[Télécharger la visite autonome](https://raw.githubusercontent.com/julesrumeautennis-cmd/3D-gallery-museum/main/outputs/Visiter-les-Nympheas.html) et ouvrir le fichier HTML dans Chrome. Il contient le moteur 3D, les textures et les panoramas et fonctionne hors ligne. Dans la vue de fichier de GitHub, le bouton **Download raw file** permet aussi de l’enregistrer.

- Utiliser ↑ et ↓ pour marcher, ← et → pour tourner, ou faire glisser la souris pour regarder autour de soi.
- Cliquer sur une toile pour afficher la reproduction complète et zoomer. **Se placer devant l’œuvre** ramène dans la salle.
- **Vue photo** ouvre le panorama de la salle. **Reprendre la marche** retrouve la position précédente.

Le [modèle GLB](outputs/Les-Nympheas.glb) contient la géométrie et les textures. Le [fichier SPZ](outputs/Les-Nympheas.spz) contient 3 709 465 splats échantillonnés sur cette géométrie et s’ouvre dans 3D Splat App.

## Reconstruire depuis les sources

La compilation a été vérifiée avec Python 3.12 et npm. Les photographies de départ et la police sont incluses dans `assets/`.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python rebuild.py
```

Le script prépare les panoramas, redresse *Le Matin aux saules*, génère les matériaux, exporte le modèle et les splats, puis assemble le HTML autonome dans `outputs/`. Les fichiers intermédiaires sont écrits dans `build/`.

L’interface et la navigation se trouvent dans `src/page.html` et `src/viewer.js`. Après une première reconstruction, une modification de l’interface peut être recompilée avec `npm run bundle` puis `python src/build.py`.

## Vérifier la visite

Avec Google Chrome installé, lancer `npm test`. Les vérifications ouvrent le HTML local hors ligne et exercent la marche, les huit œuvres, le zoom et les deux panoramas. Les captures de vérification sont écrites dans `build/`.

## Crédits

Les reproductions de sept compositions proviennent du Google Art Project via Wikimedia Commons. Pour *Le Matin aux saules*, le panorama de la deuxième salle a été redressé en prenant la reproduction du catalogue Wildenstein comme référence. Les notices des fichiers figurent dans le [manifeste des sources](src/sources.json).

Les deux panoramas et la photographie de la première salle sont de Brady Brenot. Les panoramas redimensionnés, la texture de sol dérivée de la photographie et la reproduction redressée de *Le Matin aux saules* sont disponibles sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [Salle I](https://commons.wikimedia.org/wiki/File:Mus%C3%A9e_de_L%27Orangerie_Water_Lilies_Pano_1.jpg) · [Salle II](https://commons.wikimedia.org/wiki/File:Mus%C3%A9e_de_L%27Orangerie_Water_Lilies_Pano_2.jpg) · [Photographie de référence du sol](https://commons.wikimedia.org/wiki/File:Mus%C3%A9e_de_L%27Orangerie_Water_Lilies_Room.jpg)

La disposition des salles et les dimensions des peintures sont documentées dans le [dossier pédagogique du musée de l’Orangerie](https://www.musee-orangerie.fr/sites/default/files/2024-08/Dossier_Pedagogique_Nympheas_2024.pdf#page=17). La visite utilise [Three.js](licenses/three.txt) et la police [Instrument Serif](licenses/Instrument-Serif-OFL.txt).
