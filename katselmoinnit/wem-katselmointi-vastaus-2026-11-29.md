# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/wem-katselmointi-pyynto.txt",
 "pyynto_sha256": "2db0e47acbb1624d300c1d32c63b970ced7ddfc01d890c1c17701737182a48f1",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-11-29T20:31:29+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 139361,
  "completion_tokens": 47122,
  "total_tokens": 186483,
  "completion_tokens_details": {
   "reasoning_tokens": 38867
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 139264
  }
 },
 "hinta_usd": 0.7499
}
```

Katselmointi perustuu vain annettuun tiedostoon. En voi varmistaa proxyjen todellisia vastausmuotoja, datasettien resoluutioita tai backtest-JSON:n sisältöä; näihin liittyvät löydökset on kirjoitettu ehdoiksi. En arvioi EPP v3:n painoja tai luokkarajoja muutettavaksi.

## Löydökset

1. **[B] Synteettinen data voi edelleen päätyä “Live”-tilaan ilman virhettä — rivit 3212–3247, 3453–3493, 3517–3533.** Jos `cRows` ja `pRows` ovat epätyhjiä, mutta `mergeData()` ei tuota yhteisiä tunteja tai mikään piste ei osuu `buildW168()`-ikkunaan, `buildW168()` palauttaa `generateSynthetic(W)`. Tämän jälkeen `else`-haara asettaa ehdottomasti tilan **Live**. Koska synteettisessä datassa on 168 riviä ja kaikki kerros- sekä lämpötilakentät, status voi näyttää myös 168 h layer- ja lämpötiladataa. Jälkitarkistus `isReal` korjaa vain suunnan *demo → live*, ei *live → demo*.

2. **[B] Demodata saa osioissa vastakkaisia “live”-merkintöjä — rivit 843, 1062, 3453–3458, 4000–4003, 4232–4234, 4384–4388, 4622–4638.** Kun päähaku epäonnistuu, `renderStructural()` laskee “Nykytila — LIVE-HAVAINTO” -kortin synteettisestä datasta. Backtestin `current`-rivi merkitään aina `dataQuality: 'live'`, vaikka `rawData` olisi synteettistä. §12:n CEB lasketaan samasta datasta ilman `synthetic`-tarkistusta, ja EPP-trendin alateksti väittää “Laskettu Fingrid-datasta”. Yläpalkin Demo-merkintä ei korjaa näitä paikallisia virhemerkintöjä.

3. **[B] Yksiakin yhteinen tunti riittää Live-EPP:lle ja kolmelle samalle “ikkunalle” — rivit 2109–2110, 2377–2382, 3459–3493.** Live-polulla ei ole vähimmäiskattavuusvaatimusta. Jos `buildW168()` palauttaa esimerkiksi yhden pisteen, `calcWindow()` hyväksyy sen ja W24, W72 sekä W168 lasketaan samasta yhdestä havainnosta. Status näyttää silti “Tila: Live”, eikä EPP:n vieressä ole kattavuusvaroitusta.

4. **[B] W24/W72/W168 ovat havaintomääriä, eivät välttämättä aikaikkunoita — rivit 2377–2382, 3212–3245, 3291–3293, 3355–3369.** `computeAll()` käyttää `slice(-24/-72/-168)`. Kun tunteja puuttuu, W24 voi live-datassa kattaa osan jopa koko 168 tunnin tarkkailujaksosta. Lisäksi haku päättyy `now−2h`:een ja puuttuvat tunnit vain jätetään pois, joten “viimeisin” ikkuna päättyy viimeiseen löytyvään mittaustuntiin; tätä päättymisaikaa ei näytetä. Tuntiaggregointi hyväksyy myös osittain katettuja tunteja ilman erillistä merkintää.

5. **[B] T₁₆₈ ja persistenssipreemio voivat yhdistää epäyhtenäisiä stressijaksoja — rivit 2150–2177, 2309–2314.** `spCluster` kasvattaa `run`-laskuria jokaisesta stressihavainnosta tarkistamatta havaintojen välistä aikaa. Jos välissä on puuttuvia tunteja, niiden yli muodostuu näennäisesti yhtäjaksoinen jakso. Näin ollen `t168`, Drift/Metastable/Jump-luokka ja EPP:n +0,05/+0,12-preemio voivat kasvaa virheellisesti.

6. **[B] Lämpötilojen ja Fingrid-tuntien kohdistus riippuu selaimen aikavyöhykkeestä — rivit 1991–2004, 2036–2044, 2045–2068, 3217.** Open-Meteo pyydetään aikavyöhykkeellä `Europe/Helsinki`, mutta palautettu paikallinen merkkijono luetaan `new Date(t)`:llä selaimen omassa aikavyöhykkeessä. Samalla `mergeData()` pyöristää `setMinutes()`-kutsulla *selaimen paikalliseen* tuntiin, kun taas `snapHour()` käyttää UTC:tä. Erityisesti muualla kuin Suomen aikavyöhykkeessä ja DST-siirtymissä lämpötilat voivat kohdistua vääriin tunteihin tai puuttua. Lisäksi kuukausi ja C_exp:n vuosi luetaan paikallisaikana (2120, 2197), miksi DP_s ja vuosidrifti voivat vaihdella käyttäjän sijainnin mukaan.

7. **[B] Osittainen asemahaku muuttaa lämpötilapainoja ilman varoitusta — rivit 2011–2033, 3442–3449, 3464–3489; painoväite rivillä 1306.** Jos yksi Open-Meteo-asema epäonnistuu, `Promise.allSettled()` hyväksyy loput ja painot normeerataan jäljellä olevien asemien kesken. Tällöin esimerkiksi 0,45/0,30/0,25-painot eivät enää päde. Virhettä ei lisätä `layerErrors`-listaan, ja status voi silti näyttää täyden määrän tunteja tekstillä “HKI/KUO/ROV”.

8. **[B] DP_t voidaan laskea hyvin niukasta tai osin puuttuvasta mallisyötteestä — rivit 1983–1986, 2181–2205.** W168:ssä kuusi lämpötilatuntia riittää: ehto on `tSlice.length >= Math.min(6, n * 0.3)`, eli vain 6/168 tunnista. Kulutus keskiarvoistetaan koko ikkunasta, mutta lämpötila vain saatavilla olevilta tunneilta. Jos tuulidata puuttuu kokonaan, C_exp:n tuulitermi asetetaan hiljaa nollaan (`flex = 0`), mikä laskee odotettua kulutusta ja voi nostaa DP_t:tä. Jos tuulidata on osittaista, vain sen saatavilla olevien tuntien keskiarvo yleistetään koko ikkunaan.

9. **[B] EPP- ja DP-fallbackit eivät näy päälukujen yhteydessä — rivit 969, 2211, 2297–2320, 2585–2592, 2716–2718, 2740–2742.** Kerrosten riittämättömyys vaihtaa EPP:n v3:sta fallback-kaavaan, jossa FS/WR korvautuu DC/NIR:llä. Se ei ole §02:n kuvauksen “sama ilman FS/WR”, vaan eri kaava; positiivisessa import-gapissa `(1−dc)` ja `nir` ovat käytännössä sama suure. Myös DP_t voi vaihtua DP_s:ään. `eppMode` jää näyttämättä, koska HTML:ssä ei ole `pgMode`-elementtiä, ja staattinen EPP-kaavateksti pysyy v3+T+P:nä.

10. **[B] FS ja WR on laskettu eri havaintokokoelmien osoittajasta ja nimittäjästä — rivit 2209–2217, 2233–2240, 2264–2266, 2295–2297.** FS:n `avgNuc` ja `avgHyd` lasketaan `lSlice`:sta, mutta `avgC` koko ikkunasta. WR:ssä `avgWnd` voi tulla koko ikkunasta, kun taas `avgPl` tulee `lSlice`:sta. Puuttuvat kerrostunnit voivat siten vääristää molempia ja niistä laskettavaa EPP:tä. Koodin oma FS-diagnostiikka tunnistaa tämän ongelman riveillä 2273–2279.

11. **[B] Päänäkymään voi jäädä edellisen haun arvoja uuden haun aikaleimalla — rivit 2616–2618, 2633–2652, 2861–2871, 3462, 3758–3808.** Monet kirjoitukset tehdään vain, jos uusi arvo ei ole null: vanhat lämpötilat, ydin-/tuulivoimaluvut, ECI-kortit ja §11:n arvot jäävät silloin näkyviin. CFE päivitetään vain onnistuneen päädatan haaraan; myöhempi epäonnistunut haku jättää edellisen CFE-tuloksen koskemattomaksi. Samaan aikaan “Päivitys” ja “Päivitetty” kertovat uuden haun kellonajan, eivät näiden arvojen mittausaikaa.

12. **[B] §12/§14/§16/§17:n virhe- ja tyhjätulospolut jättävät vanhaa dataa näkyviin — rivit 4669–4762, 4847–4896, 4907–4988, 5272–5274, 5501–5503, 5610–5612.** Esimerkiksi `r.ok === false` tai tyhjä DS 245 -vastaus ei päivitä kortteja lainkaan. Taajuuden/shortage-statuksen catch kirjoittaa “ladataan…”, vaikka haku on jo päättynyt virheeseen. RP-virheessä vanhat `window.__rpMargin`, graafi, vyöhykkeet ja note jäävät jäljelle; XB- ja BESS-virheissä vanhat selitetekstit jäävät. §01:n CORRECTION voi näin esittää vanhaa W72-minimiä ilman aikaleimaa.

13. **[B] RP_margin voi perustua tuntemattoman pieneen tai väärään aikaleimajoukkoon — rivit 5243–5271, 5277–5325.** Kaikki viisi sarjaa haetaan `size=400`:lla, eikä kattavuutta tarkisteta. Jos jokin sarja on tiheämpiresoluutioinen kuin 15 min, 72 tuntia ei mahdu hakuun. DS 373:n ja DS 342:n rivit liitetään vain täsmälleen samalla `startTime`-arvolla; resoluutio- tai aikaleimaeroja ei kohdenneta. Kortilla ja §01:ssä ei näytetä `marg.length`-arvoa, joten yhdenkin parin minimum voi näyttää koko W72:n minimalta. Myös kaavion aikajärjestys perustuu proxyn palautusjärjestykseen, ei lajitteluun (5117–5119).

14. **[A] “SE1→FI fyysinen siirto W72” -kuvaaja piirtää enintään 24 tuntia — rivit 558, 4757–4760.** Haun jälkeen piirtoon annetaan `(j.data||[]).slice(0,96)`. Osion omassa tekstissä DS 60 on 15 minuutin sarja, joten 96 pistettä on 24 tuntia, ei 72. Samaan aikaan `s12ChartNote` ilmoittaa koko haun `n`- ja keskiarvon, mikä vahvistaa vaikutelman koko W72:n esittämisestä.

15. **[B] CEB:n MWh-arvo ei aina vastaa 72 tunnin energiamäärää — rivit 4630–4638.** Koodi laskee `rawData.length >= 72` -ehdolla viimeiset 72 *havaintoa* ja summaa niiden MW-arvot MWh:na. Jos tunteja puuttuu, nämä havainnot eivät kata 72 tunnin aikaa eivätkä havainnon MW-arvot välttämättä edusta täyttä tuntia. Arvo voidaan lisäksi laskea kohdan 2 mukaisesta synteettisestä datasta ja arkistoida datalogiin.

16. **[B] DS 245:n resoluutiopäätelmä sekoittaa datan kattavuuden resoluutioon — rivit 4935–4957.** `stepMinFromWindow = round(4320 / vals.length)` olettaa, että pisteet kattavat koko 72 tunnin ikkunan. Jos vastaus sisältää vain osan ikkunasta, esimerkiksi 15 minuutin dataa 24 tunnilta, kaava päätellee resoluutioksi 45 minuuttia. `lowH` voi tällöin olla moninkertainen, vaikka tunnistus esitetään nimenomaan aikaleimoista riippumattomana varmistuksena.

17. **[B] Nordic-WR ja viikkohinta hyväksyvät osittaiset “W168”-ikkunat ilman kattavuusnäyttöä — rivit 1474–1490, 1498–1521, 1551–1570.** Nordic-WR:n W168 lasketaan viimeisimmän havainnon ympäriltä tarkistamatta, ulottuuko sarja pyydetyn 168 tunnin alkuun. FI:n ja SE1:n `endT` voivat myös olla eri, vaikka niiden W24-arvot summataan yhteen. Viikkohinnassa aikaleimat heitetään kokonaan pois: kaikki pisteet lasketaan keskiarvoon ilman deduplikointia tai viikon kattavuuden tarkistusta. Virheessä `lastWeekPriceMean` jää edelliseen arvoon ja voi päätyä §12:n lokiin.

18. **[B] BCI:n prosentti voi perustua hyvin pieneen hintaparijoukkoon — rivit 4719–4735, 4737–4760.** `bciBound` lasketaan kaikista löytyvistä FI/SE1-aikaleimapareista ilman vähimmäismäärää tai 72 tunnin kattavuuden vaatimusta. Kortin “sitovien tuntien osuus” on todellisuudessa parien osuus; se vastaa tuntiosuutta vain riittävän yhtenäisessä aineistossa. Näytetty `n=` koskee DS 60 -siirtopisteitä, ei BCI:n hintapareja, joten käyttäjä ei näe BCI:n otoskokoa.

19. **[B] §16:n bruttolaskenta ei mittaa ikkunan kokonaisvirtausta; tyhjäkin aineisto tuottaa netonollan — rivit 5506–5518, 5541–5555.** `tuonti` ja `vienti` lasketaan rajojen *W24-keskiarvojen* etumerkeistä, ei tuntikohtaisista suunnanvaihdoista. “Bruttovirta”-suhteessa osoittajana on vain tuonti, ei tuonnin ja viennin summa. Näin suhde voi olla väärä jo yksinkertaisessa tuonti+vienti-tilanteessa. Jos yhteisiä tunteja on nolla, kaikki rajakortit ovat tyhjiä mutta NETTO näyttää 0 MW ja nettotuonnin 0 MW, vaikka laskentapohjaa ei ole.

20. **[B] Backtestin laskentaikkunaa ei varmisteta aikaleimoista — rivit 3858–3864, 4025–4027, 4231–4259.** `btRowsToData()` ei lajittele rivejä, ja laskenta käyttää `data.slice(0,168)` sen sijaan, että rivit rajattaisiin `window_end`:iin perustuen. Taulukon `pts` on koko `data.length`, ei välttämättä laskennassa käytetty määrä. Jos JSON sisältää ylimääräisiä tai epäjärjestyksessä olevia rivejä, myös stressiklusterit voivat muodostua väärin. Aineisto ei ole annettuna, joten en voi sanoa, toteutuuko tämä nykyisellä JSON:lla.

21. **[B] CHP-arvio ja mitattu CHP sekoittuvat kerroslaskuissa ilman johdonmukaista merkintää — rivit 2218–2240, 2341–2344, 2868–2871, 2929–2949, 4457–4487.** Puuttuessaan tai ylittäessään 2 000 MW CHP korvataan kuukausibaselinella, mutta `avgOth` lasketaan edelleen raakakentistä, joissa puuttuva CHP tulkitaan nollaksi. Siksi CHP-kortti, ECI semi, “Muu tuotanto” ja tuotantosumma eivät välttämättä muodosta yhtenäistä tasetta. “(arvio)” näkyy vain pienessä W24 CHP -merkinnässä; backtestin CHP-trendi käyttää `avgChp`-arvoa ilman `chpEstimated`-tietoa.

22. **[B] §03 lupaa aurinko- ja varastokerrokset, joita sille ei haeta — rivit 606, 627, 2041–2069, 2367–2370, 2818–2834.** `mergeData()` ei lisää `sol`- tai `bat`-kenttiä, joten `avgSol` ja `avgBat` ovat aina null. DS 248:a ei haeta lainkaan, ja §17:n DS 398/399 -haku ei välitä tuloksia §03:n `rawData`:han. Pinottu palkki näyttää nämä kerrokset nollina ja residuaali “Muu tuotanto” sisältää niiden mahdollisen tuotannon. Taulukon “—” on oikeampi, mutta se on ristiriidassa palkin ja osiotekstin kanssa.

23. **[A] Kerroskuvaajan CHP-jako kaukolämpöön ja teollisuuteen on keinotekoinen — rivit 2982–2996.** Kuvaajassa on vain yhdistetty `d.chp`. Kaukolämmöksi merkitään `min(chp, 300)` ja loput teollisuudeksi, ei mitattuja DS 201- ja DS 202-arvoja. Lisäksi kulutusviiva skaalataan oman `fullData`-joukkonsa indekseillä ja kerrokset `lData`-indekseillä (2999–3003), joten puuttuvien kerrostuntien yhteydessä viivat eivät enää kohdistu samoihin aikoihin.

24. **[B] Hinta/tuuli-osio voi ilmoittaa “Pearson r = NaN (positiivinen)” — rivit 1630–1658.** Jos hinta- ja tuulipisteitä on, mutta yhtään aikaleimaparia ei muodostu, `pearsonCorrelation([])` laskee nollalla jakamisia ja palauttaa NaN. Tulosta ei tarkisteta ennen `corrLabel`:n muodostamista; kaikki vertailut epäonnistuvat ja lopputulos on “positiivinen (poikkeaa odotetusta)”. Sama ongelma koskee yhtä tai muuten degeneroitunutta parijoukkoa.

25. **[B] §17:n W24-keskiarvot ja asennettu teho eivät ole aikalisävarmistettuja — rivit 5580–5603.** Purku ja lataus keskiarvoistetaan kaikista palautuneista riveistä erikseen, ilman yhteisiä tunteja tai 24 tunnin kattavuutta. Näytetty `n` on rivimäärä, ei tuntimäärä. DS 424:n arvo on ensimmäinen positiivinen arvo vastauksessa ilman aikaleiman tai järjestyksen tarkistusta; se on oikea vain, jos proxyn palautusjärjestys on oletettu. En voi varmistaa tätä järjestystä aineistosta.

26. **[B] Automaattipäivitykset voivat mennä päällekkäin ja vanhempi haku voi korvata uudemman — rivit 3262–3266, 3608, 4512–4523.** `setInterval(init, …)` ei tarkista, onko edellinen `init()` edelleen käynnissä. Hakuilla ei ole timeouttia, eikä refresh-painikkeen disablointi estä intervallia. Jos haut kestävät yli 30 minuuttia, vanhempi suoritus voi kirjoittaa `rawData`:n, statuksen ja kortit uudemman jälkeen sekä vapauttaa painikkeen kesken uudemman haun.

27. **[C] Näytetty C_exp-kaava ei vastaa laskentaa — rivit 1306, 1968–1987, 2716–2718.** Tekstin kaava käyttää `153·max(0,18−T)` kaikilla lämpötiloilla. Koodi vaihtaa alle −5 °C:n osaksi kulmakertoimen 76 ja lisää yli 22 °C:ssa jäähdytystermin `60·(T−22)`. Näistä jäähdytys puuttuu kaavasta kokonaan, ja kylmän puolen kaava on eri. Käyttäjä ei voi todentaa DP_t:tä tai `pgCexp`-arvoa sivulla annetulla kaavalla.

28. **[B] Skenaarion “DC C_exp:ssä” voi ohittaa ilmoitetun 13 500 MW katon — rivit 1986, 2111, 2197, 4373.** `expectedConsumption()` palauttaa jo `Math.min(TEMP_CEILING, …)`-rajoitetun arvon, minkä jälkeen `calcWindow()` lisää `cexpOffset` sen päälle. Siten viimeisen skenaariosarakkeen C_exp voi olla esimerkiksi 13 500 + 3 000 = 16 500 MW, vaikka mallin katoksi ilmoitetaan 13 500 MW.

29. **[B] SP-koodin kynnys ei ole täsmälleen tekstin “kulutus > 1,05 × tuotanto” — rivit 457–460, 1068, 2131–2132, 2728–2730.** Koodi käyttää `c−p > 0,05·c`, mikä vastaa ehtoa `c/p > 1,052631…`. Tekstin ehto `c > 1,05·p` olisi hieman alempi kynnys. Rajatapauksissa stressituntien määrä ja SP voivat siis poiketa tekstistä. Kaavion selite “gap > 5 % kulutuksesta” sen sijaan vastaa koodia, eli sivulla on kaksi eri täsmennystä.

30. **[B] §10:n CHP-skenaariotekstit eivät vastaa koodin kanavia — rivit 833–840, 886, 2233, 2257–2263, 2296, 4350–4373.** Teksti sanoo SP:n olevan ainoa todellinen kanava ja toisaalla CHP:n vähenemisen kasvattavan `(1−FS)`:ää. FS ei koodissa riipu CHP:stä lainkaan. Sen sijaan `calcWindowScenario()` muuttaa `d.p`:tä, mikä muuttaa SP:n lisäksi myös `avgPl`:n ja siten WR:n. CHP vaikuttaa siis EPP:hen sekä SP:n että WR:n kautta, ei pelkästään SP:n kautta. Jos `d.chp` puuttuu, tuotantoa ei muuteta lainkaan, vaikka arvioitu `avgChp` muuttuisi.

31. **[B/C] EPP-trendin alkupisteet eivät ole W24-arvoja, ja kaavateksti unohtaa preemion — rivit 1059–1062, 2309–2314, 2410–2415.** Ensimmäisille 23 pisteelle `rollingEPP()` käyttää 1–23 havainnon ikkunoita, vaikka teksti sanoo jokaisen pisteen olevan W24-EPP. Lisäksi trenditeksti esittää kaavan “v3+T” ilman persistenssipreemiota, mutta jokainen `calcWindow()` lisää preemion myös trendiin.

32. **[C] MD_proxy:n nimitys ja selitys ovat ristiriidassa laskennan kanssa — rivit 1110, 1155–1158, 2389–2406.** Osion teksti puhuu ensin spot-hinnan volatiliteetista ja kortin alaotsikko on “Hintavolatiliteetti (CV)”. Koodi laskee `stdG / meanC`, eli import-gapin keskihajonnan suhteessa keski kulutukseen. Se ei ole hinnan volatiliteetti eikä edes gapin oma variaatiokerroin `stdG/meanG`.

33. **[C] §07:n TRR-ohjeet ovat jääneet BCI:n korvaamisen jälkeen voimaan — rivit 565, 1297–1304.** §12 ja §07:n myöhempi teksti sanovat TRR:n nimittäjän kadonneen ja BCI:n korvanneen TRR:n 25.8.2026. Sama §07 kuitenkin edelleen puhuu mallin “TRR-logiikasta” ja ohjeistaa tulkitsemaan “WEM:n TRR … TRR > 100 %”. Nykyinen pääkoodi ei laske tällaista TRR-mittaria.

34. **[C] §10:n staattinen “FS 42,8 %” on esitetty dynaamisen taulukon ominaisuutena — rivit 832–840, 4376–4382, 4420–4445.** Taulukon FS lasketaan jokaisesta nykyisestä live-ikkunasta. Tekstissä kovakoodattu 42,8 % voi siis olla eri kuin kaksi viimeistä riviä näyttää, vaikka niiden FS-arvot toki ovat keskenään identtiset. Samassa kappaleessa oleva “0,001 EPP:ssä” on historiallinen yksittäismittaus, ei nykyisen taulukon yleinen ominaisuus.

35. **[C] Backtestin tulkintateksti ei seuraa laskettuja tuloksia — rivit 4177–4185.** `renderBTPhys()` laskee Spearman-korrelaatiot ja listat dynaamisesti, mutta liittää perään aina saman valmiin johtopäätöksen, muun muassa “EPP ei järjestä ikkunoita…”, “Ainoa selvä osuma…” ja kiinteät 2024-01/2026-02/2022-12-tulkitseminen. Jos aineisto tai laskenta muuttuu, tämä tulkinta voi olla ristiriidassa juuri laskettujen lukujen kanssa. Myös EPP-rajoitteen “backtestissä 4/8 periodia” (982) on yksilöimätön suhteessa nykyiseen 20 ikkunan backtestiin (1204).

36. **[C] Pienempiä kaava- ja lähdemerkintäristiriitoja.**
   - **Rivit 2720–2723, 2785:** FS-rivin yhteyteen tulostetaan “(1−DC in EPP)”, vaikka EPP:ssä on `(1−FS)`; DC on erillinen Domestic Coverage -tunnus.
   - **Rivit 991–992, 5209–5210, 5224–5228:** samalle `data/rp-margin-talvi-2025-2026.json`-tiedostolle annetaan tiiviste `69a25d6a94ad` ja myöhemmin `11b0dc5b68a2`. “rev 3” voi selittää päivityksen, mutta sivun lähdeteksti ja vakio eivät kerro kumpaa käytetään.

37. **[C] Käsin kirjoitetut luvut ja väitteet, joilla ei ole riittävää yksilöityä lähdettä tai ajanjaksoa.** En arvioi näiden paikkansapitävyyttä; luettelen vain aineistosta puuttuvan lähde-/ajankohtatiedon:
   - **Rivit 1735–1739:** `MONTHLY_BASELINE`-kuukausilukujen laskenta-ajanjaksoa ja aineistoa ei yksilöidä, eikä `SEASONAL_SIGMA = 1800`:lle anneta kalibrointia. Ne vaikuttavat DP_s-fallbackiin. CHP-baselinella (1728–1733) on yleislähde “Fingrid tilastot 2022–2024 keskiarvo”, mutta ei laskenta-aineistoa tai poimintapäivää.
   - **Rivi 736:** liukusäätimen “Nyt ~500” MW -tasolle ei ole lähdettä tai päiväystä. Skenaarioarvot 2027/2030 on sen sijaan selkeästi merkitty projektioiksi.
   - **Rivi 1060:** väitteelle posture- ja trendi-EPP:n erolle “tyypillisesti enintään ±0,03” ei anneta mittausaineistoa tai ajanjaksoa.
   - **Rivit 913–946:** SM-015-korttien 6,3; 0,72; −650 MW; ~34 % ja 1/3 ovat käsin kirjoitettuja. Q4-päivityspäivä on annettu, mutta yksittäisten lukujen laskenta- tai tietolähteitä ei yksilöidä.
   - **Rivi 723:** tuulirakentamisen hidastumisen syistä ja noin kahden vuoden rakennusviiveestä ei ole yksilöityä lähdettä; myöhemmät yleiset Suomen uusiutuvat -viittaukset eivät kata koko kausaaliselitystä.
   - **Rivi 1282:** vähittäismarkkinan marginaaliarvio ~0,3–0,5 snt/kWh on ilman lähdettä ja päiväystä.
   - **Rivit 5451–5455:** FI–SE3 1 200 MW, FI–NO 100 MW ja FI–EE 1 016 MW -NTC-arvoilla ei ole vastaavaa lähde-/päiväysmerkintää kuin FI–SE1:n 1 900 MW:lla. Ne vaikuttavat näytettyihin NTC-prosentteihin.
   - **Rivi 5560:** “LV–EE-hintaero sitoo 72 % ajasta” puuttuu ajanjakso ja laskenta-aineisto.
   - **Rivi 586:** väite bruttovirran olevan “noin kaksinkertainen nettoon nähden” on ilman lähdejaksoa, eikä sitä sidota kohdan 19 dynaamiseen laskentaan.
   - **Rivit 1300, 1304 ja 1309:** Stegra/HYBRIT-kuormavaikutteille ei ole tässä yksilöityä lähdettä. Rakenteellisen tuonnin väitteet ovat myös erilaiset: 1 000–2 500 MW ja 500–2 500 MW, ilman selitystä tai lähdettä eroavalle alarajalle.
