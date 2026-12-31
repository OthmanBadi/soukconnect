"""Recherche par mots-clés avec index inversé (US-33)."""

from __future__ import annotations

from soukconnect.outils import mots_normalises
from soukconnect.produit import Produit

MOTS_VIDES = frozenset(
    {"a", "au", "aux", "d", "de", "des", "du", "en", "et", "l", "la", "le", "les", "un", "une"}
)


class IndexTexte:
    def __init__(self) -> None:
        self._produits: dict[str, Produit] = {}
        self._index: dict[str, set[str]] = {}

    def indexer(self, produit: Produit) -> None:
        self._produits[produit.sku] = produit
        for mot in mots_normalises(produit.nom):
            if mot not in MOTS_VIDES:
                self._index.setdefault(mot, set()).add(produit.sku)

    def rechercher(self, requete: str) -> list[Produit]:
        mots = [mot for mot in mots_normalises(requete) if mot not in MOTS_VIDES]
        if not mots:
            return []
        skus = set.intersection(*(self._index.get(mot, set()) for mot in mots))
        return sorted((self._produits[sku] for sku in skus), key=lambda p: p.nom)
