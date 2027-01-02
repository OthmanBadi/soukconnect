"""API REST de SoukConnect (FastAPI). Lancer : uvicorn soukconnect.api:app --reload"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from soukconnect.catalogue import ProduitIntrouvable
from soukconnect.categories import Categorie
from soukconnect.client import Client
from soukconnect.coffret import composer_coffret
from soukconnect.depots import RessourceIntrouvable
from soukconnect.donnees_demo import Etat, creer_etat_demo
from soukconnect.equitable import (
    cumuler_impact,
    repartir_commande,
    repartir_panier,
    repartir_produit,
)
from soukconnect.exceptions import (
    ErreurSoukConnect,
    PaiementRefuse,
    PanierVide,
    StockInsuffisant,
    TransitionInterdite,
)
from soukconnect.schemas import (
    CategorieDto,
    CoffretDto,
    CommandeDto,
    CommandeIn,
    ImpactEquitableDto,
    LigneIn,
    PanierDto,
    PanierIn,
    PartCooperativeDto,
    ProduitDto,
    QuestionIn,
    RepartitionEquitableDto,
    ReponseDto,
)

DOSSIER_WEB = Path(__file__).resolve().parent.parent / "web"

# Chaque exception métier correspond à un code HTTP précis.
CODES_HTTP: dict[type[Exception], int] = {
    ErreurSoukConnect: 400,  # par défaut : requête invalide
    ValueError: 400,  # carte ou téléphone mal saisis, moyen inconnu…
    KeyError: 404,  # produit absent du panier
    PanierVide: 400,
    PaiementRefuse: 402,  # Payment Required
    ProduitIntrouvable: 404,
    RessourceIntrouvable: 404,
    StockInsuffisant: 409,  # Conflict
    TransitionInterdite: 409,
}


def obtenir_etat(request: Request) -> Etat:
    """Injection de dépendances : chaque route reçoit l'état sans le créer elle-même."""
    return request.app.state.etat


EtatInjecte = Annotated[Etat, Depends(obtenir_etat)]
routeur = APIRouter(prefix="/api/v1")


# --- Catalogue ---------------------------------------------------------------------------
@routeur.get("/produits", response_model=list[ProduitDto], tags=["catalogue"])
def lister_produits(
    etat: EtatInjecte,
    q: str | None = None,
    categorie: str | None = None,
    prix_min: Annotated[int | None, Query(alias="prixMin", ge=0)] = None,
    prix_max: Annotated[int | None, Query(alias="prixMax", ge=0)] = None,
):
    """Filtres facultatifs ; prixMin et prixMax en centimes (30000 = 300 DH)."""
    produits = etat.catalogue.rechercher(
        texte=q,
        categorie=categorie,
        prix_min=Decimal(prix_min) / 100 if prix_min is not None else None,
        prix_max=Decimal(prix_max) / 100 if prix_max is not None else None,
    )
    return [ProduitDto.depuis(p, etat.catalogue.categorie_de(p)) for p in produits]


@routeur.get("/produits/{sku}", response_model=ProduitDto, tags=["catalogue"])
def detail_produit(sku: str, etat: EtatInjecte):
    produit = etat.catalogue.catalogue.trouver(sku)  # ProduitIntrouvable → 404
    return ProduitDto.depuis(produit, etat.catalogue.categorie_de(produit))


def _arbre(categorie: Categorie) -> CategorieDto:
    return CategorieDto(
        nom=categorie.nom,
        nombre_produits=categorie.nombre_produits(),
        enfants=[_arbre(enfant) for enfant in categorie.enfants],
    )


@routeur.get("/categories", response_model=CategorieDto, tags=["catalogue"])
def arbre_des_categories(etat: EtatInjecte):
    return _arbre(etat.catalogue.categories)


# --- Panier ------------------------------------------------------------------------------
@routeur.post("/paniers", response_model=PanierDto, status_code=201, tags=["panier"])
def creer_panier(etat: EtatInjecte, corps: PanierIn | None = None):
    corps = corps or PanierIn()
    identifiant, panier = etat.paniers.creer(Client(corps.nom, corps.email, corps.ville))
    return PanierDto.depuis(identifiant, panier)


@routeur.get("/paniers/{panier_id}", response_model=PanierDto, tags=["panier"])
def voir_panier(panier_id: str, etat: EtatInjecte):
    return PanierDto.depuis(panier_id, etat.paniers.obtenir(panier_id))


@routeur.post("/paniers/{panier_id}/lignes", response_model=PanierDto, tags=["panier"])
def ajouter_au_panier(panier_id: str, ligne: LigneIn, etat: EtatInjecte):
    panier = etat.paniers.obtenir(panier_id)
    panier.ajouter(etat.catalogue.catalogue.trouver(ligne.sku), ligne.quantite)
    return PanierDto.depuis(panier_id, panier)


@routeur.delete("/paniers/{panier_id}/lignes/{sku}", response_model=PanierDto, tags=["panier"])
def retirer_du_panier(panier_id: str, sku: str, etat: EtatInjecte):
    panier = etat.paniers.obtenir(panier_id)
    panier.retirer(etat.catalogue.catalogue.trouver(sku))
    return PanierDto.depuis(panier_id, panier)


# --- Commandes ---------------------------------------------------------------------------
@routeur.post("/commandes", response_model=CommandeDto, status_code=201, tags=["commandes"])
def passer_commande(corps: CommandeIn, etat: EtatInjecte):
    panier = etat.paniers.obtenir(corps.panier_id)
    details = {"numero_carte": corps.numero_carte or "", "telephone": corps.telephone or ""}
    moyen = etat.paiements.creer(corps.moyen, details)  # Factory
    commande = etat.service_commande.passer_commande(panier, moyen)  # Facade
    return CommandeDto.depuis(commande)


@routeur.get("/commandes/{numero}", response_model=CommandeDto, tags=["commandes"])
def detail_commande(
    numero: str,
    etat: EtatInjecte,
    email_client: Annotated[str | None, Header(alias="X-Client-Email")] = None,
):
    commande = etat.commandes.obtenir(numero)
    # Contrôle d'accès simplifié : en production, l'identité vient d'un jeton (chapitre 09)
    if email_client is not None and email_client.lower() != commande.client.email:
        raise HTTPException(status_code=403, detail="Accès refusé")
    return CommandeDto.depuis(commande)


@routeur.post("/commandes/{numero}/expedition", response_model=CommandeDto, tags=["commandes"])
def expedier_commande(numero: str, etat: EtatInjecte):
    return CommandeDto.depuis(etat.service_commande.expedier(numero))


@routeur.delete("/commandes/{numero}", status_code=204, tags=["commandes"])
def annuler_commande(numero: str, etat: EtatInjecte):
    etat.service_commande.annuler(numero)
    return Response(status_code=204)


# --- Transparence équitable --------------------------------------------------------------
@routeur.get("/produits/{sku}/repartition", response_model=PartCooperativeDto, tags=["equitable"])
def repartition_produit(sku: str, etat: EtatInjecte):
    produit = etat.catalogue.catalogue.trouver(sku)
    return PartCooperativeDto.depuis(repartir_produit(produit))


@routeur.get(
    "/paniers/{panier_id}/repartition",
    response_model=RepartitionEquitableDto,
    tags=["equitable"],
)
def repartition_panier(panier_id: str, etat: EtatInjecte):
    return RepartitionEquitableDto.depuis(repartir_panier(etat.paniers.obtenir(panier_id)))


@routeur.get(
    "/commandes/{numero}/repartition",
    response_model=RepartitionEquitableDto,
    tags=["equitable"],
)
def repartition_commande(
    numero: str,
    etat: EtatInjecte,
    email_client: Annotated[str | None, Header(alias="X-Client-Email")] = None,
):
    commande = etat.commandes.obtenir(numero)
    if email_client is not None and email_client.lower() != commande.client.email:
        raise HTTPException(status_code=403, detail="Accès refusé")
    return RepartitionEquitableDto.depuis(repartir_commande(commande))


@routeur.get("/impact-equitable", response_model=ImpactEquitableDto, tags=["equitable"])
def impact_equitable(etat: EtatInjecte):
    nombre, repartition = cumuler_impact(etat.commandes.toutes())
    return ImpactEquitableDto(
        nombre_commandes=nombre,
        repartition=RepartitionEquitableDto.depuis(repartition),
    )


# --- Coffret coopératif ------------------------------------------------------------------
@routeur.get("/coffret", response_model=CoffretDto, tags=["coffret"])
def proposer_coffret(
    etat: EtatInjecte,
    budget: Annotated[int, Query(gt=0)],
    categorie: str | None = None,
    multi_coop: Annotated[bool, Query(alias="multiCoop")] = True,
    max_articles: Annotated[int, Query(alias="maxArticles", ge=1, le=10)] = 5,
):
    budget_dh = Decimal(budget) / 100
    candidats = etat.catalogue.rechercher(categorie=categorie, prix_max=budget_dh)
    coffret = composer_coffret(
        candidats,
        budget_dh,
        multi_cooperatives=multi_coop,
        max_articles=max_articles,
    )
    return CoffretDto.depuis(coffret, etat.catalogue.categorie_de)


# --- Assistant IA ------------------------------------------------------------------------
@routeur.post("/assistant/questions", response_model=ReponseDto, tags=["assistant"])
def poser_question(corps: QuestionIn, etat: EtatInjecte):
    reponse = etat.assistant.repondre(corps.question)
    return ReponseDto(reponse=reponse.texte, sources=reponse.sources, score=reponse.score)


# --- Assemblage de l'application ---------------------------------------------------------
def _gestionnaire(code: int):
    async def gerer(request: Request, erreur: Exception) -> JSONResponse:
        message = erreur.args[0] if erreur.args else str(erreur)
        return JSONResponse(status_code=code, content={"detail": str(message)})

    return gerer


def creer_app(etat: Etat | None = None) -> FastAPI:
    """Fabrique d'application : chaque test peut partir d'un état neuf."""
    app = FastAPI(
        title="API SoukConnect",
        version="1.0.0",
        description="Catalogue, panier, commandes et assistant client des coopératives.",
    )
    app.state.etat = etat or creer_etat_demo()
    for type_erreur, code in CODES_HTTP.items():
        app.add_exception_handler(type_erreur, _gestionnaire(code))
    app.include_router(routeur)
    if DOSSIER_WEB.is_dir():  # l'interface web est servie à la racine : http://127.0.0.1:8000/
        app.mount("/", StaticFiles(directory=DOSSIER_WEB, html=True), name="web")
    return app


app = creer_app()
