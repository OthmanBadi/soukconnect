"""Transparence équitable : répartition entre coopératives (92 %) et plateforme (8 %)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from soukconnect.commande import Commande, StatutCommande
from soukconnect.outils import arrondir
from soukconnect.panier import Panier
from soukconnect.produit import Produit

TAUX_COMMISSION = Decimal("0.08")
_STATUTS_ACTIFS = {StatutCommande.PAYEE, StatutCommande.EXPEDIEE, StatutCommande.LIVREE}


@dataclass(frozen=True)
class PartCooperative:
    cooperative: str
    montant_brut: Decimal
    part_cooperative: Decimal
    commission_plateforme: Decimal


@dataclass(frozen=True)
class RepartitionEquitable:
    montant_produits: Decimal
    part_cooperatives: Decimal
    commission_plateforme: Decimal
    frais_livraison: Decimal
    par_cooperative: tuple[PartCooperative, ...]

    @property
    def taux_cooperative_pct(self) -> float:
        if self.montant_produits == 0:
            return 0.0
        return round(float(self.part_cooperatives / self.montant_produits * 100), 1)


def calculer_part_montant(
    montant: Decimal,
    taux_commission: Decimal = TAUX_COMMISSION,
) -> tuple[Decimal, Decimal]:
    if montant < 0:
        raise ValueError("Le montant ne peut pas être négatif")
    if not (Decimal("0") <= taux_commission <= Decimal("1")):
        raise ValueError("Le taux de commission doit être compris entre 0 et 1")
    brut = arrondir(montant)
    commission = arrondir(brut * taux_commission)
    part_cooperative = arrondir(brut - commission)
    return part_cooperative, commission


def _nom_cooperative(produit: Produit) -> str:
    return produit.cooperative.nom if produit.cooperative else "Coopérative partenaire"


def repartir_produit(produit: Produit) -> PartCooperative:
    brut = arrondir(produit.prix)
    part_coop, commission = calculer_part_montant(brut)
    return PartCooperative(_nom_cooperative(produit), brut, part_coop, commission)


def repartir_lignes(
    lignes: Iterable[tuple[Produit, Decimal]],
    frais_livraison: Decimal = Decimal("0"),
) -> RepartitionEquitable:
    totaux_par_coop: dict[str, Decimal] = defaultdict(Decimal)
    for produit, montant in lignes:
        totaux_par_coop[_nom_cooperative(produit)] += montant

    parts: list[PartCooperative] = []
    for nom, brut in sorted(totaux_par_coop.items(), key=lambda item: (-item[1], item[0])):
        brut_arrondi = arrondir(brut)
        part_coop, commission = calculer_part_montant(brut_arrondi)
        parts.append(PartCooperative(nom, brut_arrondi, part_coop, commission))

    montant_produits = sum((p.montant_brut for p in parts), Decimal("0.00"))
    part_cooperatives = sum((p.part_cooperative for p in parts), Decimal("0.00"))
    commission_plateforme = sum((p.commission_plateforme for p in parts), Decimal("0.00"))
    return RepartitionEquitable(
        montant_produits=arrondir(montant_produits),
        part_cooperatives=arrondir(part_cooperatives),
        commission_plateforme=arrondir(commission_plateforme),
        frais_livraison=arrondir(frais_livraison),
        par_cooperative=tuple(parts),
    )


def repartir_panier(panier: Panier) -> RepartitionEquitable:
    return repartir_lignes([(ligne.produit, ligne.sous_total()) for ligne in panier.lignes])


def repartir_commande(commande: Commande) -> RepartitionEquitable:
    paires = [(ligne.produit, ligne.sous_total()) for ligne in commande.lignes]
    brut_total = sum((montant for _, montant in paires), Decimal("0"))
    net_total = commande.sous_total()
    if brut_total > 0 and net_total != brut_total:
        ajustees = [
            (produit, arrondir(montant * net_total / brut_total)) for produit, montant in paires
        ]
        ecart = arrondir(net_total - sum((montant for _, montant in ajustees), Decimal("0")))
        if ecart != Decimal("0.00"):
            idx_max = max(range(len(ajustees)), key=lambda i: ajustees[i][1])
            produit_max, montant_max = ajustees[idx_max]
            ajustees[idx_max] = (produit_max, arrondir(montant_max + ecart))
        paires = ajustees
    return repartir_lignes(paires, frais_livraison=commande.frais_livraison())


def cumuler_impact(commandes: Iterable[Commande]) -> tuple[int, RepartitionEquitable]:
    actives = [c for c in commandes if c.statut in _STATUTS_ACTIFS]
    agregats: dict[str, list[Decimal]] = {}
    frais_total = Decimal("0.00")

    for commande in actives:
        rep = repartir_commande(commande)
        frais_total += rep.frais_livraison
        for part in rep.par_cooperative:
            if part.cooperative not in agregats:
                agregats[part.cooperative] = [Decimal("0.00"), Decimal("0.00"), Decimal("0.00")]
            agregats[part.cooperative][0] += part.montant_brut
            agregats[part.cooperative][1] += part.part_cooperative
            agregats[part.cooperative][2] += part.commission_plateforme

    parts = tuple(
        PartCooperative(nom, arrondir(val[0]), arrondir(val[1]), arrondir(val[2]))
        for nom, val in sorted(agregats.items(), key=lambda item: (-item[1][0], item[0]))
    )
    montant_produits = sum((p.montant_brut for p in parts), Decimal("0.00"))
    part_cooperatives = sum((p.part_cooperative for p in parts), Decimal("0.00"))
    commission_plateforme = sum((p.commission_plateforme for p in parts), Decimal("0.00"))
    return len(actives), RepartitionEquitable(
        montant_produits=arrondir(montant_produits),
        part_cooperatives=arrondir(part_cooperatives),
        commission_plateforme=arrondir(commission_plateforme),
        frais_livraison=arrondir(frais_total),
        par_cooperative=parts,
    )
