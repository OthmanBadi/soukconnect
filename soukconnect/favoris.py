"""Liste de favoris ordonnée d'un client (US-34)."""

from __future__ import annotations

from soukconnect.exceptions import ErreurSoukConnect
from soukconnect.produit import Produit

TAILLE_MAXIMALE = 50


class ListeFavorisPleine(ErreurSoukConnect):
    """La liste de favoris a atteint sa capacité maximale."""


class ListeFavoris:
    def __init__(self) -> None:
        self._produits: dict[str, Produit] = {}

    def ajouter(self, produit: Produit) -> bool:
        if produit.sku in self._produits:
            return False
        if len(self._produits) >= TAILLE_MAXIMALE:
            raise ListeFavorisPleine(
                f"La liste de favoris est limitée à {TAILLE_MAXIMALE} produits"
            )
        self._produits[produit.sku] = produit
        return True

    def retirer(self, produit: Produit) -> None:
        self._produits.pop(produit.sku, None)

    def produits(self) -> list[Produit]:
        return list(self._produits.values())

    def __contains__(self, produit: object) -> bool:
        return isinstance(produit, Produit) and produit.sku in self._produits
