# Kimin sokkoennuste: Q-007 ja Q-008

**Laadittu:** 28.11.2026 · **Pyyntö:** `fortum-ennuste-pyynto.txt` · **Vastaus:**
`fortum-ennuste-vastaus-<pvm>.md` (committautuu workflow'sta, ei muokata)

## Tarkoitus

Kimi K3.1 Pro saa saman lähtöaineiston kuin Q-007 ja Q-008. Se ei näe hypoteesien suuntaa
eikä TP-001:n tulkintoja. Se antaa todennäköisyysarviot kysymyksiin, joiden kynnykset ovat samat
kuin lukituissa hypoteeseissa. Kyse on lausunnosta, ei mittauksesta. Q-007:n ja Q-008:n
tulokset lasketaan omilla säännöillään, eikä Kimin vastaus vaikuta niihin.

| Pyynnön kysymys | Vastaa | "Kyllä" tarkoittaa |
|---|---|---|
| K1 | Q-007 H1 | H1 tuettu |
| K2 | Q-007 H2 | H2 tuettu |
| K3 | Q-008 H1 | H1 **kumoutui** (näkyvyys kasvoi) |
| K4 | Q-008 I1 | kuvaileva |

## Pisteytys (kirjattu ennen vastausta)

- **Brier-pisteet** kysymyksittäin: (p − o)², jossa o = 1, jos toteuma on "kyllä", ja muuten 0.
  Kimin keskiarvoa verrataan naiiviin arvioon p = 0,5 (Brier 0,25).
- **Meidän ennusteemme** on hypoteesien suunta: K1 kyllä, K2 kyllä, K3 ei. Se pisteytetään
  osumana tai hutina, ei Brierillä, koska todennäköisyyttä ei kirjattu.
- Jos Q-007:n tai Q-008:n tulos on "aineisto puutteellinen", kysymystä ei pisteytetä.
- Jos Kimin vastauksesta puuttuu JSON-lohko tai se ei jäsenny, vastaus kirjataan
  muotovirheeksi, eikä sitä korjata.
- **Tietohorisontti:** jos Kimi kertoo tietävänsä Fortumista jotain lokakuun 2026 jälkeen
  tapahtunutta, se raportoidaan pisteytyksen rinnalla. Pisteitä ei hylätä.

## Ajo

Vastaus haetaan ennen kuin ensimmäinen havainto voi syntyä, eli ennen Fortumin seuraavaa
sopimustiedotetta tai viimeistään Q4/2026-tilinpäätöstiedotetta (viikko 6/2027). Ajetaan
workflow `katselmointi`: syöte `pyynto` = `katselmoinnit/fortum-ennuste-pyynto.txt`, effort
`max`, katto 48 000.
