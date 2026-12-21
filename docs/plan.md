# Scope / Cahier des charges

## 0.1 · Inventory / Inventaire

Start on Windows 11. Collect CPU, architecture, memory, GPUs, disks, motherboard and boot mode locally. Keep OS access in `tuxadvisor/detection` and presentation in `tuxadvisor/__main__.py`. Exclude serial numbers, account names and network identifiers. Never modify storage or firmware.

La cible prioritaire est Windows 11. Chaque module de détection fournit les mêmes champs au rapport. Les capacités sont en octets avant affichage. Un champ inaccessible reste inconnu. Le programme ne demande ni numéro de série, ni nom de compte, ni adresse réseau. Il ne modifie ni les disques ni le firmware.

## Validation

1. Run the tests in the README. / Lance les tests du README.
2. Run as a standard user on Windows. Compare CPU, RAM, GPUs and disk count with Task Manager, then boot mode and board with `msinfo32`. / Lance le programme avec un compte standard. Compare le processeur, la RAM, les GPU et le nombre de disques avec le Gestionnaire des tâches, puis le mode de démarrage et la carte mère avec `msinfo32`.
3. On Linux compare with `lscpu`, `free -h`, `lspci -nn` and `lsblk -d`. / Sous Linux, compare le processeur, la mémoire utilisable, les identifiants PCI et les disques avec ces quatre commandes.
4. Record discrepancies without personal details. / Note les écarts sans publier de données personnelles.

## Roadmap / Feuille de route

| Stage | English | Français |
| --- | --- | --- |
| 0.2 | Validate native Linux and improve GPU names | Valider Linux en natif et améliorer les noms des GPU |
| 0.3 | Bilingual interface and optional report | Interface bilingue et rapport facultatif |
| 0.4–0.6 | Match usage and hardware to a versioned catalog, explain limits and upgrades | Croiser usages et matériel avec un catalogue versionné, expliquer les limites et les améliorations |
| 1.0 | Portable builds per platform | Exécutables portables par système |
| 2.0+ | Verify official images, then add USB preparation with explicit target confirmation | Vérifier les images officielles puis préparer les clés USB après confirmation explicite du support |
