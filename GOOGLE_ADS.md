# Google Ads setup and campaign plan

This document covers the site-side Google Ads integration that is already in the
codebase and the campaign structure to launch with. Creating the actual Google
Ads account, adding billing details and publishing campaigns still needs access
to the CastleForever Google Ads account.

## 1. What the site now does

| Feature | Behaviour |
| --- | --- |
| Consent Mode v2 | `ad_storage`, `ad_user_data`, `ad_personalization` and `analytics_storage` default to `denied` before any Google tag loads. |
| Consent banner | Shown only when a tracking ID is configured. Accept/reject is stored in `localStorage` under `cf-consent`; visitors can reopen it from the footer or the cookie policy. |
| Ads conversion | Fires once, after the lead is saved. Invalid forms and page refreshes do not count. |
| GA4 event | Sends `generate_lead` with `lead_type`, `value` and `currency`. |
| GTM event | Pushes `cf_lead` with the same fields, so a GTM trigger can fire the Ads conversion instead. |
| Lead types | `estate_enquiry`, `contact_enquiry`, `service_request`, `appointment`. |

The conversion is deliberately server-confirmed. The view calls
`mark_conversion()` only after `form.save()` succeeds, and the next page render
emits the tag once.

### Environment variables

```env
GOOGLE_ANALYTICS_ID=G-XXXXXXXXXX
GOOGLE_ADS_ID=AW-XXXXXXXXXX
GOOGLE_ADS_CONVERSION_LABEL=XXXXXXXXXXXXXXXX
GOOGLE_ADS_CONVERSION_VALUE=0
GOOGLE_ADS_CONVERSION_CURRENCY=EUR
DJANGO_CONSENT_BANNER=1
```

- Use **either** `GOOGLE_TAG_MANAGER_ID` **or** the direct GA4/Ads IDs. Running
  both can duplicate events. If you use GTM, set **Consent Settings** on every
  Google tag (and any other tag that stores data) to require `ad_storage` and
  `analytics_storage`; Consent Mode defaults alone do not stop non-Google tags
  inside the container.
- `GOOGLE_ADS_CONVERSION_VALUE` is optional. Leave it at `0` unless you have a
  defensible average lead value. A made-up value makes bidding worse.
- Set `DJANGO_CONSENT_BANNER=0` only if you do not need EEA/UK consent (for
  example, a purely US campaign). The default should stay `1` for Europe.

The built-in banner is a lightweight first-party consent control, not a
certified CMP. It records the choice in the browser, lets visitors change it and
uses Google Consent Mode v2. For a high-spend EEA/UK account, a Google-certified
CMP with consent logs and granular purposes is the safer long-term choice; the
site will work with one because it already sets Consent Mode defaults before the
tags load.

### Google Ads conversion action

1. In Google Ads, open **Goals → Conversions → Summary → New conversion action**.
2. Choose **Website**.
3. Enter `https://www.castleforever.com` and scan the site.
4. Create a conversion action named **Lead form submitted**.
5. Set **Count** to **One** (one lead per click) and choose a 30–90 day
   click-through window. Wedding planning is a long consideration cycle; 60 or
   90 days is usually more useful than the default 30.
6. Copy the label from the event snippet. It is the part after `AW-…/`.
   Put it in `GOOGLE_ADS_CONVERSION_LABEL`.
7. Deploy and submit a real test lead. Confirm the conversion appears in Google
   Ads (it can take a few hours) and that `generate_lead` appears in GA4
   DebugView.

If GTM is used instead, create a **Custom Event** trigger on `cf_lead` and use
that trigger for the Google Ads conversion tag.

## 2. Account structure

Start with one search campaign per market, so budget and search terms stay
readable. Do not mix all countries into one campaign.

| Campaign | Landing page | Suggested share of test budget |
| --- | --- | --- |
| Brand – CastleForever | `/` | 10% |
| France – Château weddings | `/destinations/france/` | 35% |
| Italy – Castle weddings | `/destinations/italy/` | 15% |
| Spain – Castle weddings | `/destinations/spain/` | 15% |
| Germany – Schloss weddings | `/destinations/germany/` | 10% |
| Portugal – Quinta and palace weddings | `/destinations/portugal/` | 10% |
| Remarketing | `/destinations/` | 5% |

Treat the split as a starting test, not a forecast. Move budget to the markets
that produce qualified enquiries after 3–4 weeks.

### Campaign settings

- **Networks:** Google Search only. Leave Search Partners and Display off until
  search is profitable.
- **Locations:** start with the five destination countries. For destination
  couples, also consider the UK, Ireland, the US, Canada, the UAE and
  Switzerland. Use **Presence or interest** for those outbound markets and
  **Presence** for local venue searches.
- **Languages:** English plus the local language when the landing page is
  translated. Do not send French ads to an English-only page.
- **Bidding:** start with **Maximise clicks** with a daily cap. Move to
  **Maximise conversions** after roughly 20–30 conversions per month. Add a
  target CPA only after there is enough conversion history.
- **Ad schedule:** all day at first. Review day-of-week and hour performance
  after a month.
- **Devices:** all. Check mobile conversion rate separately; it is often higher
  for first enquiries.
- **Auto-apply recommendations:** off. They can rewrite copy and change
  budgets.
- **Search themes / broad match:** avoid broad match at launch. Start with
  phrase and exact match, then add controlled broad match tests.

## 3. Ad groups and keywords

Each ad group should contain one tight theme and 5–15 keywords. Match types
below are starting points; add negatives before raising budgets.

### Brand

Ad group: **Brand – exact**

```text
[castleforever]
[castle forever weddings]
[castleforever france]
"castleforever"
"castle forever"
```

### France

Ad group: **Château weddings**

```text
"chateau wedding venue france"
"french chateau wedding"
"castle wedding france"
"chateau wedding loire valley"
"provence chateau wedding"
"destination wedding france castle"
```

Ad group: **Luxury estate weddings**

```text
"luxury wedding venue france"
"private estate wedding france"
"french estate wedding"
"palace wedding france"
```

### Italy

Ad group: **Castle and villa weddings**

```text
"castle wedding italy"
"italian castle wedding venue"
"tuscany castle wedding"
"lake como wedding venue"
"italy destination wedding castle"
"villa wedding italy"
```

### Spain

```text
"castle wedding spain"
"spanish castle wedding venue"
"andalusia wedding venue"
"barcelona castle wedding"
"spain destination wedding castle"
```

### Germany

```text
"castle wedding germany"
"german castle wedding"
"schloss wedding germany"
"germany castle wedding venue"
```

### Portugal

```text
"castle wedding portugal"
"portugal wedding venue castle"
"quinta wedding portugal"
"sintra palace wedding"
"algarve wedding venue"
```

### Negative keywords

Add these at account level before launch:

```text
free
cheap
diy
job
jobs
career
careers
salary
rent
rental
costume
toy
game
movie
film
wallpaper
history
museum
ticket
tickets
tour
hotel
airbnb
hostel
wedding dress
wedding dresses
photographer
videographer
catering
```

Review the search terms report twice a week for the first month. Add irrelevant
terms as negatives; do not let broad matching decide the budget.

## 4. Responsive search ad copy

Google Ads limits: headlines 30 characters, descriptions 90 characters. Pin only
one headline (the country or brand promise) and let the rest rotate.

### France example

Headlines:

```text
Château Weddings in France
Exclusive French Estates
Plan Your French Wedding
Castles, Palaces & Villas
Private Estate Celebrations
```

Descriptions:

```text
Discover exceptional châteaux and private estates across France. Request a tailored shortlist.
Compare castle, palace and villa venues with clear pricing guidance and local support.
```

### Italy example

Headlines:

```text
Castle Weddings in Italy
Tuscan & Lake Como Estates
Your Italian Castle Wedding
Exclusive Villas & Palaces
Plan an Italian Celebration
```

Descriptions:

```text
Explore castles, villas and lakeside estates across Italy. Tell us your guest count and dates.
From Tuscany to Lake Como, compare exceptional venues and plan the next step with our team.
```

### Spain, Germany and Portugal

Use the same shape, changing the destination and estate type. Keep the promise
concrete: “castle, palace and villa estates”, “guest-count and date guidance”,
“tailored shortlist”. Avoid unverifiable claims such as “best” or “cheapest”.

### Assets

- **Sitelinks:** Destinations, Estates, How it works, Contact.
- **Callouts:** `Private estates`, `Five countries`, `Tailored shortlist`,
  `Clear pricing guidance`.
- **Structured snippets:** Types: `Castles`, `Châteaux`, `Palaces`, `Villas`,
  `Manors`.
- **Call extension:** only if the phone number is staffed during ad hours.
- **Lead form extension:** optional, but the on-site form gives better consent
  and attribution.

## 5. Landing pages

Send each campaign to the matching country guide, not the home page:

- France → `https://www.castleforever.com/destinations/france/`
- Italy → `https://www.castleforever.com/destinations/italy/`
- Spain → `https://www.castleforever.com/destinations/spain/`
- Germany → `https://www.castleforever.com/destinations/germany/`
- Portugal → `https://www.castleforever.com/destinations/portugal/`
- Brand → `https://www.castleforever.com/`

The country pages include destination-specific FAQs and `FAQPage` schema, and
they link into the estate collection and the contact form. Keep message match
between the ad headline, the page H1 and the form copy.

## 6. Remarketing

The Google Ads tag installed by `gtag("config", "AW-…")` supports remarketing
once audiences exist in the account. With Consent Mode, audience collection only
works for visitors who accepted optional storage.

Create these audiences:

1. **All visitors – 30 days** (observation only at first).
2. **Destination page visitors – 90 days**.
3. **Estate detail viewers – 60 days**.
4. **Contact page, no lead – 30 days** (exclude the Lead form conversion).
5. **Past leads – 180 days** for exclusion and, later, customer match.

Use remarketing for a short reminder campaign, not for chasing every visitor.
Frequency-cap it and exclude existing leads.

## 7. Measurement and optimisation

Weekly:

- Search terms report: add negatives and check match-type drift.
- Conversion count by campaign and country.
- Cost per lead and lead quality (call/email follow-up, not just form count).

Monthly:

- Pause ad groups with spend but no qualified leads.
- Move budget toward the best country and ad group.
- Test one new RSA variant per ad group.
- Review mobile vs desktop conversion rate.
- Check the Google Ads conversion action is still recording and that consent
  acceptance rate is not collapsing tracking.

Do not judge a market on the first week. Wedding enquiries have a long lag
between click, form, call and booking. Track qualified leads separately in the
dashboard until offline conversion import is added.

## 8. Optional next steps

These are not implemented yet:

- **GCLID capture and offline conversion import.** Store the click ID with each
  lead, then upload “qualified lead” or “booking signed” events back into Google
  Ads. This is the biggest measurement upgrade once lead volume is stable.
- **Enhanced conversions for leads.** Hash the email/phone on the conversion
  page and send it to Google. Requires a privacy review and consent.
- **Server-side tagging** through a GTM server container.
- **Call tracking** if phone enquiries become significant.
- **Customer Match** using a consented customer email list.

## 9. Launch checklist

- [ ] Google Ads account, billing and currency set up.
- [ ] `GOOGLE_ADS_ID` and `GOOGLE_ADS_CONVERSION_LABEL` set in production.
- [ ] `DJANGO_CONSENT_BANNER=1` in production.
- [ ] Test lead submitted; conversion visible in Google Ads and GA4.
- [ ] Conversion action set to **One** per click.
- [ ] Conversion window set to 60–90 days.
- [ ] Auto-apply recommendations disabled.
- [ ] Negative keyword list applied at account level.
- [ ] Country campaigns point to the matching destination pages.
- [ ] Search-only network at launch.
- [ ] Remarketing audiences created and converters excluded.
- [ ] Weekly search-terms review scheduled.
