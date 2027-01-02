# Roadmap / Feuille de route

Objectif : aider à choisir, vérifier et préparer une installation Linux sur une machine réelle, sans confondre détection matérielle et compatibilité effective.

| Version | Objectif |
|---|---|
| 0.1 | Inventaire initial |
| 0.2 | Collecte native Windows et Linux, architecture et GPU |
| 0.3 | Exports JSON/TXT, comparaison des rapports |
| 0.4 | Interface graphique bilingue, RAM détaillée et identification du bureau |
| 0.4.1 | Correctif d'affichage, validation GNOME |
| 0.5 | Catalogue versionné des distributions (sources officielles, architecture, support) |
| 0.6 | Recommandations explicables selon le matériel et les usages |
| 0.7 | Pistes d’améliorations matérielles hors ligne et validation |
| 0.8.1 | Couverture ISO du catalogue, accès direct depuis les recommandations, repli officiel |
| 0.8 | Téléchargement HTTPS et vérification SHA-256 des images ISO |
| 0.9.0 | Portable Windows x64, Linux x64, Linux x86 expérimental, emballage du runtime, essais sur clé USB |
| 0.9.1 | Préparation de clés USB avec confirmation explicite du support, protection de la clé contenant TuxAdvisor, aucun effacement implicite |
| 0.9.2 | Corrections issues des tests multi-machines |
| 1.0 | Première version stable après validation et packaging par plateforme |

Les versions 0.x restent des prototypes. Documenter les sources, les limitations et les écarts de mesure. Ne pas demander de numéro de série, nom de compte ni adresse réseau. Ne modifier ni les disques ni le firmware lors de la collecte. Préserver les données de l'utilisateur et distinguer l'édition Community publique de futurs composants Pro privés.

## Exigences de validation graphique (validées par le porteur du projet)

GNOME et KDE Plasma : priorité haute pour chaque version Community et Professional ; vérifier lisibilité, agrandissement de police/mise à l'échelle, thème clair/sombre et redimensionnement, Wayland et X11 lorsque disponibles. Xfce, Cinnamon, LXQt et MATE : qualification progressive. Sur Linux 32 bits, conserver le CLI si la session graphique ou Tk n'est pas disponible.

Un test sans écran ou un test sous écran virtuel ne constitue pas une validation physique de GNOME/KDE. Ne pas déclarer une plateforme validée sans test correspondant.

Voir [architecture](architecture.md), [catalogue](catalogue.md) et [validation V0.5](validation-v05.md).

Validation 0.7 : voir [fiche de tests](validation-v07.md).

Validation 0.7 : GNOME et KDE Plasma confirmés par le porteur du projet ; Windows et Xvfb automatisés réussis.
Validation 0.8 : voir [ISO](iso.md).

Validation 0.8.1 rapportée : KDE, téléchargement ISO réel, Bazzite (redirection officielle), inventaire et recommandations réussis. GNOME et optimisations sur plusieurs machines restent à approfondir.
