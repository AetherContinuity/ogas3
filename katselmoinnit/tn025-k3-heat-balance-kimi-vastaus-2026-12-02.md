# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-k3-heat-balance-kimi-pyynto.txt",
 "pyynto_sha256": "89fb313641c13681b4fc182b2f8a0ed40765e8cac6f89c31e3392bd6ac4f0882",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T20:37:46+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 20686,
  "completion_tokens": 42434,
  "total_tokens": 63120,
  "completion_tokens_details": {
   "reasoning_tokens": 29157
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 20480
  }
 },
 "hinta_usd": 0.4657
}
```

# Lämpötasemoduuli — rajapinta v0.1

**Sopimus:** `malli/heat_balance/CONTRACT.md`  
**Arkkitehti:** Kimi, kierros 3  
**Rakentaja:** ChatGPT  
**Tarkastaja:** Claude  
**Fyysisten oletusten hyväksyjä:** Marko  
**Riippuvuudet:** `core.types`, `heat.dispatch_heat` ja Pythonin vakiokirjasto  
**Tila:** arkkitehtuuriehdotus; Kuopion fyysiset parametrit eivät ole vielä hyväksyttyjä

Integraation kohde on vasta PR #21:n korjattu, testattu, uusintatarkastettu ja yhdistetty runner. Alla viitataan haaran tilaan `4ff80db` vain osoittamaan kytkentäkohdat. Löydösten 1–7 sisältöä ei ole annettu, eikä niiden korjausta oleteta tässä tehdyksi.

## 0. Rakentajan ehdotusten ratkaisut

| Ehdotus | Päätös |
|---|---|
| Varasto on tilallinen, ja tila siirtyy tunnilta seuraavalle | **Hyväksytään.** Tila on eksplisiittinen syöte ja tulos. Globaalia tai moduuliin piilotettua tilaa ei ole. |
| Lataus ja purku eivät ole samanaikaisia | **Hyväksytään.** Samalla aikavälillä vähintään toinen energioista `charge_input_mwhth` ja `discharge_output_mwhth` on täsmälleen nolla. |
| Häviöt, tehorajat ja energiakapasiteetti erillisinä suureina | **Hyväksytään.** Niitä ei saa tiivistää yhdeksi varaston ”kapasiteetiksi”. |
| Tunnit käsitellään aikajärjestyksessä, eikä tuntijärjestystä muuteta | **Hyväksytään.** Runner ei saa lajitella tai optimoida tunteja varaston hyödyntämiseksi. |
| Lähdedata ja mallisopimus kohtaavat vain eksplisiittisessä syötekerroksessa | **Hyväksytään.** Lähderekisterin muutos ei muuta laskentaa, eikä tämä sopimus täytä aineistoaukkoja. |

## 1. Tehtävä ja rajaus

`heat_balance` ratkaisee yhden aikavälin:

1. lämpölähteiden suoran toimituksen kysyntään;
2. verkon kokonaisvastaanottorajan;
3. muuten hylätyksi jäävän, toimituskelpoisen lämmön lataamisen lämpövarastoon;
4. varaston purun jäljellä olevaan lämpövajeeseen;
5. varaston seisontahäviön ja tilan aikavälin lopussa;
6. lopullisen hylätyn lämmön ja lämpövajeen lähteittäin ja tunnilta;
7. lämpöpumppujen ja muiden sähkösuhdetta käyttävien lähteiden sähkötehon vain toteutuneelle lämmölle.

Moduuli **ei**:

- muodosta tai kalibroi kysyntää; se saa `heat_demand_mwth`:n valmiina;
- määritä lähteiden kapasiteetteja, COP:ia, käytettävyyttä tai polttoainerajoitteita;
- kopioi `heat.dispatch_heat`:n prioriteettidispatchia, vaan kutsuu sitä;
- ratkaise sähkötaseen tuontia, vientiä tai vajetta;
- päivitä polttoainevarastoa tai käynnistä polttoainetoimituksia;
- optimoi hintaa, varaston arvoa tai tulevien tuntien käyttöä;
- mallinna lämpöverkon hydrauliikkaa, meno- ja paluulämpötiloja tai useita lämpötilatasoja;
- muuta hylättyä raakahukkalämpöä toimituskelpoiseksi lämmöksi;
- keksi Haapaniemen yksiköiden tai Kuopion lämpöakun teknisiä arvoja.

### 1.1 Suhde muihin moduuleihin

| Moduuli | Vastuu ja rajapinta `heat_balance`:n kanssa |
|---|---|
| `demand` | Tuottaa lämpö- ja sähkökysynnän. `heat_balance` ei muuta kysyntäprofiilia eikä tulkitse puuttuvaa kysyntää nollaksi. |
| `heat` | Tuottaa toimituskelpoiset `HeatOffer`-syötteet ja suorittaa prioriteettidispatchin. `available_mwth` on edelleen verkolle tarjottava toimituskelpoinen teho, ei raaka hukkalämpövirta. |
| `fuel` | Huolehtii polttoainevarastoista. Lämpövaraston MWhth-tilaa ei saa sekoittaa `FuelState`:n MWh_LHV-tilaan; kyseessä ovat eri suureet (`core/types.py`:129–140). |
| `runner` | Antaa kysynnän, tarjoukset, prioriteetit, konfiguraation ja varaston alkutilan; kuljettaa lopputilan seuraavalle aikavälille; kirjaa sähkön ja CHP:n yhteistuotannon. |
| `power` / sähkötase | Käyttää `heat_balance`:n lähdekohtaista toteutunutta sähkötehoa. Hylätty lämpö ei saa aiheuttaa sähkönkysyntää. |

`HeatDispatch` on nykyään tehotason tulos (`core/types.py`:92–103), eikä `dispatch_heat` muuta tehotunneiksi energioita (`heat/dispatch.py`:78–83). Siksi kaikki varaston energiat ovat tässä sopimuksessa erikseen nimettyjä MWhth-kenttiä.

## 2. Rajapinta ja tietorakenteet

Rakentaja ei muuta `core/types.py`:tä tämän sopimuksen nojalla. Konfiguraatio- ja tulostyypit sijoitetaan aluksi `heat_balance.types`:iin. Mahdollinen ydintyyppimuutos on erillinen ehdotus luvussa 9.

### 2.1 Konfiguraatio

```python
@dataclass(frozen=True)
class HeatStorageConfig:
    energy_capacity: ParameterValue          # MWhth
    max_charge_power: ParameterValue         # MWth
    max_discharge_power: ParameterValue      # MWth
    standing_loss_rate: ParameterValue       # 1/h


@dataclass(frozen=True)
class HeatBalanceConfig:
    # None = ominaisuus eksplisiittisesti pois käytöstä, ei tuntematon arvo.
    storage: Optional[HeatStorageConfig]
    network_acceptance_limit: Optional[ParameterValue]  # MWth
    storage_charge_priority: Tuple[str, ...] = ()
```

Vaaditut yksiköt ovat täsmälleen `MWhth`, `MWth` ja `1/h`. `ParameterValue` itsessään tarkistaa vain yksikön oleellisuuden, ei suureen fysiikkaa tai äärellisyyttä (`core/types.py`:31–39), joten `heat_balance` validoi arvot erikseen.

`storage_charge_priority`:

- on osajoukko kyseisen aikavälin tarjottujen lähteiden tunnisteista;
- ei saa sisältää duplikaatteja tai tuntemattomia tunnisteita;
- määrää sekä lataukseen oikeutetut lähteet että niiden järjestyksen;
- voi olla tyhjä, jolloin varasto ei lataudu, mutta se voi silti purkautua;
- ei muuta suoran kysyntädispatchin `priority`-järjestystä.

### 2.2 Pakollinen funktio

```python
def step_heat_balance(
    heat_demand_mwth: float,
    offers: Sequence[HeatOffer],
    priority: Sequence[str],
    duration_h: float = 1.0,
    *,
    config: HeatBalanceConfig,
    opening_storage_mwhth: float,
) -> HeatBalanceResult:
    ...
```

Funktio on puhdas. Se ei mutatoidu syötteitä, lue kelloa tai säilytä tilaa kutsujen välillä.

`opening_storage_mwhth` on aina annettava eksplisiittisesti, myös nollana, kun varasto on pois käytöstä. Näin varaston käyttöönotossa alkutila ei voi muuttua vahingossa oletusnollaksi.

### 2.3 Varaston tase ja tulos

```python
@dataclass(frozen=True)
class HeatStorageLedger:
    opening_mwhth: float
    standing_loss_mwhth: float
    charge_input_mwhth: float
    discharge_output_mwhth: float
    closing_mwhth: float


@dataclass(frozen=True)
class HeatBalanceResult:
    duration_h: float

    # Suora dispatch ennen varaston latausta ja purkua.
    # base.unmet_heat_mwth on vaje ennen varaston purkua.
    # base.rejected_by_source_mwth on hylky ennen varaston latausta.
    base: HeatDispatch

    # Lopulliset, varaston jälkeiset tulokset.
    charge_by_source_mwth: Mapping[str, float]
    rejected_by_source_mwth: Mapping[str, float]
    storage_discharge_mwth: float
    unmet_heat_mwth: float

    # Sähkö suorasta toimituksesta JA varaston latauksesta.
    source_electricity_mw: Mapping[str, float]
    heat_pump_electricity_mw: float

    # Suora toimitus + lataus; ei sisällä varaston purkua.
    network_accepted_mwth: float

    storage: Optional[HeatStorageLedger]
```

Tuloksesta johdetaan:

```text
direct_i  = base.delivered_by_source_mwth[i]
utilized_i = direct_i + charge_by_source_mwth[i]

delivered_to_demand_mwth =
    sum(direct_i) + storage_discharge_mwth
```

Kaikki lähdekartat sisältävät jokaisen tarjotun lähteen täsmälleen kerran, myös nolla-arvoisena. `storage` on `None` vain, kun varasto on konfiguraatiossa pois käytöstä. Varastottomassa vertailutilassa alkutilan on oltava nolla.

### 2.4 Yksiköt ja aikaväli

- `heat_demand_mwth`, tarjoukset, toimitukset, hylky, vaje, verkko ja varaston tehot: **MWth**.
- Lämpöpumppujen ja sähkökattiloiden sähköteho: **MWe**, vaikka olemassa olevan rajapinnan kenttänimi on `heat_pump_electricity_mw`.
- Varaston tila, lataus, purku ja häviö: **MWhth**.
- Aikavälin keskiteho kerrotaan kestolla: `E_MWhth = P_MWth × duration_h`.
- `duration_h` on äärellinen ja positiivinen. `TimeStep`:n vastaava perusvalidointi on `core/types.py`:43–53.
- Varaston alkutila on aikavälin alun tila ja lopputila aikavälin lopun tila.

## 3. Deterministinen laskentajärjestys ja varastofysiikka

Merkitään:

- `D` = lämpökysyntä, MWth;
- `A_i` = lähteen `i` tarjottu teho, MWth;
- `h` = `duration_h`;
- `L` = verkon vastaanottoraja, MWth; ominaisuuden ollessa pois `L = ∞` laskennallisena vertailukäsitteenä;
- `C` = varaston energiakapasiteetti, MWhth;
- `P_c`, `P_d` = lataus- ja purkutehon rajat, MWth;
- `λ` = seisontahäviönopeus, 1/h;
- `E_0` = varaston alkutila, MWhth.

### 3.1 Suora toimitus kysyntään

Suoran dispatchin tehokuorma on:

```text
D_direct_target = min(D, L)
```

Tälle kutsutaan:

```python
dispatch_heat(D_direct_target, offers, priority, duration_h)
```

Näin saadaan `direct_i`. `heat_balance` ei toteuta toista prioriteettisilmukkaa.

Ennen varaston purkua:

```text
unmet_before_storage = D − sum(direct_i)
base_rejected_i = A_i − direct_i
```

`base`-kentässä `unmet_heat_mwth` on `unmet_before_storage`, ei pelkästään rajoitetun `D_direct_target`:n vaje. Näin `base` säilyttää nykyisen lämpödispatchin tuetarkastuksen:

```text
D = sum(direct_i) + base.unmet_heat_mwth
A_i = direct_i + base_rejected_i
```

### 3.2 Seisontahäviö

v0.1 käyttää eksplisiittistä, tunnin alun varaustilaan perustuvaa lineaarista häviömallia **[A]**:

```text
E_loss = E_0 × λ × h
E_pre  = E_0 − E_loss
```

Ehdot:

```text
0 ≤ E_0 ≤ C
λ ≥ 0
λ × h ≤ 1
```

Jos `λ × h > 1`, funktio antaa `ValueError`:n. Varastoa ei saa hiljaa leikata nollaan tai häviötä rajoittaa sopivammaksi.

Häviö lasketaan vain aikavälin alussa olleelle energialle. Samalla aikavälillä ladatulle energialle ei lasketa uutta häviötä ennen aikavälin loppua. Tämä laskentakonventio on hyväksytettävä fyysisenä yksinkertaistuksena; se ei ole lähteistetty Kuopion lämpöakun malli.

Lataus- ja purkuhyötysuhteet ovat v0.1:ssä yksi **[A]**. Näin ollen latausteho ja varastoon kirjattava energia sekä purkuteho ja varastosta otettava energia ovat samat rajapinnan sisällä. Jos näille halutaan hyötysuhteet, ne lisätään erillisiksi, provenienssillisia parametreja vaativiksi suureiksi.

### 3.3 Lataus vain muuten hylättävästä tarjouksesta

Latausta varten käytettävissä oleva tehopyyntö on:

```text
L_remaining = max(0, L − sum(direct_i))
headroom_power = (C − E_pre) / h

charge_request =
    min(P_c, headroom_power, L_remaining)
```

Jos varasto tai latausprioriteetti on pois käytöstä, `charge_request = 0`.

Lataus kohdistetaan vain lähteisiin, jotka:

1. ovat `storage_charge_priority`-listalla;
2. ovat suoran dispatchin jälkeen jäljellä eli `A_i − direct_i > 0`;
3. mahtuvat verkon jäljellä olevaan vastaanottorajaan ja varaston tehoon sekä kapasiteettiin.

Lataus jaetaan toisella `dispatch_heat`-kutsulla, jonka kysyntänä on `charge_request`, tarjouksina lataukseen oikeutettujen lähteiden jäljelle jääneet tehot ja prioriteettina `storage_charge_priority`. Jäännöstarjousten mahdolliset CHP- ja polttoainekentät skaalataan samalla lineaarisella osuudella kuin lämpötarjous; alkuperäisiä tarjouksia ei muuteta.

Tuloksena saadaan `charge_i`, ja:

```text
E_charge = h × sum(charge_i)
```

Varasto ei siis lataudu:

- kysyntämoduulin ulkopuolisesta oletetusta lämpönielusta;
- raakadatakeskuksen hukkalämmöstä;
- tarjouksen ylittävästä tuotannosta;
- tuntemattomasta verkosta tai ilmasta.

### 3.4 Purku vasta suoran dispatchin jälkeen

Jos suoran toimituksen jälkeen jää vajetta, purku on:

```text
storage_discharge_mwth =
    min(unmet_before_storage, P_d, E_pre / h)
```

Purku tehdään vain `E_pre`:stä, ei samalla aikavälillä ladatusta energiasta.

Varaston lopputila on:

```text
E_close = E_pre + E_charge − h × storage_discharge_mwth
```

Suora dispatch → sallittu lataus → purku -järjestys takaa ilman optimointia, että latausta ja purkua ei esiinny samalla aikavälillä:

- jos suora kysyntä jäi vajaaksi tarjonnan puutteesta, latausjäännöstä ei ole;
- jos vaje johtuu verkon rajasta, verkon latauskapasiteettia ei ole jäljellä;
- jos latausta tapahtuu, suora kysyntä on jo katettu, eikä purkutarvetta ole.

Toteutus tarkistaa tämän myös lopputuloksesta. Mahdollinen ristiriita on ohjelmointivirhe, ei korjattava pyöristystilanne.

### 3.5 Lopullinen hylky, vaje ja sähkö

```text
rejected_i = A_i − direct_i − charge_i

unmet_heat_mwth =
    D − sum(direct_i) − storage_discharge_mwth

source_electricity_i =
    (direct_i + charge_i) × offers[i].electricity_mw_per_mwth

heat_pump_electricity_mw =
    sum(source_electricity_i)
```

Hylätystä lämmöstä ei synny sähkönkulutusta. Varaston lataukseen todella käytetty lämpöpumpputeho sen sijaan aiheuttaa sähkönkulutuksen, ja runnerin on kirjattava se.

Varaston purun pumppu- tai muu apusähkö on v0.1:ssä nolla **[A]**. Tämä ei ole väite siitä, ettei todellisessa järjestelmässä olisi apusähköä.

CHP:n yhteissähkö ja mahdollinen polttoaine johdetaan runnerissa alkuperäisestä tarjouksesta ja kokonaiskäytetystä lämmöstä `direct_i + charge_i`. Lämpöä ja sähköä ei ratkaista toisistaan riippumatta.

## 4. Verkon vastaanottorajan tarkka merkitys

v0.1:n yksi skalaarinen raja koskee **yhteen aggregoituun lämpöverkkoon tarjouksista vastaanotettua kokonaislämpötehoa** **[A]**:

```text
network_accepted_mwth = sum(direct_i + charge_i) ≤ L
```

Raja:

- koskee kaikkia lähteitä yhteensä, ei jokaista lähdettä erikseen;
- koskee sekä suoraan kysyntään toimitettua että varastoon ladattua lämpöä;
- voi olla pienempi kuin kysyntä, jolloin osa kysynnästä jää vajaaksi, ellei varasto voi purkautua;
- ei kasvata kysyntää;
- ei rajoita verkon sisällä olevasta varastosta tapahtuvaa purkua;
- ei ole lähdekohtainen tai lämpötilakohtainen tekninen liittymäraja;
- ei muuta COP:ia tai tarjouksen `available_mwth`:ta.

Tarjousten on jo ennen tätä moduulia oltava oikealla lämpötilatasolla toimituskelpoisia. Erillisiä verkkoja, lämpötilatasoja tai lähdekohtaisia liittymiä ei saa kuvata yhdellä skalaarilla ilman uutta hyväksyttyä mallia.

Jos `network_acceptance_limit` on `None`, raja on eksplisiittisesti pois käytöstä. Tuntematonta Kuopion verkkorajaa ei saa merkitä `None`:ksi ilman skenaarioon kirjattua oletusta, että rajoitetta ei mallinneta.

## 5. Taseet ja hyväksymisehdot jokaiselle aikavälille

Kaikki seuraavat tarkistetaan jokaisessa tuloksessa.

### 5.1 Kysynnän tase

Tehona:

```text
D = delivered_to_demand_mwth + unmet_heat_mwth
```

Energiana:

```text
D × h =
    delivered_to_demand_mwth × h + unmet_heat_mwth × h
```

### 5.2 Tarjousten tase

Jokaiselle lähteelle:

```text
A_i = direct_i + charge_i + rejected_i
0 ≤ direct_i + charge_i ≤ A_i
```

### 5.3 Varaston tase

```text
E_close = E_0 − E_loss + E_charge − E_discharge
0 ≤ E_close ≤ C
E_charge ≤ P_c × h
E_discharge ≤ P_d × h
E_charge = 0 tai E_discharge = 0
```

### 5.4 Koko lämpöjärjestelmän energiatas.e

Käyttäen `ΔE = E_close − E_0`:

```text
sum(A_i × h) =
    delivered_to_demand_mwth × h
    + ΔE
    + E_loss
    + sum(rejected_i × h)
```

Yhtä pitkälle aikavälien sarjalle, jossa tila siirretään oikein:

```text
alkuvarasto + kaikki tarjottu energia =
    kysyntään toimitettu energia
    + hylätty energia
    + seisontahäviöt
    + loppuvarasto
```

Vaje ei ole hylkyä eikä varastohäviötä. Hylky ei ole toimitusta.

### 5.5 Toleranssit

Synteettisissä moduulitesteissä:

```text
math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-9)
```

käytetään MWth-, MWhth- ja MWe-arvoihin. Tasejäännöstä ei pyöristetä pois. Determinismi- ja avainjoukot tarkistetaan täsmällisesti.

## 6. Kytkentä runneriin

INTERFACE-CONTRACT §6:n tuntien aikajärjestys ei muutu. Muutos kohdistuu yhden aikavälin vaiheisiin 3, 4, 6, 7 ja 8:

1. Kysyntä muodostetaan kuten ennen.
2. Tarjoukset muodostetaan kuten ennen.
3. `dispatch_heat`:n suoran kutsun tilalla käytetään `step_heat_balance`:a. Syötteenä on lämpövaraston alkutila.
4. CHP:n käyttötila johdetaan kokonaiskäytetystä lämmöstä, mukaan lukien mahdollinen varaston lataus.
5. Polttoainevaraston käsittely pysyy erillisenä eikä muutu tämän sopimuksen nojalla.
6. Sähkötaseessa käytetään `source_electricity_mw`:tä, joka sisältää suoran toimituksen ja latauksen sähkön mutta ei hylätyn lämmön sähköä.
7. Tarkistetaan sekä nykyinen suoran dispatchin tase että luvun 5 lopulliset taseet.
8. Tallennetaan lopullinen hylky, vaje, verkko, varastotase ja lopputila.

Haaran `4ff80db` konkreettiset kytkentäkohdat:

- `runner/hour.py`:102: pelkkä `dispatch_heat`-kutsu ei riitä varastollisten tuntien lopputulokseksi.
- `runner/hour.py`:104–110: lähdekohtainen sähkö on laskettava `utilized_i`:stä, ei pelkästä suorasta toimituksesta.
- `runner/hour.py`:113–119: CHP:n kytkentä käyttää samaa `utilized_i`:tä.
- `runner/hour.py`:170–174: latauksen aiheuttama sähkö on sisällytettävä sähkönkysyntään.
- `runner/hour.py`:194–209: `HourResult` ja lämpöjäännös tarvitsevat laajennuksen lopullisille virtauksille.
- `runner/hour.py`:227–237: sarja-ajon on kannettava lämpövaraston tila erillään polttoainevarastojen `opening`- ja `closing`-kartoista.

Lämpötila ei saa muuttaa laskentaa skenaariokohtaisella haaralla. Sama funktio palvelee kaikkia skenaarioita konfiguraation kautta.

## 7. Parametrit ja provenienssi

Kaikki testien numeeriset arvot ovat synteettisiä testifixtuureja **[A]**, eivät Kuopion estimaatteja.

| Suure tai oletus | Arvo tässä sopimuksessa | Luokka | Hyväksyttävä tai täydennettävä |
|---|---:|---|---|
| Kuopion varaston energiakapasiteetti `C` | Ei arvoa | **?** | Tarvitaan lähde ja paikannin tai Markon hyväksymä erikseen nimetty mallinnusoletus. |
| Latausteho `P_c` | Ei arvoa | **?** | Sama; kapasiteetista ei saa johtaa tehoa. |
| Purkuteho `P_d` | Ei arvoa | **?** | Sama. |
| Seisontahäviönopeus `λ` | Ei arvoa | **?** | Todellinen arvo puuttuu. Lineaarinen mallimuoto on **[A]**. |
| Alkuv varaustila `E_0` | Ei Kuopion arvoa | **?** | Hyväksyttävä alkutila tai alkutilasääntö; vuotta ei oleteta sykliseksi. |
| Lataus- ja purkuhyötysuhde | 1 | **A** | Marko hyväksyy yksinkertaistuksen tai vaatii erilliset parametrit. |
| Lataus ja purku eivät samanaikaisesti | Käytössä | **A** | Marko hyväksyy. |
| Suora dispatch → lataus → purku | Käytössä | **A** | Hyväksyttävä v0.1:n ei-optimoivaksi prioriteetiksi. |
| Häviö lasketaan alkutilasta ennen latausta/purkua | Käytössä | **A** | Marko hyväksyy laskentakonvention. |
| Latauslähteet ja niiden järjestys | Ei Kuopion listaa | **?** | Päätettävä, saako varastoa ladata myös lisää tuottavalla CHP:llä, sähkökattilalla tai lämpöpumpulla vai vain muuten pakko-hylättävällä lämmöllä. |
| Verkon kokonaisvastaanottoraja `L` | Ei arvoa | **?** | Tarvitaan fyysinen määritelmä, arvo, lähde ja paikannin tai hyväksytty skenaario-oletus. |
| Raja koskee suoraa toimitusta ja latausta, mutta ei varaston purkua | Käytössä | **A** | Marko hyväksyy verkon ja varaston sijoittumisen rajaan nähden. |
| Varaston purun apusähkö | 0 MWe | **A** | Ei Kuopion laitetieto; myöhemmin korvattava, jos olennainen. |
| Haapaniemi 2/3:n tuntikohtainen lämpötarjous ja CHP-käyttötila | Ei uusia arvoja | **?** | Kuuluvat tarjousten syötekerrokseen, eivät tähän moduuliin. |
| Haapaniemen sähkökattila | 60 MWe → 60 MWth, vain olemassa olevan syötteen välittämisenä | **O** | `[L38][L39]`; `heat_balance` ei muuta arvoa. |
| Kasvihuone | Oletuksena pois; ei kokoa eikä profiilia | **H** | Jos otetaan mukaan, sen lämpönielu on eksplisiittinen skenaariosyöte, ei automaattinen hylkynielu. |
| S1 v0.2 -vertailun varasto ja verkkoraja | Varasto pois / nolla, raja pois / ∞ | **A** | Pelkkä vertailukonfiguraatio, ei väite todellisesta Kuopiosta. |

## 8. Hyväksymistestit

Testit sijoitetaan tiedostoon `malli/heat_balance/test_heat_balance.py` ja toteutetaan vakiokirjaston `unittest`- ja `math`-kirjastoilla.

Yhteinen merkintä:

- `OFF`: `storage=None`, `network_acceptance_limit=None`, `storage_charge_priority=()`, alkutila 0.
- `S(C, Pc, Pd, λ)`: varastokonfiguraatio; latauslähteet ilmoitetaan erikseen.
- `HPn`: lämpöpumppu, jonka `electricity_mw_per_mwth = 1/n`.
- Ellei toisin mainita, `h = 1 h`, jolloin teho MWth ja saman tunnin energia MWhth ovat numeerisesti yhtä suuret.
- Jokaisessa testissä tarkistetaan lisäksi kaikki luvun 5 taseet ja lähteiden avainjoukot.

| Testi | Syöte | Käsin lasketut välivaiheet | Odotus |
|---|---|---|---|
| **B-01 Kesätunti: uusi lähde ei tuo hyötyä pienellä kuormalla** | `OFF`. Kysyntä 5 MWth. Perustapauksessa vain lähde A, 5 MWth, sähkösuhde 0. Uudessa tapauksessa lisäksi HP3-lähde B, 60 MWth; prioriteetti `(A, B)`. | Perus: `direct_A=5`, vaje 0. Uusi: A täyttää koko kysynnän; `direct_B=0`, joten B:n koko tarjous jää hylkyyn. B:n sähkö `0 × 1/3 = 0`. | Perus: toimitus 5, vaje 0, hylky 0. Uusi: toimitus 5, vaje 0, `rejected_B=60`, HP-sähkö 0. Uuden lähteen hyöty samalla tunnilla: toimituksen muutos 0 ja vajeen muutos 0. Energiatas.e: `65 = 5 + 60`. |
| **B-02 Vuosienergia riittää, mutta aiempi pakkastunti ei; tyhjä varasto ei korvaa tehoa** | Synteettinen kaksituntinen ”vuosi”. `S(50, 50, 50, 0)`, latauslähteenä `src`, verkko pois. t1 pakkanen: `E0=0`, kysyntä 100, tarjous 40. t2 lämmin: kysyntä 10, tarjous 200. t2:n alkutilana t1:n lopputila. | t1: suora toimitus 40, vaje ennen varastoa 60. Häviö 0, latausjäännös 0. Purku `min(60,50,0)=0`, lopputila 0. t2: suora toimitus 10; lataus `min(50 MW,50 MWh/1 h)=50`; hylky `200−10−50=140`; lopputila 50. Vuosisummat: tarjous `40+200=240`, kysyntä `100+10=110`. | t1: toimitus 40, purku 0, vaje 60, lopputila 0. t2: toimitus 10, lataus 50, hylky 140, vaje 0, lopputila 50. Koko jakson energiatas.e: `240 = toimitus 50 + loppuvarasto 50 + hylky 140`. Kysyntätas.e: `110 = 50 + vaje 60`. Vuosienergian ylijäämä 130 MWhth ei poista t1:n 60 MWhth:n vajetta. |
| **B-03 Varasto siirtää ylijäämän seuraavalle tunnille ja häviö näkyy** | `S(100, 40, 40, 0.1 1/h)`, latauslähteenä `src`, verkko pois. t1: `E0=0`, kysyntä 20, tarjous 100. t2: kysyntä 50, tarjous 0; t2:n alkutilana t1:n lopputila. | t1: suora 20, häviö 0, lataus 40, hylky `100−20−40=40`, lopputila 40. t2: häviö `40×0.1×1=4`; häviön jälkeen 36. Purku `min(50,40,36/1)=36`; purkuenergia 36; lopputila `40−4−36=0`. | t1: toimitus 20, lataus 40, hylky 40, vaje 0, tase `100=20+40+40`. t2: toimitus 36, vaje 14, hylky 0, häviö 4, lopputila 0; tase `0=36+(0−40)+4`. Kahden tunnin summa: tarjottu 100 = toimitettu 56 + hylätty 40 + häviö 4. |
| **B-04 Verkon raja on kokonaisraja eikä hylätty HP-lämpö kuluta sähköä** | `OFF` paitsi `L=50 MWth`. Kysyntä 60. A: 40 MWth, sähkösuhde 0. HP4: 40 MWth, sähkösuhde 0,25. Prioriteetti `(A, HP4)`. | Suoran dispatchin tavoite `min(60,50)=50`. A toimittaa 40, HP4 täyttää verkon jäljellä olevan 10. HP4:n hylky `40−10=30`. HP-sähkö `10×0,25=2,5`. | A: toimitus 40, hylky 0. HP4: toimitus 10, hylky 30. Verkko 50, kokonaistoimitus 50, vaje 10, HP-sähkö 2,5 MWe. Hylätty 30 MWth ei lisää sähköä. Energiatas.e: `80=50+30`; kysyntätas.e `60=50+10`. |
| **B-05 Verkon raja koskee myös varaston latausta** | Kysyntä 10, HP4-tarjous 100, prioriteetti HP4. `L=30`. `S(100,50,20,0)`, `E0=0`, latauslähteenä HP4. | Suora toimitus 10. Verkkoon jää `30−10=20`. Latauspyyntö `min(50,100,20)=20`. Latausenergia 20, lopputila 20. Kokonaiskäytetty HP-teho 30; hylky `100−30=70`. | Toimitus kysyntään 10, vaje 0, verkko 30, lataus 20, lopputila 20, hylky 70. HP-sähkö `(10+20)×0,25=7,5 MWe`. Tase `100=10+20+70`. Jos latausta ei olisi laskettu verkkorajaan, verkko ja sähkö olisivat virheellisesti suuremmat. |
| **B-06 Virheelliset syötteet** | Erilliset kutsut: kysyntä −1, NaN tai ∞; `h` 0, −1, NaN tai ∞; tarjouksen arvo NaN tai ∞; duplikaattilähde; prioriteetti puutteellinen tai ylimääräinen; nollakokoinen CHP-tarjous, jolla yhteistuotanto; varaston negatiivinen parametri; väärä yksikkö; `E0<0` tai `E0>C`; `λh>1`; verkko −1 tai NaN; duplikaattinen tai tuntematon latauslähde; varasto pois, mutta alkutila ei-nolla tai latausprioriteetti ei-tyhjä. | Validointi tehdään ennen tuloksen hyväksymistä. Esimerkiksi `λ=0,75 1/h`, `h=2 h` antaa `λh=1,5`, joka ei ole sallittu. Verkkoraja 0 on sen sijaan kelvollinen. | Jokainen tapaus antaa selkeän `ValueError`:n. Ei paluuarvoa, osittaista tilaa, NaN-tulosta tai hiljaista leikkausta. Syötteet eivät muutu. Tuntematon todellinen parametri ei muutu nollaksi tai rajattomaksi. |
| **B-07 Tase ja `duration_h ≠ 1`** | `h=0,5 h`. `S(100,0,20,0,2 1/h)`, ei latauslähteitä, verkko pois, `E0=30 MWhth`. Kysyntä 50 MWth, yksi tarjous 10 MWth, sähkösuhde 0. | Häviö `30×0,2×0,5=3`; häviön jälkeen 27. Suora toimitus 10 MWth eli 5 MWhth. Vaje ennen purkua 40 MWth. Purku `min(40,20,27/0,5=54)=20 MWth`, energia 10 MWhth. Lopputila `27−10=17`. | Toimitus `10+20=30 MWth`, vaje 20 MWth. Toimitusenergia 15 MWhth, vaje-energia 10 MWhth, kysyntäenergia 25 MWhth. Lopputila 17 MWhth. `ΔE=17−30=−13`. Kokonaistas.e: tarjottu `5 = toimitettu 15 + ΔE −13 + häviö 3 + hylky 0`. |
| **B-08 Determinismi eikä piilotettua tilaa** | Suorita B-03:n kaksituntinen sarja kahdesti samoista syötteistä. Suorita lisäksi B-03:n t1 kahdesti erikseen samalla eksplisiittisellä `E0=0`. Suorita B-07 kahdesti. | Molemmissa sarjoissa tilaketju on t1 `0→40`, t2 `40→0`. Erilliset t1-kutsut saavat molemmat alkutilan 0, eivät toisen kutsun jäännöstilaa. | Kahden ajon tulokset, kartat, diagnostiikka ja tilat ovat täsmälleen samat. Molemmat erilliset t1-kutsut palauttavat lopputilan 40. B-07:n molemmat lopputilat ovat 17. Syöterakenteet ovat muuttumattomat. |
| **B-09 Varasto 0 ja raja ∞ palauttavat nykyisen `dispatch_heat`-käyttäytymisen** | `OFF`, alkutila 0. Aja samoilla syötteillä `step_heat_balance` ja `dispatch_heat` kaikille hyväksytyn lämpösopimuksen synteettisille H-01…H-05-fixtuureille. Käsin laskettu ankkuri H-02: kysyntä 100; CHP 50; HP3 60; prioriteetti CHP ensin. | Kaikissa: lataus 0, purku 0, häviö 0, alkutila = lopputila = 0, verkko ei rajoita. H-02: CHP 50, HP 50, HP:n hylky 10, HP-sähkö `50/3`. | Lähdekohtainen suora toimitus, lopullinen hylky, vaje ja HP-sähkö ovat samat kuin `dispatch_heat`:ssa 1e-9-toleranssilla. H-02: toimitus 100, vaje 0, hylky 10, HP-sähkö 16,666666667 MWe. Tämä ei tarkoita S1 v0.2:n tunnetun hylätyn lämmön sähkövirheen kopioimista. |
| **B-10 Latauslähteiden valinta ja järjestys ovat eksplisiittiset** | Kysyntä 0. A tarjoaa 50, B tarjoaa 50; molemmat sähköttömiä. Suora prioriteetti `(A,B)`. `S(100,40,0,0)`, `E0=0`, verkko pois, latausprioriteetti vain `(B,)`. | Suora toimitus 0. Latauspyyntö 40. A ei ole latausoikeutettu. B lataa 40. Lopputila 40. Hylky A: `50−0=50`; B: `50−40=10`. | `charge_A=0`, `charge_B=40`; hylky A 50 ja B 10; verkko 40; vaje 0; purku 0; lopputila 40. Tase `100 = toimitus 0 + varaston muutos 40 + hylky 60`. |

## 8.1 S1 v0.2 -vertailtavuus

S1 v0.2 -vertailun canonical-konfiguraatio on:

```text
storage = None
opening_storage_mwhth = 0
storage_charge_priority = ()
network_acceptance_limit = None
```

Tämä vastaa käsitteellisesti:

```text
energiakapasiteetti = 0 MWhth
lataus- ja purkuteho = 0 MWth
häviö = 0
alku- ja loppuvarasto = 0 MWhth
verkon raja = ∞
```

B-09 on moduulitason pakollinen vertailutesti. Koko S1 v0.2 -sarjan vertailu tehdään edelleen erillisessä `malli/test_v02_vertailu.py`-testissä vasta, kun PR #21:n edellytykset ja polttoaine- sekä runner-integrointi ovat valmiit. Sen odotuksena on nykyisen runner-sopimuksen mukainen vertailu: lämpötoimitus, vaje, CHP- ja VE2-sähkö sekä LNG pysyvät vertailun kohteena, mutta modulaarinen lämpöpumpun sähkö saa olla pienempi kuin v0.2:ssa, koska v0.2:n hylättyyn lämpöön liittyvää virhettä ei kopioida.

## 9. (a) INTERFACE-CONTRACT-muutosehdotukset

### 9.1 §1 ja §5: tilallinen lämpövarasto

Lisätään:

> Lämpövarasto on aikaväleittäin päivittyvä tila. Alkutila annetaan eksplisiittisesti, lopputila palautetaan tuloksena ja runner siirtää sen vain kronologisesti seuraavalle aikavälille. Lämpövaraston MWhth-tila ja polttoainevaraston MWh_LHV-tila ovat eri suureita. Lataus ja purku eivät ole samanaikaisia v0.1:ssä.

`heat_balance` lisätään moduulitaulukkoon:

| Moduuli | Vastuu | Ei saa tehdä |
|---|---|---|
| `heat_balance` | suoran lämmön, verkon rajan ja lämpövaraston deterministinen yhden aikavälin tase | kysynnän muodostusta, sähkötaseen ratkaisua, polttoainevaraston päivitystä, hintaoptimointia tai lähteiden teknisten arvojen keksimistä |

### 9.2 §6: yhden aikavälin järjestys

Vaihe 3 korvataan seuraavalla, kun `heat_balance` on käytössä:

> Muodosta suora dispatch kysyntään asti ja verkon vastaanottorajaan asti. Kohdista eksplisiittisesti sallittu ylijäämä varaston lataukseen. Purka varastoa vain jäljellä olevaan vajeeseen. Palauta lopullinen hylky, vaje, toteutunut lähdesähkö ja varaston lopputila.

Vaiheisiin 4, 6, 7 ja 8 lisätään:

- CHP:n käyttötila perustuu suoraan toimitukseen plus varaston lataukseen;
- lämpöpumpun tai sähkökattilan sähkö perustuu samaan kokonaiskäytettyyn lämpöön;
- hylätty lämpö ei aiheuta sähkönkulutusta;
- lämpöenergiatase sisältää varaston muutoksen ja häviön;
- tulos sisältää varaston lopputilan.

Tuntien kronologiaa ei muuteta, eikä uutta lämpö–sähkö-optimointi-iterointia oteta käyttöön.

### 9.3 §7: uusi pakollinen lämpötase

Lisätään luvun 5.4 yhtälö:

```text
tarjottu lämpöenergia =
    kysyntään toimitettu lämpöenergia
    + varaston energiamuutos
    + varaston häviö
    + hylätty lämpöenergia
```

Lisäksi tarkistetaan kysyntä = toimitus + vaje, varaston rajat ja se, ettei lataus ja purku ole samanaikaisia.

### 9.4 `HourResult`: perusteltu erillinen muutosehdotus

`HourResult` sisältää nyt vain `HeatDispatch`:n (`core/types.py`:143–151). Se ei voi yksin esittää varaston latausta, purkua, häviötä ja lopputilaa ilman olemassa olevien kenttien merkityksen rikkomista. Pelkät `diagnostics`-merkkijonot eivät riitä numeeriseen tasetarkastukseen.

Ehdotetaan:

1. `HeatStorageLedger` ja laajennuksen tulostyyppi siirretään tai määritellään yhteisina jäädytettyinä tietorakenteina;
2. `HourResult`:in loppuun lisätään oletusarvoinen kenttä:

   ```python
   heat_balance: Optional[HeatBalanceResult] = None
   ```

3. kun laajennus on käytössä, kenttä on pakollinen;
4. `HourResult.heat` säilyy suorana, ennen varastoa muodostettuna `base`-dispatchina, jonka nykyiset taseet pysyvät voimassa;
5. `HourResult.heat_balance` on lopullisen hylkyn, vajeen, verkko- ja varastovirtojen auktoritatiivinen lähde.

Jos ydintyyppimuutosta ei hyväksytä, vastaava tulos on pakollisesti kannettava runnerin `HourOutcome`:ssa ja `SeriesResult`:ssa. Sitä ei saa tiivistää pelkästään diagnostiikkateksteihin.

## 10. (b) [?]-kysymykset valvojalle

1. **[?] Varaston olemassaolo ja luvut:** Mitkä ovat mallinnettavan Kuopion lämpövaraston energiakapasiteetti, latausteho, purkuteho, seisontahäviö ja alkutila? Jokaiselle tarvitaan lähde ja paikannin. Jos niitä ei saada, hyväksyykö Marko erilliset skenaariokohtaiset **[A]**-arvot ja herkkyystarkastelun?

2. **[?] Häviö- ja hyötysuhde Malli:** Hyväksyykö Marko v0.1:n yksinkertaistuksen, jonka mukaan häviö lasketaan alkutilasta kaavalla `E0 × λ × h`, lataus- ja purkuhyötysuhteet ovat 1, eikä samalla aikavälillä ladattua energiaa voi purkaa samalla aikavälillä?

3. **[?] Latauslähteet:** Saako varastoa ladata kaikilla eksplisiittisesti sallituilla tarjouksilla, myös lisää tuottavalla CHP:llä, sähkökattilalla tai lämpöpumpulla, vai ainoastaan muuten väistämättä hylättävällä hukkalämmöllä? Mikä on lähteiden latausprioriteetti?

4. **[?] Käyttöprioriteetti:** Hyväksyykö Marko ei-optimoivan järjestyksen suora tarjousdispatch → sallittu lataus → varaston purku? Tällöin varasto ei syrjäytä tarjolla olevaa lähdettä eikä varaudu tulevaan hintaan tai pakkanseen.

5. **[?] Verkon rajan fyysinen merkitys:** Onko olemassa perusteltu yksi MWth-raja koko aggregoidun verkon tarjouslämmön vastaanotolle? Mitä liittymää tai verkkoa se koskee, ja onko varasto rajapinnan sisäpuolella siten, että sen purku ei kuluta tätä vastaanottorajaa?

6. **[?] Lämpötilatasot ja erilliset verkot:** Riittääkö v0.1:ssä, että tarjoukset ovat jo toimituskelpoisia, vai tarvitaanko lähde-, lämpötila- tai verkkokohtaisia rajoja ennen Kuopion fyysisiä johtopäätöksiä? Yhtä skalaaria ei pidä tulkita usean erillisen verkon kapasiteetiksi.

7. **[?] Alkutila ja sarjan rajat:** Mikä alkutila hyväksytään vuoden alkuun? Hyväksytäänkö aukkoa tai katkosta sisältävän sarjan aloitus vain uudella eksplisiittisellä alkutilalla? Vuoden lopputilaa ei saa hiljaa pakottaa takaisin alkutilaan.

8. **[?] Haapaniemen syötteet:** Kuka toimittaa Haapaniemi 2/3:n tuntikohtaiset tai skenaariokohtaiset lämpötarjoukset ja CHP:n käyttötilat? `heat_balance` ei käytä runnerin synteettisiä testilukuja, kuten 250 MWth CHP:ta, todellisina Haapaniemen arvoina.

9. **[?] Purun apusähkö:** Hyväksyykö Marko v0.1:n nolla-oletuksen varaston purun apusähkölle, vai onko se jätettävä kokonaan pois fyysisistä sähkötasepäätelmistä, kunnes luku on lähteistetty?

10. **[?] Kasvihuone:** Säilyykö kasvihuone oletuksena pois? Jos se aktivoidaan, hyväksytäänkö sen koko ja tuntiprofiili erilliseksi **[H]**-skenaariosyötteeksi, eikä sen anneta automaattisesti nielemään hylkyä tai ladata varastoa?

11. **[?] Vertailun tulkinta:** Vahvistetaanko, että varasto 0 ja verkkoraja ∞ ovat vain S1 v0.2 -vertailun **[A]**-konfiguraatio, eivät väitteet siitä, ettei Kuopiossa olisi varastoa tai verkon teknisiä rajoitteita?
