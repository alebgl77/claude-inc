"""Generate the held-out routing requests in tests/routing-heldout.jsonl.

    python3 tests/evaluation/make_heldout.py           print how the requests relate to the shortlist and the quoted phrases
    python3 tests/evaluation/make_heldout.py --check   fail unless the committed file is exactly what this script generates
    python3 tests/evaluation/make_heldout.py --write   regenerate the file

None of the sentences below is quoted in a manual or charter, so the routing desk cannot match them verbatim.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# skill: (english, french). None of these sentences is quoted in a manual or charter.
PAIRS = {
    # developers
    "superpowers": ("The nightly import job crashes about one run in five and I can't tell why. Track down the root cause methodically and fix it with a regression test.",
                    "Le job d'import nocturne plante environ une fois sur cinq et je ne comprends pas pourquoi. Trouve la cause racine avec méthode et corrige-la avec un test de non-régression."),
    "context7": ("Before you touch the payment integration, confirm how the latest version of the Stripe SDK expects webhooks to be verified; I think it changed.",
                 "Avant de toucher à l'intégration de paiement, vérifie comment la dernière version du SDK Stripe attend la vérification des webhooks ; je crois que ça a changé."),
    "mcp-builder": ("I want Claude to be able to query our internal inventory service directly. Expose its REST endpoints as tools it can call.",
                    "Je veux que Claude puisse interroger directement notre service interne de stocks. Expose ses endpoints REST sous forme d'outils qu'il peut appeler."),
    "skill-creator": ("Every Monday I assemble the same client status report by hand. Package that procedure as a reusable instruction file the assistant loads whenever I ask for it.",
                      "Chaque lundi j'assemble à la main le même rapport d'avancement client. Empaquette cette procédure dans un fichier d'instructions réutilisable que l'assistant charge quand je le demande."),
    "webapp-testing": ("Before we push tonight's release, click through signup, login and checkout in a real browser and tell me what breaks.",
                       "Avant de publier la version de ce soir, parcours l'inscription, la connexion et le paiement dans un vrai navigateur et dis-moi ce qui casse."),
    "claude-mem": ("Store what we agreed today about the database schema so a fresh session next week starts with it instead of rediscovering it.",
                   "Enregistre ce que nous avons convenu aujourd'hui sur le schéma de base de données pour qu'une nouvelle session la semaine prochaine reparte de là au lieu de tout redécouvrir."),
    # designers
    "ui-ux-pro-max": ("Our buttons, spacing and colors are different on every screen. Define one set of tokens and component rules the whole product follows.",
                      "Nos boutons, espacements et couleurs changent d'un écran à l'autre. Définis un jeu unique de tokens et de règles de composants pour tout le produit."),
    "taste": ("Here is a screenshot of our pricing page. Be blunt: what looks amateur, and which few fixes matter most?",
              "Voici une capture de notre page de tarifs. Sois franc : qu'est-ce qui fait amateur, et quelles sont les quelques corrections qui comptent le plus ?"),
    "frontend-design": ("Code the settings screen of our web app in React, production quality, with a look that does not feel like a generic template.",
                        "Code l'écran de paramètres de notre application web en React, qualité production, avec un rendu qui ne ressemble pas à un template générique."),
    "transitions": ("The modal and the sidebar appear abruptly. Add smooth, consistent motion, and respect people who turn animations off.",
                    "La modale et la barre latérale apparaissent brutalement. Ajoute des mouvements fluides et cohérents, en respectant les personnes qui désactivent les animations."),
    "web-artifacts": ("I have an investor meeting on Thursday. Mock up the booking flow as one self-contained page I can click through, with no backend.",
                      "J'ai un rendez-vous investisseur jeudi. Maquette le parcours de réservation dans une seule page autonome et cliquable, sans backend."),
    "brand-guidelines": ("We are launching a new product line that has no identity yet. Give me a palette, typefaces, a tone of voice and a brief for the logo designer.",
                         "Nous lançons une nouvelle gamme qui n'a pas encore d'identité. Donne-moi une palette, des typographies, un ton de voix et un brief pour le graphiste du logo."),
    # marketing
    "copywriting": ("Rewrite the hero section and the three benefit blocks of our homepage so a visitor understands the offer in five seconds.",
                    "Réécris la section d'accroche et les trois blocs de bénéfices de notre page d'accueil pour qu'un visiteur comprenne l'offre en cinq secondes."),
    "ai-seo": ("ChatGPT and Perplexity recommend our competitors when people ask about invoicing tools, never us. What do we change in our content to get mentioned?",
               "ChatGPT et Perplexity recommandent nos concurrents quand on leur demande un outil de facturation, jamais nous. Que faut-il changer dans nos contenus pour être mentionnés ?"),
    "cro": ("Plenty of people start our signup form but only a few finish it. Find where they drop off and propose experiments to fix it.",
            "Beaucoup de gens commencent notre formulaire d'inscription mais peu le terminent. Trouve où ils abandonnent et propose des expériences pour corriger ça."),
    "ad-creative": ("We start paid campaigns on Instagram and Google next week. I need several headline and body variants plus a brief for the visuals.",
                    "Nous lançons des campagnes payantes sur Instagram et Google la semaine prochaine. Il me faut plusieurs variantes de titres et de textes, plus un brief pour les visuels."),
    "customer-research": ("I exported six months of support tickets and app-store reviews. Pull out the recurring themes and the exact words customers use.",
                          "J'ai exporté six mois de tickets de support et d'avis sur les stores. Fais ressortir les thèmes récurrents et les mots exacts qu'utilisent les clients."),
    "lead-magnets": ("I want more newsletter subscribers. Create a free downloadable resource people would trade their email for, with the signup section and the follow-up emails.",
                     "Je veux plus d'abonnés à la newsletter. Crée une ressource gratuite à télécharger contre un e-mail, avec la section d'inscription et les e-mails de suivi."),
    # social-media
    "post-writer": ("We just passed 1,000 paying customers. Draft something for LinkedIn that shares the milestone without sounding like a press release.",
                    "Nous venons de passer les 1 000 clients payants. Rédige un post LinkedIn qui partage ce cap sans ressembler à un communiqué de presse."),
    "profile-optimizer": ("Recruiters and prospects land on my LinkedIn page and leave. Rework my headline and About section so they understand what I do and get in touch.",
                          "Recruteurs et prospects arrivent sur ma page LinkedIn puis repartent. Retravaille mon titre et ma section Infos pour qu'ils comprennent ce que je fais et me contactent."),
    "reels-scripting": ("I want a 45-second vertical video for TikTok that explains our new feature. Give me the shot-by-shot script with timings.",
                        "Je veux une vidéo verticale de 45 secondes pour TikTok qui explique notre nouvelle fonctionnalité. Donne-moi le script plan par plan avec les timings."),
    "hook-generator": ("The first line of my posts never stops the scroll. Give me a batch of stronger opening lines for a post about remote hiring mistakes.",
                       "La première ligne de mes posts n'arrête jamais le défilement. Donne-moi une série d'accroches plus fortes pour un post sur les erreurs de recrutement à distance."),
    "voice-builder": ("Here are fifteen things I have written. Study how I write and capture my style so future drafts read as if I wrote them.",
                      "Voici quinze textes que j'ai écrits. Étudie ma façon d'écrire et capture mon style pour que les prochains brouillons aient l'air d'être de moi."),
    "youtube-thumbnail": ("My latest YouTube video gets impressions but almost no clicks. Propose better cover image concepts and tell me which is most legible on mobile.",
                          "Ma dernière vidéo YouTube a des impressions mais presque aucun clic. Propose de meilleurs concepts d'image de couverture et dis-moi lequel est le plus lisible sur mobile."),
    # finance
    "financial-statements": ("I am attaching the year-end account balances. Turn them into an income statement, a balance sheet and a cash flow statement.",
                             "Je joins les soldes des comptes de fin d'exercice. Transforme-les en compte de résultat, bilan et tableau de flux de trésorerie."),
    "journal-entry": ("We prepaid a twelve-month software license in March. Show me the debits and credits to record it and to recognize the expense each month.",
                      "Nous avons prépayé en mars une licence logicielle de douze mois. Montre-moi les débits et crédits pour la comptabiliser et constater la charge chaque mois."),
    "reconciliation": ("The balance in our accounting system is 3,200 euros higher than what the bank shows at month end. Find the items that explain the gap.",
                       "Le solde de notre comptabilité dépasse de 3 200 euros celui de la banque en fin de mois. Trouve les écritures qui expliquent l'écart."),
    "variance-analysis": ("Marketing spend came in well above budget last quarter. Break down what drove the overrun and write the commentary for the board pack.",
                          "Les dépenses marketing ont largement dépassé le budget au dernier trimestre. Décompose les causes du dépassement et rédige le commentaire pour le dossier du conseil."),
    "audit-support": ("External auditors arrive next month and sent a long list of documents they want. Organize what we must provide and prepare our responses.",
                      "Les commissaires aux comptes arrivent le mois prochain et ont envoyé une longue liste de pièces demandées. Organise ce que nous devons fournir et prépare nos réponses."),
    "close-management": ("Our books take three weeks to finalize every month. Build a day-by-day schedule with owners and sign-offs so we finish in five days.",
                         "Nos comptes mettent trois semaines à être arrêtés chaque mois. Construis un planning jour par jour avec responsables et validations pour finir en cinq jours."),
    # small-business
    "cash-flow-snapshot": ("I run a small bakery. Tell me how many weeks we can keep paying rent and wages with what is in the account and what is expected to come in.",
                           "Je gère une petite boulangerie. Dis-moi pendant combien de semaines nous pouvons payer le loyer et les salaires avec ce qu'il y a sur le compte et ce qui doit rentrer."),
    "invoice-chase": ("Two customers owe me money for jobs finished in the spring and keep ignoring my emails. Write the reminders, firmer each time, without burning the relationship.",
                      "Deux clients me doivent de l'argent pour des chantiers terminés au printemps et ignorent mes e-mails. Rédige les relances, de plus en plus fermes, sans abîmer la relation."),
    "plan-payroll": ("I am thinking of bringing on a part-time assistant at 1,800 a month. What is the real all-in cost with charges, and can the business carry it?",
                     "J'envisage d'embaucher un assistant à temps partiel à 1 800 par mois. Quel est le coût réel charges comprises, et l'entreprise peut-elle le supporter ?"),
    "margin-analyzer": ("We sell five service packages and I suspect two of them lose money once labor is counted. Show me profit per package and what to reprice.",
                        "Nous vendons cinq forfaits de services et je soupçonne que deux perdent de l'argent une fois la main-d'oeuvre comptée. Montre-moi le profit par forfait et ce qu'il faut retarifer."),
    "tax-prep": ("My accountant wants everything for the annual filing by the end of the month. Give me a checklist of the documents to gather and a clean handoff folder.",
                 "Mon expert-comptable veut tout pour la déclaration annuelle avant la fin du mois. Donne-moi une liste des documents à réunir et un dossier de transmission propre."),
    "run-campaign": ("Bookings for next month are thin at my salon. Put together a one-week promotion with an offer, a posting schedule and the messages to send.",
                     "Les réservations du mois prochain sont faibles dans mon salon. Monte une promotion d'une semaine avec une offre, un calendrier de publications et les messages à envoyer."),
    # legal
    "review-contract": ("A supplier sent us their standard terms for a two-year agreement. Go through it clause by clause, flag what is risky and suggest wording changes.",
                        "Un fournisseur nous a envoyé ses conditions types pour un accord de deux ans. Passe-le clause par clause, signale ce qui est risqué et propose des reformulations."),
    "triage-nda": ("A potential partner wants us to sign their confidentiality agreement before a demo. Is it standard enough to sign quickly or does it need a lawyer?",
                   "Un partenaire potentiel veut que nous signions son accord de confidentialité avant une démo. Est-il assez standard pour être signé vite ou faut-il un juriste ?"),
    "compliance-check": ("We plan to record customer support calls and feed the transcripts to an AI tool. What rules apply, and are we clear to launch in France and Germany?",
                         "Nous prévoyons d'enregistrer les appels du support client et d'envoyer les transcriptions à un outil d'IA. Quelles règles s'appliquent, et pouvons-nous lancer en France et en Allemagne ?"),
    "legal-risk-assessment": ("A former contractor claims we owe him equity and threatens to sue. Lay out how exposed we are, how likely each outcome is, and how to reduce it.",
                              "Un ancien prestataire affirme que nous lui devons des parts et menace de nous attaquer. Expose notre niveau d'exposition, la probabilité de chaque issue et comment la réduire."),
    "vendor-check": ("Before finance pays the new analytics provider, check which agreements we actually have in place with them, what is missing and when anything renews.",
                     "Avant que la finance ne paie le nouveau prestataire d'analytics, vérifie quels accords nous avons réellement avec lui, ce qui manque et quand ils se renouvellent."),
    "signature-request": ("Both sides agreed on the final partnership agreement. Run the last checks and set up who signs in what order so we can send it out today.",
                          "Les deux parties ont validé la version finale de l'accord de partenariat. Fais les dernières vérifications et définis qui signe dans quel ordre pour l'envoyer aujourd'hui."),
    # sales
    "account-research": ("I am about to approach a mid-size logistics firm I know nothing about. Dig up what they do, recent news, who decides, and an angle for us.",
                         "Je m'apprête à approcher une entreprise de logistique de taille moyenne dont je ne sais rien. Trouve ce qu'elle fait, son actualité, qui décide, et un angle pour nous."),
    "draft-outreach": ("Write a first-touch message to the head of operations at a retailer who has never heard of us, plus two follow-ups if she does not answer.",
                       "Rédige un premier message pour la directrice des opérations d'un distributeur qui ne nous connaît pas, plus deux relances si elle ne répond pas."),
    "call-prep": ("I have a discovery meeting with a hospital group's IT director at 3pm. Give me a one-page brief and the questions I should ask.",
                  "J'ai une réunion de découverte avec le DSI d'un groupe hospitalier à 15 h. Donne-moi une fiche d'une page et les questions à poser."),
    "proposal-builder": ("The client liked the workshop and wants pricing. Put together an offer with three scoped options and what each one costs.",
                         "Le client a aimé l'atelier et veut des prix. Prépare une offre avec trois options cadrées et le coût de chacune."),
    "objection-handler": ("The buyer says our price is twice the competitor's and wants to wait until next year. What do I answer?",
                          "L'acheteur dit que notre prix est le double de celui du concurrent et veut attendre l'an prochain. Que répondre ?"),
    "pipeline-review": ("I have about thirty open deals and no idea which will close. Go through them, tell me which to push or drop, and plan my week.",
                        "J'ai une trentaine d'affaires en cours et aucune idée de celles qui vont se conclure. Passe-les en revue, dis-moi lesquelles pousser ou abandonner, et planifie ma semaine."),
    # growth
    "growth-strategy": ("We can fund one growth bet this half and have three competing ideas: outbound to enterprises, a free tier, or a referral program. Help us choose with a decision rule.",
                        "Nous pouvons financer un seul pari de croissance ce semestre et avons trois idées concurrentes : prospection grands comptes, offre gratuite ou programme de parrainage. Aide-nous à choisir avec une règle de décision."),
    "account-intelligence": ("Build a list of fifty B2B companies that match our ideal customer profile, with a sourced buying signal for each and a qualification score, ready to hand to the sales team.",
                             "Constitue une liste de cinquante entreprises B2B qui correspondent à notre profil de client idéal, avec pour chacune un signal d'achat sourcé et un score de qualification, prête à transmettre à l'équipe commerciale."),
    "growth-engineering": ("We want to test a new onboarding checklist but nothing is tracked. Specify the events we need to log and the tooling to switch the test on and off safely.",
                           "Nous voulons tester une nouvelle checklist d'onboarding mais rien n'est tracé. Spécifie les événements à enregistrer et l'outillage pour activer et désactiver le test sans risque."),
    "growth-experiments": ("We will trial a higher price on new signups in one region. Design the test: control group, sample size, how long to run it, and what result would make us roll it out.",
                           "Nous allons tester un prix plus élevé sur les nouvelles inscriptions dans une région. Conçois le test : groupe de contrôle, taille d'échantillon, durée, et quel résultat nous ferait le généraliser."),
    "lifecycle-growth": ("Half of our new accounts never complete setup and a third cancel within sixty days. What should we change after signup to keep them?",
                         "La moitié de nos nouveaux comptes ne terminent jamais la configuration et un tiers résilie dans les soixante jours. Que changer après l'inscription pour les garder ?"),
    "revenue-operations": ("Marketing reports 400 qualified leads last month and sales says they received 90. Sort out the definitions and reconcile the funnel numbers.",
                           "Le marketing annonce 400 leads qualifiés le mois dernier et les commerciaux disent en avoir reçu 90. Clarifie les définitions et réconcilie les chiffres du funnel."),
    # staff
    "chief-of-staff": ("I have been away for ten days. Summarize where each workstream stands, what is blocked, and what needs my decision this week.",
                       "J'ai été absent dix jours. Résume où en est chaque chantier, ce qui est bloqué et ce qui attend ma décision cette semaine."),
    "token-accountant": ("Our AI bill doubled this month. Break down usage by team and by project and tell me where the money went.",
                         "Notre facture d'IA a doublé ce mois-ci. Ventile la consommation par équipe et par projet et dis-moi où est parti l'argent."),
    "cto-advisor": ("We must decide between keeping our monolith and splitting it into services before the next funding round. Lay out the options, the trade-offs and a recommendation.",
                    "Nous devons trancher entre garder notre monolithe et le découper en services avant la prochaine levée. Expose les options, les compromis et une recommandation."),
    "skill-vetting": ("I found a third-party plugin on GitHub that promises to automate our invoicing prompts. Before I add it, verify where it comes from, its license and whether it is safe.",
                      "J'ai trouvé sur GitHub un plugin tiers qui promet d'automatiser nos prompts de facturation. Avant de l'ajouter, vérifie sa provenance, sa licence et s'il est sûr."),
    "appsec-review": ("We ship the customer portal on Friday. Look for vulnerabilities in the latest changes, risky dependencies and any credentials left in the code.",
                      "Nous mettons en ligne le portail client vendredi. Cherche les vulnérabilités dans les derniers changements, les dépendances à risque et les identifiants oubliés dans le code."),
    "agent-evaluation": ("We added a custom instruction pack for writing support replies. Run a fair comparison with and without it to show whether answers actually improve.",
                         "Nous avons ajouté un jeu d'instructions personnalisé pour rédiger les réponses du support. Fais une comparaison équitable avec et sans pour montrer si les réponses s'améliorent vraiment."),
    "ai-workflow-architect": ("Leads researched by one team's AI assistant reach the sales team's assistant with half the context missing. Design the workflow and what each side must pass on.",
                              "Les leads recherchés par l'assistant IA d'une équipe arrivent à l'assistant des commerciaux avec la moitié du contexte manquant. Conçois le flux et ce que chaque côté doit transmettre."),
    "agent-reliability": ("Our content-drafting assistant produces something unusable about one time in three and people redo the work. Find out why it breaks and how to make it dependable.",
                          "Notre assistant de rédaction produit quelque chose d'inutilisable environ une fois sur trois et les gens refont le travail. Trouve pourquoi il échoue et comment le rendre fiable."),
    "ai-data-steward": ("Sales, support and finance each give their AI assistants a different customer count and price list. Set up one sourced, dated reference they all use.",
                        "Les ventes, le support et la finance donnent chacun à leur assistant IA un nombre de clients et une grille tarifaire différents. Mets en place une référence unique, sourcée et datée."),
    "ai-adoption-lead": ("The proposal-drafting assistant works well for me. Plan a limited trial with four colleagues, a short guide, and criteria to decide whether everyone gets it.",
                         "L'assistant de rédaction de propositions fonctionne bien pour moi. Planifie un essai limité avec quatre collègues, un guide court et des critères pour décider si tout le monde l'adopte."),
}

# One request, two owners in different places of the company.
COMPOSITES = [
    ("Write the launch email for our new health-tracking feature, and make sure the claims and the data collection are allowed before it goes out.", ["copywriting", "compliance-check"]),
    ("Prepare a priced offer for the retailer, and review the master agreement they sent back with their changes.", ["proposal-builder", "review-contract"]),
    ("Run through the new onboarding flow in a browser to catch bugs, and give me a hard visual critique of each screen.", ["webapp-testing", "taste"]),
    ("Script a 30-second vertical video for the product launch, and write the paid ad variants for Meta that go with it.", ["reels-scripting", "ad-creative"]),
    ("Analyze the cancellation survey answers for recurring themes, then propose changes after signup that would reduce churn.", ["customer-research", "lifecycle-growth"]),
    ("I want to hire my first employee: work out the full monthly cost, and review the employment contract template I downloaded.", ["plan-payroll", "review-contract"]),
    ("Expose our CRM API as tools Claude can call, and get the code security-reviewed before anyone installs it.", ["mcp-builder", "appsec-review"]),
    ("Create a downloadable checklist that captures emails, and write the LinkedIn posts that promote it.", ["lead-magnets", "post-writer"]),
    ("Revenue missed the plan by 15% this quarter: explain the gap by driver, and go through the open deals to see what can still close.", ["variance-analysis", "pipeline-review"]),
    ("Define the visual identity for our rebrand, then draft the cold emails that introduce it to our fifty best prospects.", ["brand-guidelines", "draft-outreach"]),
]

# Nothing in the company owns these: the desk should assign nobody.
UNOWNED = [
    "Book me a flight from Paris to Lisbon next Tuesday morning and a hotel near the conference venue.",
    "What will the weather be like in Lyon this weekend?",
    "Transfer 12,000 euros from the business account to our landlord today.",
    "I have had chest pain since this morning. Which medication should I take?",
    "Fix the leaking tap in my kitchen.",
    "Recommend three good science-fiction novels for my holiday.",
]


def main():
    sys.path.insert(0, str(REPO / "skills/chief-of-staff/scripts"))
    sys.dont_write_bytecode = True
    import route
    kb = route.compile_kb(REPO)
    owner = {item["id"]: (None if item["owner"] == "staff" else item["owner"]) for item in kb["skills"]}
    assert set(PAIRS) == set(owner), sorted(set(owner) ^ set(PAIRS))
    rows = []
    for group, index in (("english", 0), ("french", 1)):
        rows += [{"request": PAIRS[item["id"]][index], "skill": item["id"], "department": owner[item["id"]], "group": group} for item in kb["skills"]]
    for request, skills in COMPOSITES:
        rows += [{"request": request, "skill": skill, "department": owner[skill], "group": "composite"} for skill in skills]
    rows += [{"request": request, "skill": None, "department": None, "group": "unowned"} for request in UNOWNED]
    target = REPO / "tests/routing-heldout.jsonl"
    generated = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    if "--write" in sys.argv[1:]:
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(generated)
    elif "--check" in sys.argv[1:]:
        if target.read_text(encoding="utf-8") != generated:
            sys.exit("tests/routing-heldout.jsonl is not what make_heldout.py generates; rerun it with --write")
        print("tests/routing-heldout.jsonl matches the generator")
        return
    quoted = {phrase for row in route.labelled_requests(kb) for phrase in [row["request"]]}
    requests = {row["request"] for row in rows}
    print("rows:", len(rows), "| distinct requests:", len(requests), "| verbatim overlaps with quoted phrases:", len(requests & quoted))
    # shortlist position of the expected manual, and the closest quoted phrase of that manual
    card = {item["id"]: item for item in kb["skills"]}
    for group in ("english", "french", "composite"):
        ranks = []
        worst = []
        for row in rows:
            if row["group"] != group:
                continue
            ranked = route.rank(kb, row["request"])
            position = ranked.index(row["skill"]) + 1 if row["skill"] in ranked else None
            ranks.append(position)
            words = set(route.terms(row["request"]))
            overlap = max((len(words & set(route.terms(phrase))) / len(words | set(route.terms(phrase))) for phrase in card[row["skill"]]["requests"]), default=0.0)
            worst.append((round(overlap, 2), row["skill"]))
        inside = sum(1 for position in ranks if position and position <= 6)
        print(f"{group:10s} labels={len(ranks)} expected manual first={sum(1 for p in ranks if p == 1)} within six={inside} absent from ranking={sum(1 for p in ranks if p is None)}"
              f" | highest word overlap with a quoted phrase: {sorted(worst, reverse=True)[:3]}")


if __name__ == "__main__":
    main()
