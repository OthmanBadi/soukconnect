"""Scénario de démonstration SoukConnect."""

from __future__ import annotations

from decimal import Decimal

from soukconnect.client import Client
from soukconnect.commande import Commande
from soukconnect.cooperative import Cooperative
from soukconnect.exceptions import PaiementRefuse
from soukconnect.outils import formater_prix
from soukconnect.paiement import PaiementCarte, PaiementLivraison, PasserelleSimulee
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock, ProduitNumerique, ProduitSurMesure


def main() -> None:
    # Fatima publie les produits de sa coopérative
    mogador = Cooperative("Coopérative Argan Mogador", "Essaouira")
    huile = ProduitEnStock(
        "ARG-250",
        "Huile d'argan 250 ml",
        Decimal("149.90"),
        stock=20,
        cooperative=mogador,
    )
    amlou = ProduitEnStock(
        "ARG-310",
        "Amlou aux amandes 300 g",
        Decimal("89.00"),
        stock=12,
        cooperative=mogador,
    )
    tapis = ProduitSurMesure(
        "TAP-90",
        "Tapis Azilal sur mesure",
        Decimal("2400.00"),
        delai_fabrication_jours=21,
        poids_kg=Decimal("4.50"),
        cooperative=mogador,
    )
    guide = ProduitNumerique(
        "ATL-01",
        "Guide coopérative PDF",
        Decimal("150.00"),
        cooperative=mogador,
    )
    mogador.publier(huile)
    mogador.publier(amlou)

    # Youssef remplit son panier puis commande
    youssef = Client("Youssef Alaoui", "youssef@example.ma", "Casablanca")
    panier = Panier(youssef)
    panier.ajouter(huile, 2)
    panier.ajouter(amlou)
    commande = Commande.depuis_panier(panier)

    recu = commande.payer(PaiementLivraison())
    print(f"Commande {commande.numero} payée : {recu.moyen} ({recu.reference})")
    print(f"Total     : {formater_prix(commande.total())}")

    # Exemple avec carte et passerelle simulée
    passerelle = PasserelleSimulee()
    panier_carte = Panier(youssef)
    panier_carte.ajouter(guide, 1)
    commande_carte = Commande.depuis_panier(panier_carte)
    carte = PaiementCarte("4111 1111 1111 1111", passerelle)
    recu_carte = commande_carte.payer(carte)
    print(f"Commande {commande_carte.numero} payée : {recu_carte.reference}")

    # Vérification du plafond sur un produit sur mesure en paiement à la livraison
    panier_tapis = Panier(youssef)
    panier_tapis.ajouter(tapis, 2)
    commande_tapis = Commande.depuis_panier(panier_tapis)
    try:
        commande_tapis.payer(PaiementLivraison())
    except PaiementRefuse as exc:
        print(f"Paiement livraison refusé comme prévu : {exc}")


if __name__ == "__main__":
    main()
