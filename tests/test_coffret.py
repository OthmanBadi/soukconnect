"""Tests unitaires et d'intégration pour le coffret coopératif sous budget."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from soukconnect.api import creer_app
from soukconnect.coffret import composer_coffret
from soukconnect.cooperative import Cooperative
from soukconnect.donnees_demo import creer_catalogue, creer_etat_demo
from soukconnect.produit import ProduitEnStock, ProduitNumerique

CARTE = "4111 1111 1111 1111"


@pytest.fixture
def client() -> TestClient:
    return TestClient(creer_app(creer_etat_demo()))


def test_composer_coffret_franchit_seuil_livraison_offerte():
    catalogue, _ = creer_catalogue()
    coffret = composer_coffret(catalogue, Decimal("550.00"), multi_cooperatives=True)

    assert len(coffret.produits) >= 3
    assert coffret.nombre_cooperatives >= 3
    assert coffret.sous_total > Decimal("500.00")
    assert coffret.frais_livraison == Decimal("0.00")
    assert coffret.livraison_offerte is True
    assert coffret.economie_livraison == Decimal("35.00")
    assert coffret.total <= Decimal("550.00")
    assert coffret.budget_restant == coffret.budget - coffret.total
    assert coffret.repartition.montant_produits == coffret.sous_total
    assert coffret.repartition.frais_livraison == coffret.frais_livraison


def test_composer_coffret_multi_cooperatives_vs_valeur():
    coop_a = Cooperative("Coop A", "Essaouira")
    coop_b = Cooperative("Coop B", "Safi")
    coop_c = Cooperative("Coop C", "Fès")
    produits = [
        ProduitEnStock("AAA-10", "Cher A1", Decimal("240.00"), 5, coop_a),
        ProduitEnStock("AAA-20", "Cher A2", Decimal("240.00"), 5, coop_a),
        ProduitEnStock("BBB-10", "Moyen B", Decimal("150.00"), 5, coop_b),
        ProduitEnStock("CCC-10", "Moyen C", Decimal("150.00"), 5, coop_c),
    ]

    divers = composer_coffret(produits, Decimal("520.00"), multi_cooperatives=True)
    max_valeur = composer_coffret(produits, Decimal("520.00"), multi_cooperatives=False)

    assert divers.nombre_cooperatives == 2
    assert divers.total <= Decimal("520.00")
    assert max_valeur.nombre_cooperatives == 1
    assert max_valeur.sous_total == Decimal("480.00")


def test_composer_coffret_numerique_uniquement():
    coop = Cooperative("Coop A", "Azilal")
    produits = [
        ProduitNumerique("ATL-01", "Atelier 1", Decimal("150.00"), coop),
        ProduitNumerique("ATL-02", "Guide 2", Decimal("49.00"), coop),
    ]
    coffret = composer_coffret(produits, Decimal("200.00"))

    assert len(coffret.produits) == 2
    assert coffret.frais_livraison == Decimal("0.00")
    assert coffret.livraison_offerte is False
    assert coffret.economie_livraison == Decimal("0.00")


def test_composer_coffret_ignore_rupture_et_doublons():
    coop = Cooperative("Coop A", "Essaouira")
    en_stock = ProduitEnStock("ARG-01", "Huile", Decimal("100.00"), 5, coop)
    rupture = ProduitEnStock("ARG-02", "Huile épuisée", Decimal("100.00"), 0, coop)
    coffret = composer_coffret([en_stock, en_stock, rupture], Decimal("300.00"))

    assert [p.sku for p in coffret.produits] == ["ARG-01"]
    assert coffret.frais_livraison == Decimal("35.00")


def test_composer_coffret_budget_trop_petit():
    catalogue, _ = creer_catalogue()
    coffret = composer_coffret(catalogue, Decimal("20.00"))

    assert coffret.produits == ()
    assert coffret.sous_total == Decimal("0.00")
    assert coffret.frais_livraison == Decimal("0.00")
    assert coffret.total == Decimal("0.00")
    assert coffret.budget_restant == Decimal("20.00")
    assert coffret.nombre_cooperatives == 0


def test_composer_coffret_parametres_invalides():
    with pytest.raises(TypeError, match="Decimal"):
        composer_coffret([], 100)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="strictement positif"):
        composer_coffret([], Decimal("0"))
    with pytest.raises(ValueError, match="entier positif"):
        composer_coffret([], Decimal("100"), max_articles=0)
    with pytest.raises(ValueError, match="entier positif"):
        composer_coffret([], Decimal("100"), max_articles=True)  # type: ignore[arg-type]


def test_composer_coffret_glouton_grand_catalogue():
    coops = [Cooperative(f"Coop {i}", "Settat") for i in range(5)]
    produits = [
        ProduitEnStock(f"PRD-{i:02d}", f"Produit {i}", Decimal(str(50 + i * 10)), 5, coops[i % 5])
        for i in range(25)
    ]
    coffret = composer_coffret(produits, Decimal("600.00"), multi_cooperatives=True, max_articles=4)

    assert 1 <= len(coffret.produits) <= 4
    assert coffret.total <= Decimal("600.00")
    assert coffret.repartition.montant_produits == coffret.sous_total


def test_api_coffret_et_commande(client):
    reponse = client.get("/api/v1/coffret", params={"budget": 55000})
    assert reponse.status_code == 200
    coffret = reponse.json()
    assert len(coffret["produits"]) >= 3
    assert coffret["total"] <= 55000
    assert coffret["livraison_offerte"] is True
    assert coffret["economie_livraison"] == 3500
    assert coffret["repartition"]["montant_produits"] == coffret["sous_total"]

    panier_id = client.post("/api/v1/paniers").json()["id"]
    for produit in coffret["produits"]:
        r = client.post(
            f"/api/v1/paniers/{panier_id}/lignes",
            json={"sku": produit["sku"], "quantite": 1},
        )
        assert r.status_code == 200
    commande = client.post(
        "/api/v1/commandes",
        json={"panier_id": panier_id, "moyen": "carte", "numero_carte": CARTE},
    )
    assert commande.status_code == 201
    assert commande.json()["total"] == coffret["total"]


def test_api_coffret_filtres_et_validation(client):
    terroir = client.get(
        "/api/v1/coffret",
        params={"budget": 30000, "categorie": "Terroir", "multiCoop": "false"},
    )
    assert terroir.status_code == 200
    assert terroir.json()["total"] <= 30000
    assert all(p["sku"].startswith("ARG-") for p in terroir.json()["produits"])

    vide = client.get("/api/v1/coffret", params={"budget": 2000})
    assert vide.status_code == 200
    assert vide.json()["produits"] == []

    assert client.get("/api/v1/coffret", params={"budget": 0}).status_code == 422
    assert (
        client.get("/api/v1/coffret", params={"budget": 50000, "maxArticles": 0}).status_code == 422
    )
