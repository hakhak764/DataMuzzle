// SPDX-License-Identifier: MIT
// Names of people that the detector doesn't know. It was built on Arab names; the papers of its users also name Sophie MARTIN,
// LEFEBVRE Julien and "la paie de ROUSSEAU". What gives such a name away:
//   - a common first name beside another word with a capital, in either order; French papers write the surname in capitals
//   - a surname in capitals after a word of payroll: "salaire de MARTIN", "421000 MARTIN 1 850,00"
//   - its place: Mme ..., "Hi ...,", under "Regards,", before a mail address, before the time in a chat, in a .vcf file
// Words in capitals are more often headings than names, so the words of payslips and account books are listed below.
// Pure functions: no page, no browser API.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const fold = (w) => w.normalize("NFD").replace(/\p{Mn}/gu, "").toLowerCase();
const list = (s) => new Set(s.trim().split(/\s+/));

// Left out: names that are more often a place, a month, a verb, a brand or a thing (Paris, Jordan, April, Will, Mark, Rose, Claude, Max, Bill, Grant).
const FIRST = list(`
adele adeline adrien agathe agnes alain alban albert alberto alejandro alessandro alex alexandra alexandre alexis alfred alice alison amanda amelia amelie amy ana anais andre andrea andreas andrew andrzej angela angelique anita anke
ann anna anne annette annie anthony antoine antonio arnaud arthur astrid aude audrey aurelie aurore axel barbara baptiste bastien beatrice beatriz benedicte benjamin benoit bernadette bernard bertrand bjorn blandine boris brian brigitte bruno
camille carla carlos carmen carol carole caroline catherine cecile cedric celine chantal charles charlotte chloe christelle christine christophe christopher claire clara claudia claudine clement clementine colette colin corinne craig cristina cyril cyrille
damien dan daniel daniela daniele danielle danny david deborah delphine denis denise derek didier diego dimitri dmitri dominique donald donna doris dorothee doug douglas duncan dylan edith edouard eduardo edward elena eleonore elisa elisabeth elise elizabeth
elodie eloise emily emilie emma emmanuel emmanuelle enzo eric erica erika erwan esteban estelle ethan etienne eugene eva evelyne fabien fabienne fabrice federico felix fernando ferran florian francesca francesco francis francisco francois francoise frederic frederick
gabriel gabriela gabrielle gael gaelle gary gaspard genevieve george georges gerald geraldine gerard gilbert gilles giovanni giulia gordon greg gregoire gregory guillaume gustavo guy gwendolyn hannah hans harold harry heather hector heidi helen helena helene
henri henry herve hubert hugo hugues ian ignacio ines ingrid irene iris isabel isabella isabelle ivan jacob jacqueline jacques jake james jan jane janet jared jason javier jean jeanne jeannine jeff jeffrey jennifer jeremy jerome jesse jessica jill joan joanna joanne joao
joaquin joel johan johann johanna john johnny jon jonas jonathan jorge jose josef joseph josephine joshua josiane juan judith jules julia julian julie julien juliette julio jurgen justine karen karin karine karl karolina katarina katarzyna kate katharina
katherine kathleen kathryn kathy katia kayla keith kelly kenneth kevin kim klaus kristen kristina kurt kyle larry lars laura laure laurence laurent lauren laurie lea leo leon leonard leonardo leonie leopold lena linda lionel lisa loic lorenzo lorraine louis
louise luc luca lucas lucia lucie lucien lucy ludovic luis lydia lydie madeleine mael maeva magali magdalena manon manuel marc marcel marco margaret margaux margot marguerite maria marianne marie marilyn marina mario marion marisa marlene martha
martin martina martine mathias mathieu mathilde matt matteo matthew matthias matthieu maud maureen maurice maxime megan melanie melissa mia michael michaela michel michele micheline michelle miguel mireille miriam mohamed moritz muriel myriam nadege nancy nanette nathalie
nathan nicholas nicola nicolas nicole nigel nikolai nina noah noel noemie norbert odette odile oliver olivier oscar otto pablo pamela pascal pascale patrice patricia patrick paul paula pauline pawel pedro peggy penelope peter petra philip philippe phillip pierre
piotr priscilla quentin rachel rafael ralph raphael raul raymond rebecca regine regis remi remy renaud rene renee ricardo richard robert roberta roberto robin rodrigue roger roland romain romuald ronald rosa rosalie ruben russell ruth ryan sabine sabrina
samuel sandra sandrine sandy sara sarah scott sean sebastian sebastien serge sergio severine sharon sheila shirley sidonie simon simone solange solene sonia sophia sophie stacy stefan stefano stephane stephanie stephen steve steven stuart susan suzanne sven
sybille sylvain sylvaine sylvie tamara tanya tatiana teresa thea theo theodore therese thibault thibaut thierry thomas tim timothy tobias tom tomasz tony tracy tristan ulrich ursula valentin valentine valerie vanessa veronique vincent violette virginie
vladimir walter wendy werner wilfried william wolfgang xavier yann yannick yolande yves yvette yvonne zachary zoe`);
const known = new Map();
/** Is this word a common first name? The detector knows the Arab ones. */
function isFirst(word) {
  const w = fold(word);
  if (FIRST.has(w)) return true;
  if (w.length < 3 || w.length > 20) return false;
  if (!known.has(w)) { if (known.size > 5000) known.clear(); const t = w[0].toUpperCase() + w.slice(1); known.set(w, DM.detect(t).some((e) => e.type === "PER" && e.value === t)); }
  return known.get(w);
}
const first = (word) => word.split("-").every((p) => p.length > 1 && isFirst(p));   // Jean-Pierre

// Words in capitals on payslips, in account books and in headings, without their accents
const OFFICE = list(`
abattement absence absences achat achats acompte acomptes actif activite administration adresse agence agirc aide ale allocation amortissement amortissements anciennete annee annexe annuel annuelle annulation appel appoint appointements apprenti apprentissage apres arrco arrete article assedic assurance assurances
astreinte attestation autre autres avance avances avant avantage avantages avec avoir avril banque base bareme benefice bic bilan bnp bon brut bulletin caf caisse calcul capital carte cadre cadres cas cdd cdi ce cet cfdt cfe charge charges cheque chomage cinema cice classe client clients cnaps cnav cnil cnrps cnss code
coefficient collectif collective commission commissions commune complementaire comptabilite comptable compte comptes conge conges contrat contrats contribution contributions convention copie cotisation cotisations courant coût cpam cple crds credit crediteur creances cse csg csp cumul cumule cumuls dadsu date dates debit debiteur debut
decembre declaration declarations deduction deductions deductible demande demission depart departement dette dettes devis direct direction directeur divers dossier dossiers dpae droit droits dsn dsi due dues duree echeance ecart ech effectif emploi employe employes employeur encaissement entreprise entree entretien etat etablissement euro euros
eur exceptionnel exceptionnelle exercice exoneration export extrait facture factures famille fevrier fiche fichier fin fiscal fiscale fixe fonction fonds forfait formation fournisseur fournisseurs frais france gerant gestion global grand groupe hcr heure heures hors horaire ht ijss impot impots impayes import indemnite indemnites indice information interet
interets interim interimaire irpp irsi janvier jour journal journee journees jours juillet juin km legal legale libelle ligne licenciement livre livres logement loyer mai mail maintien majoration majorations maladie manuel mars maternite matricule medecine mensuel mensuelle mention menus mode modele mois montant montants mouvement mutuelle nature nature net
nette nets nom noms non note notes nouveau nouvelle novembre nuit numero objet obligatoire octobre od office opca operation operations option ordre organisme pacte paie paiement panier par parental partiel partielle parti passif paternite patronal patronale patronales paye payee payees payer payes pee pension perco periode personnel personnels pieces piece
plafond plan plus pole pmss poste pour prefon prelevement prelevements premier prenom prevoyance prime primes prix produit produits profit projet provision provisions quote rappel rappels rapport rc reference regime reglement reglements regularisation regularisations remboursement remboursements remise remuneration remunerations repas reprise reprises repos report reserve reste
retard retenue retenues retraite retraites rib risque risques rsa rtt rubrique rupture saisie saisies salaire salaires salarial salariale salariales salarie salariee salaries sans sante sarl sas sci secu securite semaine sepa septembre service services smic sncf siege siren siret sms sociale sociales social sociaux societe solde soldes sortie source sous specifique
stage stagiaire stagiaires supplementaire supplementaires sur syndicat table tableau taux taxe taxes tel temps ticket tickets titre titres total totale totaux trajet tranche transport transports travail trimestre trimestriel tva type unite urgent urssaf usa vacances valeur variable vehicule versement veuve vente ventes virement virements visa voir vrp accident accidents aout
restaurant restaurants nuits ferie feries dimanche dimanches samedi samedis lundi mardi mercredi jeudi vendredi ouvre ouvres ouvrable ouvrables complement tout toute tous toutes solidarite ceg cet agff apec fnal cfp csa pas dgfip ape naf ccn idcc opco aga ags at mp vieillesse deces invalidite prorata reduction fillon generale general generales
the and for with from name users user select where order table readme todo chapter invoice terms conditions request response error warning note important please payroll salary gross net tax pay slip payslip statement report summary page section part draft final confidential private public internal copy new old all`);

const CAPS = /^\p{Lu}[\p{Lu}'’\-]+$/u;
const RUN = /(?<![\p{L}\p{N}_@.\/\-])\p{Lu}[\p{L}'’\-]{1,30}(?: \p{Lu}[\p{L}'’\-]{1,30}){0,5}(?![\p{L}\p{N}_@(])/gu;
const office = (w) => { const f = fold(w).replace(/^[dl]['’]/, ""); return OFFICE.has(f) || OFFICE.has(f.replace(/s$/, "")) || f.length < 2; };
const PARTICLE = /^(?:DE|DU|DA|DI|DOS|EL|AL|BEN|BIN|LE|LA|VAN|VON|O['’]\p{Lu}+)$/u;
// What stands before a surname alone, in papers about pay. 421 to 428 are the accounts of the staff in French and Tunisian books.
const PAY = /(?:(?<!\p{L})(?:paies?|payes?|salaires?|bulletins?|solde|compte|acomptes?|avances?|virements?|primes?|cong[eé]s?|absences?|arr[eê]t|maladie|contrat|dossier|matricule|licenciement|d[eé]mission|embauche|saisie|fiche|heures|note de frais|salari[eé]e?|employ[eé]e?|remboursement|indemnit[eé]s?|ijss|cdd|cdi|stagiaire)|(?<!\p{Nd})42[1-8]\p{Nd}{0,6})(?:[\s;:|,\-–\/]+(?:de|du|des|pour|à|a|sur|pay[eé]s?|tout|compte|salaires?|net|n°|\p{Nd}{1,8}|bulletin|SALAIRES?|PAIE|VIREMENT|VIR|ACOMPTE|PRIME|NET))*[\s;:|,\-–\/]+$/iu;

/** Sophie MARTIN, MARTIN Sophie, MARTIN SOPHIE, Colin Abernathy; and MARTIN alone in a sentence about pay. */
function* written(text) {
  for (const m of text.matchAll(RUN)) {
    const words = [];
    for (const w of m[0].matchAll(/\S+/g)) words.push({ word: w[0], start: m.index + w.index, end: m.index + w.index + w[0].length, caps: CAPS.test(w[0]), office: !PARTICLE.test(w[0]) && office(w[0]) });
    // the pieces of the run between words of the office: "SALAIRE MARTIN SOPHIE" holds one of two words
    for (let i = 0; i < words.length; ) {
      if (words[i].office) { i++; continue; }
      let j = i;
      while (j < words.length && !words[j].office) j++;
      const piece = words.slice(i, j), whole = { start: piece[0].start, end: piece.at(-1).end };
      i = j;
      if (piece.length > 1 && piece.length < 5) {
        const names = piece.map((w) => first(w.word)), caps = piece.some((w) => w.caps), at = Math.max(names.findIndex((x, n) => x && (!caps || !piece[n].caps)), caps && piece.every((w) => w.caps) ? names.lastIndexOf(true) : -1);
        if (at >= 0 && piece.some((w, n) => n !== at && w.caps)) {   // a surname in capitals beside a first name
          let a = at, b = at;
          while (a > 0 && (piece[a - 1].caps || first(piece[a - 1].word))) a--;
          while (b < piece.length - 1 && (piece[b + 1].caps || first(piece[b + 1].word))) b++;
          if (b > a) { yield { start: piece[a].start, end: piece[b].end }; continue; }
        }
        if (at >= 0 && !caps && at < piece.length - 1 && !NOT_PERSON.test(m[0])) { yield { start: piece[at].start, end: piece[Math.min(piece.length - 1, at + 2)].end }; continue; }
      }
      if (piece[0].caps && whole.end - whole.start > 2 && piece.length < 4) {
        const line = text.slice(Math.max(0, whole.start - 70), whole.start);
        if (PAY.test(line.slice(line.lastIndexOf("\n") + 1))) yield whole;
      }
    }
  }
}
const NOT_PERSON = /\b(?:Install|Build|Run|Set ?up|Check|Test|Deploy|Upload|Download|Create|Add|Update|Remove|Delete|Get|Start|Stop|Configure|Publish|Release|Lint|Cache|Project|Report|Service|Server|System|Company|Group|Team|Department|Inc|Ltd|LLC|Corp|SARL|GmbH|Bank|Hotel|School|University|Street|City|Product|Model|Version|File|Table|Page|Untitled|New|Default|My|The|And|Of|Support|Customer|Sir|Madam|All|Everyone|Lane|Road|Avenue|Place|Square|Saint|Museum|Theatre|Hospital|Airport|Award|Prize|Day|River|Lake|Mount|Park|Church|College|Institute|Foundation|Records|Books|Law|Act|Theorem|Method|Effect|Syndrome|Disease|Equation|Principle)\b/i;

const CAP = String.raw`\p{Lu}[\p{L}'’\-]{1,30}`;
const PLACED = [   // the first group is the name
  /^\u200e?\[?[\p{Nd}\/.\-]{6,12}[,،]? [\p{Nd}:]{4,8}(?:[ \u202f]?(?:[ap]\.?m\.?|ص|م))?\]?(?: -)? ~?[ \u202f]?(\p{L}[^:\n\p{Nd}]{1,40}): /dgimu,          // [12/11/2024, 10:14] Nadia Trabelsi: ...
  new RegExp(`^(${CAP}(?: ${CAP}){1,2}) {1,4}\\[?\\p{Nd}{1,2}:\\p{Nd}{2}(?: ?[AaPp][Mm])?\\]?[ \\t]*$`, "dgmu"),                                       // Lucia Marchetti  9:43 AM
  new RegExp(`(?<![\\p{L}\\p{N}\\-])((?:${CAP} ){1,3}${CAP})"? ?[<(](?=[^\\s<>()]{1,64}@)`, "dgu"),                                                           // Lorraine Beckett <...@...>
  new RegExp(`(?<!\\p{L})(?:M(?:rs?|s|iss|me|lle|RS?|S|ME|LLE)?|D[rR]|Prof|Monsieur|Madame|Mademoiselle)\\.? ((?:\\p{Lu}[\\p{Ll}'’\\-]{1,30} ){0,2}\\p{Lu}{2}[\\p{Lu}'’\\-]{0,30}(?: ${CAP}){0,2})`, "dgu"),   // Mme DUBOIS Martine
  new RegExp(`^(?:[Hh]i|[Hh]ello|[Hh]ey|[Dd]ear|[Bb]onjour|[Ss]alut|[Cc]oucou|[Cc]h[eè]re?|[Hh]ola|[Hh]allo) (${CAP}(?: ${CAP}){0,2})(?=[ \\t]*[,!،:]?[ \\t]*$|,)`, "dgmu"),   // Hi Priyanka,
  new RegExp(`^(?:.{0,40} )?(?:[Ss]incerely|[Rr]egards|[Tt]hanks|[Tt]hank you|[Bb]est|[Cc]heers|[Yy]ours|[Ww]ishes|[Cc]ordialement|[Ss]alutations|[Rr]espectueusement|[Bb]ien [àa] (?:toi|vous)|[Mm]erci|[Bb]isous|[Gg]racias|[Ss]aludos|[Gg]r[uü](?:ß|ss)en?)[,.!]?[ \\t]*\\r?\\n(?:[ \\t]*\\r?\\n)?[ \\t]*(${CAP}(?: ${CAP}){0,2})[ \\t]*$`, "dgmu"),   // Regards,\nColin
  new RegExp(`(?<!\\p{L})(?:[Ss]oussign[ée](?:\\(e\\)|e)?,?(?: (?:M\\.|Mme|Mlle))?|[Uu]ndersigned,?|[Mm]y name is|[Jj]e m['’]appelle|[Ii]ch hei(?:ß|ss)e|[Mm]e llamo|(?:[Cc]all|[Rr]ing|[Ee]mail|[Pp]hone|[Aa]sk|[Tt]ell|[Mm]eet|[Aa]ppelle[rz]?|[Cc]ontacte[rz]?|[Rr]appelle[rz]?|[Pp]r[eé]venir)(?: (?:M\\.|Mr|Mrs|Ms|Mme|Mlle|Dr)\\.?)?) (${CAP}(?: ${CAP}){1,2})`, "dgu"),   // call Marcus Ellingboe
];
const CARDS = /^(?:FN|N)(?:;[^:\n]{0,60})?:([^\r\n]{3,100})/dgm;   // the names in a .vcf

/** The names in a text: [{ type: "PER", start, end, value, sure }], in no order. */
function people(text) {
  const out = [], push = (start, value) => { if (value.length > 1) out.push({ type: "PER", start, end: start + value.length, value, sure: true }); };
  for (const p of written(text)) push(p.start, text.slice(p.start, p.end));
  for (const [n, rule] of PLACED.entries()) for (const m of text.matchAll(rule)) if (!n || !(NOT_PERSON.test(m[1]) || m[1].split(" ").every((w) => CAPS.test(w) && office(w)))) push(m.indices[1][0], m[1].trimEnd());
  if (text.includes("BEGIN:VCARD")) for (const m of text.matchAll(CARDS)) push(m.indices[1][0], m[1].replace(/;+$/, ""));
  return out;
}

DM.people = { people };
})();
