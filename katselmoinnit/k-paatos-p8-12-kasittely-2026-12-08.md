# K-PÄÄTÖS p8–p12 -katselmointien käsittely (8.12.2026)

Katselmoinnit: `k-paatos-p8-12-varasto-vastaus-2026-12-08.md` (ajo 48137444241) ja `k-paatos-p10-11-hankeyhtio-vastaus-2026-12-08.md` (ajo 48137516161), Kimi K3.1 Pro, max. Katselmointi on lausunto, ei mittaus. Jokainen löydös on tarkistettu koodia ja dataa vasten. Diagnoosiajot on tehty jälkikäteen, eivätkä ne muuta lukittuja tuloksia.

**A-luokan löydöksiä ei tullut kummastakaan katselmoinnista.**

## Varasto (p8, K-TALVI v0.4)

| # | Löydös | Tarkistus | Ratkaisu |
|---|---|---|---|
| B1 | v08: alkuvaraston arvostus, ero S(v1−v0) | Diagnoosi: Light 1, 2024/2025, q 10/25/40 %: v1 > v0 kaikissa, ero 0,001–0,012 M€/v. Suunta on P7:ää vastaan, joten virhe on konservatiivinen. | Merkityksetön. Kirjataan. |
| B2 | v12: alkuvarasto arvostetaan LNG-hintaan myös oma-10MW-tapauksessa | Diagnoosi: alkuarvo = PtX-jälleenhankintahinta (q 60 %). Oma 10 MW, LNG poikki: kalleimpien tuntien sähkö, palvellut tunnit ja varaston minimi täsmälleen samat kaikissa neljässä yhdistelmässä. T7 ei muutu. | Merkityksetön tälle tulokselle. Kirjataan. |
| C3 | q-pyyhkäisy muuttaa samalla alkuarvoa ja ajoa | Pitää paikkansa | Poikkeaman 8 havainnon 5 kausaalitulkinta lievennetään: q-tulos on ajosäännön kokonaisvaikutus. |
| C4 | LNG täydennetään ennen hankeyhtiötä | Pitää paikkansa, tulosraportti kertoo saman | Ei muutosta. |
| C5 | PtX-ketjun FOM/VOM puuttuu | Pitää paikkansa (`v04.py:212–225`) | Puute suosii P7:ää, joten johtopäätös "oma PtX ei kannata" vahvistuu. Kirjataan rajaukseksi. |
| C6 | "E-metaanin hinta 11–25 €/MWh" on varaston sähköperustainen kirjanpitoarvo ilman pääomaa | Pitää paikkansa | Sanamuoto korjataan. Ostokaasun 65–75 €/MWh koskee low-kulmaa ja perusvuosia. |
| C7 | Palveluosuus 56–68 %, ei 55–68 %; syksyn ja toisen talven vaikutus ajamatta | Pitää paikkansa (58,8 / 65,8 / 56,4 / 68,5 %) | Luku korjataan. Vastafaktuaalit merkitään ajamattomiksi. |
| – | `v10.fossil_gas` sisältää kaasuveron? | Ei sisällä: putkikaasu + LNG-lisä + EUA (`v10.py:42–44`). v12 lisää veron kerran. | Ei virhettä. |

## Hankeyhtiö (p10–p11)

| # | Löydös | Tarkistus | Ratkaisu |
|---|---|---|---|
| B1 | SPV:n ajotunnit `<=`-kynnyksellä voivat ylittää q:n tasahinnoilla | Data: 3 514–3 515 h (q 40 %) ja 5 271–5 272 h (q 60 %) 8 784:stä. Ylitys on enintään 2 h. | Ei vaikutusta. |
| B2 | VolagHy 640 GWh / 8 760 karkausvuodella → 641,75 GWh | Pitää paikkansa (sarja 2024 = 8 784 h) | +0,27 %, enintään 0,04 M€. Kirjataan. |
| C3 | Kääntöhinta 25–62 €/MWh on osin ekstrapolaatio | Pitää paikkansa. Kustannus on h:n suhteen täsmälleen lineaarinen (h ei vaikuta ajoon), joten ekstrapolaatio pätee mallin sisällä. | Raporttiin merkintä: yli 25 €/MWh on lineaarinen ekstrapolaatio. |
| C4 | 37–48 % voi sisältää perushylkäyksen | Tarkistettu: osuus laskettiin toimitetun lämmön erotuksena, 1 − toimitettu(täysi) / toimitettu(VolagHy pois), eli ennakkokirjatulla mittarilla. | Ei virhettä. |
| – | Vastaanottojärjestys selittää lähes koko 37–48 %:n menetyksen; vaikutus KE:n kustannukseen enintään noin 0,9 M€/v | Päättely on koodin mukainen | Havainto "VolagHy vie hankeyhtiöltä 37–48 %" muotoillaan allokaatiotulokseksi: kesän ylitarjonta on todellinen, mutta kumpi toimittaja kärsii, on sopimuskysymys. VolagHyn 5–31 M€/v pudotushinta ei riipu tästä. |

## Johtopäätös

Katselmointi ei löytänyt virhettä, joka kääntäisi poikkeamien 8–12 päähavainnot. Kaksi B-luokan kirjanpitohuomiota tarkistettiin diagnoosiajoilla, eikä kummankaan vaikutus ole olennainen. Muutettavaksi jäävät raporttien sanamuodot: e-metaanin hinta, palveluosuus, kääntöhinnan ekstrapolaatio ja kilpailuhavainnon muotoilu. Tämä tehdään ACI-Genon README:n § 18:aan.
