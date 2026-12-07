# TIAM — የትራንስፖርት መሰረተ ልማት መረጃ አስተዳደር ሲስተም
### (Transport Infrastructure Asset Management System)
**አዲስ አበባ ትራንስፖርት ቢሮ — የትራንስፖርት መሰረተ ልማት ሀብቶች አስተዳደር ዳይሬክቶሬት**

---

## 1. ይህ ፓኬጅ ምን ይዟል?

```
tiam-system/
├── backend/              ← FastAPI + PostgreSQL ትክክለኛ ሴንትራል ሲስተም (ዋናው ዳታቤዝ እዚህ ነው)
│   ├── app/
│   │   ├── main.py       ← መነሻ (entrypoint)
│   │   ├── models.py     ← የዳታቤዝ ሠንጠረዦች (Users, Terminals, Shelters, Issues, Notifications, AuditLog)
│   │   ├── schemas.py    ← API input/output validation
│   │   ├── auth.py       ← የይለፍ ቃል ማመስጠሪያ + JWT ቶክን
│   │   ├── deps.py       ← ፈቃድ ማረጋገጫ (roles) + ኦዲት መዝገብ መፃፊያ
│   │   └── routers/      ← auth, terminals, shelters, issues, notifications, reports, audit
│   ├── data/             ← ከቢሮው ነባር Excel የተወሰደ real seed data (JSON)
│   ├── seed_from_json.py ← የመጀመሪያ ዳታ መጫኛ ስክሪፕት
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── index.html        ← ነጠላ-ፋይል ፍሮንትኤንድ (Tailwind + Chart.js) ከ backend ጋር በቀጥታ የሚገናኝ
├── render.yaml            ← Render.com "Blueprint" ለ 1-ጠቅታ deploy
└── README.md  (ይህ ፋይል)
```

### ለምን ይህ ከላክኸው ፋይል (tiam.html) ይለያል?
የላክኸው `tiam.html` ያማረ ፍሮንትኤንድ ንድፍ ነበረው፤ ነገር ግን ሁሉንም መረጃ **በብሮውዘር localStorage ብቻ** የሚያስቀምጥ ነበር —
ይህ ማለት እያንዳንዱ ኮምፒተር የራሱ የተለየ ዳታ ይኖረዋል፣ ወደ ሴንትራል ዳታቤዝ የሚላክ ነገር የለም፣ እና ማንኛውም ሰው በቀላሉ
browser console ከፍቶ ዳታውን መቀየር ይችላል (ምንም ኦዲት/ፀረ-ማጭበርበር ጥበቃ የለውም)። ይሄ ደግሞ በትክክል የጠየቅከውን
"ወደ ተቋም የሚላክ፣ በሴንትራል የሚቆጣጠር፣ ማጭበርበርን የሚከላከል" ዓላማ ስለሚቃረን፣ የንድፉን መንፈስ እና የሚሞሉትን መስኮች እንደያዝኩ፣
ከስር ትክክለኛ ሴንትራል ዳታቤዝ (PostgreSQL)፣ user authentication፣ role-based permission እና
**ሊሰረዝ የማይችል የኦዲት መዝገብ (append-only audit log)** ያለው እውነተኛ backend ሰርቼልሃለሁ።

---

## 2. የሲስተሙ ዋና ዋና ባህሪያት

| ፍላጎትህ | የተፈፀመበት መንገድ |
|---|---|
| ሴንትራል ዳታቤዝ + ተቆጣጣሪ | PostgreSQL (Render) + `central` ሚና ያለው ተጠቃሚ |
| በሁሉም ቅርንጫፍ መረጃ መሙያ | `data_entry` ሚና ያለው ተጠቃሚ የራሱን ክ/ከተማ ብቻ ይሞላል/ያርማል |
| አዲስ መመዝገብ / ኢዲት / መሰረዝ | ሙሉ CRUD API ለ ተርሚናል እና መጠለያ (soft-delete, መረጃ ፈፅሞ አይጠፋም) |
| ስህተት ሲኖር ለሴንትራል ማንቂያ (alert) | `POST /api/issues` → ወዲያውኑ `Notification` ይፈጠራል፣ ፍሮንትኤንድ ላይ 🔔 ይታያል |
| ሴንትራል ብቻ ችግር መዝጋት | `PUT /api/issues/{id}/resolve` — ለ `admin`/`central` ብቻ ተፈቅዷል |
| ሳይንሳዊ ሪፖርት ለውሳኔ | `GET /api/reports/scientific` — ራስ-ሰር ትንታኔ + ምክረ ሃሳብ |
| በሎግኢን የሚከፈት | JWT-based login (`/api/auth/login`) |
| ዳታ መጭበርበር/መስረቅ መከላከል | (ሀ) ሁሉም ፅሁፍ ተግባር (create/update/delete/login/resolve) ወደ `audit_logs` ሠንጠረዥ ይመዘገባል፤ ይህ ሠንጠረዥ ምንም edit/delete API የለውም። (ለ) የይለፍ ቃል በ bcrypt ተመስጥሮ ይቀመጣል፤ ጥሬ ፅሁፍ ፈፅሞ አይታይም። (ሐ) JWT ቶክን ጊዜው ያልፋል (default 8 ሰዓት)። (መ) Role-based scoping፦ data_entry ተጠቃሚ የሌላ ክ/ከተማ መረጃ መቀየር አይችልም። |
| ማን እንደሞላ ማሳየት | እያንዳንዱ Terminal/Shelter መዝገብ `created_by_id` እና `updated_by_id` አለው፤ ሙሉ ታሪክ በ `/api/terminals/{id}/history` ይታያል |
| ፍሮንትኤንድ ዳሽቦርድ | KPI ካርዶች + bar chart (Chart.js) + ሠንጠረዦች + ፍለጋ |

**ሚናዎች (Roles):** `admin` (ሙሉ ስልጣን)፣ `central` (ይገመግማል/ይዘጋል/ሁሉንም ያያል)፣
`data_entry` (የራሱን ክ/ከተማ ይሞላል)፣ `viewer` (ለንባብ ብቻ)።

---

## 3. በቅድሚያ በኮምፒውተርህ ላይ መሞከር (Local test)

```bash
cd tiam-system/backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

# የመጀመሪያ ዳታ (ከቢሮው Excel የተገኘ) ለመጫን፦
python seed_from_json.py

# ሲስተሙን ማስነሳት፦
uvicorn app.main:app --reload
```
- API Docs (Swagger): http://localhost:8000/docs
- Default admin፦ `admin` / `ChangeMe#2026` (ወዲያውኑ ቀይረው!)

ፍሮንትኤንድ ለመሞከር `frontend/index.html` በቀጥታ በብሮውዘር ክፈት፤ ከፍ ብሎ በሚታየው ቢጫ ባር ላይ
`http://localhost:8000` ብለህ "አስቀምጥ" ተጫን።

---

## 4. ወደ Render.com ማስገባት (ደረጃ በደረጃ)

### Option A — Blueprint (ፈጣኑ መንገድ)
1. ይህን ፎልደር በ GitHub repository ላይ push አድርግ (ከስር ያለውን መመሪያ ይመልከቱ)።
2. Render.com → **New +** → **Blueprint** → repository-ህን ምረጥ።
3. Render ራሱ `render.yaml`ን አንብቦ **PostgreSQL ዳታቤዝ** እና **Web Service** ሁለቱንም በራስ-ሰር ይፈጥራል።
4. `FIRST_ADMIN_PASSWORD` የሚለውን Environment Variable ብቻ Render dashboard ላይ ገብተህ ራስህ ሙላው (ደህንነቱ የተጠበቀ password)።
5. Deploy ሲጨርስ የሚሰጥህን URL (ለምሳሌ `https://tiam-backend.onrender.com`) ቅዳ።

### Option B — በእጅ (Manual) — የላክኸውን መመሪያ የሚከተል
1. **GitHub ላይ መስቀል** — Repository ክፈት (ለምሳሌ `tiam-backend`)፣ ይህን ፎልደር ሙሉ push አድርግ።
2. **PostgreSQL መፍጠር** — Render → New + → PostgreSQL → ስም ስጠው (`tiam-db`) → Free Plan → "Internal Database URL" ቅዳ።
3. **Web Service መፍጠር** — Render → New + → Web Service → repo አገናኝ →
   - Root Directory: `backend`
   - Environment: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Environment Variables፦ `DATABASE_URL` (ከደረጃ 2)፣ `SECRET_KEY` (የራስህ የደህንነት ቁልፍ)፣
     `FIRST_ADMIN_USERNAME`፣ `FIRST_ADMIN_PASSWORD`
4. Deploy ከተጠናቀቀ በኋላ `https://<your-app>.onrender.com/docs` ላይ Swagger UI ይከፈታል።
5. **የመጀመሪያ ዳታ ለመጫን** (አንዴ ብቻ)፦ Render dashboard → service-ህ → **Shell** ትር ውስጥ፦
   ```
   python seed_from_json.py
   ```

### ፍሮንትኤንድን ማስተናገድ
`frontend/index.html`ን ወደ ማንኛውም ነፃ ስታቲክ ሆስቲንግ (Netlify, Vercel, GitHub Pages, ወይም Render Static Site)
መስቀል ትችላለህ፤ ከዚያ ሲከፈት "API አድራሻ" ብለህ የ Render backend URL-ህን አንዴ ታስገባለህ (በ browser ውስጥ ይቀመጣል)።

> ⚠️ **ማስታወሻ፦** Render Free Plan ከ15 ደቂቃ እንቅስቃሴ-አልባነት በኋላ "ይተኛል"፣ እንደገና ሲጠራ ለመነሳት ~30-60 ሰከንድ
> ይወስዳል። ለቋሚ አገልግሎት Render's paid plan ወይም ቢሮው የራሱ ሰርቨር ሲዘጋጅ ወደዚያ መቀየር ይመከራል
> (ይህን ለመቀየር `DATABASE_URL`ን ብቻ መቀየር በቂ ነው፤ ኮዱ ራሱ አይቀየርም)።

---

## 5. የደህንነት ምክሮች (ከ deploy በኋላ ወዲያውኑ)
1. የ `admin` የይለፍ ቃል ቀይር (UI ባይኖረውም Swagger `/docs` → `/api/auth/users/{id}` PUT በኩል ትችላለህ፣
   ወይም ራስህ endpoint ጨምረህ "change my password" ልትጨምር ትችላለህ)።
2. `SECRET_KEY`ን ረጅምና የማይገመት አድርግ (render.yaml ላይ `generateValue: true` ስላለ Render ራሱ ይፈጥራል)።
3. `CORS_ORIGINS`ን ወደ ፍሮንትኤንድህ ትክክለኛ domain ብቻ ገድብ (ለምሳሌ `https://tiam.yourbureau.gov.et`)
   ከ `*` ይልቅ፣ ፍሮንትኤንድህ ቋሚ domain ካገኘ በኋላ።
4. ለእያንዳንዱ ቅርንጫፍ/ክ.ከተማ የተለየ `data_entry` አካውንት ፍጠር እንጂ አንድ የጋራ አካውንት አትጠቀም —
   የኦዲት መዝገቡ ትርጉም እንዲኖረው (ማን እንዳደረገ በትክክል ለማወቅ)።

---

## 6. ተጨማሪ ማስፋፊያ ሃሳቦች (የወደፊት ስራ)
- Alembic database migrations (አሁን ባለው ኮድ ጠረጴዛዎች በራስ-ሰር ይፈጠራሉ፤ ለውጥ ሲመጣ migration ይመከራል)
- የካርታ ላይ መገኛ ለ Terminals/Shelters ማሳየት (coordinates ቀድሞ ተመዝግቧል)
- Email/SMS ማንቂያ ለ central ተቆጣጣሪዎች (አሁን በ system notification ብቻ ነው)
- Excel export ለሪፖርቶች
- ቢሮው የራሱ ሰርቨር ሲያዘጋጅ፦ `DATABASE_URL`ን ወደ እዛ ዳታቤዝ መቀየር ብቻ በቂ ነው
