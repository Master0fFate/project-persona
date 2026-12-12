"""Reproducible sample of North Quay Print tickets."""

from random import Random


def cases():
    r = Random(95473)
    pick = r.choice

    def chance(percent):
        return r.randrange(100) < percent

    def image(kind, standard):
        scale = pick([50, 75, 100, 100, 100, 125, 150, 200])
        if standard:
            dpi = pick([300, 330, 400, 600]) if kind == "tone" else pick([1200, 2400])
        else:
            if kind == "tone":
                dpi = pick([72, 119, 120, 144, 150, 200, 239, 240, 260, 299, 300, 360])
            else:
                dpi = pick([300, 600, 799, 800, 900, 999, 1000, 1200, 2400])
        return {"kind": kind, "native": (dpi * scale + 99) // 100, "scale": scale}

    def ticket():
        standard = chance(30)
        binding = pick(["loose", "loose", "wire", "saddle", "perfect"])
        stock = pick(["silk", "silk", "gloss", "uncoated", "recycled"])
        if binding == "loose":
            size = pick([(900, 550), (1050, 1480), (1480, 2100), (2100, 2970),
                         (2100, 990), (2970, 4200), (3000, 4000), (4200, 5940)])
            pages = pick([1, 1, 2, 2, 4, 6, 8, 12])
            gsm = pick([80, 90, 100, 130, 150, 170, 200, 250, 300, 350])
        else:
            size = pick([(1050, 1480), (1200, 1800), (1480, 2100), (1500, 1500),
                         (1700, 2400), (2100, 2970), (2100, 2100)])
            gsm = pick([80, 90, 100, 115, 120, 130, 150, 170, 200])
            if binding == "saddle":
                pages = pick([4, 8, 12, 16, 20, 24, 28, 32, 40, 48, 56, 64, 80, 96])
            elif binding == "perfect":
                pages = pick([24, 32, 40, 48, 64, 80, 100, 128, 144, 192, 256, 320, 400, 512, 640])
            else:
                pages = pick([16, 24, 32, 40, 48, 56, 60, 64, 72, 80, 96, 112, 128, 160, 192, 240])
        if not standard:
            if chance(35):
                pages = max(1, pages + pick([-2, -1, 1, 2, 3]))
            if chance(20):
                size = pick([(700, 1000), (699, 999), (1000, 1000), (960, 4210),
                             (1490, 2100), (1750, 2500), (2100, 3000), (2250, 3200),
                             (2450, 3450), (3040, 4300), (2970, 4200), (3000, 4000)])
            if chance(28):
                size = tuple(x + pick([-10, -5, -1, 0, 1, 5, 10]) for x in size)
            if chance(15):
                size = size[::-1]
        box = list(size)
        if not standard and chance(52):
            box[pick([0, 1])] += pick([-1, 1]) * pick([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        bleed = [pick([30, 40, 50])] * 4
        clear = [pick([60, 80, 100])] * 4
        if binding == "wire":
            clear[0] = pick([120, 130, 140, 150, 160])
        elif binding == "perfect":
            clear[0] = pick([80, 90, 100, 110, 150])
        if not standard:
            for i in range(4):
                if chance(30):
                    bleed[i] = pick([0, 10, 20, 29, 30, 35, 39, 40, 50])
                if chance(32):
                    clear[i] = pick([30, 39, 40, 41, 45, 50, 55, 60, 70, 80])
        duplex = pages > 1 and (standard or chance(85))
        copies = pick([20, 50, 100, 200, 250, 500, 749, 750, 751, 800, 1000, 2500, 5000])
        cmyk = [40, 45, 50, 90]
        if not standard and chance(50):
            total = pick([240, 250, 260, 270, 280, 300, 320, 330]) + pick([-1, 0, 0, 1, 5])
            cmyk = [total // 4] * 3 + [total - 3 * (total // 4)]
            for j in range(3):
                delta = r.randint(-5, 5)
                cmyk[j] += delta
                cmyk[3] -= delta
        images = [image(pick(["tone", "tone", "line"]), standard or chance(50))
                  for _ in range(pick([0, 1, 1, 2, 2, 3, 4]))]
        finish = "none" if standard else pick(["none", "none", "none", "matt_film",
                                                "gloss_film", "spot_uv"])
        return {
            "trim": list(size), "trim_box": box, "edge_ink": [chance(75) for _ in range(4)],
            "bleed": bleed, "safe": clear, "border": chance(30),
            "border_width": pick([20, 30, 39, 40, 45, 60, 80]),
            "binding": binding, "pages": pages, "copies": copies,
            "duplex": duplex, "allow_blanks": chance(60), "stock": stock, "gsm": gsm,
            "finish": finish, "varnish_gap": pick([10, 19, 20, 25, 30, 49, 50, 55, 75]),
            "score_layer": chance(55), "die_cut": not standard and chance(18),
            "knife_gap": pick([20, 30, 34, 35, 36, 40, 50]),
            "spot_inks": pick([0, 0, 0, 0, 1, 2]), "cmyk": cmyk, "images": images,
        }

    jobs = [ticket() for _ in range(2160)]
    r.shuffle(jobs)
    return jobs
