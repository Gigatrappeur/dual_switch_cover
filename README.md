# Dual Switch Cover — Custom Home Assistant Integration

Intégration permettant de contrôler un volet roulant piloté par **deux switchs** (montée / descente) avec suivi de position basé sur le temps.

## Installation

1. Copier le dossier `dual_switch_cover/` dans `config/custom_components/`
2. Redémarrer Home Assistant
3. Aller dans **Paramètres → Appareils & Services → Ajouter une intégration**
4. Chercher **Dual Switch Cover**
5. Sélectionner les deux switchs et nommer le volet

## Entités créées par device

| Entité | Type | Description |
|---|---|---|
| *Nom du volet* | `cover` | Contrôle principal (ouverture, fermeture, stop, position) |
| Position | `number` (slider 0–100 %) | Position courante ; modifier la valeur déplace le volet |
| Temps de montée | `number` (boîte, secondes) | Durée pour passer de 0 % à 100 % |
| Temps de descente | `number` (boîte, secondes) | Durée pour passer de 100 % à 0 % |
| Délai de démarrage | `number` (boîte, secondes) | Temps incompressible de démarrage moteur (sans déplacement) |
| Forcer la montée | `button` | Déclenche une montée complète (→ 100 %) |
| Forcer la descente | `button` | Déclenche une descente complète (→ 0 %) |

## Principe de fonctionnement

```
switch_up  ON ─────────────────────────────────── OFF
                ┌── délai démarrage ──┬── déplacement ──┐
position       [départ]              [début interpolation]  [cible]
```

- Pendant le **délai de démarrage** (`startup_delay`), les switchs sont actifs mais la position n'évolue pas (temps incompressible de mise en route du moteur).
- La **position interpolée** est recalculée chaque seconde pendant le mouvement.
- À la fin du temps calculé, les switchs sont éteints et la position est fixée à la valeur cible.
- Un `stop_cover` interrompt le mouvement et fige la position courante interpolée.

## Persistence

Les valeurs de `Temps de montée`, `Temps de descente` et `Délai de démarrage` sont persistées dans les options de la config entry : elles survivent aux redémarrages de Home Assistant.

## Compatibilité

Requiert Home Assistant 2023.6 ou supérieur.
