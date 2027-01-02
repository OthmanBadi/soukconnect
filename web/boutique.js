// Interface du TP8 : appelle l'API REST avec fetch, sans framework.
// Sécurité : on n'utilise jamais innerHTML avec des données (risque XSS) ; seulement textContent.

const API = "/api/v1";
const CLE_PANIER = "soukconnect.panierId";

const formaterDH = (centimes) =>
  (centimes / 100).toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " DH";

function element(balise, texte = "", classe = "") {
  const noeud = document.createElement(balise);
  if (texte) noeud.textContent = texte;
  if (classe) noeud.className = classe;
  return noeud;
}

async function appeler(chemin, options = {}) {
  const reponse = await fetch(API + chemin, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (reponse.status === 204) return null;
  const donnees = await reponse.json();
  if (!reponse.ok) {
    const detail = Array.isArray(donnees.detail) ? "Saisie invalide" : donnees.detail;
    throw new Error(detail || `Erreur ${reponse.status}`);
  }
  return donnees;
}

function afficherMessage(id, texte, estErreur = false) {
  const zone = document.getElementById(id);
  zone.textContent = texte;
  zone.classList.toggle("erreur", estErreur);
}

// --- Panier : identifiant gardé dans le navigateur ---------------------------------------
function lirePanierId() {
  try { return localStorage.getItem(CLE_PANIER); } catch { return null; }
}
function ecrirePanierId(id) {
  try { localStorage.setItem(CLE_PANIER, id); } catch { /* navigation privée : on continue */ }
}

async function obtenirPanier() {
  const id = lirePanierId();
  if (id) {
    try { return await appeler(`/paniers/${id}`); } catch { /* panier expiré : on en crée un */ }
  }
  const panier = await appeler("/paniers", { method: "POST" });
  ecrirePanierId(panier.id);
  return panier;
}

function afficherPanier(panier) {
  const liste = document.getElementById("lignes-panier");
  liste.replaceChildren();
  if (panier.lignes.length === 0) liste.append(element("li", "Votre panier est vide."));
  for (const ligne of panier.lignes) {
    const item = element("li");
    item.append(element("span", `${ligne.quantite} × ${ligne.nom} · ${formaterDH(ligne.sous_total)}`));
    const bouton = element("button", "Retirer");
    bouton.type = "button";
    bouton.setAttribute("aria-label", `Retirer ${ligne.nom}`);
    bouton.addEventListener("click", async () => {
      afficherPanier(await appeler(`/paniers/${panier.id}/lignes/${ligne.sku}`, { method: "DELETE" }));
    });
    item.append(bouton);
    liste.append(item);
  }
  document.getElementById("sous-total").textContent = formaterDH(panier.sous_total);
  afficherRepartition("repartition-panier", panier.repartition, "Répartition équitable du panier");
}

function creerBarreEquitable(tauxPct) {
  const barre = element("div", "", "barre-equitable");
  barre.setAttribute("role", "img");
  barre.setAttribute(
    "aria-label",
    `${tauxPct} % aux coopératives, ${Math.round((100 - tauxPct) * 10) / 10} % plateforme`,
  );
  const partCoop = element("span", "", "part-coop");
  partCoop.style.flexGrow = String(tauxPct);
  const partPlateforme = element("span", "", "part-plateforme");
  partPlateforme.style.flexGrow = String(Math.max(0, 100 - tauxPct));
  barre.append(partCoop, partPlateforme);
  return barre;
}

function afficherRepartition(zoneId, repartition, titre) {
  const zone = document.getElementById(zoneId);
  if (!repartition || repartition.montant_produits === 0) {
    zone.hidden = true;
    zone.replaceChildren();
    return;
  }
  const enfants = [
    element("p", titre, "equitable-titre"),
    creerBarreEquitable(repartition.taux_cooperative_pct),
    element(
      "p",
      `${repartition.taux_cooperative_pct} % aux coopératives : ${formaterDH(repartition.part_cooperatives)} · Plateforme : ${formaterDH(repartition.commission_plateforme)}`,
      "equitable-legende",
    ),
  ];
  if (repartition.frais_livraison > 0) {
    enfants.push(
      element("p", `Livraison : ${formaterDH(repartition.frais_livraison)}`, "equitable-legende"),
    );
  }
  const liste = element("ul", "", "equitable-coops");
  for (const part of repartition.par_cooperative) {
    liste.append(element("li", `${part.cooperative} : ${formaterDH(part.part_cooperative)}`));
  }
  enfants.push(liste);
  zone.replaceChildren(...enfants);
  zone.hidden = false;
}

async function chargerImpactEquitable() {
  try {
    const impact = await appeler("/impact-equitable");
    const texte =
      impact.nombre_commandes === 0
        ? "Commerce équitable · 92 % du prix des produits reviennent aux coopératives"
        : `Impact équitable · ${formaterDH(impact.repartition.part_cooperatives)} reversés aux coopératives (${impact.nombre_commandes} commande(s))`;
    document.getElementById("impact-equitable").textContent = texte;
  } catch {
    document.getElementById("impact-equitable").textContent = "";
  }
}

// --- Catalogue -------------------------------------------------------------------------------
function carteProduit(produit) {
  const carte = element("li", "", "carte");
  carte.append(element("h3", produit.nom));
  carte.append(element("p", produit.cooperative ?? "", "cooperative"));
  carte.append(element("p", formaterDH(produit.prix), "prix"));
  const libelles = { en_stock: `En stock : ${produit.stock}`, sur_mesure: `Sur mesure · ${produit.delai_livraison_jours} jours`, numerique: "Accès en ligne" };
  carte.append(element("span", libelles[produit.type], "badge"));
  const commission = Math.round((produit.prix * 8) / 100);
  const partCoop = produit.prix - commission;
  const equitable = element("div", "", "equitable-carte");
  equitable.append(
    creerBarreEquitable(92),
    element(
      "p",
      `Coopérative : ${formaterDH(partCoop)} (92 %) · Plateforme : ${formaterDH(commission)}`,
      "equitable-legende",
    ),
  );
  carte.append(equitable);
  const bouton = element("button", "Ajouter au panier");
  bouton.type = "button";
  bouton.disabled = !produit.disponible;
  bouton.addEventListener("click", async () => {
    try {
      const panier = await obtenirPanier();
      const corps = JSON.stringify({ sku: produit.sku, quantite: 1 });
      afficherPanier(await appeler(`/paniers/${panier.id}/lignes`, { method: "POST", body: corps }));
      afficherMessage("message-catalogue", `${produit.nom} ajouté au panier.`);
    } catch (erreur) {
      afficherMessage("message-catalogue", erreur.message, true);
    }
  });
  carte.append(bouton);
  return carte;
}

let derniersFiltres = {};

async function chargerProduits(filtres = derniersFiltres) {
  derniersFiltres = filtres;
  const parametres = new URLSearchParams();
  if (filtres.q) parametres.set("q", filtres.q);
  if (filtres.categorie) parametres.set("categorie", filtres.categorie);
  if (filtres.prixMax) parametres.set("prixMax", String(Number(filtres.prixMax) * 100)); // DH → centimes
  afficherMessage("message-catalogue", "Chargement…");
  try {
    const produits = await appeler(`/produits?${parametres}`);
    document.getElementById("produits").replaceChildren(...produits.map(carteProduit));
    afficherMessage("message-catalogue", produits.length ? "" : "Aucun produit ne correspond.");
  } catch (erreur) {
    afficherMessage("message-catalogue", erreur.message, true);
  }
}

async function chargerCategories() {
  const racine = await appeler("/categories");
  const select = document.querySelector("select[name=categorie]");
  const parcourir = (noeud, niveau) => {
    for (const enfant of noeud.enfants) {
      const option = element("option", `${"— ".repeat(niveau)}${enfant.nom} (${enfant.nombre_produits})`);
      option.value = enfant.nom;
      select.append(option);
      parcourir(enfant, niveau + 1);
    }
  };
  parcourir(racine, 0);
}

// --- Commande et assistant -----------------------------------------------------------------
function brancherCommande() {
  const moyen = document.getElementById("moyen");
  moyen.addEventListener("change", () => {
    document.getElementById("champ-carte").hidden = moyen.value !== "carte";
    document.getElementById("champ-telephone").hidden = moyen.value !== "mobile";
  });
  document.getElementById("form-commande").addEventListener("submit", async (evenement) => {
    evenement.preventDefault();
    const formulaire = new FormData(evenement.target);
    try {
      const panier = await obtenirPanier();
      const corps = {
        panier_id: panier.id,
        moyen: formulaire.get("moyen"),
        numero_carte: formulaire.get("numero_carte") || null,
        telephone: formulaire.get("telephone") || null,
      };
      const commande = await appeler("/commandes", { method: "POST", body: JSON.stringify(corps) });
      afficherMessage("message-commande", `Commande ${commande.numero} ${commande.statut} · total ${formaterDH(commande.total)} · livraison estimée sous ${commande.delai_livraison_jours} jours.`);
      afficherRepartition("repartition-commande", commande.repartition, `Impact équitable · ${commande.numero}`);
      chargerImpactEquitable();
      afficherPanier(await obtenirPanier());
      chargerProduits(); // les stocks ont changé
    } catch (erreur) {
      afficherMessage("message-commande", erreur.message, true);
    }
  });
}

function brancherAssistant() {
  document.getElementById("form-assistant").addEventListener("submit", async (evenement) => {
    evenement.preventDefault();
    const zone = document.getElementById("reponse-assistant");
    const question = new FormData(evenement.target).get("question");
    zone.replaceChildren(element("p", "Recherche dans les documents de la boutique…"));
    try {
      const reponse = await appeler("/assistant/questions", { method: "POST", body: JSON.stringify({ question }) });
      const sources = reponse.sources.length ? `Sources : ${reponse.sources.join(" ; ")}` : "";
      zone.replaceChildren(element("p", reponse.reponse), element("p", sources, "sources"));
    } catch (erreur) {
      zone.replaceChildren(element("p", erreur.message, "message erreur"));
    }
  });
}

document.getElementById("filtres").addEventListener("submit", (evenement) => {
  evenement.preventDefault();
  chargerProduits(Object.fromEntries(new FormData(evenement.target)));
});
brancherCommande();
brancherAssistant();
chargerCategories();
chargerProduits();
chargerImpactEquitable();
obtenirPanier().then(afficherPanier).catch(() => {});
