# Prédictions · TP4 (IA éteinte)

| Besoin de SoukConnect | Structure choisie | Opération dominante | Complexité prédite |
|---|---|---|---|
| Annuler la dernière modification du panier | Pile (LIFO) | Empiler / dépiler (`append` / `pop`) | O(1) |
| Préparer les commandes dans l'ordre d'arrivée | File (FIFO, `deque` ou liste chaînée) | Enfiler / défiler (`append` / `popleft`) | O(1) |
| Retrouver un produit par sa référence (SKU) | Table de hachage (`dict`) | Recherche par clé (`catalogue[sku]`) | O(1) en moyenne |
| Retirer le premier élément d'une liste Python (`list.pop(0)`) | — | Suppression en tête avec décalage | O(n) |

Prédiction : si la recherche linéaire prend 1 unité pour 1 000 produits, elle prendra 100 unités pour 100 000.

## Mesures (`python -m mesures.mesure_tp4`)

```text
            n | linéaire (ms) |    index (ms) |   pop(0) (ms) |  popleft (ms)
         1000 |       0.05294 |       0.00014 |       0.13240 |       0.04520
        10000 |       0.54538 |       0.00015 |      10.09410 |       0.49090
       100000 |       5.75590 |       0.00014 |    1016.28720 |       5.32360
```

## Interprétation

- **Facteurs multiplicatifs quand `n` est multiplié par 10 :**
  - **Recherche linéaire (`O(n)`)** : le temps est multiplié par ~10 à chaque palier (`0,053 ms → 0,545 ms → 5,756 ms`, soit ×108,7 entre 1 000 et 100 000), ce qui confirme la prédiction (×100).
  - **Index par SKU (`O(1)` en moyenne)** : le temps reste constant (~0,00014 ms) quelle que soit la taille du catalogue, comme prédit.
  - **`vider_deque` avec `popleft()` (`O(n)` au total)** : chaque `popleft()` coûte `O(1)`, donc vider `n` éléments coûte `O(n)` ; le temps est multiplié par ~10 à chaque palier (`0,045 ms → 0,491 ms → 5,324 ms`).
  - **`vider_liste` avec `pop(0)` (`O(n²)` au total)** : le temps est multiplié par ~100 quand `n` est multiplié par 10 (`0,132 ms → 10,094 ms → 1 016,287 ms`).
- **Pourquoi vider une liste avec `pop(0)` est-il si lent alors qu'un seul `pop(0)` semble instantané ?**
  Un seul appel à `list.pop(0)` coûte `O(n)` (décalage des `n - 1` éléments restants), ce qui reste de l'ordre de quelques microsecondes pour un appel isolé. En revanche, vider toute la liste appelle `pop(0)` `n` fois de suite, ce qui effectue `(n - 1) + (n - 2) + ... + 1 = n(n - 1)/2` décalages, soit une complexité quadratique `O(n²)` qui dépasse la seconde dès `n = 100 000`.
