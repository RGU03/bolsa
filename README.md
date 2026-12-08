# Gráficos de bolsa con listas y avisos por Telegram: guía paso a paso

Al terminar tendrás:

- Una página web tuya, gratuita, para ver el gráfico de cualquier acción (con medias de 50, 100 y 200 y MACD).
- Listas de favoritos que puedes crear y editar.
- Dos búsquedas automáticas cada día laborable a las 22:00 (hora de Madrid), con el resultado en tu Telegram y en dos listas nuevas: "Compra - fecha" y "Venta - fecha". También puedes lanzarlas con un botón.

**Coste:** 0 €. **Tiempo:** entre 45 y 60 minutos la primera vez. **Conocimientos:** ninguno, solo copiar y pegar con cuidado.

Los nombres de algunos botones de Cloudflare y GitHub pueden cambiar un poco con el tiempo. Si no ves exactamente uno, busca el más parecido.

---

## Qué es cada cosa (para no perderte)

| Nombre | Para qué lo usamos |
|---|---|
| **Telegram (bot)** | Es quien te envía los mensajes con los resultados. |
| **GitHub** | Es como un disco duro en internet donde guardamos los ficheros de la web. Además ejecuta las búsquedas cada día y publica tu página. |
| **Cloudflare (Worker)** | Es un mini servicio en internet que obtiene los precios, guarda tus listas y lanza la búsqueda cuando pulsas el botón. |

## Hoja de apuntes

Imprime esta tabla o cópiala en un papel. Irás anotando datos que necesitarás más adelante. **Los tokens y la clave son como contraseñas: no se los des a nadie.**

| Dato | Dónde lo consigues | Tu valor |
|---|---|---|
| TOKEN del bot | Parte 1 | |
| CHAT_ID | Parte 1 | |
| USUARIO de GitHub | Parte 2 | |
| Nombre del repositorio | Parte 2 (usaremos `bolsa`) | bolsa |
| TOKEN de GitHub | Parte 3 | |
| URL del Worker | Parte 4 | |
| CLAVE de la aplicación | La inventas tú en la Parte 4 | |

---

## Parte 0. Preparar los ficheros

1. Descarga el fichero `bolsa.zip`.
2. Descomprímelo:
   - **Windows:** clic derecho sobre el zip y "Extraer todo".
   - **Mac:** doble clic sobre el zip.
3. Se creará una carpeta `bolsa` con estos ficheros: `alerts.py`, `index.html`, `worker.js`, `universo_extra.txt` y `README.md`. Es posible que no veas la carpeta `.github`, porque empieza por un punto y el ordenador la oculta. No la necesitas: la crearemos a mano en la Parte 2.
4. Para **abrir un fichero y ver su texto**: clic derecho sobre él, "Abrir con", "Bloc de notas" (Windows) o "TextEdit" (Mac). Lo necesitarás para copiar el contenido de `worker.js`.

---

## Parte 1. Crear el bot de Telegram (5 minutos)

1. Abre Telegram en el móvil (o en web.telegram.org).
2. En el buscador escribe **BotFather**. Elige el que tiene el check azul de verificado y pulsa **Iniciar** (Start).
3. Escribe `/newbot` y envíalo.
4. Te pide un **nombre** para el bot. Escribe, por ejemplo, `Mis avisos de bolsa`.
5. Te pide un **usuario** que debe acabar en `bot`. Escribe, por ejemplo, `tunombre_bolsa_bot`. Si dice que está cogido, prueba con otro.
6. BotFather te responde con un mensaje que incluye una línea parecida a `123456789:AAFxxxxxxxxxxxxxxxxxxxxxxxxxxxx`. Ese es tu **TOKEN del bot**. Cópialo y anótalo en la hoja de apuntes.
7. En ese mismo mensaje hay un enlace a tu bot (`t.me/tunombre_bolsa_bot`). Púlsalo, abre el chat, pulsa **Iniciar** (Start) y escribe `hola`. Este paso es obligatorio: sin él, el bot no puede escribirte.
8. En el ordenador, abre el navegador y entra en esta dirección, sustituyendo `TOKEN` por tu token (sin espacios y sin los signos < >):

   `https://api.telegram.org/botTOKEN/getUpdates`

   Ejemplo: `https://api.telegram.org/bot123456789:AAFxxxxxxxx/getUpdates`. Fíjate en que la palabra `bot` va pegada justo delante del token.
9. Aparecerá un texto largo. Busca la parte `"chat":{"id":` seguida de un número, por ejemplo `987654321`. Ese número es tu **CHAT_ID**. Anótalo.
   - Si ves `"result":[]` (vacío), es que no hiciste el paso 7. Vuelve a escribir `hola` a tu bot y recarga la página.

---

## Parte 2. Crear tu cuenta de GitHub y subir los ficheros

### 2.1 Crear la cuenta
1. Entra en **github.com** y pulsa **Sign up**.
2. Escribe tu email, una contraseña y un nombre de usuario. **Anota el nombre de usuario**: será parte de la dirección de tu web. Mejor en minúsculas y sin espacios.
3. Resuelve el puzle y confirma el email con el código que te llegue. Elige el plan **gratuito** (Free).

### 2.2 Crear el repositorio (la "carpeta" en internet)
1. Arriba a la derecha pulsa el botón **+** y elige **New repository**.
2. En **Repository name** escribe `bolsa` (sin espacios ni tildes).
3. Marca la opción **Public**. Es necesario para que la web sea gratuita. No es peligroso: en los ficheros no hay contraseñas ni datos tuyos.
4. No marques ninguna otra casilla (ni "Add a README", ni ".gitignore", ni licencia).
5. Pulsa el botón verde **Create repository**.

### 2.3 Subir los ficheros
1. En la página que aparece busca el enlace **uploading an existing file** y púlsalo. (Si no lo ves, pulsa **Add file** y luego **Upload files**.)
2. Abre la carpeta `bolsa` de tu ordenador y **arrastra a la ventana del navegador estos cinco ficheros**: `alerts.py`, `index.html`, `worker.js`, `universo_extra.txt`, `README.md`.
3. Espera a que aparezcan los cinco en la lista.
4. Abajo pulsa el botón verde **Commit changes**. (Dejas el mensaje como está.)

### 2.4 Crear el fichero del horario (el que pone la alarma de las 22:00)
1. En la página principal del repositorio pulsa **Add file** y luego **Create new file**.
2. En el cuadro de arriba "Name your file…" escribe **exactamente** esto: `.github/workflows/alerts.yml`. Al escribir cada `/` verás que se crean carpetas solas. Es normal.
3. En el cuadro grande de abajo pega el texto del **Anexo** de esta guía (el final del documento). Pégalo completo y sin cambiar nada: los espacios del principio de las líneas son importantes.
4. Arriba a la derecha pulsa el botón verde **Commit changes…** y, en la ventana que sale, otra vez **Commit changes**.
5. Comprueba que en la página del repositorio ves una carpeta `.github` y los cinco ficheros.

---

## Parte 3. Crear el token de GitHub (el permiso para el botón "Buscar ahora")

1. Arriba a la derecha pulsa tu **foto de perfil** y elige **Settings**.
2. En el menú de la izquierda, casi al final, pulsa **Developer settings**.
3. Pulsa **Personal access tokens** y luego **Fine-grained tokens**.
4. Pulsa **Generate new token** (si te pide la contraseña, escríbela).
5. Rellena:
   - **Token name:** `bolsa`
   - **Expiration:** elige "Custom" y pon la fecha más lejana que te deje (como máximo un año). Apunta en el calendario renovarlo ese día.
   - **Repository access:** elige **Only select repositories** y selecciona `bolsa`.
6. Baja hasta **Permissions**, abre **Repository permissions**, busca **Actions** y cambia a **Read and write**. No toques nada más.
7. Pulsa **Generate token** y confirma. Aparece un texto que empieza por `github_pat_`: es tu **TOKEN de GitHub**. **Cópialo ahora y anótalo**: no se puede volver a ver.

---

## Parte 4. Configurar Cloudflare

### 4.1 Crear la cuenta
1. Entra en **dash.cloudflare.com/sign-up** y regístrate con tu email y una contraseña. Confirma el email.
2. Si te pregunta por un dominio ("Add a domain" / "Add a site"), no lo necesitas: salta ese paso o ciérralo hasta ver el panel principal. Usa siempre el plan gratuito (Free).

### 4.2 Crear el Worker y pegar el código
1. En el menú de la izquierda pulsa **Workers & Pages** (puede estar dentro de **Compute**).
2. Pulsa **Create application** y luego **Start with Hello World!** (a veces hay que pulsar también **Get started**).
3. En el nombre escribe `bolsa` y pulsa **Deploy**. Si te pide elegir un nombre de subdominio `workers.dev`, pon el que quieras y confirma.
4. Pulsa **Edit code**. Se abre un editor con un código de ejemplo.
5. Haz clic dentro del código, pulsa **Ctrl + A** (Mac: **Cmd + A**) para seleccionarlo todo y pulsa **Suprimir** para borrarlo.
6. En tu ordenador abre el fichero `worker.js` con el Bloc de notas o TextEdit (mira la Parte 0), pulsa **Ctrl + A**, luego **Ctrl + C** (Mac: Cmd + A, Cmd + C) para copiar todo.
7. Vuelve al editor de Cloudflare y pega con **Ctrl + V** (Mac: Cmd + V).
8. Pulsa el botón **Deploy** de arriba a la derecha (a veces se llama **Save and deploy**).
9. Anota la **URL del Worker**. Tiene esta forma: `https://bolsa.tu-subdominio.workers.dev`. La ves en la página del Worker (por ejemplo en **Settings** y **Domains & Routes**). Anótala **sin barra (/) al final**.
10. Compruébalo: abre en el navegador tu URL seguida de `/chart?symbol=AAPL&range=1y`. Por ejemplo `https://bolsa.tu-subdominio.workers.dev/chart?symbol=AAPL&range=1y`. Debe salir un texto largo lleno de números. Si sale un error o una página en blanco, repite los pasos 4 a 8 asegurándote de haber pegado todo el código.

### 4.3 Crear el almacén de listas (KV)
1. En el menú de la izquierda pulsa **Storage & Databases** y luego **Workers KV**.
2. Pulsa **Create instance** (o **Create a namespace**). Ponle el nombre `listas` y pulsa **Add** (o **Create**).
3. Vuelve a **Workers & Pages** y entra en tu Worker `bolsa`.
4. Abre la pestaña **Bindings**, pulsa **Add binding** y elige **KV namespace**.
5. En **Variable name** escribe **exactamente** `LISTAS` (en mayúsculas). En **KV namespace** elige `listas`. Pulsa **Add binding** (o **Deploy**).

### 4.4 Añadir las claves
1. En tu Worker abre la pestaña **Settings** y busca **Variables and Secrets**. Pulsa **Add**.
2. Crea estas tres variables, una a una:

   | Type | Variable name | Value |
   |---|---|---|
   | **Secret** | `APP_KEY` | Una clave que **inventas tú**: 12 o más caracteres, letras y números, sin espacios (por ejemplo `Bolsa2026Mesa77`). **Anótala en la hoja de apuntes**. |
   | **Secret** | `GH_TOKEN` | El token de GitHub de la Parte 3 (empieza por `github_pat_`). |
   | **Text** | `GH_REPO` | `USUARIO/bolsa`, cambiando USUARIO por tu usuario de GitHub. Ejemplo: `maria123/bolsa`. |

3. Pulsa **Deploy** para guardar los cambios.

---

## Parte 5. Poner la URL del Worker en la web

1. Entra en GitHub, abre tu repositorio `bolsa` y pulsa sobre el fichero **index.html**.
2. Arriba a la derecha pulsa el icono del **lápiz** (Edit this file).
3. Busca la línea 61, que dice así: `const API = "https://TU-WORKER.workers.dev";`. (Truco: pulsa Ctrl + F y escribe `TU-WORKER`.)
4. Cambia solo el texto entre comillas por tu URL del Worker. Debe quedar, por ejemplo: `const API = "https://bolsa.tu-subdominio.workers.dev";`. Mantén las comillas y el punto y coma, y no pongas barra (/) al final.
5. Arriba a la derecha pulsa **Commit changes…** y, en la ventana, **Commit changes**.

---

## Parte 6. Publicar la web

1. En tu repositorio pulsa la pestaña **Settings** (arriba) y, en el menú izquierdo, **Pages**.
2. En **Build and deployment**, en **Source** elige **Deploy from a branch**.
3. En **Branch** elige `main`, deja la carpeta en `/ (root)` y pulsa **Save**.
4. Espera uno o dos minutos y recarga la página. Aparecerá un mensaje del estilo "Your site is live at `https://USUARIO.github.io/bolsa/`". Esa es la dirección de tu web. **Guárdala en favoritos.**
5. Ábrela. La primera vez te pedirá la **Clave de la aplicación**: escribe la `APP_KEY` que inventaste. Se queda guardada en ese navegador.
6. Prueba escribiendo `SAN.MC` en el cuadro de arriba y pulsando Intro: debería salir el gráfico del Santander.

---

## Parte 7. Guardar los secretos para las búsquedas diarias

1. En tu repositorio de GitHub pulsa **Settings**, luego **Secrets and variables** y **Actions**.
2. Pulsa **New repository secret** y crea estos cuatro, uno por uno (en **Name** el nombre exacto, en **Secret** el valor, y **Add secret**):

   | Name | Secret (el valor) |
   |---|---|
   | `TELEGRAM_TOKEN` | El token del bot (Parte 1) |
   | `TELEGRAM_CHAT_ID` | El número CHAT_ID (Parte 1) |
   | `WORKER_URL` | La URL del Worker, sin barra al final (Parte 4) |
   | `APP_KEY` | La clave que inventaste (Parte 4) |

---

## Parte 8. Probar que todo funciona

1. En tu repositorio pulsa la pestaña **Actions**. Si aparece un aviso para activar los workflows, pulsa el botón verde para habilitarlos.
2. En la columna izquierda pulsa **Búsquedas de bolsa**. A la derecha pulsa **Run workflow**, deja la rama `main` y pulsa el botón verde **Run workflow**.
3. Recarga la página: aparecerá una fila con un círculo **amarillo** (en marcha). Tarda entre 5 y 15 minutos.
4. Cuando termine:
   - **Círculo verde con ✓:** todo bien. Te habrán llegado dos mensajes de Telegram, "Compra - fecha" y "Venta - fecha". Ambos pueden decir "Sin resultados hoy", y es normal: depende del mercado.
   - **Círculo rojo con ✗:** hay un error. Pulsa en la fila, luego en **buscar**, abre el paso que tiene la ✗ y copia las últimas líneas. Con eso se puede encontrar el problema.
5. En tu web pulsa **Actualizar listas**. Si hubo resultados, verás las listas "Compra - fecha" y "Venta - fecha".
6. Prueba también el botón **Buscar ahora** de la web: debe decir "Búsqueda lanzada…".

---

## Cómo se usa cada día

- **Ver un gráfico:** escribe el nombre o el código del valor y pulsa Intro. Códigos: Estados Unidos `AAPL`, España terminan en `.MC` (`SAN.MC`), Alemania terminan en `.DE` (`SAP.DE`). Según escribes salen sugerencias.
- **Cambiar lo que ves:** el periodo (1, 2, 5 o 10 años) y las casillas Media 50, Media 100, Media 200 y MACD.
- **Listas:**
  - Escribe un nombre y pulsa **Crear lista**.
  - Pulsa sobre una lista para desplegar sus valores. Pulsa un valor para ver su gráfico.
  - Para meter un valor: abre su gráfico y, en la lista, pulsa **Añadir** (con el nombre del valor).
  - Para quitarlo: pulsa la **×** junto al valor.
  - Para borrar una lista entera con todos sus valores: pulsa **Eliminar lista** y confirma.
- **Búsquedas:**
  - **Compra:** revisa el S&P 500, el Nasdaq 100, la bolsa española (mercado continuo, small caps y BME Growth) y la alemana.
  - **Venta:** revisa solo los valores de **tus** listas de favoritos.
  - Se ejecutan solas de lunes a viernes a las 22:00 (hora de Madrid) o cuando pulses **Buscar ahora**.
  - Las listas "Compra - fecha" y "Venta - fecha" de más de 14 días se borran solas. **Tus listas no se borran nunca.** Eso sí: no llames a una lista tuya con ese formato exacto (por ejemplo "Compra - 2026-01-01").

---

## Si algo falla

| Qué ves | Qué hacer |
|---|---|
| La web dice "clave incorrecta" | La clave que escribiste no es igual a `APP_KEY` de Cloudflare. Recarga la página y escribe la correcta. |
| "No se pudo cargar" un gráfico | O el código del valor está mal escrito, o la URL del Worker en `index.html` (Parte 5) está mal. Debe terminar en `.workers.dev` y no tener barra final. |
| Las listas no cargan o no se guardan | Revisa en Cloudflare, pestaña Bindings, que la variable se llama exactamente `LISTAS` y apunta a `listas`. |
| "Buscar ahora" da error | Revisa en Cloudflare `GH_REPO` (formato `usuario/bolsa`), que `GH_TOKEN` no haya caducado y que tenga el permiso Actions en **Read and write**. |
| No llegan mensajes de Telegram | Comprueba `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID` en los secretos de GitHub, y que pulsaste **Iniciar** en tu bot. |
| La búsqueda no se ejecuta sola | GitHub desactiva las tareas programadas de un repositorio público si pasan 60 días sin ninguna actividad en él. Entra en **Actions** y reactívala con el botón verde. También puede retrasarse; si se retrasa más de una hora ese día, se salta: usa **Buscar ahora**. |
| Un valor español o alemán no sale en las búsquedas | Añádelo a `universo_extra.txt`: en GitHub abre el fichero, pulsa el lápiz, añade una línea con el código (por ejemplo `ABC.MC`) y confirma con Commit changes. |
| Error rojo en Actions | Copia las últimas líneas del paso con la ✗ (Parte 8, punto 4) y pídele ayuda a Claude. |

## Mantenimiento

- **Token de GitHub:** cuando caduque (Parte 3), crea otro igual y cámbialo en Cloudflare, en `GH_TOKEN`.
- **Cambiar la clave de la web:** cambia `APP_KEY` en Cloudflare y en los secretos de GitHub (deben ser iguales). En cada navegador te pedirá la nueva.
- **Seguridad:** no compartas ningún token ni la clave. Si crees que se han filtrado, crea otros nuevos y sustitúyelos.

---

## Anexo: contenido del fichero `.github/workflows/alerts.yml`

Copia y pega exactamente este texto (Parte 2.4):

```
name: Búsquedas de bolsa
on:
  schedule:
    - cron: "0 20 * * 1-5"   # 22:00 en horario de verano (CEST)
    - cron: "0 21 * * 1-5"   # 22:00 en horario de invierno (CET); el script descarta la hora que no toca
  workflow_dispatch:
jobs:
  buscar:
    runs-on: ubuntu-latest
    timeout-minutes: 180
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install requests pandas lxml yfinance
      - run: python alerts.py
        env:
          TELEGRAM_TOKEN: ${{ secrets.TELEGRAM_TOKEN }}
          TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
          WORKER_URL: ${{ secrets.WORKER_URL }}
          APP_KEY: ${{ secrets.APP_KEY }}
```
