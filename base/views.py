from django.conf import settings
from django.http import Http404
from django.shortcuts import render

from catalog.models import Estate
from core.marketing import marketing_snapshot
from core.models import Testimonial
from core.seo import (
    breadcrumb_schema,
    faq_schema,
    graph_schema,
    item_list_schema,
    page_seo,
    web_page_schema,
)

from .content import APPROACH_FAQS, DESTINATION_ORDER, DESTINATIONS, HOME_FAQS


def _destination_cards():
    return [DESTINATIONS[slug] for slug in DESTINATION_ORDER]


def _seo(title, description, *, page_type="website", schema=None, path="/", faqs=None):
    return page_seo(
        title,
        description,
        page_type=page_type,
        schema=graph_schema(
            web_page_schema(title, description, f"{settings.SITE_URL}{path}"),
            schema,
            faq_schema(faqs or []),
        ),
    )


def home(request):
    estates = Estate.objects.filter(is_published=True).order_by("country", "name")[:6]
    title = "Castle Wedding Estates in France, Italy, Spain & Portugal | CastleForever"
    description = (
        "Discover castle, château, palace and villa wedding estates across France, "
        "Italy, Spain, Germany and Portugal. Compare destinations, plan your "
        "celebration and enquire with CastleForever."
    )
    return render(request, "base/home.html", {
        "estates": estates,
        "destinations": _destination_cards(),
        "testimonials": Testimonial.objects.filter(is_published=True).select_related("estate")[:3],
        "results": marketing_snapshot(),
        "faqs": HOME_FAQS,
        "seo": _seo(title, description, faqs=HOME_FAQS),
    })


def privacy(request):
    title = "Privacy Policy | CastleForever"
    description = "How CastleForever handles the information you share when planning your celebration."
    return render(request, "legal/privacy.html", {"seo": _seo(title, description, path="/privacy/")})


def terms(request):
    title = "Terms & Conditions | CastleForever"
    description = "Terms and conditions for using the CastleForever wedding estate planning service."
    return render(request, "legal/terms.html", {"seo": _seo(title, description, path="/terms/")})


def cookies(request):
    title = "Cookie Policy | CastleForever"
    description = "Learn which cookies CastleForever uses and how they support your experience."
    return render(request, "legal/cookies.html", {"seo": _seo(title, description, path="/cookies/")})


def _estate_type_sections():
    """Group published estates into sections ordered by the model's type choices."""
    grouped = {}
    estates = Estate.objects.filter(is_published=True).order_by("estate_type", "country", "name")
    for estate in estates:
        grouped.setdefault(estate.estate_type, []).append(estate)

    sections = []
    for value, label in Estate.EstateType.choices:
        if value in grouped:
            sections.append({
                "key": value,
                "label": label,
                "estates": grouped[value][:3],
            })
    return sections


def destinations(request):
    sections = _estate_type_sections()
    cards = _destination_cards()
    title = "Wedding Destinations in France, Italy, Spain, Germany & Portugal | CastleForever"
    description = (
        "Explore castle, château, palace, villa, manor and garden wedding estates by "
        "destination in France, Italy, Spain, Germany and Portugal, with planning "
        "advice for every region."
    )
    schema = item_list_schema(
        title,
        f"{settings.SITE_URL}/destinations/",
        [
            (destination["name"], f"/destinations/{destination['slug']}/")
            for destination in cards
        ],
    )
    return render(request, "base/destinations.html", {
        "estate_types": sections,
        "destinations": cards,
        "seo": _seo(title, description, page_type="CollectionPage", schema=schema, path="/destinations/"),
    })


def destination_detail(request, slug):
    """Country landing page with unique planning content and FAQ schema."""
    destination = DESTINATIONS.get(slug)
    if not destination:
        raise Http404("Unknown destination")

    estates = list(
        Estate.objects.filter(is_published=True, country=destination["code"])
        .order_by("region", "name")[:12]
    )
    path = f"/destinations/{slug}/"
    title = f"{destination['headline']} | CastleForever"
    description = destination["intro"]

    schema = graph_schema(
        item_list_schema(
            str(destination["headline"]),
            f"{settings.SITE_URL}{path}",
            [(estate.name, estate.get_absolute_url()) for estate in estates],
        ),
        breadcrumb_schema([
            ("Home", "/"),
            ("Destinations", "/destinations/"),
            (str(destination["name"]), path),
        ]),
    )

    return render(request, "base/destination_detail.html", {
        "destination": destination,
        "destination_estates": estates,
        "walk_of_destinations": [
            DESTINATIONS[item]
            for item in DESTINATION_ORDER
            if item != slug
        ],
        "faqs": destination["faqs"],
        "seo": _seo(
            title,
            description,
            page_type="CollectionPage",
            schema=schema,
            path=path,
            faqs=destination["faqs"],
        ),
    })


def approach(request):
    title = "Wedding Estate Payment Approach & Planning | CastleForever"
    description = (
        "See how CastleForever helps you plan a destination wedding, from choosing an "
        "estate to a clear, staged payment approach with an initial deposit and an "
        "agreed instalment schedule."
    )
    return render(request, "base/approach.html", {
        "faqs": APPROACH_FAQS,
        "seo": _seo(title, description, path="/approach/", faqs=APPROACH_FAQS),
    })


# Backwards/alternative-friendly aliases
our_approach = approach
our_approach_page = approach
