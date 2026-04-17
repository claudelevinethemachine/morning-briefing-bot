"""
extras.py — Joke, Fun Fact, Word of the Day, Country of the Day
Plug-in module for Bradley's Morning Briefing Bot.

Everything here fails silently: if an API is down, that section is just skipped.
The briefing still sends.
"""

import datetime
import html as _html

import requests


# ---------------------------------------------------------------------------
# Curated Word of the Day list
# Mix of vocabulary-builder words (sharpen thinking / writing) and
# business / finance / real-estate words (useful in Bradley's industry).
# Picked deterministically by day-of-year so it rotates predictably.
# ---------------------------------------------------------------------------
WORD_LIST = [
    # --- Vocabulary builder ---
    {"word": "sophistry", "pos": "noun", "definition": "Clever but false argument, especially one made with intent to deceive.", "example": "The pitch wasn't analysis — it was sophistry dressed up in spreadsheets."},
    {"word": "truculent", "pos": "adj.", "definition": "Eager to argue or fight; aggressively defiant.", "example": "He turned truculent the moment anyone questioned the comps."},
    {"word": "quixotic", "pos": "adj.", "definition": "Extremely idealistic; unrealistic and impractical.", "example": "Buying class-A multifamily at a 3-cap is a quixotic play in this rate environment."},
    {"word": "perfunctory", "pos": "adj.", "definition": "Carried out with minimum effort or reflection.", "example": "The inspection report was perfunctory — two pages for a 140-pad park."},
    {"word": "laconic", "pos": "adj.", "definition": "Using very few words; terse.", "example": "His laconic 'pass' said more than a ten-page memo would have."},
    {"word": "obsequious", "pos": "adj.", "definition": "Excessively eager to please or obey.", "example": "Brokers get obsequious the moment they smell a 1031 exchange."},
    {"word": "sanguine", "pos": "adj.", "definition": "Optimistic or positive, especially in a difficult situation.", "example": "She stayed sanguine about closing even after the lender pulled out."},
    {"word": "ephemeral", "pos": "adj.", "definition": "Lasting for a very short time.", "example": "The cap rate compression of 2021 was ephemeral — and we're paying for it now."},
    {"word": "pernicious", "pos": "adj.", "definition": "Having a harmful effect, especially in a gradual or subtle way.", "example": "Deferred maintenance is the most pernicious line item in underwriting."},
    {"word": "tacit", "pos": "adj.", "definition": "Understood or implied without being stated.", "example": "There was a tacit agreement to not touch the rent roll until after closing."},
    {"word": "recondite", "pos": "adj.", "definition": "Dealing with subject matter that is difficult or obscure.", "example": "Property tax appeals in Texas are a recondite art."},
    {"word": "mendacious", "pos": "adj.", "definition": "Not telling the truth; lying.", "example": "A mendacious seller is worse than a bad deal — you can't price around dishonesty."},
    {"word": "equanimity", "pos": "noun", "definition": "Mental calmness and composure, especially under stress.", "example": "You need equanimity when a deal blows up in due diligence."},
    {"word": "alacrity", "pos": "noun", "definition": "Brisk and cheerful readiness.", "example": "He accepted the counteroffer with alacrity — maybe too much."},
    {"word": "perspicacious", "pos": "adj.", "definition": "Having a ready insight into and understanding of things.", "example": "A perspicacious LP will spot padding in the pro forma on page one."},
    {"word": "tendentious", "pos": "adj.", "definition": "Expressing a strong, biased point of view.", "example": "The market report was tendentious — it was really just a listing pitch."},
    {"word": "circumlocution", "pos": "noun", "definition": "The use of many words where fewer would do; evasive speech.", "example": "Cut the circumlocution — are the utilities master-metered or not?"},
    {"word": "phlegmatic", "pos": "adj.", "definition": "Not easily excited to action; calm and unemotional.", "example": "Good underwriters are phlegmatic by nature — hype is the enemy."},
    {"word": "bellicose", "pos": "adj.", "definition": "Demonstrating aggression and willingness to fight.", "example": "The seller's counsel was bellicose right up until the deposit went hard."},
    {"word": "intransigent", "pos": "adj.", "definition": "Unwilling to change one's views or to agree about something.", "example": "Sellers get intransigent on price when they don't actually have to sell."},
    {"word": "recalcitrant", "pos": "adj.", "definition": "Having an obstinately uncooperative attitude.", "example": "One recalcitrant tenant can tank a value-add thesis."},
    {"word": "cupidity", "pos": "noun", "definition": "Greed for money or possessions.", "example": "The spread widened because of cupidity on both sides of the table."},
    {"word": "parsimonious", "pos": "adj.", "definition": "Unwilling to spend money or use resources; frugal to a fault.", "example": "The GP was parsimonious on capex — and the park's NOI showed it in year two."},
    {"word": "fulsome", "pos": "adj.", "definition": "Complimentary or flattering to an excessive degree.", "example": "The OM's fulsome language about 'upside' was doing a lot of heavy lifting."},
    {"word": "lugubrious", "pos": "adj.", "definition": "Looking or sounding sad and dismal.", "example": "The market call was lugubrious — rates, absorption, exits, all bad."},
    {"word": "pellucid", "pos": "adj.", "definition": "Translucently clear; easily understood.", "example": "Write the memo pellucid — assume the reader is smart and tired."},
    {"word": "pugnacious", "pos": "adj.", "definition": "Eager or quick to argue, quarrel, or fight.", "example": "Pugnacious negotiators win small fights and lose deals."},
    {"word": "vociferous", "pos": "adj.", "definition": "Expressing feelings or opinions in a loud and forceful manner.", "example": "The vociferous minority at the city council killed the rezone."},
    {"word": "inchoate", "pos": "adj.", "definition": "Just begun and so not fully formed or developed.", "example": "His thesis on MH in the Southeast is still inchoate but worth stress-testing."},
    {"word": "vituperative", "pos": "adj.", "definition": "Bitter and abusive in criticism.", "example": "The online review was vituperative — one star, six paragraphs, mostly unfair."},

    # --- Business / Finance / Real Estate ---
    {"word": "arbitrage", "pos": "noun", "definition": "Simultaneous buying and selling to profit from price differences.", "example": "The betting arbitrage closed in under a minute once the market saw it."},
    {"word": "fungible", "pos": "adj.", "definition": "Mutually interchangeable; one unit indistinguishable from another.", "example": "Dollars are fungible; MH parks are not."},
    {"word": "hypothecate", "pos": "verb", "definition": "To pledge property as collateral without giving up possession.", "example": "He hypothecated the park to pull cash for the next acquisition."},
    {"word": "amortize", "pos": "verb", "definition": "To pay off debt with regular payments over time, or to spread a cost across a period.", "example": "We amortize the loan over 25 but it balloons in 7."},
    {"word": "covenant", "pos": "noun", "definition": "A binding agreement or restriction written into a contract or loan.", "example": "The DSCR covenant is what kills most marginal deals, not the interest rate."},
    {"word": "forbearance", "pos": "noun", "definition": "A lender's temporary refraining from enforcing a right.", "example": "The bank offered 90 days of forbearance rather than force a foreclosure sale."},
    {"word": "escrow", "pos": "noun", "definition": "Money or property held by a third party until conditions are met.", "example": "The deposit goes hard into escrow at day 45."},
    {"word": "underwrite", "pos": "verb", "definition": "To assess risk and agree to assume responsibility for it in exchange for payment.", "example": "Underwrite the exit, not the entry — that's where the surprises live."},
    {"word": "encumbrance", "pos": "noun", "definition": "A claim, lien, or liability attached to property.", "example": "The title search turned up an encumbrance that hadn't been disclosed."},
    {"word": "indemnify", "pos": "verb", "definition": "To compensate someone for harm or loss; to secure against liability.", "example": "The seller will indemnify us for environmental issues predating closing."},
    {"word": "usufruct", "pos": "noun", "definition": "The right to use and enjoy another's property without owning it.", "example": "The surface lease gave the operator a usufruct but no equity upside."},
    {"word": "lien", "pos": "noun", "definition": "A legal right or interest that a creditor has in another's property.", "example": "There was a mechanic's lien from a roofing job three years back."},
    {"word": "accretive", "pos": "adj.", "definition": "Adding to earnings, value, or assets.", "example": "The acquisition was accretive on day one because of operational synergies."},
    {"word": "dilutive", "pos": "adj.", "definition": "Reducing the value, ownership percentage, or earnings per unit.", "example": "Raising more equity at this stage would be dilutive to the existing LPs."},
    {"word": "collateralize", "pos": "verb", "definition": "To pledge an asset as security for a loan.", "example": "We collateralized the new credit line with the three stabilized parks."},
    {"word": "pari passu", "pos": "adv.", "definition": "Ranking equally; on equal footing (Latin, used in finance).", "example": "The co-investors came in pari passu with the sponsor — no preferred return."},
    {"word": "tranche", "pos": "noun", "definition": "A portion or installment of a larger financing or security.", "example": "The senior tranche gets paid before anyone else sees a dollar."},
    {"word": "bifurcate", "pos": "verb", "definition": "To divide or split into two branches.", "example": "We bifurcated the portfolio — stabilized assets in one LLC, value-add in another."},
    {"word": "rescission", "pos": "noun", "definition": "The formal cancellation of a contract, returning parties to pre-contract positions.", "example": "Fraud in the inducement is grounds for rescission, not just damages."},
    {"word": "novation", "pos": "noun", "definition": "The replacement of a contract or party to a contract with a new one.", "example": "We did a novation so the new entity assumed the existing loan."},
    {"word": "proration", "pos": "noun", "definition": "The proportional division of costs or revenues at closing.", "example": "Proration of property taxes is where most closing statements have errors."},
    {"word": "perpetuity", "pos": "noun", "definition": "A stream of cash flows continuing forever; also, a bond with no maturity.", "example": "A cap rate is effectively the discount rate on a perpetuity of NOI."},
    {"word": "escheat", "pos": "noun", "definition": "The reversion of property to the state when no legal heirs exist.", "example": "Unclaimed tenant deposits eventually escheat to the state — track them."},
    {"word": "capitulate", "pos": "verb", "definition": "To cease resisting an opponent or demand; surrender.", "example": "Sellers capitulate around day 75 of a hard market, not day 15."},
    {"word": "subordinate", "pos": "verb", "definition": "To place in a lower rank or position, especially in debt priority.", "example": "The seller agreed to subordinate their note to the new senior lender."},
    {"word": "recapitalize", "pos": "verb", "definition": "To restructure a company's capital — mix of debt and equity.", "example": "They recapitalized the fund to extend hold periods past the original term."},
    {"word": "contra", "pos": "adj.", "definition": "An account that offsets another account; opposite in effect.", "example": "Bad debt expense is a contra account against gross rental income."},
    {"word": "assignation", "pos": "noun", "definition": "The formal transfer of rights or property to another.", "example": "The assignation of the PSA let the JV close without re-tradeing the seller."},
    {"word": "prepayment", "pos": "noun", "definition": "The repayment of a loan before its scheduled due date, often with a penalty.", "example": "Yield maintenance on prepayment is what locks you into agency debt."},
    {"word": "defeasance", "pos": "noun", "definition": "Substituting Treasuries for a loan's collateral to release a property early.", "example": "Defeasance costs tripled once the 10-year crossed 4%."},
]


# ---------------------------------------------------------------------------
# Fetchers — each returns None on any failure (never raises)
# ---------------------------------------------------------------------------

def get_joke(timeout=6):
    """Clean two-part joke. Returns {'setup': ..., 'punchline': ...} or None."""
    try:
        r = requests.get(
            "https://official-joke-api.appspot.com/random_joke",
            timeout=timeout,
        )
        r.raise_for_status()
        data = r.json()
        if "setup" in data and "punchline" in data:
            return {"setup": data["setup"], "punchline": data["punchline"]}
    except Exception:
        pass
    # Fallback: JokeAPI (safe-mode)
    try:
        r = requests.get(
            "https://v2.jokeapi.dev/joke/Any",
            params={"safe-mode": "true", "type": "twopart"},
            timeout=timeout,
        )
        r.raise_for_status()
        data = r.json()
        if data.get("type") == "twopart":
            return {"setup": data["setup"], "punchline": data["delivery"]}
    except Exception:
        pass
    return None


def get_fun_fact(timeout=6):
    """Random fun fact string or None."""
    try:
        r = requests.get(
            "https://uselessfacts.jsph.pl/api/v2/facts/random",
            params={"language": "en"},
            timeout=timeout,
        )
        r.raise_for_status()
        return r.json().get("text")
    except Exception:
        return None


def get_word_of_the_day(today=None):
    """Deterministic pick from curated list based on day-of-year."""
    if today is None:
        today = datetime.date.today()
    idx = today.timetuple().tm_yday % len(WORD_LIST)
    return WORD_LIST[idx]


def get_country_of_the_day(unsplash_access_key=None, today=None, timeout=10):
    """
    Returns a dict with country facts + flag + optional landscape photo.
    None on failure.
    """
    if today is None:
        today = datetime.date.today()

    try:
        r = requests.get(
            "https://restcountries.com/v3.1/all",
            params={"fields": "name,capital,population,region,subregion,languages,currencies,flags,area"},
            timeout=timeout,
        )
        r.raise_for_status()
        countries = r.json()
        # Sort alphabetically for deterministic ordering, then pick by day-of-year
        countries = sorted(countries, key=lambda c: c.get("name", {}).get("common", ""))
        pick = countries[today.timetuple().tm_yday % len(countries)]
    except Exception:
        return None

    name = pick.get("name", {}).get("common", "Unknown")
    capital_list = pick.get("capital") or []
    capital = capital_list[0] if capital_list else "—"
    population = f"{pick.get('population', 0):,}"
    region = pick.get("region", "—")
    subregion = pick.get("subregion", "")
    region_full = f"{region} / {subregion}" if subregion else region
    languages = ", ".join(pick.get("languages", {}).values()) or "—"

    currencies_dict = pick.get("currencies", {}) or {}
    currencies = ", ".join(
        f"{v.get('name', '')} ({k})" for k, v in currencies_dict.items()
    ) or "—"
    area_val = pick.get("area")
    area = f"{area_val:,.0f} km²" if isinstance(area_val, (int, float)) else "—"

    flag_url = pick.get("flags", {}).get("png") or pick.get("flags", {}).get("svg")

    result = {
        "name": name,
        "capital": capital,
        "population": population,
        "region": region_full,
        "languages": languages,
        "currencies": currencies,
        "area": area,
        "flag_url": flag_url,
        "photo_url": None,
        "photo_credit": None,
    }

    # Optional landscape photo via Unsplash
    if unsplash_access_key:
        try:
            photo_r = requests.get(
                "https://api.unsplash.com/search/photos",
                params={
                    "query": name,
                    "orientation": "landscape",
                    "per_page": 3,
                    "content_filter": "high",
                },
                headers={"Authorization": f"Client-ID {unsplash_access_key}"},
                timeout=timeout,
            )
            photo_r.raise_for_status()
            photos = photo_r.json().get("results", [])
            if photos:
                # Use day-of-year to pick among top 3 so it varies even if the
                # same country repeats on a future rotation
                p = photos[today.timetuple().tm_yday % len(photos)]
                result["photo_url"] = p.get("urls", {}).get("regular")
                user = p.get("user", {})
                result["photo_credit"] = f"Photo by {user.get('name', 'Unsplash')} on Unsplash"
        except Exception:
            pass

    return result


# ---------------------------------------------------------------------------
# HTML renderer — produces a single HTML string to splice into the email body
# ---------------------------------------------------------------------------

def render_extras_html(joke=None, fact=None, word=None, country=None):
    """
    Build the HTML for the 4 new sections. Any argument that is None is skipped.
    Style matches the inline-CSS pattern used by email clients (no <style> tag).
    """
    esc = _html.escape
    blocks = []

    # --- Joke ---
    if joke:
        blocks.append(f"""
<div style="margin:24px 0; padding:16px; background:#fffbea; border-left:4px solid #f59e0b; border-radius:4px;">
  <div style="font-size:11px; font-weight:700; letter-spacing:0.1em; color:#92400e; text-transform:uppercase;">Joke of the Day</div>
  <p style="margin:10px 0 4px; font-size:15px; color:#111; line-height:1.45;">{esc(joke.get('setup',''))}</p>
  <p style="margin:0; font-size:15px; color:#111; font-weight:600; line-height:1.45;">{esc(joke.get('punchline',''))}</p>
</div>""")

    # --- Fun Fact ---
    if fact:
        blocks.append(f"""
<div style="margin:24px 0; padding:16px; background:#eef2ff; border-left:4px solid #6366f1; border-radius:4px;">
  <div style="font-size:11px; font-weight:700; letter-spacing:0.1em; color:#3730a3; text-transform:uppercase;">Fun Fact of the Day</div>
  <p style="margin:10px 0 0; font-size:15px; color:#111; line-height:1.5;">{esc(fact)}</p>
</div>""")

    # --- Word of the Day ---
    if word:
        blocks.append(f"""
<div style="margin:24px 0; padding:16px; background:#ecfdf5; border-left:4px solid #10b981; border-radius:4px;">
  <div style="font-size:11px; font-weight:700; letter-spacing:0.1em; color:#065f46; text-transform:uppercase;">Word of the Day</div>
  <p style="margin:10px 0 6px; font-size:20px; font-weight:700; color:#111;">
    {esc(word.get('word',''))}
    <span style="font-size:13px; font-weight:400; color:#666; font-style:italic;">({esc(word.get('pos',''))})</span>
  </p>
  <p style="margin:0 0 8px; font-size:14px; color:#222; line-height:1.5;">{esc(word.get('definition',''))}</p>
  <p style="margin:0; font-size:13px; color:#555; font-style:italic; line-height:1.5;">&ldquo;{esc(word.get('example',''))}&rdquo;</p>
</div>""")

    # --- Country of the Day ---
    if country:
        photo_html = ""
        if country.get("photo_url"):
            photo_html = f"""
  <img src="{esc(country['photo_url'])}" alt="{esc(country['name'])}" style="width:100%; max-height:280px; object-fit:cover; border-radius:6px; display:block; margin-bottom:6px;" />
  <div style="font-size:11px; color:#777; margin-bottom:12px;">{esc(country.get('photo_credit') or '')}</div>"""

        flag_img = ""
        if country.get("flag_url"):
            flag_img = f'<img src="{esc(country["flag_url"])}" alt="flag" style="width:48px; height:auto; border:1px solid #ddd; vertical-align:middle; margin-right:10px;" />'

        blocks.append(f"""
<div style="margin:24px 0; padding:16px; background:#fef2f2; border-left:4px solid #dc2626; border-radius:4px;">
  <div style="font-size:11px; font-weight:700; letter-spacing:0.1em; color:#991b1b; text-transform:uppercase;">Country of the Day</div>
  <div style="margin:10px 0 12px;">
    {flag_img}<span style="font-size:22px; font-weight:700; color:#111; vertical-align:middle;">{esc(country['name'])}</span>
  </div>{photo_html}
  <table style="font-size:14px; color:#222; border-collapse:collapse; width:100%;">
    <tr><td style="padding:4px 10px 4px 0; color:#666; width:130px;">Capital</td><td>{esc(country['capital'])}</td></tr>
    <tr><td style="padding:4px 10px 4px 0; color:#666;">Population</td><td>{esc(country['population'])}</td></tr>
    <tr><td style="padding:4px 10px 4px 0; color:#666;">Region</td><td>{esc(country['region'])}</td></tr>
    <tr><td style="padding:4px 10px 4px 0; color:#666;">Languages</td><td>{esc(country['languages'])}</td></tr>
    <tr><td style="padding:4px 10px 4px 0; color:#666;">Currency</td><td>{esc(country['currencies'])}</td></tr>
    <tr><td style="padding:4px 10px 4px 0; color:#666;">Area</td><td>{esc(country['area'])}</td></tr>
  </table>
</div>""")

    return "\n".join(blocks)


# ---------------------------------------------------------------------------
# Convenience: build all four at once
# ---------------------------------------------------------------------------

def build_extras_html(unsplash_access_key=None):
    """One call — fetch all four sections and return the merged HTML string."""
    joke = get_joke()
    fact = get_fun_fact()
    word = get_word_of_the_day()
    country = get_country_of_the_day(unsplash_access_key=unsplash_access_key)
    return render_extras_html(joke=joke, fact=fact, word=word, country=country)


if __name__ == "__main__":
    # Quick smoke test when run directly: `python3 extras.py`
    import json
    print("Joke:", json.dumps(get_joke(), indent=2))
    print("Fact:", get_fun_fact())
    print("Word:", json.dumps(get_word_of_the_day(), indent=2))
    print("Country:", json.dumps(get_country_of_the_day(), indent=2, default=str))
