# Journal IA

Règle d'or : je dois pouvoir expliquer chaque ligne que je commite.
Une entrée par usage en zone orange (et par usage notable en zone verte).

| Date | TP | Outil | Prompt (résumé) | Gardé | Modifié ou rejeté, et pourquoi | Vérifié par |
|---|---|---|---|---|---|---|
| 2026-09-15 | TP1 | Assistant de l'établissement | « Explique la différence entre git add et git commit » | L'explication des zones | Rien : confirmée par le chapitre 2 de Pro Git | Lecture de la doc |
| 2026-12-20 | TP2 | Assistant autorisé | « Modélise les produits et les paiements de SoukConnect en Python orienté objet. » | Rien (audit uniquement) | Rejeté : hiérarchie 4 niveaux, getters/setters, GestionnaireBoutique, isinstance, float | Revue critique & pytest |
| 2026-12-31 | TP4 | Assistant autorisé | « Compléter FileCommandes, RetirerArticle, ChangerQuantite et interpréter les mesures TP4 » | Implémentation des méthodes et interprétation des mesures | Vérifié la conformité aux signatures, exceptions et complexités attendues | pytest (95 passed), ruff check & mesure_tp4 |

# Audit IA — Modélisation produits et paiements (TP2 SoukConnect)

## Prompt
« Modélise les produits et les paiements de SoukConnect en Python orienté objet. »

## Défauts relevés
- **Hiérarchie trop profonde** : EntiteBase -> CatalogueItem -> ProduitPhysique -> ProduitArtisanal.
- **Getters/setters** : get_prix(), set_stock() sans validation ni @property.
- **Classe Dieu (GestionnaireBoutique)** : mélange panier, stock, calcul du total et routage du paiement.
- **Chaîne isinstance** : payer() teste le type de paiement via isinstance au lieu du polymorphisme.
- **Prix en float** : risque d'imprécision sur les montants monétaires.

## Ce que j'aurais fait autrement
- Représenter les montants en Decimal avec un helper d'arrondi (arrondir()).
- Utiliser le polymorphisme (Protocol ou stratégie) pour gérer les différents types de paiement.
- Séparer Panier (brouillon) et Commande (lignes figées, réservation « tout ou rien » et table de transitions TRANSITIONS).
