# Dual Switch Cover — Custom Home Assistant Integration

Intégration permettant de contrôler un volet roulant piloté par **deux switchs** (montée / descente) avec suivi de position basé sur le temps.

## Installation

1. Copier le dossier `dual_switch_cover/` dans `config/custom_components/`
2. Redémarrer Home Assistant
3. Aller dans **Paramètres → Appareils & Services → Ajouter une intégration**
4. Chercher **Dual Switch Cover**
5. Renseigner le nom du volet, les deux switchs et les durées de déplacement

## Entités créées par device

| Entité | Type | Description |
|---|---|---|
| *Nom du volet* | `cover` | Contrôle principal (ouverture, fermeture, stop, position) |
| Position | `number` (slider 0–100 %) | Position courante ; modifier la valeur recalibre sans déplacer |
| Forcer la montée | `switch` | Active le relais montée sans suivi de position |
| Forcer la descente | `switch` | Active le relais descente sans suivi de position |

## Paramètres de configuration

Accessibles à la création puis via **Configurer** sur la fiche de l'appareil :

| Paramètre | Défaut | Description |
|---|---|---|
| Switch de montée | — | Entité `switch` qui active le relais montée |
| Switch de descente | — | Entité `switch` qui active le relais descente |
| Temps de montée | 30 s | Durée pour passer de 0 % à 100 % |
| Temps de descente | 30 s | Durée pour passer de 100 % à 0 % |
| Délai de démarrage | 0,5 s | Temps incompressible de démarrage moteur (sans déplacement) |

## Principe de fonctionnement

```
switch_up  ON ─────────────────────────────────── OFF
                ┌── délai démarrage ──┬── déplacement ──┐
position       [départ]              [début interpolation]  [cible]
```

- Pendant le **délai de démarrage** (`startup_delay`), les switchs sont actifs mais la position n'évolue pas.
- La **position interpolée** est recalculée chaque seconde pendant le mouvement.
- À la fin du temps calculé, les switchs sont éteints et la position est fixée à la valeur cible.
- Un `stop_cover` interrompt le mouvement et fige la position courante interpolée.

## Persistence

Toutes les valeurs — durées de déplacement, délai de démarrage et **position courante** — sont persistées dans les options de la config entry et survivent aux redémarrages de Home Assistant.

## Compatibilité

Requiert Home Assistant 2023.6 ou supérieur.
