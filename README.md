# TuxAdvisor 0.2.0

Inventaire matériel local pour Windows et Linux. Python 3.10+ requis. Aucune dépendance Python externe, aucun besoin de Git pour le ZIP. L’outil ne modifie ni les partitions ni le firmware. La recommandation de distributions viendra plus tard.

## Démarrage

Décompresser toute l’archive dans un nouveau dossier, puis ouvrir le dossier contenant les deux lanceurs.

- Windows 11 → double-cliquer sur **Lancer-TuxAdvisor.cmd**. Autre possibilité dans PowerShell, `py -3 -m tuxadvisor`.
- Ubuntu, Kubuntu, Debian et autres Linux avec Python 3.10+ → ouvrir un terminal dans ce dossier et saisir `sh Lancer-TuxAdvisor.sh`. Alternative avec `python3 -m tuxadvisor`. Aucun droit administrateur nécessaire.
- Pour afficher le rapport en anglais, ajouter `--lang en` à la commande.

## Lire le rapport

Chaque disque et chaque GPU a sa propre ligne. iGPU désigne un circuit intégré et dGPU une carte dédiée. Les étiquettes sont des estimations fondées sur les noms reconnus. Une absence d’étiquette indique que le rôle reste à vérifier. La VRAM dépend des données du pilote, et peut inclure une réserve de mémoire partagée sur certains circuits. Le type SSD ou HDD sous Linux est estimé selon le bus et l’indicateur de rotation.

Windows utilise PowerShell et CIM, la capacité des modules mémoire et les propriétés du pilote. Sous Linux, la RAM utilisable peut être inférieure à la capacité installée. Les outils facultatifs lspci, lsblk et nvidia-smi enrichissent le rapport. Sans eux, les identifiants PCI peuvent remplacer les noms commerciaux. Certains GPU ARM hors PCI ne sont pas visibles. Le modèle dépend des données du constructeur.

Architecture indique la plateforme visible du système. Python indique la cible de l’interpréteur, estimée sous Linux. Une machine virtuelle ou WSL peut masquer le matériel réel. La reconnaissance des architectures ARM, RISC-V, PowerPC ou LoongArch ne garantit aucune compatibilité avec une distribution. macOS n’est pas pris en charge.

Un état Secure Boot inconnu ne signifie pas désactivé. Les informations inaccessibles restent inconnues. Relire le rapport avant tout partage.

## English

Extract the entire ZIP. Run Lancer-TuxAdvisor.cmd on Windows or `sh Lancer-TuxAdvisor.sh --lang en` on Linux. Requires Python 3.10+. Hardware inventory only. GPU roles and drive types are estimates. Missing firmware or driver details remain unknown.

[Tests et feuille de route](docs/plan.md) · [MIT](LICENSE)
