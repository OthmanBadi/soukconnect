"""Coffret coopératif : composition optimisée de produits sous budget."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from soukconnect.commande import FRAIS_LIVRAISON, SEUIL_LIVRAISON_GRATUITE
from soukconnect.equitable import RepartitionEquitable, repartir_lignes
from soukconnect.outils import arrondir
from soukconnect.produit import Produit

SEUIL_OPTIMISATION_EXACTE = 20


@dataclass(frozen=True)
class Coffret:
    produits: tuple[Produit, ...]
    sous_total: Decimal
    frais_livraison: Decimal
    total: Decimal
    budget: Decimal
    budget_restant: Decimal
    livraison_offerte: bool
    economie_livraison: Decimal
    nombre_cooperatives: int
    repartition: RepartitionEquitable


def _calculer_livraison(
    produits: list[Produit], sous_total: Decimal
) -> tuple[Decimal, bool, Decimal]:
    if not produits:
        return Decimal("0.00"), False, Decimal("0.00")
    poids = sum((p.poids_kg for p in produits), Decimal("0"))
    if poids == 0:
        return Decimal("0.00"), False, Decimal("0.00")
    if sous_total > SEUIL_LIVRAISON_GRATUITE:
        return Decimal("0.00"), True, arrondir(FRAIS_LIVRAISON)
    return arrondir(FRAIS_LIVRAISON), False, Decimal("0.00")


def _score(
    selection: list[Produit],
    sous_total: Decimal,
    total: Decimal,
    multi_cooperatives: bool,
) -> tuple[int, Decimal, int, Decimal] | tuple[Decimal, int, int, Decimal]:
    nb_coops = len({p.cooperative.nom for p in selection if p.cooperative})
    if multi_cooperatives:
        return (nb_coops, sous_total, len(selection), -total)
    return (sous_total, nb_coops, len(selection), -total)


def _optimiser_exact(
    eligibles: list[Produit],
    budget: Decimal,
    multi_cooperatives: bool,
    max_articles: int,
) -> list[Produit]:
    meilleure_selection: list[Produit] = []
    meilleur_score: tuple[int, Decimal, int, Decimal] | tuple[Decimal, int, int, Decimal] | None = (
        None
    )
    courant: list[Produit] = []

    def explorer(index: int, sous_total: Decimal) -> None:
        nonlocal meilleure_selection, meilleur_score
        if courant:
            frais, _, _ = _calculer_livraison(courant, sous_total)
            total = arrondir(sous_total + frais)
            if total <= budget:
                note = _score(courant, sous_total, total, multi_cooperatives)
                if meilleur_score is None or note > meilleur_score:
                    meilleur_score = note
                    meilleure_selection = list(courant)
        if len(courant) == max_articles:
            return
        for i in range(index, len(eligibles)):
            produit = eligibles[i]
            nouveau_sous_total = arrondir(sous_total + produit.prix)
            if nouveau_sous_total > budget:
                break
            courant.append(produit)
            explorer(i + 1, nouveau_sous_total)
            courant.pop()

    explorer(0, Decimal("0.00"))
    return meilleure_selection


def _optimiser_glouton(
    eligibles: list[Produit],
    budget: Decimal,
    multi_cooperatives: bool,
    max_articles: int,
) -> list[Produit]:
    selection: list[Produit] = []
    restants = list(eligibles)
    sous_total = Decimal("0.00")

    while len(selection) < max_articles and restants:
        meilleur_index: int | None = None
        meilleur_score: (
            tuple[int, Decimal, int, Decimal] | tuple[Decimal, int, int, Decimal] | None
        ) = None
        for i, produit in enumerate(restants):
            nouveau_sous_total = arrondir(sous_total + produit.prix)
            if nouveau_sous_total > budget:
                continue
            candidat = [*selection, produit]
            frais, _, _ = _calculer_livraison(candidat, nouveau_sous_total)
            total = arrondir(nouveau_sous_total + frais)
            if total > budget:
                continue
            note = _score(candidat, nouveau_sous_total, total, multi_cooperatives)
            if meilleur_score is None or note > meilleur_score:
                meilleur_score = note
                meilleur_index = i
        if meilleur_index is None:
            break
        choisi = restants.pop(meilleur_index)
        selection.append(choisi)
        sous_total = arrondir(sous_total + choisi.prix)

    return selection


def composer_coffret(
    produits: Iterable[Produit],
    budget: Decimal,
    *,
    multi_cooperatives: bool = True,
    max_articles: int = 5,
) -> Coffret:
    if not isinstance(budget, Decimal):
        raise TypeError("Le budget doit être un Decimal, par exemple Decimal('550.00')")
    if budget <= 0:
        raise ValueError("Le budget doit être strictement positif")
    if isinstance(max_articles, bool) or not isinstance(max_articles, int) or max_articles < 1:
        raise ValueError("Le nombre maximal d'articles doit être un entier positif")

    budget_arrondi = arrondir(budget)
    vus: set[str] = set()
    eligibles: list[Produit] = []
    for produit in produits:
        if produit.sku in vus or not produit.est_disponible(1):
            continue
        if produit.prix <= budget_arrondi:
            vus.add(produit.sku)
            eligibles.append(produit)
    eligibles.sort(key=lambda p: (p.prix, p.sku))

    if len(eligibles) <= SEUIL_OPTIMISATION_EXACTE:
        selection = _optimiser_exact(eligibles, budget_arrondi, multi_cooperatives, max_articles)
    else:
        selection = _optimiser_glouton(eligibles, budget_arrondi, multi_cooperatives, max_articles)

    selection.sort(key=lambda p: (p.prix, p.sku))
    sous_total = arrondir(sum((p.prix for p in selection), Decimal("0.00")))
    frais, offerte, economie = _calculer_livraison(selection, sous_total)
    total = arrondir(sous_total + frais)
    restant = arrondir(budget_arrondi - total)
    nb_coops = len({p.cooperative.nom for p in selection if p.cooperative})
    repartition = repartir_lignes([(p, p.prix) for p in selection], frais_livraison=frais)
    return Coffret(
        produits=tuple(selection),
        sous_total=sous_total,
        frais_livraison=frais,
        total=total,
        budget=budget_arrondi,
        budget_restant=restant,
        livraison_offerte=offerte,
        economie_livraison=economie,
        nombre_cooperatives=nb_coops,
        repartition=repartition,
    )
