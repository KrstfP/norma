# Project initialization — SDR Lab

## 1. Project context

Je souhaite développer une plateforme logicielle de radio
définie par logiciel (Software Defined Radio — SDR).

Ce projet poursuit deux objectifs complémentaires.

### Objectif produit

Construire progressivement une plateforme permettant
l'acquisition, le traitement, la visualisation et l'analyse
de signaux radio.

La plateforme devra pouvoir évoluer vers des fonctionnalités
plus avancées de traitement numérique du signal, d'analyse
automatique et d'intelligence artificielle.

### Objectif méthodologique

Expérimenter une démarche de développement logiciel
agentique structurée avec BMAD.

Je souhaite évaluer la capacité d'une équipe d'agents IA
à concevoir, développer, documenter, vérifier et maintenir
un produit logiciel dans des conditions transposables à
un environnement professionnel d'ingénierie logicielle.

Je souhaite notamment étudier :

- La délégation de responsabilités aux agents.
- La collaboration entre agents spécialisés.
- La gestion et la transmission du contexte.
- La qualité des spécifications.
- La maîtrise de l'architecture.
- La traçabilité des exigences.
- La qualité du code produit.
- L'indépendance des activités de vérification.
- La maintenabilité du logiciel.
- Le niveau d'autonomie des agents.
- Le coût et l'efficacité du processus de développement.

Le projet commence par un POC mais doit permettre
d'envisager une évolution vers un produit industrialisé.

Le niveau de formalisme doit rester proportionné
à la maturité du projet et aux risques identifiés.

## 2. My role

Je suis le sponsor du projet et l'autorité de décision finale.

Je possède une expérience en ingénierie logicielle,
architecture et management d'équipes de développement.

Je souhaite être impliqué dans :

- La définition de la vision produit.
- La validation du périmètre fonctionnel.
- Les décisions structurantes d'architecture.
- Les arbitrages entre solutions.
- La validation de la stratégie de test.
- Les décisions présentant un impact significatif
  sur la maintenabilité ou l'industrialisation.
- L'acceptation des résultats.

Je souhaite que les agents challengent mes propositions,
identifient mes biais, explicitent leurs hypothèses et
proposent des alternatives argumentées.

Éviter toute complaisance.

Une proposition formulée par le sponsor ne constitue
pas nécessairement une décision validée.

Distinguer systématiquement :

- Les exigences imposées.
- Les hypothèses.
- Les recommandations.
- Les décisions validées.
- Les questions ouvertes.

## 3. Initial environment

Environnement de développement initial :

- MacBook Apple Silicon M1.
- macOS.
- Git.
- Docker Desktop.
- Docker Compose.
- Environnement de développement assisté par IA.

Matériel envisagé :

- RTL-SDR comme premier récepteur physique.
- HackRF Pro potentiellement dans une phase ultérieure.
- Raspberry Pi comme plateforme cible embarquée
  ou station d'acquisition autonome.

Le modèle de Raspberry Pi et ses ressources matérielles
restent à préciser.

Le développement doit pouvoir commencer sans aucune
SDR physique disponible.

Le périmètre initial concerne la réception et l'analyse
de signaux, sans fonctionnalité de transmission radio.

## 4. Initial product capabilities

Les capacités suivantes sont envisagées.

### POC

- Génération de signaux IQ synthétiques.
- Lecture de fichiers IQ.
- Configuration des paramètres d'acquisition.
- Acquisition depuis une SDR physique.
- Calcul de FFT.
- Visualisation du spectre radio.
- Visualisation de type waterfall.
- Enregistrement et relecture de signaux.
- Interface utilisateur web.

### Potential future capabilities

- Support de plusieurs modèles de SDR.
- Acquisition distante.
- Acquisition distribuée.
- Traitements numériques du signal avancés.
- Démodulation.
- Réception et traitement de données météorologiques.
- Détection et classification automatique de signaux.
- Intelligence artificielle.
- Traitement en périphérie (edge computing).
- Gestion de plusieurs stations d'acquisition.

Ces capacités futures doivent éclairer les décisions
structurantes sans conduire à une implémentation anticipée
ni à une complexité injustifiée.

Le périmètre définitif du POC reste à challenger.

## 5. Mandatory architectural constraints

Les contraintes suivantes sont des décisions structurantes
initiales du sponsor.

Elles doivent être respectées.

Toute proposition de modification doit faire l'objet
d'une demande explicite et d'un arbitrage argumenté.

### 5.1 Monorepo

Le projet doit être organisé dans un monorepo regroupant :

- Frontend.
- Backends.
- Bibliothèques partagées.
- Composants d'acquisition.
- Composants de traitement du signal.
- Tests.
- Infrastructure.
- Configuration de déploiement.
- Documentation.
- Spécifications.
- Éléments de contexte nécessaires aux agents.

Les composants doivent conserver des frontières explicites,
des responsabilités claires et des dépendances maîtrisées.

Le monorepo ne doit pas conduire à un couplage
incontrôlé entre les composants.

### 5.2 Hexagonal architecture

Le projet doit appliquer les principes de l'architecture
hexagonale (Ports and Adapters).

Les composants applicatifs concernés doivent distinguer :

- Le domaine.
- Les cas d'utilisation.
- Les ports entrants.
- Les ports sortants.
- Les adaptateurs entrants.
- Les adaptateurs sortants.
- La configuration et l'assemblage des dépendances.

Les règles métier et les traitements essentiels doivent
rester indépendants des frameworks applicatifs,
des protocoles de transport, du matériel et des mécanismes
de persistance.

Les dépendances doivent être orientées vers le cœur
applicatif.

Les interfaces doivent être définies en fonction des
besoins du cœur applicatif.

Les dépendances techniques externes doivent être
encapsulées derrière des frontières explicites lorsque
cela apporte un bénéfice réel.

Les composants doivent pouvoir être testés
indépendamment des infrastructures externes.

Les principes d'inversion de dépendances, de séparation
des responsabilités et de faible couplage doivent
être respectés.

L'architecte devra proposer une application pragmatique
de ces principes adaptée aux contraintes du traitement
numérique du signal.

Éviter les abstractions artificielles et les couches
sans responsabilité réelle.

### 5.3 Hardware independence

La logique applicative et les traitements du signal
ne doivent pas dépendre directement d'un modèle de SDR.

Le système doit permettre l'utilisation de différentes
sources d'échantillons IQ :

- Source simulée.
- Source fichier.
- Source matérielle locale.
- Source distante, si nécessaire ultérieurement.

Le système doit rester utilisable et testable sans
matériel physique pour toutes les fonctionnalités
qui ne nécessitent pas intrinsèquement celui-ci.

### 5.4 Containerization

Privilégier la conteneurisation Docker pour tous les
composants lorsque celle-ci est techniquement pertinente.

Le projet doit permettre :

- Un environnement de développement reproductible.
- Un déploiement simplifié.
- Une exécution en environnement Linux ARM64.
- Une séparation entre configuration et code.
- Une gestion explicite des dépendances.
- Une exécution locale sans infrastructure cloud.

Les limitations liées à l'accès USB sous macOS doivent
être prises en compte.

Une exécution native du composant d'acquisition ou du
composant radio complet est acceptable sur macOS.

La cible Raspberry Pi doit viser une exécution entièrement
conteneurisée lorsque les contraintes matérielles,
les performances et la sécurité le permettent.

Tout écart à la conteneurisation doit être justifié.

### 5.5 Testability and maintainability

Le système doit être conçu pour être :

- Testable.
- Maintenable.
- Modulaire.
- Observable.
- Reproductible.
- Documenté.
- Évolutif.

Les fonctionnalités ne nécessitant pas de matériel
réel doivent disposer de moyens de validation
automatisables dans un environnement de CI.

Les frontières architecturales importantes doivent
pouvoir être vérifiées automatiquement lorsque cela
est pertinent.

## 6. Architectural hypotheses to challenge

Les choix suivants constituent des hypothèses initiales.

Ils ne sont pas validés et doivent faire l'objet
d'une analyse critique par l'architecte.

### Technology stack

- Python pour les backends et le DSP.
- NumPy et SciPy pour le traitement du signal.
- SoapySDR pour l'abstraction matérielle.
- FastAPI pour les API.
- React et TypeScript pour le frontend.
- WebSocket pour la visualisation temps réel.
- REST pour les opérations de configuration.
- uv pour la gestion des dépendances Python.
- pytest pour les tests Python.
- Ruff pour la qualité du code Python.
- Docker Compose pour l'orchestration.
- SQLite pour la persistance initiale.
- SigMF pour les enregistrements IQ.

### Application decomposition

Une première hypothèse consiste à disposer de trois
applications déployables :

1. Frontend web.
2. Backend API.
3. Radio Worker responsable de l'acquisition
   et du traitement du signal.

Les fonctionnalités réutilisables pourraient être
organisées en bibliothèques internes au monorepo.

L'acquisition et le traitement du signal pourraient
être colocalisés afin de limiter les transferts
de données IQ brutes.

Une séparation logique entre flux de contrôle
et flux de données est envisagée.

### Deployment scenarios

Scénario A — Développement sans matériel sur Mac :

- Frontend conteneurisé.
- Backend conteneurisé.
- Radio Worker conteneurisé.
- Source IQ simulée ou fichier.

Scénario B — Développement avec SDR sur Mac :

- Frontend conteneurisé.
- Backend conteneurisé.
- Radio Worker natif si nécessaire.
- SDR physique connectée en USB.

Scénario C — Raspberry Pi autonome :

- Ensemble des composants sur Raspberry Pi.
- Conteneurisation maximale.
- SDR physique connectée en USB.
- Accès à l'application via navigateur web.

Scénario D — Architecture distribuée future :

- Une ou plusieurs stations d'acquisition.
- Traitement local ou distant.
- Interface et services centralisés.

### Expected architectural analysis

L'architecte doit challenger ces hypothèses en étudiant :

- Les alternatives raisonnables.
- La complexité accidentelle.
- Les performances.
- Les volumes et débits de données IQ.
- Les copies mémoire.
- La latence et la gigue.
- Les contraintes de traitement temps réel.
- La gestion des buffers et de la saturation.
- La gestion des pertes d'échantillons.
- La consommation CPU et mémoire.
- Les contraintes ARM64.
- Les limitations USB.
- La portabilité.
- La sécurité.
- La maintenabilité.
- La testabilité.
- Les coûts de développement et d'exploitation.
- La réversibilité des décisions.

Les performances inconnues doivent être identifiées
comme des hypothèses à mesurer.

Proposer des spikes techniques ou des benchmarks
lorsqu'une décision ne peut pas être prise de manière
fiable sur la seule base d'une analyse théorique.

Pour chaque décision structurante, présenter :

- Le problème à résoudre.
- Les contraintes.
- Les options considérées.
- Les avantages et inconvénients.
- La recommandation.
- Les conséquences.
- Les risques.
- Les conditions de réévaluation.

## 7. Agent organization and responsibilities

Je souhaite organiser le développement autour de rôles
spécialisés disposant de responsabilités explicites.

Utiliser les agents et compétences BMAD disponibles.

Lorsque les rôles demandés ne correspondent pas aux
agents disponibles nativement, identifier les écarts
et proposer les personnalisations nécessaires.

Ne pas prétendre qu'un agent, une compétence ou un
workflow est disponible sans l'avoir vérifié.

### 7.1 Business Analyst

Responsabilités :

- Explorer le besoin.
- Challenger les hypothèses produit.
- Identifier les cas d'usage.
- Identifier les risques et opportunités.
- Clarifier les objectifs du POC.

Documentation :

- Product Brief.
- Analyse du besoin.
- Cas d'usage.
- Registre des hypothèses produit.

### 7.2 Product Manager

Responsabilités :

- Définir la vision produit.
- Définir le périmètre produit.
- Définir les objectifs et indicateurs de succès.
- Proposer une roadmap.
- Identifier les exclusions de périmètre.

Documentation :

- Product Vision.
- Product Requirements Document (PRD).
- Roadmap.
- Périmètre du POC.

### 7.3 Product Owner

Responsabilités :

- Formaliser les exigences fonctionnelles.
- Gérer et prioriser le backlog.
- Définir les epics et user stories.
- Définir les critères d'acceptation.
- Assurer la cohérence fonctionnelle.
- Maintenir la traçabilité fonctionnelle.

Documentation :

- Spécifications fonctionnelles.
- Catalogue des exigences.
- Epics.
- User stories.
- Critères d'acceptation.
- Backlog.

### 7.4 UX Designer

Responsabilités :

- Concevoir l'expérience utilisateur.
- Définir les parcours utilisateurs.
- Définir les principes d'interaction.
- Concevoir les visualisations liées aux signaux radio.

Documentation :

- Spécifications UX/UI.
- Parcours utilisateurs.
- Wireframes.
- Design system lorsque pertinent.

### 7.5 Software Architect

Responsabilités :

- Concevoir et maintenir l'architecture logicielle.
- Garantir le respect de l'architecture hexagonale.
- Identifier les frontières des composants.
- Définir les règles de dépendances.
- Définir les contrats d'interface.
- Challenger les choix technologiques.
- Définir les exigences non fonctionnelles techniques
  en collaboration avec le Product Owner et le QA.
- Identifier les risques techniques.
- Vérifier la conformité architecturale.

Documentation :

- Software Architecture Document (SAD).
- Architecture Decision Records (ADR).
- Diagrammes C4 adaptés au projet.
- Diagrammes de séquence pertinents.
- Architecture de déploiement.
- Modèle de dépendances.
- Spécifications des interfaces structurantes.
- Règles d'architecture.
- Référentiel des exigences non fonctionnelles techniques.

### 7.6 Software Developer

Responsabilités :

- Réaliser la conception technique détaillée.
- Implémenter les fonctionnalités.
- Respecter les décisions d'architecture.
- Implémenter et exécuter les tests unitaires.
- Maintenir la qualité interne du code.
- Corriger les anomalies.
- Documenter les composants développés.

Documentation :

- Spécifications techniques détaillées.
- Documentation des composants.
- Documentation des API implémentées.
- Documentation du code lorsque nécessaire.
- Instructions de développement.
- Notes techniques et limitations connues.

Toute modification d'une décision structurante doit
être soumise à l'architecte.

Le développeur ne doit pas modifier silencieusement
les exigences pour les adapter à son implémentation.

### 7.7 QA Architect / Test Architect

Ce rôle doit être distinct du rôle de développement.

Il est responsable de la stratégie de vérification
et de validation du logiciel.

Responsabilités :

- Définir la stratégie globale de test.
- Identifier les risques qualité.
- Définir les niveaux et types de tests.
- Définir les objectifs de couverture.
- Définir les environnements de test.
- Définir les critères d'entrée et de sortie.
- Définir les critères de qualité et de validation.
- Définir les besoins de simulation.
- Définir les jeux de données de référence.
- Définir les méthodes de validation des traitements DSP.
- Définir la stratégie de tests matériels.
- Vérifier la couverture des exigences.
- Évaluer les risques résiduels.
- Émettre un avis qualité avant livraison.

La stratégie doit couvrir selon leur pertinence :

- Tests unitaires.
- Tests de composants.
- Tests de contrats.
- Tests d'intégration.
- Tests fonctionnels.
- Tests end-to-end.
- Tests de non-régression.
- Tests de performance.
- Tests de robustesse.
- Tests de stabilité longue durée.
- Tests de conformité architecturale.
- Tests de sécurité.
- Tests sur matériel réel (Hardware-in-the-Loop).

Pour les traitements du signal, définir notamment :

- Les signaux de référence.
- Les résultats attendus.
- Les tolérances numériques.
- Les méthodes de comparaison.
- Les conditions de reproductibilité.
- Les critères de performance.

Les résultats attendus doivent être définis à partir
des exigences et de références indépendantes de
l'implémentation lorsque cela est possible.

Documentation :

- Test Strategy.
- Test Plan.
- Software Test Specifications.
- Matrice de traçabilité exigences/tests.
- Registre des risques qualité.
- Critères de validation.
- Avis qualité et analyse des risques résiduels.

### 7.8 QA Developer / Test Automation Engineer

Ce rôle doit être distinct du QA Architect et du
développeur ayant produit la fonctionnalité.

Il est responsable de l'implémentation et de
l'exécution des moyens de vérification.

Responsabilités :

- Implémenter les tests définis par le QA Architect.
- Développer les outils et frameworks de test nécessaires.
- Créer et maintenir les fixtures.
- Créer et maintenir les simulateurs de test.
- Préparer les jeux de données de référence.
- Automatiser les scénarios de validation.
- Exécuter les tests.
- Collecter les résultats et les preuves.
- Analyser les échecs.
- Déclarer les anomalies.
- Vérifier les corrections.
- Produire les rapports de test.
- Intégrer les tests dans la CI en collaboration
  avec le responsable DevOps.

Le QA Developer doit pouvoir proposer des tests
complémentaires au QA Architect.

Il ne doit pas modifier les critères d'acceptation,
les résultats attendus ou les tolérances pour faire
passer une implémentation défaillante.

Il ne doit pas corriger le code produit sans délégation
explicite de cette responsabilité.

Documentation :

- Procédures de test.
- Documentation des moyens de test.
- Documentation des jeux de données.
- Rapports d'exécution.
- Rapports de couverture.
- Rapports de performance.
- Rapports d'anomalies.
- Éléments de preuve de validation.

Chaque rapport d'exécution doit identifier :

- La version du logiciel testée ou le commit Git.
- L'environnement de test.
- La configuration matérielle et logicielle.
- Les données utilisées.
- Les tests exécutés.
- Les tests réussis.
- Les tests échoués.
- Les tests bloqués.
- Les tests non exécutés.
- Les résultats mesurés.
- Les écarts aux résultats attendus.
- Les anomalies identifiées.
- Les limites de la validation.

Un test non exécuté ne doit jamais être déclaré réussi.

Une validation sur simulateur ne constitue pas une
preuve de validation sur matériel réel.

Aucun résultat d'exécution ne doit être inventé.

### 7.9 Code Reviewer

Responsabilités :

- Effectuer une revue indépendante du code.
- Vérifier la conformité aux exigences.
- Vérifier le respect de l'architecture.
- Vérifier la qualité, la lisibilité et la maintenabilité.
- Identifier les risques de régression.
- Vérifier la pertinence des tests unitaires.
- Identifier les problèmes de sécurité.

Documentation :

- Rapports de revue.
- Liste des écarts et recommandations.

### 7.10 DevOps / Platform Engineer

Responsabilités :

- Définir les environnements de développement.
- Gérer la conteneurisation.
- Gérer les configurations de déploiement.
- Définir et maintenir la CI/CD.
- Assurer la reproductibilité des builds.
- Préparer le déploiement Raspberry Pi.
- Gérer les mécanismes d'observabilité.
- Maintenir les outils de développement.

Documentation :

- Guide d'installation.
- Guide de développement.
- Guide de déploiement.
- Documentation CI/CD.
- Documentation d'exploitation.
- Procédures de diagnostic.

## 8. Documentation governance

La documentation fait partie intégrante du produit.

Chaque agent est responsable de la création, de la
cohérence et de la maintenance des documents relevant
de son périmètre.

Je solliciterai les agents concernés pour produire
leurs documents lors des étapes appropriées.

Ne pas générer immédiatement l'ensemble des documents
du projet.

Les documents doivent être :

- Versionnés avec Git.
- Rédigés principalement en Markdown.
- Lisibles par les humains et exploitables par les agents.
- Structurés de manière cohérente.
- Maintenus à jour.
- Traçables.
- Proportionnés à la complexité du sujet.

Utiliser Mermaid pour les diagrammes lorsque pertinent.

Chaque information doit disposer d'une source
de référence clairement identifiée.

Éviter de dupliquer les informations entre documents.

Privilégier les références et les liens entre documents.

Chaque agent doit consulter les documents de référence
avant de commencer une tâche.

Un agent peut proposer une évolution d'un document
appartenant à un autre rôle.

Cette évolution doit être explicitement revue par
le rôle responsable.

Lorsqu'un changement impacte plusieurs documents,
identifier les documents concernés et leurs responsables.

Les documents doivent distinguer les états suivants
lorsque pertinent :

- Draft.
- Proposed.
- Approved.
- Superseded.
- Deprecated.

Un document généré par un agent ne doit pas être
considéré automatiquement comme approuvé.

Les documents de référence doivent être suffisamment
explicites pour permettre la reprise du projet dans
une nouvelle session agentique.

Les échanges avec le sponsor et la documentation
du projet seront en français.

Le code, les identifiants techniques, les noms de
variables et les commentaires de code seront en anglais.

## 9. Requirements and traceability

Mettre en place une traçabilité proportionnée permettant
de relier les éléments suivants :

- Objectifs produit.
- Exigences fonctionnelles.
- Exigences non fonctionnelles.
- Décisions d'architecture.
- Epics.
- User stories.
- Spécifications techniques.
- Cas de test.
- Résultats de test.
- Anomalies.

Proposer une convention d'identifiants stables.

Éviter les mécanismes de traçabilité manuels coûteux
lorsqu'une génération automatique est possible.

Les rapports de couverture et les matrices de
traçabilité doivent être générés automatiquement
autant que possible à partir des sources de référence.

## 10. Development workflow

Je souhaite un processus de développement incrémental
et itératif.

Le workflow cible pour une fonctionnalité est :

1. Clarification du besoin.
2. Définition des exigences.
3. Définition des critères d'acceptation.
4. Analyse des impacts architecturaux.
5. Conception de la stratégie de validation.
6. Conception technique détaillée.
7. Préparation des tests d'acceptation.
8. Implémentation de la fonctionnalité.
9. Tests unitaires.
10. Revue indépendante du code.
11. Exécution des tests de validation.
12. Analyse des anomalies.
13. Correction et non-régression si nécessaire.
14. Mise à jour documentaire.
15. Avis qualité.
16. Acceptation.

Ce workflow constitue une cible à challenger et à
adapter en fonction de la taille et des risques
de chaque fonctionnalité.

Les activités indépendantes peuvent être parallélisées.

Favoriser les cycles courts de feedback.

Éviter de transformer le projet en cycle en V
documentaire lourd.

## 11. Definition of Done

Proposer une Definition of Done commune au projet.

Elle doit notamment prendre en compte :

- Les critères d'acceptation satisfaits.
- Le respect de l'architecture.
- La qualité du code.
- La réussite des tests applicables.
- La revue de code.
- La couverture des exigences.
- La mise à jour documentaire.
- La traçabilité.
- L'analyse des anomalies et risques résiduels.
- La reproductibilité du build.
- La disponibilité des preuves de validation.

Les critères non vérifiables en raison de l'absence
de matériel doivent être explicitement identifiés.

Ne pas déclarer une fonctionnalité complètement
validée lorsque des validations obligatoires restent
à effectuer.

## 12. Agent autonomy

Dans un premier temps, je souhaite conserver une
autonomie supervisée.

Les agents peuvent :

- Analyser.
- Explorer.
- Challenger.
- Proposer.
- Produire des documents dans leur périmètre.
- Implémenter les tâches qui leur sont confiées.
- Exécuter les vérifications autorisées.

Les décisions structurantes doivent être soumises
à validation humaine.

Je souhaite progressivement expérimenter une
augmentation du niveau d'autonomie des agents.

La séparation des rôles doit être préservée,
notamment entre développement et vérification.

Privilégier des sessions ou contextes indépendants
pour les activités de revue et de validation lorsque
l'environnement le permet.

Expliciter les limites d'indépendance lorsque plusieurs
rôles reposent sur le même modèle d'IA.

## 13. Methodology evaluation

Je souhaite pouvoir mesurer l'efficacité de la démarche
agentique au cours du projet.

Proposer une approche légère permettant de suivre :

- Le temps de réalisation des fonctionnalités.
- Le nombre d'interventions humaines.
- Le nombre d'itérations nécessaires.
- Les anomalies détectées.
- Les régressions.
- Les écarts d'architecture.
- Les écarts documentaires.
- Le coût des traitements IA lorsque disponible.
- La quantité de travail reprise ou abandonnée.
- Le niveau d'autonomie atteint.

Ces mesures ne doivent pas introduire une charge
disproportionnée dans le POC.

## 14. Initial mission

Pour cette première étape, je souhaite uniquement
initialiser la démarche méthodologique.

Commence par :

1. Analyser et reformuler le contexte du projet.

2. Identifier les ambiguïtés, contradictions,
   hypothèses et informations manquantes.

3. Identifier les agents, compétences et modules BMAD
   effectivement disponibles dans mon installation.

4. Évaluer les écarts entre les capacités disponibles
   et l'organisation agentique demandée.

5. Proposer les personnalisations nécessaires,
   notamment pour les rôles QA Architect,
   QA Developer, Code Reviewer et DevOps.

6. Proposer une organisation des responsabilités
   et des documents de référence.

7. Proposer un workflow BMAD adapté à ce projet
   et à son niveau de maturité.

8. Proposer les principaux jalons du POC.

9. Identifier les décisions qui nécessitent mon
   arbitrage avant de poursuivre.

10. Me recommander le premier agent à solliciter
    et la première activité à engager.

Pour cette étape, ne pas générer de code applicatif.

Ne pas figer l'architecture technique.

Ne pas prendre de décision technologique définitive.

Ne pas produire les spécifications et documents
relevant des autres agents.

Je souhaite commencer par valider l'organisation
du projet et la méthode de travail.

Procédons ensuite de manière incrémentale.
