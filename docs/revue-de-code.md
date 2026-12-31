# Grille de revue de code (TP7)

Règle de bienveillance : on commente le code, jamais la personne. On propose plutôt qu'on impose.

| Critère | Questions à se poser | OK / À revoir | Commentaire |
|---|---|---|---|
| Lisibilité | Noms explicites ? Fonctions courtes ? PEP 8 respecté ? | OK | Noms métier cohérents, fonctions courtes et typées |
| Correction | Cas limites traités ? Erreurs gérées par des exceptions métier ? Besoin de la user story couvert ? | OK | Tous les scénarios Gherkin et bornes couverts (mots vides, doublons, limite 50) |
| Conception | Une responsabilité par classe ? Couches respectées (pas de règle métier dans l'API) ? Pas de duplication ? | OK | Index inversé dédié (`IndexTexte`), liste ordonnée dédiée (`ListeFavoris`) |
| Sécurité | Entrées validées ? Aucun secret dans le code ? | OK | Normalisation Unicode sûre, aucun secret |
| Tests | Un test par scénario Gherkin ? Tests lisibles (AAA) ? CI et Quality Gate vertes ? | OK | Tous les tests d'acceptation verts, ruff et couverture >= 80 % |

## Relecture par l'IA (3e relecteur)

- Ce que l'IA a signalé et que nous avions vu : gestion des mots vides (« de la ») dans la recherche par mots-clés et conservation de l'ordre d'insertion pour les favoris.
- Ce que l'IA a signalé et que nous n'avions pas vu : vérifier le tri final par nom dans `IndexTexte.rechercher()` lorsque plusieurs produits correspondent.
- Ce que nous avons vu et que l'IA a manqué : cohérence du nommage des exceptions métier (`ListeFavorisPleine` héritant de `ErreurSoukConnect`).
- Remarques de l'IA rejetées, et pourquoi : suggestion d'ajouter une recherche floue (distance de Levenshtein) hors périmètre des critères d'acceptation de l'US-33.
