# TuxAdvisor Community 0.7 — validation

Le module Optimisations n'identifie ni les pièces achetables ni leur compatibilité physique.
Repères de confort pour un poste : usage courant/multimédia 8 GiB, jeu/développement 16 GiB ;
serveur : dimensionnement selon charge. Ces repères heuristiques ne constituent pas des exigences
officielles des distributions. La RAM disponible est une observation ponctuelle, pas une mesure
de manque durable. La capacité utilisable est préférée à l'installée, et explicitement libellée.
Les conseils de stockage se basent sur les types HDD/SSD identifiés, sans déterminer le disque
système. Aucun téléchargement ni écriture de disque système.

## Tests automatisés

Depuis la racine :

```sh
python3 -m unittest discover -s tests -v
python3 -m tuxadvisor --version
python3 -m tuxadvisor --upgrades --usage gaming
```

Sous Windows, remplacer python3 par py -3. Sur Linux, si Xvfb et Tkinter sont disponibles :

```sh
TUXADVISOR_REQUIRE_GUI=1 xvfb-run -a /usr/bin/python3 -m unittest discover -s tests -p test_gui.py -v
```

Le test graphique doit être exécuté avec une session réelle ou virtuelle ; un test passé sous
Xvfb ne valide pas en soi GNOME ou Plasma.

## Tests manuels à réaliser

| Machine / environnement | Contrôles | Statut |
|---|---|---|
| Kubuntu KDE Plasma, PC de jeu | Scan, onglet Optimisations, profil jeux, RAM utilisable correctement nommée, SSD/HDD si détectés, avertissement NVIDIA, changement de langue | À tester |
| Ubuntu GNOME, portable | Scan, conseils pour un bureau léger et RAM selon mesure, défilement, français/anglais | À tester |
| Windows 11 | Scan, RAM installée et utilisable, conseils jeux, export JSON/TXT | À tester |
| antiX 32 bits (Python 3.10+ disponible) | CLI, mention x86 prudente, aucune capacité maximale estimée | À tester |
| ARM64 | CLI/GUI si disponibles, vérification modèle/firmware, aucune compatibilité garantie | À tester |

Pour GNOME et KDE : thème clair/sombre, police agrandie, redimensionnement, Wayland et X11 si
disponibles. Vérifier également l'absence de conseils périmés lors d'un nouveau scan et
le maintien des onglets historiques. Ne pas publier de rapports matériels personnels sur GitHub.
