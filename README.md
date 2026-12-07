# RTV Slovenija za Kodi

[English](README.en.md) | **Slovenščina**

Neuradna dodatka za Kodi za **arhiv RTV Slovenija (365)** — televizija in radio, en za radio, en za televizijo:

| Dodatek | Ime | Vsebine |
|---|---|---|
| `plugin.video.rtvslo365` | Televizija Slovenija | Video |
| `plugin.audio.rtvslo365` | Radio Slovenija | Zvok |

## Značilnosti

- Predvajanje programov v živo (TV in radio)
- Brskanje po oddajah po imenu (A–Ž) ali po najnovejših prispevkih v arhivu
- Besedilno iskanje po celotnem arhivu
- Seznami oddaj za posamezne serije, po straneh
- Video se predvaja kot HLS, radio kot progresivni tok MP3
- Radijski prispevki se predvajajo v glasbenem predvajalniku, televizijski v videopredvajalniku

## Namestitev

1. Prenesite oba zipa s strani [Zadnje izdaje](../../releases/latest).
2. V Kodi: **Nastavitve → Dodatki → Namesti iz datoteke zip** in izberite vsak zip posebej.
3. **Omogočite ju.** Dodatki, nameščeni iz datoteke zip in ne iz uradnega repozitorija, so privzeto **onemogočeni** — pojdite v **Dodatki → Moji dodatki**, poiščite vsak dodatek in ga omogočite. To zahteva varnostno pravilo sistema Kodi za neznane vire.

Potrebujete Kodi 19 (Matrix) ali novejši; preizkušeno na Kodi 21.3 na Raspberry Pi OS s Pi 5.

## Nastavitve

Oba dodatka imata eno samo nastavitev, **API client ID**. Privzeta vrednost je že vgrajena. Nastavitev je izpostavljena zato, ker lahko RTV ključ kadarkoli zamenja — če brskanje ali predvajanje nenadoma prenehata delovati, utegne biti rešitev posodobitev te vrednosti, brez čakanja na novo izdajo dodatkov.

## Kako to deluje

Dodatka komunicirata z javnim API "ava", ki ga daje na voljo RTV Slovenija, in sistemu Kodi posredujeta le naslov URL, ki kaže na strežnike za pretakanje pri RTV. Nič se ne kopira, predpomni ali znova oddaja.

Sodobnejši API "4d" zavrača zahteve brez overjanja, "ava" pa še vedno streže arhiv, kar omogoča delovanje dodatkov.

Tega nisem preveril, ampak verjetno je API zemljepisno omejen in dostopen samo v Sloveniji.

## Pravno obvestilo

To ni uraden projekt in ni povezan z RTV Slovenija ter je ne zastopa. Vsa vsebina, blagovne znamke in tokovi pripadajo njihovim lastnikom. Dodatka zagotavljata le vmesnik za brskanje — vsa medijska vsebina se pretaka neposredno s strežnikov RTV skladno z njihovimi pogoji uporabe. Če RTV projektu nasprotuje, bo na zahtevo odstranjen.

## Razvoj

Narejeno s podporo UI z orodjem Lurus Code in modelom Lura.

`shared/main.py` je edini vir resnice za oba dodatka. Zazna, pod katerim dodatkom se izvaja, in ustrezno filtrira arhiv ("audio" ali "video", ali "radio" + "mixed" ali "tv" + "mixed").

```
kodi-rtvslo/
├── shared/main.py              # edini vir resnice
├── plugin.video.rtvslo365/     # dodatek za TV (addon.xml, kopija main.py, nastavitve)
├── plugin.audio.rtvslo365/     # dodatek za radio
├── build.sh                    # sinhronizira main.py v oba dodatka in zgradi zipe
└── LICENSE
```

Uredite `shared/main.py`, nato zaženite:

```sh
./build.sh
```

Skript kopira skupno datoteko v oba dodatka in ustvari datoteko `build/<dodatek>-<različica>.zip`, pripravljeno za uporabo.

Za dvig različice uredite `version="..."` v **obeh** datotekah `addon.xml`.

## Licenca

GPL-2.0, copyleft. Glej [LICENSE](LICENSE). 
