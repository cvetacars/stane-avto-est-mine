# Avto.net alert

Vsakih ~10 min preveri avto.net in ti na telefon pošlje push (ntfy), ko se pojavi nov oglas:

- **Subaru Impreza**, dizel (brez drugih omejitev)
- **VW Golf** hatchback, dizel, ročni menjalnik, < 200.000 km, < 8.000 €, brez poškodb

## Postavitev (5 min)

1. **Telefon:** namesti aplikacijo **ntfy** (Android/iOS) → "+" → naroči se na svoj skrivni kanal, npr. `stane-avto-x7k2q9` (izmisli si dolgo naključno ime, kdor ga ve, lahko bere).
2. **GitHub:** ustvari **javni** repozitorij (glej opombo spodaj; skrivnost ostane v secretu) in naloži vse te datoteke (vključno z mapo `.github`).
3. Repozitorij → **Settings → Secrets and variables → Actions → New repository secret**
   - Name: `NTFY_TOPIC`, Value: ime kanala iz koraka 1.
4. Zavihek **Actions** → omogoči workflowe → "avto.net monitor" → **Run workflow** (prvi zagon samo shrani obstoječe oglase, brez obvestil).
5. Od tu naprej teče sam.

## Pomembno: preveri URL-je filtrov

Filtre (dizel, ročni menjalnik, hatchback…) sem sestavil po spominu na avto.net iskalnik, zato jih **enkrat preveri**:

1. Na avto.net nastavi iskanje ročno (znamka, model, dizel, ročni menjalnik, karoserija hatchback, max cena 8000, max km 200000, brez poškodovanih).
2. Kopiraj URL iz naslovne vrstice rezultatov.
3. Prilepi ga v `searches.json` pod `url` (zamenjaj obstoječega).

Skript ima še dodatno varovalo (cena, km, besede kot "karambol", "za dele"), ampak glavno filtriranje dela avto.net.

## Opombe

- Če avto.net blokira GitHub strežnike (captcha), bo v logu v Actions napaka "captcha/blokada" – javi mi in preklopim na Playwright.
- GitHub Actions cron je lahko zamaknjen za nekaj minut, "takoj" pomeni v ~10–15 min.
- V zasebnem repozitoriju je meja 2000 min/mesec brezplačno; 10-minutni cron porabi ~4300 min/mesec, zato je **javni repozitorij** (neomejeno) boljša izbira, ali pa cron na 20–30 min. Kanal ntfy ostane skrit v secretu.
