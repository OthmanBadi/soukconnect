"""Arbre binaire de recherche (ABR) des produits, ordonné par prix."""

from __future__ import annotations

from collections import deque
from decimal import Decimal

from soukconnect.produit import Produit


class _Noeud:
    __slots__ = ("droite", "gauche", "prix", "produits")

    def __init__(self, produit: Produit):
        self.prix = produit.prix
        self.produits = [produit]  # les produits de même prix partagent un nœud
        self.gauche: _Noeud | None = None  # prix plus petits
        self.droite: _Noeud | None = None  # prix plus grands


class ArbrePrix:
    """Insertion et recherche en O(h), h = hauteur : O(log n) si l'arbre reste équilibré."""

    def __init__(self) -> None:
        self._racine: _Noeud | None = None
        self._taille = 0

    def inserer(self, produit: Produit) -> None:
        """Version itérative : pas de limite de récursion, même sur un arbre dégénéré."""
        self._taille += 1
        if self._racine is None:
            self._racine = _Noeud(produit)
            return
        noeud = self._racine
        while True:
            if produit.prix == noeud.prix:
                noeud.produits.append(produit)
                return
            if produit.prix < noeud.prix:
                if noeud.gauche is None:
                    noeud.gauche = _Noeud(produit)
                    return
                noeud = noeud.gauche
            else:
                if noeud.droite is None:
                    noeud.droite = _Noeud(produit)
                    return
                noeud = noeud.droite

    def rechercher_intervalle(self, prix_min: Decimal, prix_max: Decimal) -> list[Produit]:
        """Produits dont le prix est dans [prix_min, prix_max], triés : O(h + k)."""
        resultat: list[Produit] = []
        pile: list[_Noeud] = []
        noeud = self._racine
        while pile or noeud is not None:
            # 1. descendre à gauche tant que des prix >= prix_min peuvent s'y trouver
            while noeud is not None:
                if noeud.prix >= prix_min:
                    pile.append(noeud)
                    noeud = noeud.gauche
                else:
                    noeud = noeud.droite  # tout le sous-arbre gauche est trop petit : élagué
            if not pile:
                break  # plus aucun nœud en attente
            # 2. visiter le plus petit nœud en attente (ordre infixe = ordre croissant)
            noeud = pile.pop()
            if noeud.prix > prix_max:
                break  # tous les nœuds suivants sont encore plus chers : on s'arrête
            resultat.extend(noeud.produits)
            noeud = noeud.droite
        return resultat

    def minimum(self) -> Decimal | None:
        """Le plus petit prix : on descend toujours à gauche. None si l'arbre est vide."""
        if self._racine is None:
            return None
        noeud = self._racine
        while noeud.gauche is not None:
            noeud = noeud.gauche
        return noeud.prix

    def maximum(self) -> Decimal | None:
        if self._racine is None:
            return None
        noeud = self._racine
        while noeud.droite is not None:
            noeud = noeud.droite
        return noeud.prix

    def hauteur(self) -> int:
        """Nombre de niveaux (0 si vide). Sans récursion : un arbre dégénéré a 4 000 niveaux."""
        if self._racine is None:
            return 0
        file: deque[_Noeud] = deque([self._racine])
        niveaux = 0
        while file:
            niveaux += 1
            for _ in range(len(file)):
                noeud = file.popleft()
                if noeud.gauche is not None:
                    file.append(noeud.gauche)
                if noeud.droite is not None:
                    file.append(noeud.droite)
        return niveaux

    def __len__(self) -> int:
        return self._taille


def filtrer_lineaire(
    produits: list[Produit], prix_min: Decimal, prix_max: Decimal
) -> list[Produit]:
    """La version naïve : tout parcourir, garder ceux qui conviennent, puis trier."""
    trouves = [p for p in produits if prix_min <= p.prix <= prix_max]
    return sorted(trouves, key=lambda p: p.prix)
