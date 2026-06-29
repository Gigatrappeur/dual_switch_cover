# Changelog

## [1.2.0] — 2026-06-29

### Ajouté
- **Persistence de la position** : la position du volet est désormais sauvegardée dans les options de la config entry à chaque fin de mouvement et à chaque recalibration manuelle. Elle est restaurée au redémarrage de Home Assistant.

### Détails techniques
- Nouvelle constante `OPT_POSITION` dans `const.py`.
- Nouvelle méthode `_save_position()` sur `DualSwitchCoverHub` : synchrone, no-op si l'entrée n'existe pas (tests).
- Appelée dans `_async_cancel_movement()` (fin de mouvement) et `set_position()` (recalibration via slider).
- Le paramètre `position` du constructeur du hub est lu depuis `entry.options` au démarrage.

---

## [1.1.0] — 2026-06-29

### Modifié (breaking)
- **Les entités `Temps de montée`, `Temps de descente` et `Délai de démarrage` sont supprimées.** Ces paramètres sont désormais des options de configuration, accessibles via **Paramètres → Appareils & Services → (appareil) → Configurer**.

> ⚠️ **Migration** : si des automatisations ou des cartes Lovelace référençaient ces entités (`number.*_up_time`, `number.*_down_time`, `number.*_startup_delay`), elles doivent être mises à jour. Les valeurs sont à resaisir dans le formulaire d'options lors du premier démarrage (les valeurs par défaut sont appliquées automatiquement jusqu'à cette resaisie).

### Ajouté
- Les trois paramètres de durée sont intégrés dans le formulaire de configuration initial (création) et dans le formulaire d'options (modification ultérieure).
- Les valeurs pré-remplissent le formulaire avec les valeurs actuellement sauvegardées.

---

## [1.0.0] — initial

- Contrôle d'un volet roulant via deux switchs (montée / descente).
- Suivi de position interpolé basé sur le temps de déplacement.
- Délai de démarrage configurable.
- Entités : `cover`, `number` (position), `switch` (force montée / force descente).
- Config flow et options flow.
- Suite de tests pytest complète.
