import smtplib

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import NewsletterForm
from .models import Bag, Order, OrderItem


def _cart_lines(request):
    """Lignes du panier ; les produits supprimés entre-temps sont retirés."""
    cart = request.session.get("cart", [])
    bags = Bag.objects.in_bulk([item["id"] for item in cart])
    lines, valid = [], []
    for item in cart:
        bag = bags.get(item["id"])
        if bag is None:
            continue
        lines.append({"bag": bag, "quantity": item["quantity"]})
        valid.append(item)
    if len(valid) != len(cart):
        request.session["cart"] = valid
    return lines


def home(request):
    return render(request, "store/index.html", {"bags": Bag.objects.all()[:3]})


def more_bags(request):
    bags = Bag.objects.all()[3:]
    return JsonResponse({
        "bags": [
            {
                "id": bag.id,
                "name": bag.name,
                "price": str(bag.price),
                "description": bag.description,
                "stock": bag.stock,
                "image_url": bag.image.url,
            }
            for bag in bags
        ]
    })


def bag_detail(request, id):
    bag = get_object_or_404(Bag, pk=id)
    images = [bag.image, bag.image_angle1, bag.image_angle2, bag.image_in_use]
    return render(request, "store/bag_detail.html", {
        "bag": bag,
        "other_bags": Bag.objects.exclude(pk=id)[:3],
        "images": images,
        "indicators": list(range(len(images))),
    })


def cart(request):
    lines = _cart_lines(request)
    total = sum(line["bag"].price * line["quantity"] for line in lines)
    return render(request, "store/cart.html", {"cart_items": lines, "total": total})


def _respond(request, ok, message, url_name, **url_kwargs):
    """Réponse JSON pour les appels AJAX, message + redirection sinon."""
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"ok": ok, "message": message}, status=200 if ok else 400)
    (messages.success if ok else messages.error)(request, message)
    return redirect(url_name, **url_kwargs)


@require_POST
def add_to_cart(request, bag_id):
    bag = get_object_or_404(Bag, id=bag_id)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 0
    if quantity < 1:
        return _respond(request, False, "Quantité invalide.", "bag_detail", id=bag_id)

    cart = request.session.get("cart", [])
    item = next((i for i in cart if i["id"] == bag.id), None)
    already = item["quantity"] if item else 0
    if already + quantity > bag.stock:
        return _respond(request, False, "Stock insuffisant pour la quantité demandée.",
                        "bag_detail", id=bag_id)

    if item:
        item["quantity"] += quantity
    else:
        cart.append({"id": bag.id, "quantity": quantity})
    request.session["cart"] = cart
    return _respond(request, True, "Sac ajouté au panier avec succès.", "bag_detail", id=bag_id)


@require_POST
def remove_from_cart(request, bag_id):
    cart = request.session.get("cart", [])
    new_cart = [i for i in cart if i["id"] != bag_id]
    request.session["cart"] = new_cart
    if len(new_cart) != len(cart):
        messages.success(request, "Article supprimé du panier.")
    else:
        messages.error(request, "Article non trouvé dans le panier.")
    return redirect("cart")


@require_POST
def place_order(request):
    cart = request.session.get("cart", [])
    if not cart:
        return redirect("cart")

    try:
        # Tout ou rien : si un produit manque de stock, rien n'est enregistré.
        with transaction.atomic():
            bags = Bag.objects.select_for_update().in_bulk([i["id"] for i in cart])
            order = Order.objects.create()
            total = 0
            for item in cart:
                bag = bags.get(item["id"])
                if bag is None or item["quantity"] > bag.stock:
                    raise ValueError("Quantité demandée supérieure au stock disponible.")
                bag.stock -= item["quantity"]
                bag.save(update_fields=["stock"])
                OrderItem.objects.create(
                    order=order, bag=bag, quantity=item["quantity"], price=bag.price
                )
                total += bag.price * item["quantity"]
            order.total = total
            order.save(update_fields=["total"])
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("cart")

    request.session["cart"] = []
    messages.success(request, "Votre commande a été passée avec succès.")
    return redirect("cart")


def newsletter_view(request):
    if request.method == "POST":
        form = NewsletterForm(request.POST)
        if form.is_valid():
            try:
                send_mail(
                    "Merci de vous être inscrit à notre newsletter",
                    "Merci de vous être inscrit à notre newsletter ! "
                    "Nous vous tiendrons informé de nos dernières nouveautés et offres spéciales.",
                    settings.DEFAULT_FROM_EMAIL,
                    [form.cleaned_data["email"]],
                    fail_silently=False,
                )
            except (OSError, smtplib.SMTPException):
                form.add_error(None, "L'e-mail n'a pas pu être envoyé. Réessayez plus tard.")
            else:
                return redirect("newsletter_success")
    else:
        form = NewsletterForm()
    # Le gabarit se trouve dans store/templates/store/ (le chemin était incorrect)
    return render(request, "store/newsletter.html", {"form": form})


def newsletter_success_view(request):
    return HttpResponse("Merci pour votre inscription !")


@staff_member_required  # les ventes ne doivent pas être publiques
def sales_statistics(request):
    sales_data = (
        OrderItem.objects.values("bag__name")
        .annotate(total_quantity=Sum("quantity"))
        .order_by("-total_quantity")
    )
    return render(request, "store/sales_statistics.html", {
        "sales_data": sales_data,
        "best_selling_bag": sales_data[0] if sales_data else None,
    })
