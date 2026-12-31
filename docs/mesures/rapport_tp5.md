# Rapport de mesures · TP5

Binôme : Othman BADI · Date : 2026-04-20 · Machine : Windows 11, Python 3.12.10

## 1. Prédictions (écrites AVANT de lancer le script, IA éteinte)

| Opération | Complexité prédite | Temps prédit pour n = 100 000 si n = 1 000 prend 1 unité |
|---|---|---|
| Filtre linéaire d'une fourchette de prix | O(n) | ~100 unités |
| Recherche dans l'arbre binaire (prix aléatoires) | O(log n + k) | ~1,7 unité |
| Liste triée + bisect | O(log n + k) | ~1,7 unité |
| Construction de l'arbre avec des prix déjà triés | O(n²) | doubler n multiplie le temps par 4 |

## 2. Mesures

Tableau affiché par `python -m mesures.bench_tp5` (médiane de 5 séries).

| n | hauteur de l'arbre | linéaire (ms) | arbre (ms) | bisect (ms) |
|---|---|---|---|---|
| 1 000 | 23 | 0.1792 | 0.0076 | 0.0016 |
| 10 000 | 30 | 1.8924 | 0.0045 | 0.0011 |
| 100 000 | 39 | 17.5098 | 0.0053 | 0.0023 |

Arbre dégénéré (prix insérés dans l'ordre croissant) :
- `n = 1 000` : hauteur `1 000`, construction en `158.4 ms`
- `n = 2 000` : hauteur `2 000`, construction en `592.3 ms` (×3,74)
- `n = 4 000` : hauteur `4 000`, construction en `2177.0 ms` (×3,68)

![Courbe temps = f(n)](courbe_tp5.png)

## 3. Interprétation (trois phrases au minimum)

1. Prédiction et mesure concordent bien pour chaque structure : le filtre linéaire passe de `0,1792 ms` à `17,5098 ms` entre `n = 1 000` et `n = 100 000` (rapport de `×97,7`, très proche des `×100` prédits), tandis que l'arbre binaire (`0,0076 ms` à `0,0053 ms`) et `bisect` (`0,0016 ms` à `0,0023 ms`, soit `×1,44`) restent quasi constants de l'ordre de quelques microsecondes ; pour l'arbre dégénéré, doubler `n` multiplie le temps par `×3,74` puis `×3,68`, ce qui confirme le comportement quadratique `O(n²)`.
2. Les légers écarts (par exemple `0,0076 ms` pour `n = 1 000` contre `0,0045 ms` pour `n = 10 000` sur l'arbre, et l'avantage de `bisect` d'un facteur 2 à 4 sur l'arbre) s'expliquent par la très courte durée des requêtes (sensible au bruit système et au ramasse-miettes), par les constantes multiplicatives (la boucle de `bisect` est écrite en C sur une liste contiguë favorable au cache CPU, alors que l'arbre suit des pointeurs Python et compare des objets `Decimal`), ainsi que par le nombre de résultats `k` légèrement variable autour de 10.
3. Pour l'écran « produits entre 100 et 300 DH » de SoukConnect, je recommande `bisect` sur une liste triée si le catalogue est rarement modifié (très rapide et simple), ou un arbre binaire de recherche si les ajouts/modifications de prix sont fréquents — à condition impérative d'utiliser un arbre équilibré (AVL, arbre rouge-noir ou index B-Tree en base de données) pour éviter la dégénérescence en `O(n)` lorsque les prix arrivent dans un ordre trié.
