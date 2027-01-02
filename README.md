# SoukConnect

Plateforme SaaS de vente en ligne pour les coopératives d'artisans marocains.
Projet fil rouge du module M114 · Développement web et génie logiciel (INNIA, Settat).

## Binôme

| Nom | Compte GitHub |
|---|---|
| Othman BADI | @OthmanBadi |

## Choix de la pile pour le TP8 (mini-ADR)

- **Décision** : API en FastAPI, dans la continuité du domaine écrit en Python aux TP2 à TP7.
- **Raisons** : validation et documentation OpenAPI intégrées (`/docs`) ; écosystème Python pour le volet IA ; aucun code métier à réécrire.
- **Conséquence** : le contrat d'API (montants en centimes, codes HTTP) est le même que celui de l'atelier A5 en NestJS.

## Installer

```bash
git clone https://github.com/OthmanBadi/soukconnect.git
cd soukconnect
python -m venv .venv
# Windows (PowerShell) : .venv\Scripts\Activate.ps1   ·   Linux / macOS : source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Lancer

| Pour… | Commande | Puis ouvrir |
|---|---|---|
| les tests et la couverture | `python -m pytest --cov --cov-report=html` | `htmlcov/index.html` |
| l'application | `uvicorn soukconnect.api:app --reload` | http://127.0.0.1:8000/ |
| la documentation de l'API | (application lancée) | http://127.0.0.1:8000/docs |
| l'évaluation de l'assistant | `python -m mesures.evaluer_assistant` | |
| les mesures du TP5 | `python -m mesures.bench_tp5` | `docs/mesures/` |

## API REST (`/api/v1`)

| Méthode | Ressource | Action | Succès | Erreurs |
|---|---|---|---|---|
| GET | `/produits?q=&categorie=&prixMin=&prixMax=` | Lister et filtrer (prix en centimes) | 200 | 422 |
| GET | `/produits/{sku}` | Détail d'un produit | 200 | 404 |
| GET | `/categories` | Arbre des catégories | 200 | |
| POST | `/paniers` | Créer un panier | 201 | |
| POST | `/paniers/{id}/lignes` | Ajouter un produit | 200 | 404, 409 stock, 422 |
| DELETE | `/paniers/{id}/lignes/{sku}` | Retirer un produit | 200 | 404 |
| POST | `/commandes` | Commander et payer | 201 | 400, 402 refus, 409 |
| GET | `/commandes/{numero}` | Détail (en-tête `X-Client-Email`) | 200 | 403, 404 |
| POST | `/commandes/{numero}/expedition` | Expédier (back-office) | 200 | 409 |
| DELETE | `/commandes/{numero}` | Annuler | 204 | 409 déjà expédiée |
| POST | `/assistant/questions` | Question à l'assistant | 200 | 422 |
| GET | `/produits/{sku}/repartition` | Part coopérative / plateforme d'un produit | 200 | 404 |
| GET | `/paniers/{id}/repartition` | Répartition équitable d'un panier | 200 | 404 |
| GET | `/commandes/{numero}/repartition` | Répartition équitable d'une commande (`X-Client-Email`) | 200 | 403, 404 |
| GET | `/impact-equitable` | Impact cumulé des commandes actives | 200 | |
| GET | `/coffret?budget=&categorie=&multiCoop=&maxArticles=` | Composer un coffret sous budget | 200 | 422 |

## Architecture

```mermaid
flowchart LR
  web[web/ · HTML, CSS, JS] -->|fetch JSON| api[api.py · routes, DTO]
  api --> services[service_commande · service_catalogue]
  services --> domaine[Domaine : Produit, Panier, Commande, Paiement…]
  services --> depots[depots.py · en mémoire]
  api --> assistant[assistant.py · RAG]
  assistant --> faq[(donnees/faq/*.md)]
```

Patterns utilisés : Strategy (remises, livraison, générateur de l'assistant), Factory (moyens de paiement), Facade (`ServiceCommande`), Observer (alerte de stock), Command (annulation du panier), Composite (catégories), Repository et DTO.

## Assistant client

Recherche des passages par TF-IDF dans `donnees/faq/`, puis réponse extractive citant sa source ; refus poli sous un seuil de pertinence ; passages contenant des instructions filtrés (injection de prompt). Option : générateur local Ollama (`GenerateurOllama`), aucune donnée ne quitte le poste.
Évaluation sur 15 questions de référence : hit@1 = 87 %, hit@3 = 100 % (seuils vérifiés par `tests/test_assistant.py`).

## Transparence équitable

Chaque produit, panier et commande expose la répartition exacte entre la coopérative (**92 %**) et la commission de plateforme (**8 %**), en `Decimal` côté domaine (`soukconnect/equitable.py`) et en centimes entiers côté API, avec ventilation par coopérative et suivi de l'impact cumulé (`/api/v1/impact-equitable`).

## Coffret coopératif

L'endpoint `GET /api/v1/coffret` (`soukconnect/coffret.py`) compose automatiquement un assortiment de produits disponibles respectant un budget donné (en tenant compte des 35 DH de frais de port et de la gratuité au-delà de 500 DH), en privilégiant la diversité entre coopératives et en affichant la répartition équitable du coffret avec ajout en un clic au panier.

## Limites connues

- Données en mémoire : tout est perdu au redémarrage (une base PostgreSQL viendrait derrière les dépôts).
- Pas d'authentification réelle : l'en-tête `X-Client-Email` simule l'identité.
- Accès concurrents au stock non protégés (une base ferait la réservation dans une transaction).

## Structure

```
soukconnect/   code de l'application (domaine, services, API, assistant)
tests/         tests automatisés (pytest)
web/           interface du TP8 et pages des ateliers
donnees/       documents de la boutique, jeu d'évaluation
mesures/       scripts de mesure (TP4, TP5) et d'évaluation (TP8)
docs/          conception, mesures, revues, sprint
IA.md          journal d'utilisation de l'IA
```

## Avancement

- [x] TP1 · Environnement et Git
- [x] TP2 · Modèle objet
- [x] TP3 · Héritage et interfaces
- [x] TP4 · Structures linéaires
- [x] TP5 · Arbres et complexité
- [x] TP6 · Tests et qualité
- [x] TP7 · Travail collaboratif
- [x] TP8 · API web et volet IA
