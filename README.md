# TuxAdvisor

**0.1-dev · [Français](#français) · [MIT](LICENSE)**

TuxAdvisor helps people prepare for a move to Linux. This first command-line prototype inventories the computer it runs on. Distribution selection, upgrades and USB preparation are planned.

## Quick start

Use Python 3.10+ from the repository root. No third-party packages or administrator privileges are required. Windows uses Windows PowerShell and CIM. Linux support is experimental.

```powershell
git clone https://github.com/gdwggkp6zb-oss/TuxAdvisor.git
cd TuxAdvisor
py -3 -m tuxadvisor --lang en
```

On Linux, use `python3 -m tuxadvisor --lang en` after cloning. The report stays in the terminal. Review hardware details before sharing them publicly.

Windows reports installed memory when all module capacities are available. Linux reports usable memory and PCI graphics IDs. Unknown means the value could not be established. In a VM or WSL, results describe the environment visible to the process.

[Scope, validation and roadmap](docs/plan.md)

## Français

TuxAdvisor aide à préparer une migration vers Linux. Ce prototype en ligne de commande affiche l’inventaire du PC. Le choix de la distribution, les conseils matériels et la préparation USB sont prévus pour la suite.

Avec Git et Python 3.10 ou plus récent, reprends les deux premières commandes ci-dessus, puis lance le programme depuis le dossier TuxAdvisor.

| Système | Inventaire | Tests |
| --- | --- | --- |
| Windows 11 | `py -3 -m tuxadvisor` | `py -3 -m unittest discover -s tests -v` |
| Linux expérimental | `python3 -m tuxadvisor` | `python3 -m unittest discover -s tests -v` |

Aucune bibliothèque externe ni élévation de privilèges nécessaire. Le rapport reste dans le terminal. Relis-le avant tout partage public.

Sous Windows, PowerShell interroge CIM pour identifier les composants et additionner la capacité des barrettes. Sous Linux, la RAM correspond à la mémoire utilisable et les cartes graphiques apparaissent sous forme d’identifiants PCI. « Inconnu » indique une donnée indisponible. Dans WSL ou une machine virtuelle, seuls les composants exposés au système invité sont visibles.

[Cahier des charges, validation et feuille de route](docs/plan.md)
