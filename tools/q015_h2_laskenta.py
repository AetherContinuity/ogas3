"""Q-015 H2: kuvaileva haarukka. Parametrit q015.md § 5 (kirjattu commitissa d5bb537 ennen laskentaa)."""
import json, os

K_EUR = 0.8 * 5.2e9
WACC = (0.047, 0.052, 0.059)
PITO = (40, 50)
KUORMATTA = (0.25, 0.5, 0.75)
E_MWH = 84.6e6
MAKSUT_EUR = 2 * 277e6


def annuiteetti(k, r, n):
    return k * r / (1 - (1 + r) ** -n)


def laske():
    rivit = []
    for n in PITO:
        for r in WACC:
            a = annuiteetti(K_EUR, r, n)
            for u in KUORMATTA:
                c = a * u
                rivit.append({"pito_v": n, "wacc": r, "kuormatta": u, "annuiteetti_meur": round(a / 1e6, 1),
                              "kuormatta_meur_v": round(c / 1e6, 1), "eur_per_mwh": round(c / E_MWH, 2),
                              "osuus_maksuista": round(c / MAKSUT_EUR, 3)})
    return rivit


if __name__ == "__main__":
    r = laske()
    os.makedirs("data/q015", exist_ok=True)
    json.dump({"skeema": "q015-h2-haarukka/1", "parametrit_commit": "d5bb537", "rivit": r},
              open("data/q015/h2-haarukka.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for x in r:
        print(x["pito_v"], x["wacc"], x["kuormatta"], x["annuiteetti_meur"], x["kuormatta_meur_v"], x["eur_per_mwh"], x["osuus_maksuista"])
