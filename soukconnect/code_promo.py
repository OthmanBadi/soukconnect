"""Codes promotionnels et adaptateur vers PolitiqueRemise."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from soukconnect.exceptions import ErreurSoukConnect
from soukconnect.outils import arrondir

MOTIF_CODE = re.compile(r"^[A-Z0-9]{4,20}$")


class CodePromoInvalide(ErreurSoukConnect):
    """Le code promo ne peut pas être appliqué (expiré ou montant insuffisant)."""


@dataclass(frozen=True)
class CodePromo:
    code: str
    pourcentage: int
    expire_le: date | None = None
    montant_minimum: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        code_normalise = self.code.strip().upper()
        object.__setattr__(self, "code", code_normalise)
        if not MOTIF_CODE.match(self.code):
            raise ValueError(f"Code promo invalide : {self.code!r}")
        if isinstance(self.pourcentage, bool) or not (1 <= self.pourcentage <= 50):
            raise ValueError("Le pourcentage de remise doit être compris entre 1 et 50")

    def remise(self, sous_total: Decimal, aujourd_hui: date) -> Decimal:
        if self.expire_le is not None and aujourd_hui > self.expire_le:
            raise CodePromoInvalide(f"Code promo {self.code} expiré le {self.expire_le}")
        if sous_total < self.montant_minimum:
            raise CodePromoInvalide(
                f"Montant minimum de {self.montant_minimum} DH non atteint pour {self.code}"
            )
        return arrondir(sous_total * Decimal(self.pourcentage) / Decimal("100"))


class RemiseCodePromo:
    def __init__(self, code: CodePromo, aujourd_hui: date) -> None:
        self._code = code
        self._aujourd_hui = aujourd_hui

    def appliquer(self, montant: Decimal) -> Decimal:
        return arrondir(montant - self._code.remise(montant, self._aujourd_hui))
