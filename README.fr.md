# Ti Kloud

[English](README.md) | **Français**

Ti Kloud est un **fournisseur de cloud PaaS managé basé à La Réunion**. Nous
construisons une plateforme cloud qui permet aux développeurs et aux
organisations de déployer, exploiter et gérer leurs applications et leurs
données près de chez eux, avec une expérience bilingue qui privilégie le
français et un accompagnement local.

> **Statut : avant lancement.** Ti Kloud est en cours de conception et de
> développement. La Console, le site vitrine et l'API publique de la plateforme
> ne sont pas encore des produits utilisables. La fondation Rust de clients
> OpenStack est implémentée et publiée : c'est une brique interne de la
> plateforme, pas le produit lui-même.

## Les surfaces du produit

| Surface | Rôle | Adresse | Statut |
|---|---|---|---|
| **Console** | Application web où les clients gèrent leurs organisations, membres, projets et ressources PaaS | <https://console.tikloud.org> (prévu) | Conception |
| **Site vitrine** | Site public de découverte pour les futurs clients | <https://tikloud.org> (prévu) | Conception |
| **Documentation globale** | Produit, plateforme, multi-tenant, sécurité, feuille de route et ingénierie | ce dépôt | Documentation vivante |
| **Fondation plateforme** | Clients Rust OpenStack, socle commun et outillage de génération | `tikloud/openstack-*` | Fondation implémentée |

La langue principale des surfaces clients est le **français**, avec l'**anglais**
disponible. Les surfaces publiques et la documentation produit sont conçues
pour les deux langues.

## Ce que proposera Ti Kloud

L'offre de lancement prévue est une expérience **PaaS managé** : les clients
travaillent avec des applications, des services de données et des projets via
Ti Kloud, sans avoir à exploiter OpenStack ni l'infrastructure cloud brute. Le
catalogue de lancement exact et le conditionnement sont encore en cours de
définition et seront documentés avant toute annonce de disponibilité publique.

La facturation est une **phase ultérieure** de la Console. Les tarifs, offres,
SLA et certifications ne sont pas annoncés.

## Architecture de la plateforme

```text
Client
   │  français / anglais, navigateur
   ▼
console.tikloud.org
   │  compte Ti Kloud + contexte organisation / projet
   ▼
Plan de contrôle / API de plateforme Ti Kloud
   ├── comptes, organisations, appartenances, invitations, rôles
   ├── projets, quotas, consommation
   ├── provisioning PaaS et opérations
   ├── audit et administration de la plateforme
   └── identifiants de service chiffrés
          │
          ▼
Infrastructure OpenStack                 Fondation Rust de clients OpenStack
Keystone · Nova · Neutron · Cinder · …   openstack-core + clients de service
```

- Les clients s'authentifient avec un **compte Ti Kloud**, pas avec des
  identifiants Keystone.
- La Console est l'application web de gestion des organisations et des projets.
  Elle appelle le plan de contrôle Ti Kloud et n'expose pas OpenStack directement
  au navigateur.
- Le plan de contrôle associe organisations et projets à un tenant OpenStack
  isolé et utilise la fondation Rust pour provisionner et exploiter
  l'infrastructure.
- La séparation exacte entre le backend de la Console et le plan de contrôle
  reste une décision d'implémentation. La frontière de service fait partie de
  l'architecture.
- La facturation, le SSO d'organisation et d'autres régions sont des phases
  ultérieures.

Voir [`docs/product.fr.md`](docs/product.fr.md) et
[`docs/architecture.md`](docs/architecture.md).

## Carte des dépôts

| Dépôt | Rôle |
|---|---|
| [`tikloud/tikloud`](https://github.com/tikloud/tikloud) | Documentation globale Ti Kloud (ce dépôt) |
| [`tikloud/console`](https://github.com/tikloud/console) | Documentation de conception de `console.tikloud.org` |
| [`tikloud/landing-page`](https://github.com/tikloud/landing-page) | Documentation de conception du site vitrine Ti Kloud |
| [`tikloud/openstack-rust`](https://github.com/tikloud/openstack-rust) | Socle `openstack-core`, outillage de génération et workflows |
| `tikloud/openstack-*-rs` | Clients Rust des API OpenStack utilisés par la plateforme |

La liste complète des clients, leurs versions et leurs dépendances se trouve
dans [`docs/repositories.md`](docs/repositories.md).

## Documentation

| Document | Contenu |
|---|---|
| [`docs/README.md`](docs/README.md) | Index de la documentation et parcours de lecture |
| [`docs/product.fr.md`](docs/product.fr.md) · [English](docs/product.md) | Vision, clients, PaaS managé et décisions produit ouvertes |
| [`docs/architecture.md`](docs/architecture.md) | Console, plan de contrôle, infrastructure OpenStack et fondation clients |
| [`docs/tenancy.md`](docs/tenancy.md) | Comptes, organisations, rôles, projets, quotas et ressources |
| [`docs/security-compliance.md`](docs/security-compliance.md) | Sécurité, localisation des données, RGPD et statut de conformité |
| [`docs/console.md`](docs/console.md) | Résumé de la Console et lien vers sa documentation canonique |
| [`docs/landing-page.md`](docs/landing-page.md) | Résumé du site vitrine Ti Kloud |
| [`docs/repositories.md`](docs/repositories.md) | Catalogue des dépôts, versions des clients et dépendances |
| [`docs/openstack-support.md`](docs/openstack-support.md) | Couverture de la fondation OpenStack 2026.2 et provenance des spécifications |
| [`docs/versioning.md`](docs/versioning.md) | Versionnage des clients, du socle, de la Console et du site |
| [`docs/development.md`](docs/development.md) | Ingénierie de la fondation clients et des futurs dépôts produit |
| [`docs/automation.md`](docs/automation.md) | CI, bots, releases et protections de la fondation clients |
| [`docs/roadmap.md`](docs/roadmap.md) | État actuel, phases de livraison et limites connues |
| [`docs/decisions/`](docs/decisions/) | Décisions d'architecture et de documentation |
| [`SECURITY.md`](SECURITY.md) | Signalement des vulnérabilités |

## Politique linguistique

- Les **surfaces clients** — site vitrine, interface de la Console,
  onboarding, mentions légales et documentation produit — sont conçues pour le
  **français et l'anglais**, avec le français par défaut pour le public
  réunionnais.
- La **documentation produit globale** est disponible en français et en
  anglais ; la présentation produit est publiée dans les deux langues.
- La **documentation d'ingénierie** de la fondation OpenStack est une
  documentation technique d'abord rédigée en anglais. Les affirmations destinées
  aux clients doivent tout de même être revues dans les deux langues.
- Les traductions sont versionnées avec la source ; une traduction obsolète ne
  doit pas introduire d'affirmation absente de la documentation produit
  actuelle.

## Contribution et sécurité

- Les décisions produit et les affirmations publiques sont consignées dans
  cette documentation avant d'apparaître sur le site vitrine ou dans la
  Console.
- Signalez les vulnérabilités en privé comme décrit dans
  [`SECURITY.md`](SECURITY.md).
- N'inscrivez pas d'identifiants, de données clients ou de détails
  d'infrastructure privée dans la documentation ou les exemples.

## Mentions légales

Ti Kloud est un projet indépendant et n'est pas un projet OpenStack officiel.
OpenStack est une marque déposée de l'OpenInfra Foundation. « La Réunion »
désigne le département et la région ultrapériphérique française de l'océan
Indien où Ti Kloud est basé.

## Licence

Apache-2.0.
