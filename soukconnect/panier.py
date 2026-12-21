from __future__ import annotations

from decimal import Decimal

from soukconnect.client import Client
from soukconnect.exceptions import QuantiteInvalide
from soukconnect.outils import arrondir
from soukconnect.produit import ProduitEnStock, verifier_quantite


class LignePanier:
    """Un produit et sa quantité dans le panier."""

    def __init__(self, produit: ProduitEnStock, quantite: int):
        verifier_quantite(quantite)
        self.produit = produit
        self.quantite = quantite

    def sous_total(self) -> Decimal:
        return self.produit.prix * self.quantite

    def __repr__(self) -> str:
        return f"LignePanier({self.produit.sku!r}, quantite={self.quantite})"


class Panier:
    """Le panier d'un client.

    Le panier vérifie la disponibilité mais ne réserve pas le stock :
    la réservation a lieu quand la commande est passée.
    """

    def __init__(self, client: Client):
        self._client = client
        self._lignes: dict[str, LignePanier] = {}  # clé : SKU du produit

    @property
    def client(self) -> Client:
        return self._client

    @property
    def lignes(self) -> tuple[LignePanier, ...]:
        return tuple(self._lignes.values())

    def quantite_de(self, produit: ProduitEnStock) -> int:
        """Quantité de ce produit dans le panier (0 s'il n'y est pas)."""

        ligne = self._lignes.get(produit.sku)
        return ligne.quantite if ligne is not None else 0

    def ajouter(self, produit: ProduitEnStock, quantite: int = 1) -> None:
        """Ajoute ou cumule ; lève StockInsuffisant si le total dépasse le stock."""
        verifier_quantite(quantite)

        ligne_existante = self._lignes.get(produit.sku)
        nouvelle_quantite = (ligne_existante.quantite if ligne_existante else 0) + quantite

        produit.verifier_disponibilite(nouvelle_quantite)

        if ligne_existante is None:
            self._lignes[produit.sku] = LignePanier(produit=produit, quantite=nouvelle_quantite)
        else:
            ligne_existante.quantite = nouvelle_quantite

    def retirer(self, produit: ProduitEnStock, quantite: int | None = None) -> None:
        """Retire une quantité, ou toute la ligne si quantite vaut None ; KeyError si absent."""
        ligne_existante = self._lignes.get(produit.sku)

        ligne_existante = self._lignes.get(produit.sku)
        if ligne_existante is None:
            raise KeyError(produit.sku)

        if quantite is None:
            del self._lignes[produit.sku]
            return

        verifier_quantite(quantite)
        if quantite >= ligne_existante.quantite:
            del self._lignes[produit.sku]
        else:
            ligne_existante.quantite -= quantite

    def changer_quantite(self, produit: ProduitEnStock, quantite: int) -> None:

        if isinstance(quantite, bool) or not isinstance(quantite, int) or quantite < 0:
            raise QuantiteInvalide(f"Quantité invalide : {quantite!r}")

        if quantite == 0:
            self._lignes.pop(produit.sku, None)
            return

        produit.verifier_disponibilite(quantite)

        ligne = self._lignes.get(produit.sku)

        if ligne is None:
            self._lignes[produit.sku] = LignePanier(produit=produit, quantite=quantite)
        else:
            ligne.quantite = quantite

    def nombre_articles(self) -> int:
        return sum(ligne.quantite for ligne in self._lignes.values())

    def sous_total(self) -> Decimal:
        return arrondir(sum((ligne.sous_total() for ligne in self._lignes.values()), Decimal("0")))

    def est_vide(self) -> bool:
        return self.nombre_articles() == 0

    def vider(self) -> None:
        """Vide toutes les lignes du panier."""
        self._lignes.clear()
