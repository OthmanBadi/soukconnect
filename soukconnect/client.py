"""Le client de la plateforme SoukConnect (particulier ou professionnel)."""

from __future__ import annotations

import re

MOTIF_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)


class Client:
    def __init__(self, nom: str, email: str, ville: str, est_pro: bool = False):
        if not nom or not nom.strip():
            raise ValueError("Le nom du client est obligatoire")

        email_normalise = email.strip().lower()
        if not MOTIF_EMAIL.match(email_normalise):
            raise ValueError(f"Adresse e-mail invalide : {email!r}")

        self._nom = nom.strip()
        self._email = email_normalise
        self._ville = ville.strip()
        self._est_pro = bool(est_pro)

    @property
    def nom(self) -> str:
        return self._nom

    @property
    def email(self) -> str:
        return self._email

    @property
    def ville(self) -> str:
        return self._ville

    def est_pro(self) -> bool:
        return self._est_pro

    def __eq__(self, autre: object) -> bool:
        return isinstance(autre, Client) and self._email == autre._email

    def __hash__(self) -> int:
        return hash(self._email)

    def __repr__(self) -> str:
        return (
            f"Client(nom={self._nom!r}, email={self._email!r}, "
            f"ville={self._ville!r}, est_pro={self._est_pro})"
        )
