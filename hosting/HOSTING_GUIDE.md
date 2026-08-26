# Hosting h2f - the HL7 v2 to FHIR converter API

Same shape as Project 5's hosting, and worth saying out loud again before you touch
anything: there is no Streamlit app here. The thing you built *is* a REST API -
`h2f/api.py`, a FastAPI service - and the thing you host is that API itself, running
somewhere public. There's no separate demo layer to wrap it in. Once it's deployed,
the API's own auto-generated `/docs` page is the demo: open it in a browser, and
you're looking at your own service live. Anyone with the URL can do the same, or just
hit it with curl - and for this particular API, curl is often the easier tool, for
reasons Step 4 explains.

Three pieces, three free places, same shape as the earlier projects:

1. The **code** lives on GitHub.
2. The **tests** run in GitHub Actions on every push.
3. The **service itself** runs on Render's free tier - a real public URL serving the
   real FastAPI app, not a screenshot of it.

All three are free at this size. No credit card.

---

## Step 1 - Put the code on GitHub

### 1a. Check Git knows who you are

Only needed once per machine.

```powershell
git config --global user.name "Your Name"
git config --global user.email "mathuransada@gmail.com"
```

### 1b. The .gitignore

There's already a `.gitignore` at `build_from_scratch/.gitignore`. Since you're pushing
the whole `06_hl7_to_fhir_converter/` folder as one repo (so `hosting/` and
`build_from_scratch/` sit together the way the deploy expects), add a `.gitignore` at
the project root too - `06_hl7_to_fhir_converter/.gitignore` - with the same rules, so
nothing generated at the top level leaks in either:

```
.venv/
__pycache__/
*.pyc
.pytest_cache/
.ipynb_checkpoints/
.env
out/
```

Why these matter, briefly:

- `.venv/` - your local virtual environment (hundreds of files). Never goes in Git.
- `__pycache__/`, `*.pyc`, `.pytest_cache/` - Python and pytest's own scratch files.
  Regenerated automatically; committing them just adds noise.
- `.env` - if you ever add a secret (an API key, say), it goes here. Git remembers
  every commit forever, so a secret committed once is leaked forever even if you
  delete it in a later commit. This project doesn't need one today - Render needs no
  key, there is no external API this service calls - but the habit is worth having
  before the day you do need one.

What is **not** ignored, and should show up in `git status` as tracked:
`build_from_scratch/data/sample/adt_a01.hl7`,
`build_from_scratch/data/sample/adt_a03.hl7`,
`build_from_scratch/data/sample/oru_r01.hl7`, and
`build_from_scratch/data/sample/oru_r01_sparse.hl7`. That's deliberate, not an
oversight: those four files are small, synthetic, deterministic sample messages -
`generate_samples.py` produces byte-for-byte the same four files every time it's rerun,
built from a made-up patient (Chad Scott, MRN696853) and a made-up metabolic panel.
There is no real patient anywhere in them, nothing to regenerate secretly, and the demo
is more useful with them checked in - `curl --data-binary @adt_a01.hl7` (Step 4) only
works if that file is actually in the repo you deployed.

### 1c. Push the whole project folder, not just build_from_scratch

Push `06_hl7_to_fhir_converter/` as the repo root, with `hosting/` and
`build_from_scratch/` as siblings inside it - same reasoning as Project 5. Render's
"root directory" setting (Step 3) expects to find `build_from_scratch/` at a known path
inside the repo; if you push only the inner folder, that path won't line up and
render.yaml (Step 3d) won't resolve either.

### 1d. Initialize, stage, commit

From `06_hl7_to_fhir_converter/`:

```powershell
git init
git add .
git commit -m "Initial commit: h2f converter API + hosting"
```

Sanity-check before you push:

```powershell
git status
```

You should **not** see `.venv/`, `.env`, or `.pytest_cache/` listed as tracked. You
**should** see the four `.hl7` files under `build_from_scratch/data/sample/`. If a
`.venv/` folder shows up as staged, the `.gitignore` isn't catching it - run
`git rm -r --cached build_from_scratch/.venv`, fix the ignore rule, and commit again,
before you push.

### 1e. Make the empty repo on github.com

1. Go to github.com, sign in.
2. Top-right, click the **+** then **New repository**.
3. Name it something like `hl7-to-fhir-converter` or `h2f`. Lowercase, hyphens, no
   spaces.
4. Leave it **Public** - recruiters need to see it, and public repos get unlimited
   free GitHub Actions minutes.
5. Do **not** check "Add a README", "Add .gitignore", or "Add a license" - leave the
   new repo completely empty, otherwise your first push hits a merge conflict.
6. Click **Create repository**.

### 1f. Connect and push

Copy the repo URL GitHub shows you (the `https://github.com/yourname/h2f.git` one),
then:

```powershell
git remote add origin https://github.com/YOURNAME/h2f.git
git branch -M main
git push -u origin main
```

The first push pops a browser sign-in or credential prompt - use it (a typed password
no longer works; use the browser flow or a Personal Access Token). Refresh the GitHub
page and confirm your files are there, including the four `.hl7` samples under
`build_from_scratch/data/sample/`.

---

## Step 2 - Turn on CI (run the tests automatically)

`build_from_scratch/tests/` has 28 tests covering the parser, the field mappings, the
FHIR bundle builder, the structural + spec validation, and the API itself (via
FastAPI's `TestClient`, which calls the app in-process over `httpx` - no real server,
no network needed). Right now those only run when you type `pytest`. GitHub Actions
runs them for you, on GitHub's machines, on every push, for free.

### 2a. Copy the workflow into place

A workflow only runs from `.github/workflows/` in your repo - nowhere else. This
hosting folder ships a ready-made one at `hosting/github_actions/tests.yml`. From the
project root:

```powershell
mkdir .github\workflows
copy hosting\github_actions\tests.yml .github\workflows\tests.yml
git add .github\workflows\tests.yml
git commit -m "Add CI: run pytest on every push"
git push
```

### 2b. What it does

Open `.github/workflows/tests.yml` and read the comments - it's written to be read.
On every push (or pull request, or a manual click from the Actions tab) it:

1. Checks out your code onto a fresh Ubuntu box.
2. Installs Python 3.12.
3. Installs `build_from_scratch/requirements.txt` (fastapi, uvicorn, httpx, pytest,
   fhir.resources).
4. Runs `pytest -v` inside `build_from_scratch/`.

The `working-directory: build_from_scratch` line on the install and test steps matters:
it stands the runner inside that folder because that's where the `h2f` package and
`tests/` live. Run pytest from the repo root instead and it wouldn't find either. It
also means the 28 tests include real FHIR R4 spec validation via `fhir.resources` on
every push - CI is not just checking that the code runs, it's checking that the
Bundles the code produces are actually valid FHIR, offline, every time.

### 2c. Watch it run, add the badge

1. Repo's **Actions** tab - a run should already be going, triggered by your push.
2. Click in, click the **pytest** job, watch the steps go green (or red, with a log
   telling you which assertion failed).
3. Back on the workflow page, the `...` menu has **Create status badge** - copy the
   Markdown it gives you and paste it at the top of your README:

```markdown
![Tests](https://github.com/YOURNAME/h2f/actions/workflows/tests.yml/badge.svg)
```

Public repos get unlimited free Actions minutes, and this workflow only runs on push -
nothing to schedule or manage.

---

## Step 3 - Deploy the real API to Render (free tier)

This is the actual point of this project's hosting: a public URL where
`https://your-service.onrender.com/convert` takes a raw HL7 v2 message and hands back
real FHIR JSON, computed by your real `h2f` code, running on a server you don't own or
maintain.

Render is the primary recommendation here because it deploys a plain Python web
service - no Dockerfile required, no Gradio/Streamlit-shaped assumptions to work
around - and it has a genuinely free tier for exactly this shape of app. Two paths
below: the **manual dashboard** path (do this first - you see every field as you type
it, which makes typos easy to catch) and the **Blueprint** path (a `render.yaml` file
that does the same thing in one click, once you've seen the fields once and trust
them).

### 3a. Sign up

Go to https://render.com and sign up with your GitHub account. Authorize Render to see
your repos (it needs read access to deploy from one).

### 3b. Manual path - create the web service by hand

1. Dashboard -> **New** -> **Web Service**.
2. Connect your GitHub account if prompted, then pick the `h2f` (or whatever you
   named it) repository.
3. Fill in the fields exactly:

   | Field | Value |
   |---|---|
   | **Name** | `h2f-api` (or anything - this becomes part of your URL) |
   | **Root Directory** | `build_from_scratch` |
   | **Runtime** | `Python 3` |
   | **Build Command** | `pip install -r requirements.txt` |
   | **Start Command** | `uvicorn h2f.api:app --host 0.0.0.0 --port $PORT` |
   | **Instance Type** | **Free** |

   Two of these are the ones people get wrong:

   - **Root Directory: `build_from_scratch`** - this tells Render "stand inside this
     folder before running anything else." Without it, Render looks for
     `requirements.txt` at the repo root, doesn't find it (it's a level down), and the
     build fails immediately. This is exactly the same idea as the CI workflow's
     `working-directory`.
   - **`--host 0.0.0.0`, not `127.0.0.1`** - `serve.py`'s default (`127.0.0.1`) only
     accepts connections from inside the same machine. Render's health checker and the
     outside world both reach your process over the network, from a different
     machine - `0.0.0.0` means "accept connections on any interface," which is what a
     hosted service needs. `--port $PORT` matters too: Render assigns the port at
     runtime and expects your process to bind to whatever it hands you, not a
     hardcoded 8000.

4. Click **Create Web Service**. Render clones the repo, `cd`s into
   `build_from_scratch`, runs the build command, then the start command. First deploy
   takes a couple of minutes - watch the log scroll. When it says "Live," Render shows
   you a URL like `https://h2f-api.onrender.com`.

5. Open `https://h2f-api.onrender.com/docs` in a browser. That's the FastAPI
   interactive docs page, generated automatically from `api.py` - the exact same page
   you'd see locally at `127.0.0.1:8000/docs`, just now on the public internet.

### 3c. If the deploy goes red

- **"requirements.txt not found"** - Root Directory is wrong or missing. It must be
  `build_from_scratch`, spelled exactly, no leading slash.
- **Health check fails / service never goes "Live"** - almost always the host/port.
  Double check the start command says `--host 0.0.0.0 --port $PORT` verbatim, not
  `127.0.0.1` and not a hardcoded `8000`.
- **`ModuleNotFoundError: No module named 'fastapi'`** (or uvicorn, fhir.resources) -
  the build command didn't run, or Root Directory pointed somewhere without
  `requirements.txt`. Re-check both fields.
- **First request after a while hangs for 30-60 seconds, then works** - this isn't a
  bug, see the free-tier note below.

### 3d. The one-click alternative - render.yaml Blueprint

`hosting/render.yaml` describes the exact same service as a file, so Render can read
it straight from your repo instead of you typing the table above into the dashboard.
Once you've done 3b once and understand each field, this is the faster way to
reproduce it (on a new repo, or after deleting and recreating the service):

1. Push `render.yaml` to the **root** of your repo (not inside `hosting/` - copy it
   up; Render's Blueprint scan looks for `render.yaml` at the top level by default):

   ```powershell
   copy hosting\render.yaml render.yaml
   git add render.yaml
   git commit -m "Add Render Blueprint spec"
   git push
   ```

2. Render dashboard -> **New** -> **Blueprint** -> pick your repo. Render parses
   `render.yaml`, shows you the one service it found (`h2f-api`, free plan, root dir
   `build_from_scratch`), and you click **Apply** to create it.

Read `hosting/render.yaml` - it's commented line by line, including the
`healthCheckPath: /health`, which points at the `GET /health` endpoint already in
`h2f/api.py` so Render can confirm the service actually came up before it calls the
deploy successful.

### 3e. The free-tier caveat - read this before your interview

Render's **free** web service instance type sleeps after roughly 15 minutes with no
incoming requests, and wakes on the next request - which then takes something like
30-60 seconds while the container spins back up, before it responds. Every request
after that is fast again, until it goes idle and sleeps once more.

This is fine for a portfolio piece and fine to explain out loud ("it's on a free tier,
first hit after a while has a cold start, then it's instant") - it is not fine for
anything that needs to always answer instantly, which is exactly why Render's paid
tiers exist. If you're demoing this live, hit the URL yourself a minute before the
call to wake it up.

### 3f. Alternatives, briefly

Render is the simplest free option for a plain FastAPI app - no Dockerfile needed.
Three others worth knowing about if Render ever doesn't fit, all of which use
`hosting/Dockerfile` in this folder as-is:

- **Railway** - similar free-tier ergonomics, deploys straight from a GitHub repo,
  also happy to build from `requirements.txt` directly or from a Dockerfile.
- **Fly.io** - free allowance is compute credits rather than a fixed free web service,
  and it deploys from a Dockerfile by default (`fly launch` generates one for you if
  you don't have one) - `hosting/Dockerfile` works for it as-is.
- **Hugging Face Spaces (Docker SDK)** - Spaces is built around Gradio/Streamlit
  apps, but it also supports a raw **Docker** SDK: you create a Space, choose
  "Docker" as the SDK, and push a `Dockerfile` - HF builds and runs whatever it says,
  which for this project means a plain FastAPI service instead of the
  Gradio/Streamlit UI Spaces normally expects. Useful to know if you ever want your
  demo sitting next to other HF-hosted work, but Render remains the more direct path
  for an API-shaped project like this one.

All three need the same `Dockerfile` shape as `hosting/Dockerfile` in this folder (see
its header comment for exactly how to build it - short version: copy it into
`build_from_scratch/` and build from there, so its `COPY` paths line up with the
`h2f/` package).

---

## Step 4 - The demo IS the API, but this one takes a raw body - read this before you curl it

Once `https://h2f-api.onrender.com` is live, you're done - there is no second step
where you build a UI on top of it. `/docs` is the demo, same as every other project in
this roadmap that ships an API. But `h2f` has one wrinkle the others don't:
`POST /convert` doesn't take JSON - it takes the **raw HL7 v2 message as a plain text
body**. Look at `api.py`: the handler reads `await request.body()` directly, not a
Pydantic model. That's deliberate - HL7 v2 isn't JSON, and re-wrapping it in a JSON
envelope (`{"message": "MSH|^~\\&|..."}`) would mean escaping every `\r` segment
separator and every embedded `|`, `^`, `~` delimiter, which is exactly the kind of
busywork a real interface engine doesn't make you do either.

FastAPI's `/docs` "Try it out" button still works for `/convert` - Swagger UI gives you
a text box and lets you paste the raw message into it - but a raw-body endpoint like
this is often just easier to test straight from a terminal, where you can point curl
at an actual file on disk instead of copy-pasting multi-line text into a browser
widget. Both work; curl is usually less fiddly for this one endpoint specifically.

Swap in your real deployed URL and run these from `build_from_scratch/` (so the sample
paths resolve) against your own deployed service:

```powershell
# service info
curl "https://h2f-api.onrender.com/"

# liveness check - also what Render's health check hits
curl "https://h2f-api.onrender.com/health"

# convert an ADT admit message -> Patient + Encounter FHIR Bundle
curl -X POST https://h2f-api.onrender.com/convert --data-binary "@data/sample/adt_a01.hl7"

# convert an ORU lab-result message -> Patient + Encounter + 5 Observations
curl -X POST https://h2f-api.onrender.com/convert --data-binary "@data/sample/oru_r01.hl7"

# feed it garbage on purpose - confirms the 422 path works, not just the happy path
curl -X POST https://h2f-api.onrender.com/convert --data-binary "not an HL7 message"
```

`--data-binary` matters over plain `-d` or `--data`: HL7 segments are separated by `\r`
(carriage return), and `-d` can mangle newlines depending on your shell. `--data-binary`
sends the file exactly as-is, byte for byte, which is what the parser expects.

The response for a successful convert has three top-level keys - `bundle` (the FHIR R4
transaction Bundle itself), `source` (the MSH header info: message type, trigger event,
control ID, timestamp - kept separate from the Bundle on purpose, see the README's bug
story about why), and `validation` (`structural_ok`, `structural_issues`,
`spec_validation`, `spec_issues` - the real `fhir.resources` check running against your
live deployed output, not just locally).

---

## What production adds

This is an honest demo, not a production interface engine. Naming exactly what's
missing is itself a hiring signal - it shows you know where the line is.

- **Coverage.** This project maps a handful of MSH/PID/PV1/OBR/OBX fields for two
  trigger events (ADT A01/A03, ORU R01). The official
  [HL7 v2-to-FHIR Implementation Guide](https://build.fhir.org/ig/HL7/v2-to-fhir/)
  covers vastly more segments, more message types, and more HL7 versions (2.3 through
  2.8.x) than this toy mapper ever attempts to. Real interfaces have to handle Z-segments
  (site-specific custom fields), repeating segments, and message types this project has
  never seen.
- **A real interface engine, not a script.** A production HL7 integration runs inside
  something like Mirth Connect (now NextGen Connect) - open source, and the thing this
  project's logic most resembles in miniature. That engine adds queuing (messages don't
  get lost if the destination is briefly down), retries, ACK/NACK handling (HL7's own
  acknowledgment protocol - the sender needs to know the message was received and
  processed, not just accepted over the wire), and routing across dozens of message
  types and dozens of destination systems at once. `h2f` does none of that: it's a
  stateless request/response converter, one message at a time, no queue behind it.
- **PHI, and why the free/public/synthetic combination is safe here specifically.**
  `data/sample/*.hl7` is synthetic - a made-up patient, a made-up MRN, made-up lab
  values - and it's the only data this deployed service ever sees unless you feed it
  something else. That is exactly why hosting it free and public is fine: no real PHI
  ever touches this instance. That said, `h2f` is stateless and read-only by
  design - `POST /convert` computes a response and keeps nothing, there's no database,
  no file gets written, nothing persists between requests - which is a meaningfully
  different risk profile from a service that stores what you send it. It's *that*
  combination (synthetic input today, and no persistence even if real input showed up)
  that makes this particular free-tier deployment defensible. It does not generalize:
  a real deployment carrying real HL7 traffic - real patient names, real MRNs, real lab
  results flowing hospital-to-hospital - would need to run inside an environment
  covered by a signed Business Associate Agreement (BAA) under HIPAA, with access
  controls, audit logging, and encryption in transit and at rest. A free public Render
  instance is not that environment, and swapping in real messages here - even once,
  even for a quick test - would be a HIPAA problem, not just a bad idea.

The one-line version worth having ready in an interview: *this is a real converter over
a small slice of the v2-to-FHIR mapping guide - production needs the full IG's segment
coverage behind a real interface engine with queuing and ACK/NACK, and it never runs
outside a BAA-covered environment once real HL7 traffic is involved.*
