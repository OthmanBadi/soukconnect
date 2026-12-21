"""Tests unitaires du cycle de vie et du polymorphisme de Commande."""

from __future__ import annotations

from decimal import Decimal

import pytest

from soukconnect.client import Client
from soukconnect.commande import Commande, StatutCommande
from soukconnect.exceptions import PaiementRefuse, TransitionInterdite
from soukconnect.paiement import (
    MoyenPaiement,
    PaiementCarte,
    PaiementLivraison,
    PaiementMobile,
    PaiementVirement,
    PasserelleSimulee,
)
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock, ProduitNumerique, ProduitSurMesure


def _client() -> Client:
    return Client("Youssef Alaoui", "youssef@example.ma", "Casablanca")


def _huile(stock: int = 10) -> ProduitEnStock:
    return ProduitEnStock("ARG-250", "Huile d'argan 250 ml", Decimal("149.90"), stock=stock)


def _commande_de(
    *items: tuple[ProduitEnStock | ProduitSurMesure | ProduitNumerique, int],
) -> Commande:
    panier = Panier(_client())
    for produit, quantite in items:
        panier.ajouter(produit, quantite)
    return Commande.depuis_panier(panier)


def test_cycle_de_vie_normal() -> None:
    produit = _huile(stock=5)
    commande = _commande_de((produit, 2))

    recu = commande.payer(PaiementLivraison())
    assert recu.encaisse is False
    assert commande.statut == StatutCommande.PAYEE

    commande.expedier()
    assert commande.statut == StatutCommande.EXPEDIEE


def test_on_ne_peut_pas_expedier_une_commande_non_payee() -> None:
    commande = _commande_de((_huile(), 1))

    with pytest.raises(TransitionInterdite):
        commande.expedier()


def test_on_ne_peut_pas_annuler_une_commande_expediee() -> None:
    commande = _commande_de((_huile(), 1))
    commande.payer(PaiementLivraison())
    commande.expedier()

    with pytest.raises(TransitionInterdite):
        commande.annuler()


def test_annuler_remet_le_stock() -> None:
    produit = _huile(stock=10)
    commande = _commande_de((produit, 4))
    assert produit.stock == 6

    commande.annuler()

    assert commande.statut == StatutCommande.ANNULEE
    assert produit.stock == 10


def test_paiement_refuse_garde_la_commande_en_attente() -> None:
    tapis = ProduitSurMesure(
        "TAP-90",
        "Tapis Azilal",
        Decimal("3500.00"),
        delai_fabrication_jours=10,
        poids_kg=Decimal("5.00"),
    )
    commande = _commande_de((tapis, 1))

    with pytest.raises(PaiementRefuse):
        commande.payer(PaiementLivraison())

    assert commande.statut == StatutCommande.EN_ATTENTE
    assert commande.recu is None


@pytest.mark.parametrize(
    "moyen_factory",
    [
        lambda: PaiementLivraison(),
        lambda: PaiementVirement(),
        lambda: PaiementMobile("0612345678"),
        lambda: PaiementCarte("4111 1111 1111 1111", PasserelleSimulee()),
    ],
)
def test_polymorphisme_la_commande_accepte_tout_moyen(moyen_factory) -> None:
    commande = _commande_de((_huile(stock=5), 1))
    moyen: MoyenPaiement = moyen_factory()

    recu = commande.payer(moyen)

    assert recu.montant == commande.total()
    assert commande.statut == StatutCommande.PAYEE
    assert commande.recu == recu
