# Daily Job Search: roz ka guide

Ye tool roz **122 companies ke official job boards** padhta hai (Amazon, Google, Uber, PhonePe, JPMorgan, Oracle, ...). Har job ko aapke profile se score karta hai aur ek dashboard dikhata hai jahan se aap seedha company ke official job page par jaakar apply kar sakte ho.

> **Ye khud kabhi apply ya submit nahi karta.** Ye sirf public job listings padhta hai. Apply hamesha aap khud karte ho.

---

## ▶️ Play button (roz ek click)

**Finder mein ye file double-click karo:**

```
AI Job Search/Daily Job Search.command
```

Ye kya karta hai:
1. Terminal window khulti hai aur saari companies scan hoti hain (read-only, **5–15 minute**).
2. Excel export banta hai (`autoapply_data/exports/`).
3. **Dashboard browser mein khul jaata hai.**

| File | Kab use karein |
|---|---|
| `Daily Job Search.command` | Roz subah ek baar. Naya scan karke dashboard kholta hai. |
| `Open Dashboard.command` | Dashboard dobara dekhna ho. Scan nahi karta, turant khulta hai. |

**Tip:** `Daily Job Search.command` ko Finder se **Dock** mein drag kar do. Phir roz bas Dock par ek click.

Pehli baar macOS warning de to file par **right-click → Open** karo.

**Claude app ke andar dekhna ho:** Claude ko bolo *"job dashboard dikhao"*. Ye `.claude/launch.json` wala `job-dashboard` preview kholta hai, jo sirf aapke computer par (127.0.0.1) chalta hai. Dhyan rakho: wahan lagaye "Mark applied" marks browser wale marks se alag save hote hain.

### Terminal se chalana ho to

```bash
cd "/Users/ayushgupta/IdeaProjects/LLD_2026/AI Job Search"
```

```bash
.venv/bin/python -m autoapply daily
```

Sirf dashboard kholna ho (scan ke bina):
```bash
.venv/bin/python -m autoapply daily --no-scan
```

---

## Roz ka routine (10–15 minute)

1. **Play button dabao.** Scan chalne tak chai pi lo ☕
2. Dashboard mein **High match** tab kholo. **Bengaluru** filter lagao.
3. **NEW** badge wali jobs pehle dekho; ye pichhle 48 ghante mein aayi hain.
4. Job pasand aaye: **Open job page ↗** dabao, company ki site par details padho aur wahin apply karo.
5. Apply karne ke baad dashboard mein **Mark applied** dabao.
6. Pasand nahi aayi: **Not interested** dabao, wo list se hat jayegi.
7. Hafte mein ek-do baar **Check manually** tab kholo. Wahan wo companies hain jinki site automatic nahi padhi ja sakti (list neeche hai).

---

## Dashboard samjho

### Tabs
| Tab | Matlab |
|---|---|
| **High match** | Score 70+ aur koi rukawat nahi. Title, experience, skills aur location sab fit. **Yahin se shuru karo.** |
| **Potential** | Score 50–69. Thoda kam fit (jaise junior title, ya kuch skills missing). |
| **Review** | Khud dekhna padega: data/SRE/frontend jaisa alag role, Staff level, location saaf nahi, ya description nahi mila. |
| **Applied** | Jin par aapne "Mark applied" dabaya. Yahan se **CSV download** bhi kar sakte ho. |
| **Check manually** | Wo companies jinki site automatic nahi padhi ja sakti. Har ek ka link aur wajah ke saath. |

**NOT ELIGIBLE** jobs dashboard par nahi dikhti (galat role, bahut senior/junior, ya aisi jagah jahan aap kaam nahi kar sakte). Wo Excel ki "All open jobs" sheet mein hain.

### Filters
- **All places / Bengaluru / Other India / Abroad**
- **Search box:** title, company ya city likho
- **New (48h) only:** sirf nayi jobs
- **Show applied / hidden:** applied aur not-interested wali bhi dikhao

### Badges
| Badge | Matlab |
|---|---|
| **NEW** | Pichhle 48 ghante mein pehli baar dikhi. |
| **IN TRACKER** | Ye job pehle se `job_search_tracker.csv` mein hai (shayad aap draft ya apply kar chuke ho). |
| **APPLIED date** | Aapne Mark applied dabaya tha. |
| **CHECK POSTING** | Posting ke text mein kuch ajeeb mila, jaise chhupe hue instructions. Dhyan se padho. |

**"Why this score"** kholne par dikhta hai ki score kaise bana: title fit, experience (posting kitne saal maangti hai vs aapke 6.1), skills match aur location.

### Header
- **Last full scan:** aakhri poora scan kab hua. 1 din se purana ho to laal warning aati hai.
- **Newer partial re-scan:** agar beech mein sirf kuch companies dobara scan hui hon.

> "Mark applied", "Not interested" aur "Checked" sirf **isi browser** mein save hote hain (local storage). Browser data clear kiya to ye marks chale jayenge, par jobs nahi. Asli record ke liye neeche wala tracker step karo.

---

## Apply kaise karein

1. Dashboard mein **Open job page ↗** dabao. Ye company ki official site kholta hai.
2. **Tailored CV aur cover letter chahiye?** Claude mein likho:
   ```
   /apply <job ka link>
   ```
   Claude pehle fit check karega, phir us job ke liye CV aur cover letter banayega.
3. Form **aap khud bharte ho aur Submit aap khud dabate ho.**
4. Apply karne ke baad:
   - Dashboard mein **Mark applied** dabao.
   - Tracker mein record karwao. Claude ko likho: *"Maine Uber Sr Software Engineer - Membership pe apply kiya, tracker mein daal do"*.
   - Baad mein result aaye (interview ya reject) to `/outcome` use karo.

**Resume:** hamesha original PDF `Ayush_Gupta_Walmart_2026.pdf` upload karo (SHA-256 `f90b4dcb…1ed374`). Check karne ke liye:
```bash
.venv/bin/python -m autoapply resume verify
```

---

## Check manually wali companies

In companies ki site automatic nahi padhi ja sakti. Wajah ye hai ki unki koi public job API nahi hai, ya unki site automated requests mana karti hai, aur hum wo rule nahi todte. Dashboard ke **Check manually** tab mein har ek ka link hai. Hafte mein 1–2 baar khol kar Bengaluru/India backend roles dekh lo.

| Wajah | Kuch companies |
|---|---|
| Apni site, public API nahi | Apple, LinkedIn, Microsoft, Nvidia, PayPal, Qualcomm, Adobe, Cisco, Mastercard, Swiggy, Zepto, Zerodha, Myntra, Zoho, Salesforce |
| Site ne automated access mana kiya | Flipkart, Goldman Sachs, Visa, Bloomberg, Morgan Stanley, Akamai |
| Workday ne "429 rate limit" diya | Target, CrowdStrike, Palo Alto Networks, BrowserStack, Intel, Sprinklr. **Ye har scan mein apne aap dobara try hoti hain.** |

---

## Excel export

Har Play button run ke baad `autoapply_data/exports/autoapply_<date>.xlsx` banti hai, jisme 3 sheets hain:
- **Matches:** High, Potential aur Review jobs
- **All open jobs:** saari jobs, NOT ELIGIBLE bhi
- **Company scan status:** har company ka status aur wajah

---

## Kuch galat lage to

| Problem | Kya karein |
|---|---|
| Dashboard purana dikh raha hai | Play button dobara dabao. Header mein "Last full scan" ka time dekho. |
| "another scan is running" | Ek scan pehle se chal raha hai. Use khatam hone do. Dashboard phir bhi pichhle results dikhayega. |
| Scan beech mein band ho gaya | Ye chalao: `.venv/bin/python -m autoapply scan --resume` |
| "429" / "failed" kuch companies ke liye | Site ne thodi der ke liye mana kiya. Kuch mat karo; agla scan dobara try karega. |
| Galat job HIGH mein dikhi | Claude ko batao (title + company). Rules theek karke `rescore` chala denge. |
| ".venv folder is missing" | Neeche "First-time setup" dekho. |
| Kisi company ko list mein jodna hai | Claude ko bolo: *"<company> ko job search mein add karo"*. Official portal dhoondh kar verify karke `autoapply/ats/portals.yaml` mein jodega. |

### Kaam ke commands
```bash
.venv/bin/python -m autoapply report --quiet-companies
```
```bash
.venv/bin/python -m autoapply status
```
```bash
.venv/bin/python -m autoapply scan --only phonepe uber
```

---

## First-time setup (sirf tab jab `.venv` na ho)

```bash
cd "/Users/ayushgupta/IdeaProjects/LLD_2026/AI Job Search" && python3 -m venv .venv && .venv/bin/pip install -r requirements-autoapply.txt
```

---

## Files kahan hain

| Kya | Kahan |
|---|---|
| Play button | `Daily Job Search.command`, `Open Dashboard.command` |
| Dashboard | `autoapply_data/dashboard/index.html` |
| Excel / CSV exports | `autoapply_data/exports/` |
| Database (saari jobs ki history) | `autoapply_data/autoapply.db` |
| Aapka profile (scoring ke liye) | `autoapply_data/candidate.yaml` |
| Company → job portal mapping | `autoapply/ats/portals.yaml` |
| Logs | `autoapply_data/logs/` |
| Technical details | `autoapply/README.md`, `autoapply/ARCHITECTURE.md` |

`autoapply_data/` git mein commit nahi hota (`.gitignore` mein hai), kyunki usme aapka personal data hai.

---

## Safety rules (hamesha lagu)

- **Kabhi automatic apply ya submit nahi.** Sirf public job listings padhna.
- Har company ki `robots.txt` aur rate limit ka respect. Mana kiya to manual list mein daal dete hain, bypass nahi karte.
- Resume PDF kabhi badla nahi jaata; har baar hash check hota hai.
- Experience: dates ke hisaab se (Nov 2020 se, abhi 6.1 saal). Walmart title: **Senior Software Engineer**.
- Logs mein email aur phone chhupa diye jaate hain.
