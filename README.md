# Hornbeak Baltic klimata pārskats Streamlit vidē

Šī versija saglabā karti ar sensoru punktiem, izvērsamos grafikus, mēnešu un nedēļu filtrus, kopsavilkumu un CSV importu. Komplektā iekļauts sākotnējais 2026. gada 23.–29. novembra CSV. Jūsu esošos papildu CSV var ielasīt no arhīva rezerves kopijas.

## 1. Augšupielādē GitHub

1. Izvelc visu ZIP. Atver mapi **Hornbeak-Streamlit**.
2. GitHub izveido **New repository**, piemēram, `hornbeak-klimats`, ar redzamību **Private**. Vari to izveidot ar sākuma README, lai uzreiz būtu filiāle `main`.
3. Repo atver **Add file → Upload files**. Ievelc izvilktās mapes saturu, ieskaitot mapi `frontend`, un apstiprini **Commit changes**. Ja repo ir tukšs, izmanto lapā piedāvāto **uploading an existing file**.
4. Pārbaudi, ka `app.py`, `requirements.txt`, `advangrid.py` un `frontend` redzami tieši repo sākumlapā. `frontend` mapē jābūt `index.html`.

[GitHub failu augšupielādes pamācība](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)

## 2. Palaid Streamlit Community Cloud

1. Atver [Streamlit Community Cloud](https://share.streamlit.io/) un pieslēdz savu GitHub kontu. Atļauj Streamlit piekļuvi šim privātajam repo. Lai publicētu no repo, vajadzīgas tā administratora tiesības.
2. Spied **Create app → Yup, I have an app**. Norādi savu repo, filiāli `main` un **Main file path** vērtību `app.py`.
3. Spied **Deploy**. Kad parādās adrese, atver to. Pirms pievieno kolēģus, pārbaudi, ka lietotnes iestatījumos tā ir **Private**.
4. Kolēģus pievieno ar **Share**, ievadot viņu e-pastus. Privātam pārskatam skatītāji pierakstās Streamlit. Community Cloud dokumentācijā šobrīd norādīta viena privāta lietotne vienlaikus.

[Streamlit izvietošana](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Piekļuve privātam GitHub repo](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account) · [Privātās lietotnes kopīgošana](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)

## 3. Pievieno Advangrid, kad ir piekļuve

No Advangrid vajadzīga API servera HTTPS adrese un lasīšanas atslēga jūsu sensoriem. Skats ar CSV un karti darbojas arī pirms šo vērtību ievadīšanas.

Streamlit atver **Advanced settings → Secrets** pirms izvietošanas vai **Settings → Secrets** pēc tās. Ielīmē šīs divas rindas un aizstāj vērtības pēdiņās ar Advangrid izsniegtajām vērtībām.

```toml
ADVANGRID_API_BASE_URL = "IEVIETO_ADVANGRID_HTTPS_ADRESI"
ADVANGRID_API_TOKEN = "IEVIETO_ADVANGRID_ATSLĒGU"
```

Adreses laukā der Advangrid apstiprinātā servera pamatadrese vai pilnā pamatadrese ar `/api/v1.25f`. Atslēgas laukā ielīmē pašu atslēgu, kas sākas ar `adv01.`. Izmanto **Save** un atver **Tiešsaistes mērījumi** vai **Mape**. Aktīva Streamlit sesija atkārtoti pārbauda datus apmēram ik pēc piecām minūtēm.

Atslēgas ievadei izmanto Streamlit **Secrets**. GitHub ievieto tikai komplektā sagatavotos projekta failus.

[Streamlit Secrets pamācība](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

## 4. Pārnes savu CSV arhīvu

Vecajā bezsaistes pārskatā spied **Failu arhīvs → Lejupielādēt arhīva kopiju**. Jaunajā Streamlit pārskatā spied **Failu arhīvs → Ielasīt arhīva kopiju** un izvēlies JSON failu. Vari arī pievienot oriģinālos CSV.

Šajā komplektā papildu CSV glabājas tajā pārlūka profilā, kurā tos ielasīji. Kolēģiem savu kopiju var pārnest ar arhīva JSON. Esošās ChatGPT vietnes kopīgais arhīvs uz Streamlit automātiski nepāriet.

## Ja pārskatu gribi atvērt no savas mājaslapas

Savā mājaslapā vai iekštīklā vari pievienot pogu **Klimata pārskats**, kas atver privātās lietotnes `streamlit.app` adresi. Streamlit Community Cloud oficiāli atbalsta publisku lietotņu iegulšanu lapā. Privātam pārskatam izmanto saiti. Ja vajadzīga atvēršana zem sava uzņēmuma domēna, izvieto lietotni savā hostingā ar HTTPS un piekļuves kontroli.

[Streamlit iegulšanas dokumentācija](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app/embed-your-app)

## Papildu iespēja — palaišana uz sava datora

Atver projekta mapi terminālī un izpildi šīs komandas. Nepieciešams Python.

```text
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Lokālai Advangrid pieslēgšanai izveido `.streamlit/secrets.toml` un ielīmē abas iepriekš minētās rindas. Šis fails ir iekļauts `.gitignore`. Ja failus augšupielādē GitHub pārlūkā ar roku, atslēgas failu nepievieno.
