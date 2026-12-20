# Présentation du produit

**Français** | [English](product.md)

## Mission

**Ti Kloud est un fournisseur de cloud PaaS managé basé à La Réunion.**
L'objectif est de permettre aux organisations et aux développeurs de La Réunion
et de l'océan Indien de déployer, d'exploiter et de faire évoluer leurs
applications et leurs services de données sur une plateforme cloud proche d'eux,
compréhensible et disponible dans leur langue.

Ti Kloud n'a pas vocation à être un simple revendeur de machines virtuelles
brutes déguisé en PaaS, ni une console obligeant les clients à comprendre
OpenStack. Le produit est la plateforme managée : les clients gèrent leurs
organisations, leurs projets et leurs ressources PaaS ; Ti Kloud exploite
l'infrastructure sous-jacente.

## Statut (20 décembre 2026)

- **Étape produit :** avant lancement ; définition et conception du produit.
- **Implémenté :** la fondation Rust de clients OpenStack et l'outillage de
  génération utilisés pour construire la plateforme.
- **Conception seulement :** la Console (`console.tikloud.org`), le site vitrine
  (`tikloud.org`), l'architecture du plan de contrôle et le modèle de tenancy
  client.
- **Non annoncé :** date de lancement, tarifs, offres, SLA, certifications,
  zones de disponibilité ou catalogue exact de lancement.

Les surfaces publiques doivent refléter fidèlement ce statut tant qu'il n'évolue
pas.

## Clients cibles

| Client | Besoin |
|---|---|
| **Entreprises et acteurs d'intérêt général locaux** | Héberger applications et données dans un cloud régional de confiance, avec un accompagnement en français et une information claire sur la localisation des données |
| **Équipes de développement et agences à La Réunion / océan Indien** | Un environnement managé pour déployer applications, bases de données et services associés sans exploiter eux-mêmes Kubernetes ou OpenStack |
| **Équipes attentives à la localisation et à la latence** | Une plateforme pensée autour d'une présence à La Réunion, avec une histoire explicite sur les données en Europe/à La Réunion plutôt qu'un hébergement par défaut à l'autre bout du monde |
| **Développeurs attachés à un outillage ouvert et typé** | Une plateforme avec une API documentée et une fondation interne en Rust, sans obliger les clients à utiliser Rust |

Ces segments seront validés avant le lancement. Le site vitrine ne doit pas
laisser croire que Ti Kloud sert déjà une clientèle nommée.

## Offre de lancement prévue : PaaS managé

L'expérience cible est un PaaS managé. Les clients doivent pouvoir :

1. créer un compte Ti Kloud ;
2. créer ou rejoindre une **organisation** ;
3. créer des **projets** dans l'organisation ;
4. déployer et gérer des applications/conteneurs et des services de données via
   la Console ;
5. consulter la consommation, les quotas et l'état des opérations ;
6. gérer les membres, les rôles et l'accès aux projets.

Capacités indicatives à l'étude :

- hébergement managé d'applications/conteneurs ;
- bases de données managées ;
- isolation et quotas par projet ;
- gestion des équipes et organisations ;
- historique d'audit et des opérations.

Ce sont des **capacités candidates**, pas un catalogue engagé. Avant le
lancement public, les responsables produit doivent documenter pour chaque
service :

- nom et description visibles par le client ;
- ce qui est géré par Ti Kloud par rapport à ce que le client configure ;
- langages/runtimes/versions et moteurs de données pris en charge ;
- limites, quotas, régions et comportement de sauvegarde/restauration ;
- tarif/offre ou mention « tarification non annoncée » ;
- statut (prévu, bêta, disponible, retiré).

Les types de ressources OpenStack sous-jacents (flavors, images, réseaux,
volumes, load balancers, key pairs) sont des détails d'implémentation sauf si un
produit les expose explicitement.

## Proposition de valeur

- **Pensé pour La Réunion.** Présence locale et équipe qui comprend le contexte
  régional, le fuseau horaire et la langue.
- **Managé par défaut.** Les clients se concentrent sur leur application et
  leurs données ; Ti Kloud exploite les couches de plateforme en dessous.
- **Français d'abord, bilingue par conception.** La Console, le site vitrine et
  la documentation produit sont conçus en français et en anglais, et non
  traduits après coup.
- **Exploitation transparente.** Chaque action de provisioning doit produire une
  opération suivable et une erreur claire avec identifiant de requête ; la
  consommation et les quotas sont visibles dans la Console.
- **Fondation d'ingénierie ouverte.** La couche de clients OpenStack de la
  plateforme est du code Rust public, versionné et testé, même si le service
  managé est commercial.

Les affirmations sur la latence, la disponibilité, la souveraineté, les
certifications ou les économies doivent être mesurées ou validées
juridiquement avant d'apparaître sur le site.

## Localisation des données et confiance

Ti Kloud est basé à La Réunion, région ultrapériphérique de l'Union européenne.
L'histoire produit prévue inclut une information claire sur le lieu de stockage
et de traitement des données et des sauvegardes. Avant le lancement, il faudra
documenter avec revue juridique et technique :

- les sites d'hébergement et chemins réseau ;
- la résidence des données et des sauvegardes ;
- les sous-traitants et les accès du support ;
- les rôles RGPD (responsable/sous-traitant), les registres et la procédure de
  demande des personnes concernées ;
- la conservation et la suppression ;
- la réponse à incident et la notification des violations ;
- les certifications/audits de sécurité, ou une mention explicite de leur
  absence.

L'objectif d'hébergement régional n'est pas une affirmation de certification.
Voir [`security-compliance.md`](security-compliance.md).

## Facturation

La facturation est une phase ultérieure de la Console. Le produit pourra d'abord
être proposé avec un onboarding et des souscriptions gérés manuellement ; la
documentation publique et le site ne doivent pas présenter le paiement
self-service, les factures ou la tarification à l'usage comme disponibles avant
leur implémentation. Le modèle de données doit réserver la place aux relevés de
consommation, offres et factures sans les implémenter prématurément.

## Principes produit

1. **Le langage du client, pas celui de l'infrastructure.** La Console parle
   d'organisations, de projets, d'applications, de bases de données, de
   consommation et d'opérations ; pas par défaut de tenants Keystone, de flavors
   Nova ou de volumes Cinder.
2. **Cacher OpenStack, sans le combattre.** Ti Kloud utilise OpenStack en
   dessous et associe l'isolation des clients à ses projets, mais les clients ne
   gèrent pas OpenStack directement.
3. **Une frontière organisation/projet.** Chaque ressource appartient à un seul
   projet et n'est accessible qu'avec une appartenance d'organisation adaptée à
   l'action.
4. **Asynchrone en toute honnêteté.** Le provisioning est présenté comme une
   opération avec état et chronologie, pas comme un faux succès instantané.
5. **Pas de facture ni de quota surprises.** Afficher clairement quotas et
   consommation ; la facturation ultérieure ne doit pas laisser croire à la
   gratuité définitive.
6. **Bilingue dès le départ.** Contenus, chaînes d'interface et e-mails en
   français et en anglais font partie de la définition de « terminé » pour les
   fonctionnalités client.
7. **Local, durable, mesurable.** Préférer l'hébergement régional, les
   sauvegardes et l'observabilité aux slogans flous de « cloud souverain ».
8. **Concevoir avant d'affirmer.** Les textes du site et de la Console doivent
   être adossés à un comportement implémenté ou explicitement marqués prévus.

## Hors périmètre

- Être une distribution OpenStack, un installateur ou un plan de contrôle cloud
  public pour exploitants d'infrastructure.
- Exposer comme expérience principale des tableaux de bord ou des identifiants
  OpenStack bruts.
- Devenir un fournisseur IaaS généraliste au lancement ; l'accès à
  l'infrastructure n'est pas le produit initial.
- Fournir une suite complète de facturation/finance dans la première version de
  la Console.
- Ouvrir plusieurs régions avant que la fondation La Réunion soit solide.
- Revendiquer une affiliation officielle OpenStack ou des certifications non
  obtenues.

## Signaux de succès du premier jalon public

- Un visiteur comprend dès le premier écran que Ti Kloud est un PaaS managé basé
  à La Réunion, en français ou en anglais.
- Un prospect peut contacter Ti Kloud / rejoindre la liste de lancement via une
  destination réelle et fonctionnelle.
- Un client inscrit peut créer une organisation, un projet et voir la vue
  d'ensemble du projet dans la Console, avec bascule français/anglais.
- L'équipe plateforme peut inviter des membres, attribuer des rôles et consulter
  une piste d'audit.
- Les erreurs et états de provisioning en arrière-plan sont compréhensibles et
  rattachés à une opération/un identifiant de requête.
- Les textes publics ne contiennent aucune affirmation non vérifiée de
  disponibilité, de tarif, de SLA ou de conformité.

## Décisions produit ouvertes

- Catalogue exact de lancement et nommage des services PaaS.
- Mode de déploiement des applications : conteneurs, buildpacks, build depuis
  les sources ou autre abstraction.
- Moteurs de bases de données et modules managés pris en charge.
- Offre gratuite/essai, modèle tarifaire et calendrier de facturation.
- Noms de domaine : confirmer `tikloud.org` et `console.tikloud.org`.
- Structure d'URL française par défaut et emplacement de l'anglais (`/en`).
- Canaux de support, horaires et engagements linguistiques.
- Partenaires datacenter/hébergeurs à La Réunion et géographie des sauvegardes.
- Entité juridique, conditions d'utilisation, politique de confidentialité et
  DPA.
