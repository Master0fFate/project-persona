"""North Quay Print • preflight for one production ticket."""

_BULK = {"silk": 85, "gloss": 77, "uncoated": 122, "recycled": 138}
_INK_LIMIT = {"silk": 320, "gloss": 330, "uncoated": 280, "recycled": 260}


def _ceil(n, d):
    return (n + d - 1) // d


def evaluate(case):
    errors, holds = [], []
    w, h = case["trim"]
    actual_w, actual_h = case["trim_box"]
    stock = case["stock"]
    coated = stock in ("silk", "gloss")
    gsm = case["gsm"]
    pages = case["pages"]
    copies = case["copies"]
    bind = case["binding"]
    finish = case["finish"]
    stitched = bind == "saddle"
    glued = bind == "perfect"
    drilled = bind == "wire"
    film = finish in ("matt_film", "gloss_film")
    offset = copies > 750 or case["spot_inks"] > 0
    sides = 2 if case["duplex"] else 1
    press = "offset" if offset else "digital"

    # File geometry, in tenths of a millimetre.
    tolerance = 3 if case["border"] else (5 if offset else 8)
    if max(abs(w - actual_w), abs(h - actual_h)) > tolerance:
        errors.append("trim_box")
    if min(w, h) < 700:
        errors.append("small_trim")
    if case["border"] and case["border_width"] < 40:
        holds.append("border_drift")

    # Page groups are complete even on a ticket that needs a correction.
    if (stitched or glued) and sides == 1:
        errors.append("needs_duplex")
    group = 4 if stitched or (glued and offset) else sides
    padded = _ceil(pages, group) * group
    blanks = padded - pages
    if blanks:
        if case["allow_blanks"]:
            holds.append("confirm_blanks")
        else:
            errors.append("page_group")
    leaves = padded // (2 if stitched or glued else sides)
    gauge = _ceil(gsm * _BULK[stock], 100)
    block = _ceil(leaves * gauge, 100)
    creep, wire, spine = 0, 0, 0
    if stitched:
        sections = padded // 4
        creep = _ceil((sections - 1) * gauge, 100)
        if padded < 8 or block > 60:
            errors.append("saddle_capacity")
        elif block >= 50:
            holds.append("saddle_sample")
    elif glued:
        spine = block + 5
        if block < 30 or block > 480:
            errors.append("glue_capacity")
        if coated and gsm >= 170:
            holds.append("pull_test")
    elif drilled:
        for capacity, diameter in ((30, 48), (50, 64), (75, 80), (95, 110),
                                   (125, 143), (160, 191), (220, 254)):
            if block <= capacity:
                wire = diameter
                break
        if wire == 0:
            errors.append("wire_capacity")
        if h < 1000 or h > 4200:
            errors.append("punch_length")

    # Normalized edges run from the binding edge clockwise.
    bleed_min = 40 if case["die_cut"] else 30
    inside = 120 if drilled else (80 if glued else 40)
    clear = [inside, 40, 40 + creep, 40]
    if glued and spine >= 180:
        clear[0] += 20
    if drilled and wire >= 191:
        clear[0] += 15
    for i, edge in enumerate(("inside", "head", "outside", "foot")):
        required = 0 if stitched and i == 0 else bleed_min
        if case["edge_ink"][i] and case["bleed"][i] < required:
            errors.append("bleed_" + edge)
        if case["safe"][i] < clear[i]:
            errors.append("live_" + edge)

    # Worst effective resolution of each supplied image class.
    large = w * h >= 12000000 and bind == "loose"
    worst = {}
    for image in case["images"]:
        kind = image["kind"]
        dpi = image["native"] * 100 // image["scale"]
        worst[kind] = min(dpi, worst.get(kind, dpi))
    for kind in sorted(worst):
        target = 1000 if kind == "line" else (150 if large else 300)
        if worst[kind] * 5 < target * 4:
            errors.append("resolution_" + kind)
        elif worst[kind] < target:
            holds.append("resolution_" + kind)
    limit = _INK_LIMIT[stock] - (10 if sides == 2 and gsm < 100 else 0)
    if sum(case["cmyk"]) > limit:
        errors.append("ink_limit")
    if case["spot_inks"] == 2 and finish == "spot_uv":
        holds.append("second_pass")

    # Finishing desk.
    if film and (gsm < 150 or stock == "recycled"):
        errors.append("film_stock")
    if film and sides == 1 and gsm < 250:
        holds.append("curl")
    if finish == "spot_uv":
        if not coated or gsm < 170:
            errors.append("uv_stock")
        if case["varnish_gap"] < (50 if glued else 20):
            errors.append("uv_clearance")
    score = stitched and (gsm > 150 or film)
    if score and not case["score_layer"]:
        holds.append("missing_score")
    if case["die_cut"]:
        if case["knife_gap"] < 35:
            errors.append("knife_clearance")
        if drilled or glued:
            holds.append("binding_jig")

    # Long-grain stock. A rotated panel places its spine across the grain.
    sheet_w, sheet_h = (5200, 7200) if offset else (3200, 4500)
    usable_w = sheet_w - 100
    usable_h = sheet_h - (220 if offset else 140)
    if case["spot_inks"]:
        usable_h -= 100
    panel_w = (2 * w if stitched else w) + 2 * bleed_min
    panel_h = h + 2 * bleed_min
    gap = 30 if case["die_cut"] else 0
    straight = ((usable_w + gap) // (panel_w + gap)
                * ((usable_h + gap) // (panel_h + gap)))
    turned = ((usable_w + gap) // (panel_h + gap)
              * ((usable_h + gap) // (panel_w + gap)))
    locked = glued or (stitched and (gsm >= 130 or coated))
    if locked:
        turned = 0
    up = max(straight, turned)
    orientation = "turned" if turned > straight else "straight"
    if not up:
        errors.append("sheet_size")
        orientation = None
    elif orientation == "turned" and stitched:
        holds.append("grain_sample")

    # Production estimate includes press setup for each form.
    panels = padded // 4 if stitched else leaves
    net = setup = waste = total = None
    if up:
        forms = _ceil(panels, up)
        net = _ceil(copies * panels, up)
        setup = forms * (65 + 12 * case["spot_inks"] if offset else 4)
        rate = 25 if offset else 12
        if film or finish == "spot_uv":
            rate += 15
        if case["die_cut"]:
            rate += 20
        waste = _ceil(net * rate, 1000)
        total = net + setup + waste

    return {
        "status": "stop" if errors else ("review" if holds else "release"),
        "errors": errors,
        "holds": holds,
        "press": press,
        "blanks": blanks,
        "block": block if bind != "loose" else None,
        "creep": creep,
        "wire": wire,
        "spine": spine,
        "dpi": worst,
        "up": up,
        "orientation": orientation,
        "net": net,
        "setup": setup,
        "waste": waste,
        "sheets": total,
    }
