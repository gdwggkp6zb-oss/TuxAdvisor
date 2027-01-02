# TuxAdvisor Community 0.9.0

Prototype d'inventaire matériel en vue d'une migration Linux. Windows et Linux, Python 3.10+. **Aucune modification de partition, du firmware ou des paramètres système.** Le catalogue des distributions est disponible hors ligne. Le moteur de recommandation et les pistes d’amélioration fonctionnent hors ligne, sans certifier la compatibilité.

## Nouveautés 0.9.0 — Portable

- Archive USB autonome commune : Windows x64 et Linux x64, Linux x86 (32 bits) si la compilation expérimentale réussit ; Python et Tcl/Tk inclus ; ouvrir le lanceur du système sans installer Python.
- Les rapports et les ISO sont proposés dans des dossiers de la clé ; l'utilisateur choisit toujours le fichier ou le dossier à enregistrer.
- Les binaires sont construits nativement par GitHub Actions et testés. Voir [mode d'emploi portable, limites et licences](docs/portable.md).
- Priorité donnée aux essais multi-machines. La création de clés bootables est reportée à 0.9.1, avec protections explicites. Aucune écriture brute de disque.

## Nouveautés 0.8.1

- Accès ISO depuis les 14 fiches du catalogue et les recommandations non écartées, avec architecture détectée ou filtre choisi.
- Téléchargement et vérification intégrés pour 13 éditions : ajout de Linux Mint Cinnamon/MATE/Xfce, Fedora Workstation/KDE, antiX Full, openSUSE Tumbleweed et Arch Linux. Debian netinst couvre aussi ARM32, RISC-V 64, PowerPC64 LE et s390x.
- Bazzite : sélecteur officiel dans le navigateur, car l'image dépend du matériel. Pour toutes les éditions, bouton source officielle et comparaison locale d'une somme SHA-256 saisie, sans prétendre authentifier sa provenance.
- Les manifests GNU et BSD sont pris en charge ; les redirections hors liste restent bloquées. Aucun changement de licence MIT ni de feuille de route.
- Les nouveaux chemins sont testés avec des fichiers synthétiques ; la disponibilité réelle des serveurs et les transferts complets restent à confirmer.

## Nouveautés 0.8.0

- Cinquième onglet **ISO** : téléchargement HTTPS depuis des sources officielles intégrées, architecture cible, dossier de destination, progression/débit et annulation.
- Ubuntu 26.04 LTS (x86-64, ARM64), Kubuntu, Xubuntu et Lubuntu 26.04 LTS (x86-64), Debian 13 netinst (x86-64, ARM64). Les autres distributions restent consultables dans le catalogue.
- Lit le manifeste SHA256SUMS officiel à la demande et sélectionne la version ponctuelle la plus récente qui correspond à la source. Vérifie également une ISO locale dont le nom figure dans le manifeste actuel.
- SHA-256 vérifié après téléchargement puis relecture du fichier sur disque ; aucun écrasement, aucun téléchargement automatique, aucun accès aux périphériques USB. La signature OpenPGP n'est pas vérifiée : la concordance SHA-256 ne constitue pas une authentification indépendante de l'éditeur.
- CLI sans Tkinter : `python3 -m tuxadvisor --iso-list`, `python3 -m tuxadvisor --iso-download debian-amd64 --destination .` ou `python3 -m tuxadvisor --iso-verify debian-amd64 --iso-file /chemin/image.iso` (remplacer le nom par celui de l'ISO exacte).
- Voir [ISO : fonctionnement, sécurité, limites et validation](docs/iso.md). Les tests automatiques utilisent des données synthétiques et n'effectuent pas de téléchargement multi-Go.

## Nouveautés 0.7.0

- Quatrième onglet **Optimisations** : pistes pour la RAM, le stockage, le CPU, le GPU et l’architecture selon l’usage prévu.
- Aucune estimation de slots libres, de capacité maximale, de type de disque inconnu ou de compatibilité physique. Les repères de RAM (8/16 GiB selon l’usage) sont indicatifs, pas des minima de distribution.
- Conseils bilingues et hors ligne, fondés sur le dernier inventaire. Le profil de cet onglet peut être sélectionné indépendamment de celui des recommandations de distributions.
- CLI : `python3 -m tuxadvisor --upgrades --usage gaming --lang fr` (sans Tkinter). Sur Windows : `py -3 -m tuxadvisor --upgrades --usage gaming`.
- Tests automatisés et fiche de validation [0.7](docs/validation-v07.md). Pas de changement de licence ni de schéma d'export.

## Nouveautés 0.6.0

Troisième onglet : recommandations hors ligne, score heuristique sur 100 et explications bilingues. Les seuils minimum documentés et architectures non proposées excluent une fiche. Les autres résultats restent à vérifier, jamais certifiés compatibles. Espace libre saisi manuellement en Go décimaux ; fréquence CPU non évaluée. Le catalogue desktop ne permet pas une recommandation serveur spécifique. Les usages général et multimédia utilisent le classement généraliste. Vérifier les pilotes, Secure Boot et le modèle exact, notamment ARM64. Les données du catalogue 0.5 sont conservées sans nouvelle vérification. Voir docs/recommendations.md.

## Nouveautés 0.5.0

- Deux onglets : **Matériel** et **Distributions Linux**, disponibles en français et anglais.
- 14 fiches de distributions/éditions, dont des solutions pour PC 32 bits, ARM64 et gaming.
- Recherche et filtres combinables : architecture proposée, bureau, cycle de publication.
- Fiches détaillées : sources officielles, dates de support publiées quand connues, exigences matérielles documentées, limites d'architecture.
- Catalogue local JSON versionné avec date de vérification ; indicateur de vieillissement à 90 jours.
- Correctif 0.4.1 conservé : hauteur des lignes calculée sur la police réelle, colonnes ajustées et défilement. Les onglets d’inventaire et de catalogue réutilisent ce principe.

Le catalogue ne détermine pas automatiquement la compatibilité avec ton PC. Il ne garantit pas les pilotes, le démarrage ou les périphériques. Les informations sans source suffisante restent inconnues, non estimées. Les liens officiels s'ouvrent seulement à la demande ; seuls les téléchargements explicitement lancés dans l'onglet ISO ou via la CLI génèrent un transfert.

## Démarrer l'interface graphique

Cloner le dépôt GitHub ou décompresser l'archive source dans un dossier neuf. Pour récupérer la branche de test 0.9 :

```sh
git clone --branch dev/0.9 https://github.com/gdwggkp6zb-oss/TuxAdvisor.git
cd TuxAdvisor
```

- **Windows** : double-cliquer sur `Lancer-Interface.cmd` (Python 3.10+ avec Tcl/Tk, option habituelle de l'installateur Python).
- **Linux** : ouvrir un terminal dans le dossier décompressé et exécuter :

  ```sh
  sh Lancer-Interface.sh
  ```

  Ubuntu/Kubuntu/Debian : si Tkinter manque, installer le paquet correspondant à Python avec `sudo apt install python3-tk`. La collecte elle-même ne demande jamais de droits administrateur. Sous d'autres distributions, le nom du paquet peut varier.

Cliquer sur **Analyser le matériel**. Les informations sont présentées par catégories ; les deux boutons d'export sont activés après une analyse réussie. Choisir Français ou English change la langue sans relancer la collecte.

Les rapports restent locaux. Choisir un nouveau nom de fichier : l'outil refuse un remplacement de fichier existant. Vérifier le contenu avant de le partager.

## Ligne de commande (conservée)

```sh
sh Lancer-TuxAdvisor.sh
sh Lancer-TuxAdvisor.sh --lang en
sh Lancer-TuxAdvisor.sh --export rapport.json
sh Lancer-TuxAdvisor.sh --compare rapport03.json rapport04.json
```

Sous Windows, remplacer `sh Lancer-TuxAdvisor.sh` par `Lancer-TuxAdvisor.cmd` (cmd.exe) ou `py -3 -m tuxadvisor` (PowerShell). L'option `--gui` ouvre aussi l'interface ; `--version` affiche la version. Le mode CLI n'a pas besoin de Tkinter.

## Consulter le catalogue sans interface graphique

```sh
sh Lancer-TuxAdvisor.sh --catalog
sh Lancer-TuxAdvisor.sh --catalog --arch ARM64 --desktop GNOME
sh Lancer-TuxAdvisor.sh --catalog --search gaming --lang en
sh Lancer-TuxAdvisor.sh --catalog --detail debian-13
sh Lancer-TuxAdvisor.sh --catalog-json --arch x86
```

Filtres combinables : `--arch`, `--desktop`, `--channel` (lts, stable, regular, rolling, image), `--search`. `--catalog-json` imprime les fiches filtrées en JSON, sans lancer l'inventaire. Sous Windows, utiliser `Lancer-TuxAdvisor.cmd` ou `py -3 -m tuxadvisor`.

Une fiche ayant une date de fin de maintenance dépassée le signale ; les fiches sans date fixe invitent à vérifier la politique officielle. Un catalogue de plus de 90 jours affiche un rappel de vérification. Pour le programme de maintenance des données, voir [catalogue](docs/catalogue.md).

## Interpréter le rapport

- **RAM installée** : somme des modules si la source physique fournit toutes leurs capacités. Sur Linux, la lecture DMI avec `dmidecode` est tentée sans élévation de privilèges ; si indisponible, la valeur reste inconnue. Aucune estimation par arrondi.
- **RAM utilisable** : mémoire totale visible par le système. **RAM disponible** : capacité disponible au moment de la mesure. Elle fluctue pendant l'utilisation ; ce n'est pas un changement matériel. Les exports utilisent des octets et gardent le champ historique `ram` (Windows : installée ; Linux : utilisable).
- **Distribution** : identification de base via os-release ; le bureau et la session sont séparés. La variante Kubuntu est signalée si le bureau KDE et le méta-paquet kubuntu-desktop sont détectés sur Ubuntu. Cela ne prouve pas l'origine de l'installation. GNOME/KDE seuls ne permettent pas de déduire une distribution.
- **GPU** : rôles iGPU/dGPU et type SSD/HDD estimés à partir des informations accessibles. La VRAM dépend du pilote.
- **Démarrage et Secure Boot** : une valeur inconnue n'est pas synonyme de désactivé.
- **Architecture** : détectée séparément de celle de Python ; elle ne garantit pas la compatibilité Linux.

Les outils système facultatifs lspci, lsblk, nvidia-smi, dmidecode et dpkg-query enrichissent la collecte Linux s'ils sont disponibles et accessibles. Aucun n'est installé automatiquement. Sous Windows, PowerShell/CIM et les API système sont utilisés. Une VM ou WSL peut masquer le matériel réel.

Les rapports JSON restent au schéma 1, avec des champs facultatifs supplémentaires compatibles avec les exports 0.3. Les différences de rapports sont brutes, y compris les valeurs momentanées de mémoire et l'ordre des disques.

## English

Extract the complete ZIP; run `Lancer-Interface.cmd` on Windows or `sh Lancer-Interface.sh` on Linux. Python 3.10+ with Tkinter is required for the GUI (on Debian/Ubuntu, install python3-tk if needed). CLI remains available without Tk. Scan, switch language and export local JSON/TXT reports. Unknown data is never guessed. Installed, usable and currently available memory are separate measurements.

## Développement

```sh
python3 -m unittest discover -s tests -v
```

Windows : `py -3 -m unittest discover -s tests -v`. Le test de l'interface nécessite une session graphique, sinon il est explicitement ignoré. Voir le [plan](docs/plan.md), l'[architecture](docs/architecture.md) et les [tests manuels V0.5](docs/validation-v05.md).

Licence Community : [MIT](LICENSE). Le développement de macOS est différé. Cette version est un prototype, non un installateur final.
