"""Objets de transfert (DTO) : ce que l'API reçoit et renvoie, validé par Pydantic.

Le contrat exprime les montants en centimes entiers (14990 = 149,90 DH), comme l'atelier A5.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import BaseModel, Field

from soukconnect.coffret import Coffret
from soukconnect.commande import Commande
from soukconnect.equitable import (
    PartCooperative,
    RepartitionEquitable,
    repartir_commande,
    repartir_panier,
)
from soukconnect.panier import Panier
from soukconnect.produit import Produit, ProduitEnStock, ProduitNumerique


def centimes(montant: Decimal) -> int:
    return int((montant * 100).to_integral_value(rounding=ROUND_HALF_UP))


class ProduitDto(BaseModel):
    sku: str
    nom: str
    prix: int = Field(description="Prix en centimes de dirham")
    type: Literal["en_stock", "sur_mesure", "numerique"]
    stock: int | None = Field(description="null si le produit n'est pas stocké")
    disponible: bool
    categorie: str | None
    cooperative: str | None
    delai_livraison_jours: int

    @classmethod
    def depuis(cls, produit: Produit, categorie: str | None) -> ProduitDto:
        if isinstance(produit, ProduitEnStock):
            type_, stock = "en_stock", produit.stock
        elif isinstance(produit, ProduitNumerique):
            type_, stock = "numerique", None
        else:
            type_, stock = "sur_mesure", None
        return cls(
            sku=produit.sku,
            nom=produit.nom,
            prix=centimes(produit.prix),
            type=type_,
            stock=stock,
            disponible=produit.est_disponible(),
            categorie=categorie,
            cooperative=produit.cooperative.nom if produit.cooperative else None,
            delai_livraison_jours=produit.delai_livraison_jours(),
        )


class CategorieDto(BaseModel):
    nom: str
    nombre_produits: int
    enfants: list[CategorieDto] = []


class PanierIn(BaseModel):
    nom: str = "Client invité"
    email: str = "invite@example.ma"
    ville: str = "Casablanca"


class LigneIn(BaseModel):
    sku: str
    quantite: int = Field(default=1, ge=1, le=99)


class LignePanierDto(BaseModel):
    sku: str
    nom: str
    prix: int
    quantite: int
    sous_total: int


class PartCooperativeDto(BaseModel):
    cooperative: str
    montant_brut: int
    part_cooperative: int
    commission_plateforme: int

    @classmethod
    def depuis(cls, part: PartCooperative) -> PartCooperativeDto:
        return cls(
            cooperative=part.cooperative,
            montant_brut=centimes(part.montant_brut),
            part_cooperative=centimes(part.part_cooperative),
            commission_plateforme=centimes(part.commission_plateforme),
        )


class RepartitionEquitableDto(BaseModel):
    montant_produits: int
    part_cooperatives: int
    commission_plateforme: int
    frais_livraison: int
    taux_cooperative_pct: float
    par_cooperative: list[PartCooperativeDto]

    @classmethod
    def depuis(cls, repartition: RepartitionEquitable) -> RepartitionEquitableDto:
        return cls(
            montant_produits=centimes(repartition.montant_produits),
            part_cooperatives=centimes(repartition.part_cooperatives),
            commission_plateforme=centimes(repartition.commission_plateforme),
            frais_livraison=centimes(repartition.frais_livraison),
            taux_cooperative_pct=repartition.taux_cooperative_pct,
            par_cooperative=[
                PartCooperativeDto.depuis(part) for part in repartition.par_cooperative
            ],
        )


class ImpactEquitableDto(BaseModel):
    nombre_commandes: int
    repartition: RepartitionEquitableDto


class PanierDto(BaseModel):
    id: str
    lignes: list[LignePanierDto]
    nombre_articles: int
    sous_total: int
    repartition: RepartitionEquitableDto

    @classmethod
    def depuis(cls, identifiant: str, panier: Panier) -> PanierDto:
        lignes = [
            LignePanierDto(
                sku=ligne.produit.sku,
                nom=ligne.produit.nom,
                prix=centimes(ligne.produit.prix),
                quantite=ligne.quantite,
                sous_total=centimes(ligne.sous_total()),
            )
            for ligne in panier.lignes
        ]
        return cls(
            id=identifiant,
            lignes=lignes,
            nombre_articles=panier.nombre_articles(),
            sous_total=centimes(panier.sous_total()),
            repartition=RepartitionEquitableDto.depuis(repartir_panier(panier)),
        )


class CommandeIn(BaseModel):
    panier_id: str
    moyen: Literal["carte", "virement", "livraison", "mobile"]
    numero_carte: str | None = None
    telephone: str | None = None


class LigneCommandeDto(BaseModel):
    sku: str
    nom: str
    prix_unitaire: int
    quantite: int
    sous_total: int


class CommandeDto(BaseModel):
    numero: str
    statut: str
    lignes: list[LigneCommandeDto]
    sous_total: int
    frais_livraison: int
    total: int
    delai_livraison_jours: int
    paiement: str | None
    reference_paiement: str | None
    repartition: RepartitionEquitableDto

    @classmethod
    def depuis(cls, commande: Commande) -> CommandeDto:
        recu = commande.recu
        return cls(
            numero=commande.numero,
            statut=commande.statut.value,
            lignes=[
                LigneCommandeDto(
                    sku=ligne.produit.sku,
                    nom=ligne.produit.nom,
                    prix_unitaire=centimes(ligne.prix_unitaire),
                    quantite=ligne.quantite,
                    sous_total=centimes(ligne.sous_total()),
                )
                for ligne in commande.lignes
            ],
            sous_total=centimes(commande.sous_total()),
            frais_livraison=centimes(commande.frais_livraison()),
            total=centimes(commande.total()),
            delai_livraison_jours=commande.delai_livraison_jours(),
            paiement=recu.moyen if recu else None,
            reference_paiement=recu.reference if recu else None,
            repartition=RepartitionEquitableDto.depuis(repartir_commande(commande)),
        )


class QuestionIn(BaseModel):
    question: str = Field(min_length=3, max_length=300)


class ReponseDto(BaseModel):
    reponse: str
    sources: list[str]
    score: float


class CoffretDto(BaseModel):
    produits: list[ProduitDto]
    sous_total: int
    frais_livraison: int
    total: int
    budget: int
    budget_restant: int
    livraison_offerte: bool
    economie_livraison: int
    nombre_cooperatives: int
    repartition: RepartitionEquitableDto

    @classmethod
    def depuis(
        cls,
        coffret: Coffret,
        categorie_de: Callable[[Produit], str | None],
    ) -> CoffretDto:
        return cls(
            produits=[ProduitDto.depuis(p, categorie_de(p)) for p in coffret.produits],
            sous_total=centimes(coffret.sous_total),
            frais_livraison=centimes(coffret.frais_livraison),
            total=centimes(coffret.total),
            budget=centimes(coffret.budget),
            budget_restant=centimes(coffret.budget_restant),
            livraison_offerte=coffret.livraison_offerte,
            economie_livraison=centimes(coffret.economie_livraison),
            nombre_cooperatives=coffret.nombre_cooperatives,
            repartition=RepartitionEquitableDto.depuis(coffret.repartition),
        )
