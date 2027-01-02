# ISO — TuxAdvisor Community 0.8.1

## Usage

Depuis Distributions Linux ou Recommandations, sélectionner une fiche puis « Télécharger ISO… » ; le filtre reprend l’architecture sélectionnée ou détectée. « Toutes les distributions » réinitialise ce filtre. Dans l’onglet ISO, sélectionner l'architecture **de la machine cible**, puis l'image. Le scan local
est facultatif ; l'architecture détectée est un indicateur, pas une garantie de compatibilité.
Le filtre inclut les architectures sans source intégrée : dans ce cas, consulter le catalogue
existant et les sites officiels. Choisir un dossier ordinaire et confirmer le transfert.
La progression indique les octets reçus, la taille et le pourcentage si le serveur expose
Content-Length, ainsi que le débit moyen. L'annulation est coopérative ; une requête bloquée
peut prendre du temps (timeout réseau de 15 secondes par opération de socket).
Le bouton Vérifier une ISO permet également de vérifier un fichier déjà téléchargé.

## Sources intégrées

| Projet | Architecture | Origine |
|---|---|---|
| Ubuntu 26.04 LTS | x86-64 | https://releases.ubuntu.com/26.04/ |
| Ubuntu 26.04 LTS | ARM64 | https://cdimage.ubuntu.com/releases/26.04/release/ |
| Kubuntu 26.04 LTS | x86-64 | https://cdimage.ubuntu.com/kubuntu/releases/26.04/release/ |
| Xubuntu 26.04 LTS | x86-64 | https://cdimage.ubuntu.com/xubuntu/releases/26.04/release/ |
| Lubuntu 26.04 LTS | x86-64 | https://cdimage.ubuntu.com/lubuntu/releases/26.04/release/ |
| Debian 13 netinst | x86-64 / ARM64 / ARM32 / RISC-V 64 / PowerPC64 LE / s390x | https://cdimage.debian.org/debian-cd/current/ |
| Linux Mint 27 Cinnamon, MATE, Xfce | x86-64 | https://mirrors.edge.kernel.org/linuxmint/stable/27/ |
| Fedora 45 Workstation, KDE | x86-64 / ARM64 | https://dl.fedoraproject.org/pub/fedora/linux/releases/45/ (build 1.4) |
| antiX 26.1 Full | x86-64 / x86 | https://mirror.it.ubc.ca/mxlinux-iso/ANTIX/Final/antiX-26.1/ |
| openSUSE Tumbleweed DVD | x86-64 / x86 / ARM64 | https://download.opensuse.org/ |
| Arch Linux | x86-64 | https://geo.mirror.pkgbuild.com/iso/latest/ |
| Bazzite | x86-64 | https://bazzite.gg/ — sélection web uniquement |

Les 14 éditions sont accessibles. Les 13 éditions intégrées ont 24 sources architecture/édition.
Bazzite nécessite un choix d’image en fonction du GPU, du type d’appareil et du bureau ; ouvrir
son sélecteur officiel plutôt que supposer une image générique. Le bouton « Source officielle »
est également disponible pour les autres éditions, y compris si aucune image ne correspond au
filtre. Si un serveur redirige vers un miroir non autorisé, utiliser ce bouton.
« Comparer SHA-256… » fonctionne hors ligne avec une somme obtenue indépendamment auprès de
l’éditeur : le verdict ne garantit pas la provenance de cette somme.

Références complémentaires : [Mint](https://linuxmint.com/download.php),
[Fedora](https://fedoraproject.org/workstation/download/),
[antiX](https://antixlinux.com/download/), [openSUSE](https://get.opensuse.org/tumbleweed/),
[Arch](https://archlinux.org/download/), [Bazzite](https://bazzite.gg/).

Références : [Ubuntu : authentification des images](https://ubuntu.com/tutorials/how-to-verify-ubuntu),
[Debian : netinst](https://www.debian.org/distrib/netinst),
[Debian : vérification](https://www.debian.org/CD/verify).
Les pages officielles ont été consultées le 2 janvier 2027 ; aucun téléchargement ISO complet
n'a été réalisé dans l'environnement de développement. Netinst nécessite une connexion
Internet pendant l'installation. La disponibilité des versions dépend des éditeurs.
Une distribution qui change de version majeure n'est pas automatiquement substituée :
le téléchargement échoue proprement jusqu'à mise à jour des sources.
Les logiciels non intégrés ne sont pas téléchargés automatiquement.

## Sécurité et limites

- Pas de réseau au démarrage ni pendant l'inventaire. Aucun envoi de rapport matériel.
- TLS avec validation standard des certificats ; liste de sources intégrée, aucun champ URL libre.
  Redirections contrôlées vers les hôtes et chemins explicitement admis.
- Manifeste GNU ou BSD lu à la demande (taille bornée) ; seuls les noms ISO attendus par distribution,
  version et architecture sont acceptés. Les empreintes contradictoires sont rejetées.
- Transfert par blocs, limite de 20 GiB, espace disponible vérifié ; écriture temporaire
  dans le dossier choisi, comparaison SHA-256 puis relecture de l'image sur disque.
  Échec, annulation et incohérence suppriment la partie temporaire dans les conditions normales.
  En cas d'arrêt forcé ou de coupure, un fichier caché `.tuxadvisor-*.part` peut rester.
- Publication sans écrasement (renommage Windows ; lien physique atomique POSIX).
  Sous Linux utiliser un système de fichiers compatible avec les liens physiques (ext4,
  btrfs, etc.). Les systèmes incompatibles échouent sans publier d'ISO ; pas de reprise
  automatique, ni de remplacement d'une image existante.
- SHA-256 vérifie la concordance avec le manifeste récupéré en HTTPS, pas la signature
  OpenPGP ni la confiance dans la clé de l'éditeur. Pour une authentification indépendante,
  suivre les instructions officielles ci-dessus. La v0.8 ne prétend pas effectuer ce contrôle.
- Aucune ISO n'est exécutée, montée ou écrite sur une clé USB. Cette dernière fonction est prévue
  pour la v0.9.1 avec sélection et confirmation explicites du périphérique.

## CLI (sans Tk)

```sh
python3 -m tuxadvisor --iso-list
python3 -m tuxadvisor --iso-download debian-amd64 --destination .
python3 -m tuxadvisor --iso-verify debian-amd64 --iso-file debian-13.2.0-amd64-netinst.iso
```

Le nom ci-dessus est un exemple : adapter à l'image actuelle. Sur Windows utiliser `py -3`.
Ctrl+C annule le téléchargement et nettoie la partie temporaire dans les conditions normales.
Le mode CLI retourne zéro seulement lorsque la vérification réussit (ou pour la liste hors ligne).

## Qualification 0.8.1

Automatique : `python3 -m unittest discover -s tests -v`. CI Windows, Ubuntu,
et graphique Xvfb. Les essais utilisent des données fictives sans connexion externe.
Les cas testés incluent la sélection d'architecture, fichier corrompu/tronqué, absence
d'image, redirection interdite, manque d'espace, annulation, tentative d'écrasement,
traduction et actualisation de la GUI.

Essais physiques à réaliser sous GNOME, KDE Plasma et Windows 11 :
1. Lancer l'app, vérifier les cinq onglets et la lisibilité à taille normale et agrandie.
2. Choisir Debian netinst x86-64 (image plus petite qu'un desktop complet), télécharger dans
   un dossier libre, observer progression/débit et verdict. Vérifier séparément la somme officielle.
3. Vérifier le fichier local ; une seconde tentative de téléchargement ne doit pas l'écraser.
4. Annuler un transfert d'une autre image et vérifier qu'aucune ISO incomplète n'est publiée.
5. Tester une copie altérée, le changement de langue et la fermeture pendant une opération.
6. Sur ARM64, contrôler le filtre et le modèle exact avant toute installation.
7. Changer la police et le thème ; essayer Wayland/X11 si disponibles.

La validation Xvfb ne constitue pas un essai physique GNOME/KDE. Ne pas publier de rapports
ou chemins personnels sur GitHub.
