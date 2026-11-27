# BagShop (Cozy & Co) : boutique en ligne de sacs

Site e-commerce développé avec **Django** : catalogue de sacs avec galerie photo, panier, passage de commande avec gestion du stock, inscription à une newsletter et statistiques de ventes réservées à l'administration.

## Fonctionnalités

- Catalogue : page d'accueil, page produit avec 4 images, chargement des produits suivants en AJAX
- Panier en session : ajout (quantité contrôlée par rapport au stock, y compris ce qui est déjà dans le panier), suppression
- Commande **atomique** : si un produit n'a plus assez de stock, rien n'est enregistré ; sinon le stock est décrémenté et la commande est créée
- Newsletter : e-mail de confirmation (affiché dans la console tant qu'aucun serveur SMTP n'est configuré)
- Administration Django : produits, commandes et lignes de commande
- Statistiques de ventes (produits les plus vendus), accessibles aux membres du staff uniquement

## Installation

```bash
python -m venv venv
source venv/bin/activate          # Windows : venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # puis adaptez les valeurs
python manage.py migrate
python manage.py createsuperuser  # pour /admin et les statistiques
python manage.py runserver
```

Ouvrez http://127.0.0.1:8000, ajoutez des produits dans http://127.0.0.1:8000/admin/. Tests : `python manage.py test`.

## Configuration

Les variables d'environnement (voir `.env.example`) remplacent les valeurs sensibles : clé secrète Django, mode debug, hôtes autorisés et identifiants e-mail. Rien de sensible n'est écrit dans le code.

## Structure

```
bagshop/        configuration Django
store/
├── models.py   Bag, Order, OrderItem
├── views.py    catalogue, panier, commande, newsletter, statistiques
├── templates/  pages HTML (Bootstrap)
└── tests.py    tests du panier et des commandes
```

## Limites et pistes d'amélioration

- Pas de paiement en ligne : la commande est enregistrée sans règlement, et il n'y a pas de comptes clients.
- Le panier est stocké en session (il disparaît à l'expiration de la session).
- Pistes : paiement (Stripe ou CMI), comptes clients et historique de commandes, base PostgreSQL, déploiement avec Docker.
