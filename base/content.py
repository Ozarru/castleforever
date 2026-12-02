"""Editorial content for the public destination and FAQ sections.

Keeping the copy here (rather than inside templates) lets the views build
matching ``FAQPage`` and ``CollectionPage`` structured data from exactly the
same questions and answers that visitors see on the page.
"""

from django.utils.translation import gettext_lazy as _

DESTINATION_ORDER = ["france", "italy", "spain", "germany", "portugal"]

DESTINATIONS = {
    "france": {
        "code": "FR",
        "slug": "france",
        "name": _("France"),
        "eyebrow": _("Châteaux, gardens & vineyards"),
        "headline": _("Castle weddings in France"),
        "intro": _(
            "From the formal gardens of the Loire Valley to the lavender fields of "
            "Provence, France offers some of Europe's most recognisable settings for "
            "a castle or château wedding. CastleForever helps you compare historic "
            "estates by capacity, season and style, then coordinates the practical "
            "details around your celebration."
        ),
        "regions": [
            _("Loire Valley"),
            _("Provence"),
            _("Dordogne"),
            _("Normandy"),
            _("Bordeaux"),
        ],
        "highlights": [
            {
                "title": _("Châteaux and formal gardens"),
                "copy": _(
                    "Private châteaux, orangeries and walled gardens give ceremonies a "
                    "sense of occasion that is difficult to recreate elsewhere."
                ),
            },
            {
                "title": _("A short journey from Paris"),
                "copy": _(
                    "The Loire Valley and Normandy are easily reached by train or car, "
                    "which keeps travel simple for international guests."
                ),
            },
            {
                "title": _("Seasonal menus and local wine"),
                "copy": _(
                    "Many estates work with regional chefs and vintners, so your menu "
                    "can reflect the produce and wines of the surrounding countryside."
                ),
            },
        ],
        "faqs": [
            (
                _("When is the best time to get married in France?"),
                _(
                    "May to October is the most popular window for outdoor ceremonies. "
                    "June and September often combine reliable weather with better "
                    "availability, while July and August book earliest."
                ),
            ),
            (
                _("Can we have a legal ceremony at a French château?"),
                _(
                    "French civil weddings normally take place at the town hall in the "
                    "commune where you have established the required residence. Many "
                    "couples hold a symbolic ceremony at the estate and arrange the "
                    "legal formalities separately; we can explain the sequence."
                ),
            ),
            (
                _("How far in advance should we book a French estate?"),
                _(
                    "For peak summer dates, twelve to eighteen months is common. "
                    "Off-season dates can sometimes be secured with shorter notice, "
                    "subject to the estate's availability."
                ),
            ),
        ],
        "image": (
            "https://images.unsplash.com/photo-1590490360182-c33d57733427"
            "?auto=format&fit=crop&w=1600&q=85"
        ),
    },
    "italy": {
        "code": "IT",
        "slug": "italy",
        "name": _("Italy"),
        "eyebrow": _("Villas, lakes & romance"),
        "headline": _("Castle and villa weddings in Italy"),
        "intro": _(
            "Italy pairs historic architecture with landscapes that need very little "
            "decoration: cypress-lined drives in Tuscany, lake terraces in Lombardy "
            "and whitewashed courtyards in Puglia. Use CastleForever to shortlist "
            "Italian villas, palazzi and castles that suit your guest count and "
            "the way you want to celebrate."
        ),
        "regions": [
            _("Tuscany"),
            _("Lake Como"),
            _("Amalfi Coast"),
            _("Puglia"),
            _("Veneto"),
        ],
        "highlights": [
            {
                "title": _("Villas with gardens and views"),
                "copy": _(
                    "Tuscan villas and lakeside estates often include terraces, "
                    "gardens and guest accommodation in one private setting."
                ),
            },
            {
                "title": _("Regional food and wine"),
                "copy": _(
                    "Menus can be built around local produce, from Chianti and "
                    "Brunello wines to Puglian olive oil and seafood."
                ),
            },
            {
                "title": _("Multi-day celebrations"),
                "copy": _(
                    "Many Italian venues are well suited to a welcome dinner, the "
                    "wedding day and a relaxed farewell lunch on site."
                ),
            },
        ],
        "faqs": [
            (
                _("Where are the most popular wedding regions in Italy?"),
                _(
                    "Tuscany, Lake Como, the Amalfi Coast and Puglia are among the "
                    "most requested. Each offers a different balance of scenery, "
                    "travel time and venue style."
                ),
            ),
            (
                _("Do Italian venues usually require a minimum stay?"),
                _(
                    "Some villas and estates ask for a minimum number of nights or a "
                    "minimum spend, especially in high season. We confirm the exact "
                    "conditions before you commit."
                ),
            ),
            (
                _("Can guests stay at the venue?"),
                _(
                    "Many villas and estates have on-site rooms, while others work "
                    "with nearby hotels. We can suggest a combination that keeps "
                    "your group close together."
                ),
            ),
        ],
        "image": (
            "https://images.unsplash.com/photo-1516483638261-f4dbaf036963"
            "?auto=format&fit=crop&w=1600&q=85"
        ),
    },
    "spain": {
        "code": "ES",
        "slug": "spain",
        "name": _("Spain"),
        "eyebrow": _("Palaces, fincas & sunshine"),
        "headline": _("Palace and finca weddings in Spain"),
        "intro": _(
            "Spain offers sunlit courtyards, Moorish details and long tables under "
            "the stars. From Andalusian palaces to Catalan masías and Mallorcan "
            "fincas, CastleForever helps you find a setting that feels generous, "
            "relaxed and unmistakably Spanish."
        ),
        "regions": [
            _("Andalusia"),
            _("Catalonia"),
            _("Mallorca"),
            _("Valencia"),
            _("Madrid"),
        ],
        "highlights": [
            {
                "title": _("Late-evening celebrations"),
                "copy": _(
                    "Spanish weddings often run late into the night, with dinner, "
                    "dancing and a second wave of food as the temperature drops."
                ),
            },
            {
                "title": _("Courtyards and coastal terraces"),
                "copy": _(
                    "Interior patios, shaded arcades and sea-facing terraces create "
                    "natural spaces for different parts of the day."
                ),
            },
            {
                "title": _("Easy access from across Europe"),
                "copy": _(
                    "Madrid, Barcelona, Málaga and Palma are well connected, making "
                    "weekend travel straightforward for international guests."
                ),
            },
        ],
        "faqs": [
            (
                _("Which Spanish regions are best for a destination wedding?"),
                _(
                    "Andalusia and Mallorca are popular for warm-weather celebrations, "
                    "while Catalonia and the Madrid region offer palaces and fincas "
                    "within easy reach of major airports."
                ),
            ),
            (
                _("How do Spanish wedding timings usually work?"),
                _(
                    "Ceremonies are often held in the late afternoon or early evening, "
                    "followed by dinner and dancing until late. We help you plan a "
                    "timeline that works for your guests and the venue."
                ),
            ),
            (
                _("Is summer too hot for an outdoor ceremony?"),
                _(
                    "July and August can be very hot inland. Coastal venues, shaded "
                    "courtyards and later start times can help; May, June, September "
                    "and October are often more comfortable."
                ),
            ),
        ],
        "image": (
            "https://images.unsplash.com/photo-1509840841025-9088ba78a826"
            "?auto=format&fit=crop&w=1600&q=85"
        ),
    },
    "germany": {
        "code": "DE",
        "slug": "germany",
        "name": _("Germany"),
        "eyebrow": _("Castles, forests & tradition"),
        "headline": _("Castle weddings in Germany"),
        "intro": _(
            "Germany's castles, manor houses and forest estates offer a quieter, "
            "romantic alternative to the Mediterranean. Think candlelit halls, "
            "walled gardens and celebrations that carry on around a fire. "
            "CastleForever helps you compare German venues with realistic travel, "
            "season and capacity guidance."
        ),
        "regions": [
            _("Bavaria"),
            _("Rhine Valley"),
            _("Saxony"),
            _("Brandenburg"),
            _("Baden-Württemberg"),
        ],
        "highlights": [
            {
                "title": _("Historic halls and gardens"),
                "copy": _(
                    "Many German castles and manors combine formal reception rooms "
                    "with parkland or walled gardens for photographs and ceremonies."
                ),
            },
            {
                "title": _("Cosy off-season celebrations"),
                "copy": _(
                    "Fireplaces, vaulted cellars and winter gardens make Germany a "
                    "strong choice for autumn and winter weddings."
                ),
            },
            {
                "title": _("Central European access"),
                "copy": _(
                    "Frankfurt, Munich, Berlin and Düsseldorf connect easily to the "
                    "castle regions, which helps guests travelling from several countries."
                ),
            },
        ],
        "faqs": [
            (
                _("Are German castle weddings only possible in summer?"),
                _(
                    "No. Indoor halls and heated marquees make autumn and winter "
                    "celebrations practical, and off-season dates can be easier to "
                    "secure."
                ),
            ),
            (
                _("Do we need to arrange our own suppliers?"),
                _(
                    "Some castles work with approved caterers and suppliers, while "
                    "others allow external partners. We confirm the venue's rules "
                    "before you build a shortlist."
                ),
            ),
            (
                _("How accessible are German castle venues?"),
                _(
                    "Accessibility varies widely in historic buildings. Tell us about "
                    "any mobility needs early so we can check entrances, bedrooms and "
                    "event spaces before proposing a venue."
                ),
            ),
        ],
        "image": (
            "https://images.unsplash.com/photo-1759955766386-01dba8a0ec49"
            "?auto=format&fit=crop&w=1600&q=85"
        ),
    },
    "portugal": {
        "code": "PT",
        "slug": "portugal",
        "name": _("Portugal"),
        "eyebrow": _("Quintas, palaces & Atlantic light"),
        "headline": _("Quinta and palace weddings in Portugal"),
        "intro": _(
            "Portugal combines Atlantic light, generous hospitality and venues that "
            "range from walled quintas to tiled palaces. It is an appealing choice "
            "for couples who want a warm climate without the peak-summer intensity "
            "of some Mediterranean destinations. CastleForever helps you compare "
            "Portuguese estates and plan a celebration that fits your guests."
        ),
        "regions": [
            _("Alentejo"),
            _("Douro Valley"),
            _("Sintra"),
            _("Algarve"),
            _("Lisbon"),
        ],
        "highlights": [
            {
                "title": _("Quintas with room to gather"),
                "copy": _(
                    "Many Portuguese estates include gardens, pools and guest rooms, "
                    "which makes a multi-day celebration feel relaxed and private."
                ),
            },
            {
                "title": _("Atlantic seafood and wine"),
                "copy": _(
                    "Menus can draw on coastal seafood, Alentejo produce and Douro "
                    "wines, with plenty of options for dietary requirements."
                ),
            },
            {
                "title": _("Mild shoulder seasons"),
                "copy": _(
                    "Spring and early autumn often bring comfortable temperatures and "
                    "a calmer pace, especially in the south."
                ),
            },
        ],
        "faqs": [
            (
                _("When should we plan a wedding in Portugal?"),
                _(
                    "April to June and September to October are popular for mild "
                    "weather and fewer crowds. July and August are warmer and busier, "
                    "particularly in the Algarve."
                ),
            ),
            (
                _("What is the difference between a quinta and a palace venue?"),
                _(
                    "A quinta is usually a country estate or farm with gardens and "
                    "guest accommodation, while a palace tends to offer grander "
                    "reception rooms. Many venues combine elements of both."
                ),
            ),
            (
                _("Can you help with transfers from Lisbon or Porto?"),
                _(
                    "Yes. We can discuss group transfers and local transport options "
                    "as part of your plan, alongside the estate and ceremony details."
                ),
            ),
        ],
        "image": (
            "https://images.unsplash.com/photo-1555881400-74d7acaacd8b"
            "?auto=format&fit=crop&w=1600&q=85"
        ),
    },
}


HOME_FAQS = [
    (
        _("What is CastleForever?"),
        _(
            "CastleForever is a destination wedding estate service. We help couples "
            "discover castle, palace, villa and manor venues across Europe, compare "
            "them clearly, and plan the practical details around their celebration."
        ),
    ),
    (
        _("Which countries do you cover?"),
        _(
            "Our current destinations are France, Italy, Spain, Germany and Portugal. "
            "Each destination page explains the regions, venue styles and typical "
            "planning considerations."
        ),
    ),
    (
        _("How does the CastleForever payment approach work?"),
        _(
            "The proposed approach lets you confirm an estate with an initial deposit "
            "and spread the remaining balance over an agreed schedule. Any extended "
            "schedule is subject to an eligibility review, a signed agreement and "
            "applicable law."
        ),
    ),
    (
        _("Can you help with the ceremony and suppliers?"),
        _(
            "We help you shortlist estates and coordinate the planning process. "
            "Ceremony formalities, catering and local suppliers are confirmed with "
            "the venue and the relevant professionals for your destination."
        ),
    ),
    (
        _("How do we start planning?"),
        _(
            "Browse the collection or book a private call. Tell us your preferred "
            "dates, guest count and budget, and we will prepare a shortlist of "
            "estates that fit."
        ),
    ),
]


APPROACH_FAQS = [
    (
        _("Is the payment approach a loan or financing product?"),
        _(
            "No. The illustration on this page is not a financing offer. It shows how "
            "an estate balance could be divided into instalments. Any arrangement "
            "that extends beyond the wedding date remains subject to eligibility, a "
            "signed agreement and applicable law."
        ),
    ),
    (
        _("How much is the initial deposit?"),
        _(
            "The example uses a €3,000 initial deposit toward the estate rental. The "
            "actual amount depends on the estate, the date and the agreed contract."
        ),
    ),
    (
        _("What happens after the wedding if a balance remains?"),
        _(
            "Any remaining balance follows the schedule in your signed agreement. We "
            "explain the terms before you commit so there are no surprises."
        ),
    ),
    (
        _("Are transport services included in the payment plan?"),
        _(
            "No. Vehicle rentals and transport services are payable in full at the "
            "time of booking and are separate from the estate payment schedule."
        ),
    ),
]


CONTACT_FAQS = [
    (
        _("How quickly will you reply?"),
        _(
            "We aim to reply within one business day. Messages that include your "
            "preferred dates, guest count and destination are easiest to answer."
        ),
    ),
    (
        _("Can we visit an estate before booking?"),
        _(
            "Yes, where the estate allows visits. We can arrange a viewing or a "
            "virtual tour and explain what to look at during the visit."
        ),
    ),
    (
        _("Do you speak languages other than English?"),
        _(
            "Our team works in English and can coordinate with French, Italian, "
            "Spanish, German and Portuguese-speaking venue partners."
        ),
    ),
    (
        _("What should we include in a first enquiry?"),
        _(
            "Share your preferred dates or season, approximate guest count, budget "
            "range and any must-have features such as on-site accommodation or a "
            "religious ceremony space."
        ),
    ),
]
