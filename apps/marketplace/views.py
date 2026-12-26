from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.common.decorators import verified_user_required
from apps.common.transport import TransportBodyType, transport_catalog

from .forms import LoadForm
from .services import create_load, visible_loads, visible_trucks


def load_list(request):
    query = request.GET.get("q", "").strip()
    qs = visible_loads()
    if query:
        qs = qs.filter(Q(origin__icontains=query) | Q(destination__icontains=query) | Q(cargo_type__icontains=query))
    if request.GET.get("body_type"):
        qs = qs.filter(body_type=request.GET["body_type"])
    min_weight = request.GET.get("min_weight", "")
    if min_weight.isdecimal() and len(min_weight) <= 7 and int(min_weight) <= 1000000:
        qs = qs.filter(weight_kg__gte=int(min_weight))
    pagination_params = request.GET.copy()
    pagination_params.pop("page", None)
    return render(
        request,
        "marketplace/load_list.html",
        {"page_obj": Paginator(qs.order_by("pickup_date", "pk"), 20).get_page(request.GET.get("page")),
         "query": query, "pagination_query": pagination_params.urlencode(),
         "body_type_choices": TransportBodyType.choices, "selected_body_type": request.GET.get("body_type", "")},
    )


def load_detail(request, slug):
    return render(request, "marketplace/load_detail.html", {"load": get_object_or_404(visible_loads(), slug=slug)})


def truck_list(request):
    query = request.GET.get("q", "").strip()
    body_type = request.GET.get("body_type", "")
    trucks = visible_trucks()
    if query:
        trucks = trucks.filter(Q(origin__icontains=query) | Q(destination__icontains=query))
    if body_type:
        trucks = trucks.filter(body_type=body_type)
    pagination_params = request.GET.copy()
    pagination_params.pop("page", None)
    return render(
        request,
        "marketplace/truck_list.html",
        {"page_obj": Paginator(trucks.order_by("available_date", "pk"), 20).get_page(request.GET.get("page")),
         "query": query, "selected_body_type": body_type, "body_type_choices": TransportBodyType.choices,
         "transport_types": transport_catalog(), "pagination_query": pagination_params.urlencode()},
    )


def truck_detail(request, slug):
    return render(
        request,
        "marketplace/truck_detail.html",
        {"truck": get_object_or_404(visible_trucks(), slug=slug)},
    )


@verified_user_required
def load_create(request):
    form = LoadForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        return redirect("loads:detail", slug=create_load(form=form, user=request.user, request=request).slug)
    return render(request, "marketplace/load_form.html", {"form": form})
