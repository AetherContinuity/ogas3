# Q-015 — poikkeama 1: "lähes 5 GW (elokuu 2026)" on lähteellinen

**15.12.2026** · kirjattu ennen H1:n ensimmäistä mittauspistettä (tilinpäätöstiedote 2026, odotettu 2/2027) ·
ei muuta H1:tä, H2:ta, koodia (`tools/q015.py`) eikä testejä.

## Syy

Q-015 § 3 (lukittu 14.12.2026) toteaa: "Korjaus 14.12.2026: aiempi 'lähes 5 GW (elokuu 2026)' oli lähteetön."
Luku on lähteellinen. Fingrid, *Sähkön tuotannon ja kulutuksen kehitysnäkymät, Fingridin ennuste Q3/2026* (syyskuu 2026), s. 3:

> "Elokuun puoliväliin 2026 mennessä liittymissopimuksen tehneiden datakeskushankkeiden suunniteltu lopullinen
> kokonaislaajuus [...] yhteensä lähes 5 gigawattia (nimellisteho)."

Alaviite 2: luku sisältää jakeluverkkoon liittyvät hankkeet. Luettu 15.12.2026 (WebFetch, sanatarkka lause pyydetty;
PDF:ää ei tallennettu). Kirjattu myös ACI-Genon `tieto/INVESTOINNIT.md` § 5.1.

## Vaikutus

1. **H1 ei muutu.** H1:n parituksessa käytetään vain suomenkielisissä tiedotteissa julkaistuja arvoja; kehitysnäkymät
   ei ole tiedote. Elokuun luku ei siis ole H1:n mittausarvo eikä korvaa mitään.
2. **Määritelmät vaihtelevat mittauspisteittäin.** 30.6.2026 (puolivuosikatsaus): "yli kolme gigawattia", lause ei kerro,
   sisältyvätkö jakeluverkon hankkeet. 8/2026 (kehitysnäkymät) ja 10/2026 (tiedote "ruuhkautunut"): lähes 5 / yli 5 GW,
   jakeluverkko mukana. Hyppy 3 → 5 GW voi siksi olla osin määritelmän muutos eikä kasvua. H1:n tulosraportissa
   kirjataan kunkin mittauspisteen osoittajan lauseesta, mainitaanko jakeluverkko. Tämä on raportointia, ei päätössäännön
   muutos; R:n suunta R₀:aan nähden (kuvaileva) tulkitaan tämän varauksen kanssa.
3. **Kaavahuomio, ei muutosta.** Kehitysnäkymien lause käyttää muotoa "liittymissopimuksen tehneiden" (yksikkö), kun
   `KAAVA_SOP` odottaa muotoa "liittymissopimusten tehneiden". Jos tilinpäätöstiedote käyttää yksikkömuotoa, kiinteä
   kaava ei osu ja ennalta kirjattu varakaava (`VARA_SOP`) poimii arvon merkinnällä "laajennettu", kuten lukittu
   menettely sanoo.
