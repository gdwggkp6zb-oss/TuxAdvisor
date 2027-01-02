# TuxAdvisor Community 0.9.0 — Portable / USB

## FR — Démarrage

1. Télécharger l'archive de test complète TuxAdvisor-Community-0.9.0-Portable depuis les artefacts du workflow GitHub Actions « Portable builds » (connexion GitHub requise ; durée de conservation limitée). Décompresser **une fois** sur une clé USB, en conservant tous les dossiers. Consulter PLATEFORMES.txt : Linux-x86 est expérimental et n’est inclus que si sa compilation et ses tests réussissent.
2. Windows 10/11 x64 : double-cliquer sur `Lancer-Windows.cmd` ou `Windows-x64/TuxAdvisor.exe`.
3. Linux : ouvrir un terminal dans le dossier décompressé et exécuter `sh Lancer-Linux.sh`. Le lanceur détermine l'architecture du système utilisateur et copie seulement le binaire dans un répertoire temporaire privé, nettoyé en fin normale. Le logiciel n'est pas installé. Un dossier temporaire exécutable et suffisamment d'espace libre sont nécessaires. Sur une clé montée noexec, ce lanceur évite d'exécuter un binaire directement sur la clé.
4. Analyser, puis exporter dans Rapports ; choisir le dossier ISO pour les téléchargements. Rien n'est enregistré automatiquement. Fermer avant de retirer la clé.

Python et Tcl/Tk sont intégrés dans les binaires. Le diagnostic et les recommandations sont hors ligne. Les pilotes, un serveur d'affichage fonctionnel X11/XWayland, libc et outils système demeurent ceux de l'ordinateur. Pas de privilèges requis pour le lancement ; certaines informations matérielles restent inconnues sans droits ou outils système. Si le montage temporaire est noexec, choisir explicitement un autre TMPDIR exécutable autorisé. Si une bibliothèque système manque, lire le message et installer uniquement via le gestionnaire de paquets de la distribution, si nécessaire et volontairement. En secours, le code source et les instructions Python/Tkinter sont disponibles dans le README principal.

Cibles Linux construites sur Debian 12 (glibc 2.36 ou plus récente ; systèmes glibc, pas Alpine/musl). Sur Linux 32 bits, si le binaire expérimental est présent : utilisateurs i386/i686 ; ordinateur x86 compatible. Les systèmes plus anciens ne sont pas garantis. ARM64, macOS, Windows 32 bits non inclus. Windows : binaire de test non signé, vérifier SHA-256 et provenance avant de lancer ; ne pas désactiver les protections système. Le SHA-256 fourni détecte des écarts de contenu, pas l'identité de l'éditeur.

## EN — Start

Extract the complete archive from the Portable builds workflow onto a USB drive once. Check PLATEFORMES.txt: the experimental Linux-x86 binary is included only after a successful build and smoke test. On Windows x64 double-click Lancer-Windows.cmd or Windows-x64/TuxAdvisor.exe. On Linux run `sh Lancer-Linux.sh` from the extracted directory: it chooses 32/64-bit Linux and runs a temporary private copy, cleaned on normal exit. Python and Tcl/Tk are bundled. Reports and ISO dialogs default to the corresponding USB folders. No automatic installs, disk writing or privilege elevation. Close before unplugging. Linux requires glibc 2.36+, a working display (X11/XWayland), executable temporary storage, and sufficient space. Older distributions and ARM/macOS are not supported by these builds. Windows binaries are unsigned test builds; verify provenance and SHA-256 without disabling security protections.

## Validation / licences

- CI native x64 Windows et Debian x64 ; i386 expérimental, contrôle de l'exécutable réellement gelé, des cinq onglets Tk, du catalogue, de l'architecture, des certificats TLS système et de la version.
- Vérification sur les ordinateurs réels : MSI GE60, Lenovo L512, Acer, Dell antiX 32 bits, PC gaming. Tester depuis USB, sans Python installé, sous GNOME et KDE ; tester scan, optimisations, ISO et export. Aucune écriture de clé bootable à ce stade.
- Le code TuxAdvisor reste MIT. Conserver les notices des composants tiers fournies dans chaque dossier de plateforme. Les sources et avis des paquets Debian, de Python, Tcl/Tk et PyInstaller sont indiqués dans Licences-tierces. Le bundle reste destiné aux tests avant qualification de distribution publique.
