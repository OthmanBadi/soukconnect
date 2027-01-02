"""Tests unitaires et d'intégration pour la transparence équitable."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from soukconnect.api import creer_app
from soukconnect.client import Client
from soukconnect.commande import Commande
from soukconnect.cooperative import Cooperative
from soukconnect.donnees_demo import creer_etat_demo
from soukconnect.equitable import (
    PartCooperative,
    calculer_part_montant,
    cumuler_impact,
    repartir_commande,
    repartir_panier,
    repartir_produit,
)
from soukconnect.paiement import PaiementLivraison
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock
from soukconnect.remise import RemisePro

CARTE = "4111 1111 1111 1111"


@pytest.fixture
def client() -> TestClient:
    return TestClient(creer_app(creer_etat_demo()))


def nouveau_panier(client: TestClient, *lignes: tuple[str, int]) -> str:
    panier_id = client.post("/api/v1/paniers").json()["id"]
    for sku, quantite in lignes:
        reponse = client.post(
            f"/api/v1/paniers/{panier_id}/lignes", json={"sku": sku, "quantite": quantite}
        )
        assert reponse.status_code == 200
    return panier_id


def test_calculer_part_montant_exact():
    part_coop, commission = calculer_part_montant(Decimal("149.90"))
    assert part_coop == Decimal("137.91")
    assert commission == Decimal("11.99")
    assert part_coop + commission == Decimal("149.90")


def test_calculer_part_montant_zero():
    assert calculer_part_montant(Decimal("0")) == (Decimal("0.00"), Decimal("0.00"))


def test_calculer_part_montant_valeurs_invalides():
    with pytest.raises(ValueError, match="négatif"):
        calculer_part_montant(Decimal("-1"))
    with pytest.raises(ValueError, match="taux"):
        calculer_part_montant(Decimal("100"), Decimal("1.5"))


def test_repartir_produit_avec_et_sans_cooperative():
    coop = Cooperative("Coopérative Argan Mogador", "Essaouira")
    huile = ProduitEnStock("ARG-250", "Huile d'argan", Decimal("149.90"), 10, coop)
    sans_coop = ProduitEnStock("DIV-01", "Produit libre", Decimal("100.00"), 5)

    assert repartir_produit(huile) == PartCooperative(
        "Coopérative Argan Mogador",
        Decimal("149.90"),
        Decimal("137.91"),
        Decimal("11.99"),
    )
    assert repartir_produit(sans_coop).cooperative == "Coopérative partenaire"


def test_repartir_panier_vide_et_multi_cooperatives():
    acheteur = Client("Youssef", "youssef@example.ma", "Casablanca")
    panier = Panier(acheteur)
    vide = repartir_panier(panier)
    assert vide.montant_produits == Decimal("0.00")
    assert vide.taux_cooperative_pct == 0.0
    assert vide.par_cooperative == ()

    mogador = Cooperative("Coopérative Argan Mogador", "Essaouira")
    fakhar = Cooperative("Coopérative Fakhar Safi", "Safi")
    panier.ajouter(ProduitEnStock("ARG-250", "Huile", Decimal("100.00"), 10, mogador), 1)
    panier.ajouter(ProduitEnStock("POT-12", "Tajine", Decimal("200.00"), 5, fakhar), 1)

    rep = repartir_panier(panier)
    assert rep.montant_produits == Decimal("300.00")
    assert rep.part_cooperatives == Decimal("276.00")
    assert rep.commission_plateforme == Decimal("24.00")
    assert rep.taux_cooperative_pct == 92.0
    assert [p.cooperative for p in rep.par_cooperative] == [
        "Coopérative Fakhar Safi",
        "Coopérative Argan Mogador",
    ]


def test_repartir_commande_livraison_et_remise_exacte():
    acheteur = Client("Youssef", "youssef@example.ma", "Casablanca")
    mogador = Cooperative("Coopérative Argan Mogador", "Essaouira")
    fakhar = Cooperative("Coopérative Fakhar Safi", "Safi")
    jeld = Cooperative("Coopérative Jeld Fès", "Fès")

    panier = Panier(acheteur)
    panier.ajouter(ProduitEnStock("ARG-01", "A", Decimal("10.00"), 5, mogador), 1)
    panier.ajouter(ProduitEnStock("POT-01", "B", Decimal("10.00"), 5, fakhar), 1)
    panier.ajouter(ProduitEnStock("CUI-01", "C", Decimal("10.00"), 5, jeld), 1)
    commande = Commande.depuis_panier(panier, remise=RemisePro())
    rep = repartir_commande(commande)

    assert rep.montant_produits == Decimal("27.00")
    assert rep.frais_livraison == Decimal("35.00")
    assert sum((p.montant_brut for p in rep.par_cooperative), Decimal("0.00")) == Decimal("27.00")
    assert rep.part_cooperatives + rep.commission_plateforme == Decimal("27.00")


def test_repartir_commande_livraison_gratuite_et_arrondi_remise():
    acheteur = Client("Youssef", "youssef@example.ma", "Casablanca")
    mogador = Cooperative("Coopérative Argan Mogador", "Essaouira")
    fakhar = Cooperative("Coopérative Fakhar Safi", "Safi")
    jeld = Cooperative("Coopérative Jeld Fès", "Fès")

    panier = Panier(acheteur)
    panier.ajouter(ProduitEnStock("ARG-01", "A", Decimal("200.00"), 5, mogador), 1)
    panier.ajouter(ProduitEnStock("POT-01", "B", Decimal("200.00"), 5, fakhar), 1)
    panier.ajouter(ProduitEnStock("CUI-01", "C", Decimal("200.00"), 5, jeld), 1)

    class RemiseTest:
        def appliquer(self, montant: Decimal) -> Decimal:
            return (montant * Decimal("0.8983")).quantize(Decimal("0.01"))

    commande = Commande.depuis_panier(panier, remise=RemiseTest())
    rep = repartir_commande(commande)

    assert rep.frais_livraison == Decimal("0.00")
    assert sum((p.montant_brut for p in rep.par_cooperative), Decimal("0.00")) == (
        commande.sous_total()
    )
    assert rep.part_cooperatives + rep.commission_plateforme == commande.sous_total()


def test_cumuler_impact_ignore_en_attente_et_annulees():
    acheteur = Client("Youssef", "youssef@example.ma", "Casablanca")
    mogador = Cooperative("Coopérative Argan Mogador", "Essaouira")
    fakhar = Cooperative("Coopérative Fakhar Safi", "Safi")
    p1 = ProduitEnStock("ARG-01", "Huile", Decimal("100.00"), 10, mogador)
    p2 = ProduitEnStock("POT-01", "Tajine", Decimal("200.00"), 10, fakhar)

    def creer_cmd(produit: ProduitEnStock) -> Commande:
        panier = Panier(acheteur)
        panier.ajouter(produit, 1)
        return Commande.depuis_panier(panier)

    en_attente = creer_cmd(p1)
    payee = creer_cmd(p1)
    payee.payer(PaiementLivraison())
    expediee = creer_cmd(p2)
    expediee.payer(PaiementLivraison())
    expediee.expedier()
    annulee = creer_cmd(p2)
    annulee.payer(PaiementLivraison())
    annulee.annuler()

    nb, impact = cumuler_impact([en_attente, payee, expediee, annulee])
    assert nb == 2
    assert impact.montant_produits == Decimal("300.00")
    assert impact.part_cooperatives == Decimal("276.00")
    assert impact.commission_plateforme == Decimal("24.00")
    assert impact.frais_livraison == Decimal("70.00")
    assert len(impact.par_cooperative) == 2


def test_api_repartition_produit(client):
    reponse = client.get("/api/v1/produits/ARG-250/repartition")
    assert reponse.status_code == 200
    assert reponse.json() == {
        "cooperative": "Coopérative Argan Mogador",
        "montant_brut": 14990,
        "part_cooperative": 13791,
        "commission_plateforme": 1199,
    }
    assert client.get("/api/v1/produits/XXX-000/repartition").status_code == 404


def test_api_repartition_panier_et_commande(client):
    panier_id = nouveau_panier(client, ("ARG-250", 2), ("POT-12", 1))
    panier = client.get(f"/api/v1/paniers/{panier_id}").json()
    rep_panier = client.get(f"/api/v1/paniers/{panier_id}/repartition").json()
    assert panier["repartition"] == rep_panier
    assert rep_panier["montant_produits"] == 51980
    assert rep_panier["taux_cooperative_pct"] == 92.0
    assert len(rep_panier["par_cooperative"]) == 2

    commande = client.post(
        "/api/v1/commandes",
        json={"panier_id": panier_id, "moyen": "carte", "numero_carte": CARTE},
    ).json()
    numero = commande["numero"]
    rep_cmd = client.get(f"/api/v1/commandes/{numero}/repartition")
    assert rep_cmd.status_code == 200
    assert rep_cmd.json() == commande["repartition"]
    assert rep_cmd.json()["frais_livraison"] == 0

    assert (
        client.get(
            f"/api/v1/commandes/{numero}/repartition",
            headers={"X-Client-Email": "autre@example.ma"},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/commandes/SC-9999/repartition").status_code == 404


def test_api_impact_equitable_cycle_de_vie(client):
    initial = client.get("/api/v1/impact-equitable").json()
    assert initial["nombre_commandes"] == 0
    assert initial["repartition"]["part_cooperatives"] == 0

    panier_id = nouveau_panier(client, ("ARG-310", 1))
    numero = client.post(
        "/api/v1/commandes",
        json={"panier_id": panier_id, "moyen": "livraison"},
    ).json()["numero"]

    apres_paiement = client.get("/api/v1/impact-equitable").json()
    assert apres_paiement["nombre_commandes"] == 1
    assert apres_paiement["repartition"]["montant_produits"] == 8900
    assert apres_paiement["repartition"]["part_cooperatives"] == 8188
    assert apres_paiement["repartition"]["commission_plateforme"] == 712
    assert apres_paiement["repartition"]["frais_livraison"] == 3500

    assert client.delete(f"/api/v1/commandes/{numero}").status_code == 204
    apres_annulation = client.get("/api/v1/impact-equitable").json()
    assert apres_annulation["nombre_commandes"] == 0
    assert apres_annulation["repartition"]["part_cooperatives"] == 0
