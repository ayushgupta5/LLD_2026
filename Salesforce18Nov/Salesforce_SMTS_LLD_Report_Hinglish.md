# Salesforce SMTS Low-Level Design: Evidence-Based Interview Report (Hinglish)

*Research date: 18 Nov 2026. Primary source: LeetCode Discuss. Posts ko site ke apne data API se poora padha gaya. Secondary sources: Medium, Substack, aur Glassdoor/Blind/Reddit/1point3acres, jahan khul sake.*

**Report kaise padhein.** Is report mein teen tarah ke statements hain, aur har ek pe label laga hai:
- **[Fact]**: source mein jo actually likha hai. `A07` jaisa source ID §10 ki audit table se match karta hai.
- **[Inference]**: alag-alag sources ko dekh kar jo pattern mujhe dikha.
- **[Recommendation]**: aapko kya karna chahiye, meri raay mein.

§6 ke saare problem statements, requirement lists aur follow-up answers **mere reconstruction** hain. Candidates aksar bas ek line likhte hain ("design an elevator"), isliye poore prompts interview-style mein dobara likhe gaye hain. Ye quotes nahi hain.

---

## 1. Executive Summary

**[Fact]** Mujhe **27 firsthand reports** mili jahan Salesforce **SMTS** candidate ne LLD/design question ka naam bataya hai aur round clearly pehchana ja sakta hai (Tier A). Ye June 2024 se August 2026 ke beech post hui hain. 5 aur reports Tier B hain, jahan level ya round clear nahi hai. Lagbhag 30 reports dusre levels (AMTS/MTS/LMTS/PMTS/full-stack) ki hain; inhe maine SMTS evidence mein count nahi kiya.

**[Fact]** SMTS par koi ek question dominate nahi karta. Independent SMTS reports ke hisaab se repeat hone wale questions:

| Question family | SMTS reports (Tier A) | Sabse recent SMTS report |
|---|---|---|
| Notification service / notification library / YouTube-style notifications (Observer) | **4** | Jul 2026 (`A01`) |
| Elevator system (state + dispatch algorithm) | **3** | Aug 2026 (`A02`) |
| Parking lot (concurrency follow-ups ke saath) | **3** (+1 MTS report jismein panel par SMTS interviewer tha) | May 2025 (`A17`) |
| Pub-sub / in-memory message queue (Kafka-like, offsets, thread-safe) | **2** (+1 jahan Observer ko Kafka producer/consumer tak extend karwaya) | Jul 2026 (`A03`) |
| Food-delivery app (order state machine + agent assignment) | **2** (+1 LMTS) | May 2026 (`A04`) |
| Board games (Snake & Ladder, Monopoly class diagrams) | 2 (+5 MTS/LMTS par) | Mar 2025 |
| Baaki sab (stock trading app, thread-safe task scheduler, service-dependency impact analyzer, cab booking, Spotify, Stack Overflow, logging framework, bike rental, movie booking, e-commerce cart, LFU cache, B2B marketplace) | 1-1 | alag-alag |

**[Inference]** Questions alag hain, lekin unke peeche ki skills kaafi overlap karti hain:
1. **Event-driven / producer-consumer design.** Notifications, pub-sub aur message queues 27 mein se 6–7 SMTS reports hain; ye sabse bada cluster hai. Sabse naye do reports textbook Observer nahi, balki real systems ki tarah frame kiye gaye the: ingestion, filtering, offsets, thread safety.
2. **Stateful entities jinke legal transitions hain, plus ek pluggable decision algorithm.** Elevator, food-delivery orders, trading orders aur parking spots, sab isi shape ke hain.
3. **SMTS par concurrency expected hai.** Candidates ne explicitly report kiya: thread-safe working code, offsets, concurrent booking, aur multi-thread vs distributed locking ke follow-ups (`A06`, `A08`, `A20`, `A25`). Ek SMTS candidate ko is feedback ke saath reject kiya gaya: *"did not sufficiently demonstrate the level of design thinking expected for an SMTS role"* (`A11`). Do aur candidates ne bataya ki LLD performance ki wajah se unka level badla (`C-5416333` aur `A05`).
4. **Format team ke hisaab se badalta hai.** Kahin pure LLD discussion, kahin LLD + working code ("machine coding"), kahin LLD HLD round ke andar, aur kahin hiring-manager round ke andar. Isliye **dono** ki taiyari karein: class-diagram discussion **aur** ~45 minute mein compile hone wala Java.

**[Recommendation] Priority order.** Top 10 mein se har ek ka poora analysis §6 mein hai, compiled aur tested Java ke saath:

1. Notification Service (multi-channel, rules/filters, retries, priority)
2. Pub-Sub / In-Memory Message Queue (topics, partitions, consumer groups, offsets)
3. Elevator System (LOOK algorithm + dispatch strategy)
4. Parking Lot (concurrency-safe allocation, pricing strategy)
5. Thread-safe Task / Job Scheduler (bina polling ke delay)
6. Food Delivery (order state machine, agent assignment, idempotent payment)
7. Movie / Seat Booking (expiry wala seat hold, all-or-nothing locking)
8. Stock Trading App (order book, price-time matching)
9. Splitwise (split strategies, exact money arithmetic, debt simplification)
10. LRU/LFU Cache with pluggable eviction (thread-safe)

**Seedhi baat, limits.** LeetCode posts self-reported hain, aksar chhoti hain, aur team pe depend karti hain. Sample chhota hai: 2.5 saal mein lagbhag 27 SMTS reports. Koi question 3–4 baar aaya hai to wo ek signal hai, guarantee nahi. Kai secondary sources (Blind, Reddit, 1point3acres, Glassdoor detail pages) khul nahi sake; details §10 mein.

---

## 2. Research Methodology

**Collection: LeetCode Discuss (primary).**
- LeetCode Discuss ke apne search mein keyword `salesforce` se, most recent order mein query kiya. 1,000 results tak peeche gaya, jo 31 Mar 2024 tak pahunchta hai.
- Wahi posts rakhi jinke title mein "Salesforce" hai aur date **1 May 2024 – 18 Nov 2026** hai. Internship, support-engineer, TPM, resume-review aur offer-comparison threads hata diye. **661 posts** bachi.
- **Saari 661 posts ka full body text** download kiya aur design signals search kiye: `LLD`, `low level`, `machine coding`, `OOD`, `object oriented`, `class diagram`, `design a/an/the`, `design round`. 118 hits mile. Baaki posts mein bhi `design`/`round` dhoondha jinka title experience ya interview wala tha (~100 aur).
- Har relevant post manually padhi aur nikala: date, level, YOE, location, round, question, follow-ups, outcome. Jin posts ke key sections extraction mein kat gaye the, unka full text dobara khola.
- "Salesforce kaunse LLD questions poochta hai?" type posts ke comment threads spot-check kiye. Unmein sirf suni-sunaai baatein thi (parking lot, Amazon locker, chess, snake & ladder), jinhe Tier C mana.

**Secondary sources.** Web searches chalayi: Salesforce SMTS LLD interview experience; Salesforce Senior Member of Technical Staff LLD; Salesforce LLD round; design round; machine coding round; India SMTS; MTS/SMTS design; low level design questions; OOP design. Medium aur Substack par mile candidate write-ups khole. Reddit, Blind, 1point3acres aur enginebogie padhe nahi ja sake (§10).

**Evidence tiers** (aapki definition ke hisaab se):
- **Tier A.** Salesforce candidate kehta hai ki usne **SMTS** ke liye interview diya aur question ka naam batata hai, aur round LLD, design ya machine coding ke roop mein pehchana ja sakta hai.
- **Tier B.** Salesforce candidate ne design question bataya, lekin level ya round clear nahi hai. Jaise: title mein SMTS likha hai par offer MTS-3 ka mila, ya bina context ke question post kiya gaya.
- **Tier C.** Salesforce par **dusre level** (AMTS/MTS/LMTS/PMTS/full-stack) par poocha gaya, ya comments, aggregators ya prep guides mein suni-sunaai baat.
- **Tier D.** Generic LLD questions jinke liye Salesforce ka koi evidence nahi mila.

**De-duplication rules jo lagaye.**
- "Tanu" ka Medium post (MTS, Nov 2025) aur LeetCode post 7299688 **ek hi experience** hai. Ek baar count kiya.
- LeetCode 5732465 aur 5727294 ek hi MTS candidate ke hain; ek baar count kiya.
- 6151834, 6162551 ka follow-up hai; ek baar count kiya.
- 7840961, 7840794 ka compensation post hai.
- Aggregator sites (codingkaro, techscreen) par re-posts **count nahi** kiye.

**Dates ka handling.** Audit table mein **post date** di hai. Jahan candidate ne alag interview date bataya, wo bhi di hai (jaise "May 2025 mein post, Feb 2025 mein interview").

**Jo LLD nahi maana, isliye exclude kiya.**
- Pure HLD rounds: distributed rate limiter, Dropbox, metric collection, flash sale, TinyURL, property-listing migration.
- DSA rounds, chahe title mein "design" ho, jaise "design a queue with getMax() in O(1)" (`7330654`).
- Frontend system-design rounds, jaise Slack ka send-message UI (`7369785`).

---

## 3. Verified Salesforce SMTS LLD Questions (Tier A)

Sabse naye pehle. "Outcome" candidate ka apna bataya hua hai. Post IDs ka URL: `https://leetcode.com/discuss/post/<ID>/`.

| ID | Posted (interview) | Level / YOE / Location | Round | LLD question & reported details | Reported follow-ups | Outcome |
|---|---|---|---|---|---|---|
| A02 | 24 Aug 2026 | SMTS, ~5 YOE, India | R2 "LLD / Design" | **Elevator system**: objects aur unki responsibilities, elevator state, customer wait time kam karna | Controller/scheduler algorithm par deep dive, jo decide karta hai kaunsi car request serve karegi | Nahi bataya |
| A01 | 29 Jul 2026 (hiring drive Jul 2026) | SMTS, India | LLD + HLD, 90 min | **Notification service**, template wala nahi, "real-world" wala: client businesses se events ka ingestion, event processing aur **filtering logic**, scalability aur extensibility | Ambiguous tha; problem samajhne mein hi kaafi time gaya | Candidate ko rejection ki ummeed thi |
| A03 | 15 Jul 2026 | SMTS (offer); US bank mein SDE-3 | R2 LLD | **Kafka jaisa pub-sub system** | — | Offer |
| A04 | 22 May 2026 | SMTS Backend | R4 HM round jismein LLD tha | **Food delivery app**: entities (User, Restaurant, MenuItem, Order, Cart, DeliveryAgent, Payment), **order state machine**, services ka separation | Delivery-agent assignment (nearest vs load-balanced), delivery ke beech agent unavailable, sync vs async confirmation, **idempotent payment retries**, push vs poll tracking, schema, menu caching | Nahi bataya |
| A05 | 9 Apr 2026 (Feb 2026) | LMTS ke liye apply, 9+ YOE, Hyderabad; **SMTS par downlevel** | R2 LLD | **Stock trading app**; interviewer ne functionality list aur criteria pehle se diye | — | Offer (SMTS) |
| A06 | 2 Mar 2026 | SMTS, 5 YOE | R3 "LLD + Coding", interviewer LMTS | Shuru hua **thread-safe task scheduler** se (pehle design, phir implementation). Candidate threads mein atak gaya, to question badal kar **Observer pattern implement karo** kar diya | Observer implementation ko **Kafka producer/consumer** tak extend karna, phir Kafka ke questions | Rejected |
| A07 | 13 Feb 2026 | SMTS | R2 "LLD + Coding" | Microservices ke liye **Service Dependency Impact Analyzer**: ek service fail ho to impact, impact ki depth, cyclic dependencies detect karna | Traversal, depth aur cycle detection implement karna | Selected |
| A08 | 28 Jan 2026 | SMTS | R2 LLD | **In-memory message queue**: producers, consumers, topics, multiple consumers, **offsets maintain karna**, **thread-safe**, **working code expected** | — | Nahi bataya |
| A09 | 1 Jan 2026 | SMTS, in-office drive | Design round (saath mein HLD question) | **Spotify ka LLD**, sirf class diagrams, whiteboard par | Passwords kaise store hote hain (BCrypt) | Rejected |
| A10 | 23 Dec 2025 | SMTS, 5 YOE | R2 DSA + LLD, 60 min virtual | **Elevator system** | — | Round positive; baad ke extra rounds ke baad rejected |
| A11 | 22 Dec 2025 | SMTS (loop mein "login page" system design bhi tha) | R2 "LLD", 60 min | **LFU cache**, poora implementation (~100 lines) | — | **Rejected**; feedback: SMTS-level design thinking kam thi |
| A12 | 7 Dec 2025 | SMTS (post title) | LLD | **Cab booking (Uber jaisa)**: ride request, driver accept/fulfil, passenger cancel, pickup/destination, **distance/ride type/time se fare** | — | Nahi bataya |
| A13 | 7 Dec 2025 | SMTS | Onsite "HLD-LLD combined" | **Businesses ko bechne wala marketplace platform** (details kam) | — | Nahi bataya |
| A14 | 6 Nov 2025 | SMTS | R2 | **Elevator service**, N floors, direction-change option ke saath | — | Nahi bataya |
| A15 | 14 Sep 2025 | SMTS (offer) | R2 "Low Level / Machine Coding" | **YouTube notifications (Observer pattern)**, **working code required** | — | Offer |
| A16 | 31 May 2025 (Feb 2025) | SMTS | R2 LLD | **Stack Overflow** | — | Nahi bataya |
| A17 | 27 May 2025 | SMTS, 7 YOE (ex-Amazon L5), **USA** | R5 system design: parking lot HLD + LLD, zyaada LLD | **Parking lot**: class diagrams, **sequence diagram**, DB design | — | Pass |
| A18 | 13 May 2025 (Feb 2025) | SMTS (SDE-3), 5.5 YOE | R2 LLD + HLD | **Zomato-style food delivery**: core functionality | Order-tracking table design, user tak notification kaise pahunchega, sabse paas wala delivery partner assign karna | Round "hire" |
| A21 | 25 Mar 2025 | SMTS, 4+ YOE | F2F "system design" round | **Snake & Ladder** game + OOP concepts | — | Candidate ko lagta hai rejected (Python fit) |
| A19 | 14 Mar 2025 (Substack) | SMTS, 5.5 YOE, Bangalore | R3 "LLD & Coding", 60 min | **Notification system/library**: email, SMS, push | Hints chahiye the; candidate ko laga design chal raha tha par structure kam tha | Rejected |
| A20 | 22 Feb 2025 | SMTS, 6.5 YOE (ex-Amazon, Microsoft), Hyderabad | R2 LLD | **Parking lot**: Factory, Strategy, Singleton ke saath class structure; DB schema | **Concurrency** (a) multi-threaded single process, (b) central DB wala distributed app; HM round ne failure-handling aur trade-off constraints add kiye | Offer |
| A22 | 23 Jan 2025 | SMTS, 6.5 YOE, Bangalore | R2 LLD + HLD | **Notification service**: ~40 min HLD, phir LLD (class diagrams, APIs, edge cases, design patterns) | — | Offer |
| A23 | 19 Dec 2024 | SMTS | R2 LLD | **Logging framework** | — | Result ka wait |
| A24 | 16 Sep 2024 (Aug–Sep 2024) | SMTS, 6 YOE (5+ MAANG mein) | R2 LLD | **Bike rental app**: use cases, class structure, interfaces | **`searchBikes(filters, location)` implement karna** | Selected |
| A25 | 8 Sep 2024 | SMTS, 6 YOE | R2 LLD | **Movie booking**: class structure, services/controllers, APIs, **concurrency handling**, DB schema, DB choice, indices, sharding | — | Selected |
| A26 | 9 Jul 2024 | SMTS, 8 YOE (Bangalore offer) | R2 LLD | **Parking lot** (R1 mein LRU cache tha, jise dusri policies tak extensible banane ki taareef hui) | — | Offer |
| A27 | 17 Jun 2024 (May 2024) | SMTS, Hyderabad | Do rounds | **Monopoly** class diagrams (problem-solving round mein); **e-commerce cart**: proper patterns ke saath shippable working code (LLD round) | Implementation choices ke peeche ka reasoning | Rejected |

**Process-level SMTS evidence (question ka naam nahi).**
- [Fact] `A-Padma` (Medium, Nov 2025, SMTS offer): LLD round mein OOD, abstractions aur interfaces, **thread safety**, clean API signatures, extensibility aur SOLID test hue; unhone production-style thread-safe Java likha.
- [Fact] `C-5416333` ne SMTS ke liye apply kiya, LLD feedback positive nahi aaya, aur MTS ka offer mila.
- [Fact] `A06` ke HM ne candidate ke 5 YOE ko team ke typical ~7 YOE se compare kiya.

---

## 4. Other Salesforce LLD Questions

### 4a. Tier B: Salesforce, lekin level ya round clear nahi

| ID | Posted | Kya unclear hai | Question | Notes |
|---|---|---|---|---|
| B1 | 26 Mar 2026 | Title mein SMTS, offer "MTS-3"; 6 YOE, Hyderabad | **Splitwise**: equal split, percentage split | Offer |
| B2 | 23 Aug 2026 | Level nahi bataya (7 YOE, Hyderabad) | **Job scheduler**, polling ki jagah delay par wait karna expected tha | Us round mein rejected |
| B3 | 2 Sep 2026 | Role ya round nahi; title "Salesforce LLD Question" | **Blinkit inventory service**: `checkAvailability`, `reserve` (temporary hold), `confirm`, `release` | Candidate ne review ke liye apna design post kiya |
| B4 | 22 Nov 2025 | SMTS **USA** offer, lekin round "Coding/Design" Q&A tha | LRU/LFU implement karna, hashmap internals; **stock-broker app** par design discussion: historical prices, ticker changes, pub/sub vs polling, Redis pub/sub | Offer. HLD (Ticketmaster) alag se poocha |
| B5 | 13 Nov 2025 | MTS post 7299688 wala hi Medium experience | (C mein count) | Duplicate, count nahi kiya |

### 4b. Tier C: Salesforce par reported, dusre levels ya hearsay

| Level | Posted | Question (LeetCode post ID) |
|---|---|---|
| MTS, ~2 YOE, Bangalore | 31 Oct 2026 | **BookMyShow**: city→movie→show→seats→pay; **seat locking**, failed payments, expired holds (8596242) |
| MTS, ~3 YOE | 8 Sep 2026 | **Ludo** (board ko 2D grid se path list mein badalna pada) (8508596) |
| AMTS, pool hiring | 10 Sep 2026 | **LRU cache**, production-ready OOP (8514030) |
| MTS | 14 Aug 2026 | **Splitwise** (requirements, entities, production-quality code) (8461169) |
| MTS, 3 YOE | 3 Sep 2026 | LRU cache (8500258) |
| MTS, Bangalore | 23 Jun 2026 | **BookMyShow** (8354296) |
| MTS | 10 Jun 2026 | **Watch Party**: room ke sab members ke liye synchronized play/pause/seek/speed (8325797) |
| MTS | 16 May 2026 | LRU cache (8247304) |
| MTS | 5 Apr 2026 | **Workflow step state-transition logger**: Pending/Running/Completed/Failed, history persist karna (7785889) |
| MTS, Hyderabad | 10 Feb 2026 | **Concurrent ride-sharing**: ek passenger ko ek driver, waiting queue, ExecutorService/BlockingQueue; phir LFU + LRU; HM: capacity ke saath **job→worker scheduler** (7568444) |
| MTS | 7 Feb 2026 | LRU cache (problems mein se choice) (7561138) |
| MTS, 3+ YOE | 17 Jan 2026 | **Search bar** LLD: top-K, pagination, virtual list (7501200) |
| LMTS, ~10 YOE | 7 Nov 2025 | 1,000–2,000 connections ka **connection pool**, exhaust hone par timeouts (7333207) |
| LMTS | 11 Nov 2025 | **Office seat booking** (WFH), entities aur schema (7340729) |
| MTS (Tanu, Hyderabad) | 25 Oct 2025 | **Meeting scheduler** (classes, patterns, conflicts); SMTS + Director ke saath onsite: whiteboard par **parking lot** + code, concurrency (7299688 = Medium) |
| MTS | 15 Oct 2025 | **2-player game**, `startGame()` (7276999) |
| MTS, 3.3 YOE | 8 Jul 2025 | Billion-user HLD ke baad **sign-up/login** LLD (6934266) |
| MTS | 25 Jun 2025 | **Splitwise**: entities, DB schema, class implementation (6883899) |
| MTS, 2.7 YOE | 23 Jun 2025 | **Tic-tac-toe** (6875243) |
| Full-stack, San Francisco | 22 Jun 2025 | **Cron jaise scheduled jobs** (6874283) |
| LMTS | 18 Jun 2025 | **Job scheduler**: creation, persistence, dispatching, execution (6857467) |
| Full-stack (US) | 2 Jun 2025 | **Cron expression parser**; traffic-light system (6803349) |
| MTS | 5 Mar 2025 | **Meeting scheduler**, 70 min, phir scheduling function implement (6500428) |
| LMTS | 3 Feb 2025 | **IRCTC ticket booking** (API/DB heavy) (6368269) |
| MTS, 4 YOE | 21 Sep 2024 | **Zoom Car** rental (5815567) |
| LMTS | 19 Nov 2024 | **Food delivery**: restaurants ko naam/cuisine se aur food ko naam se search (6062720) |
| MTS | 4 Oct 2024 | **Snake & Ladder** (design defend nahi kar paaye, rejected) (5869377) |
| MTS | 3 Sep 2024 | **Maze** classes + solver; **food cart** (5732465) |
| MTS, ~2.5 YOE | 24 Jul 2024 | **BookMyShow** (5526715) |
| LMTS, 10 YOE | 18 Jul 2024 | Working solution ke saath **Snake & Ladder** (5494430) |
| PMTS, 13 YOE | 13 Aug 2025 | **LFU cache**, working code (coding round) (7076921) |
| AMTS | 15 Mar 2026 | Library management (entities/tables) (7650288) |
| Unknown | 1 Dec 2025 | **Meeting room reservation platform**, third-party write-up jiska title "asked in Salesforce" hai (7385630) |
| Sirf comments | 25 Feb 2026 | "Parking lot, Amazon locker, chess, snake & ladder" (7607551 mein hearsay) |

---

## 5. Ranked Question Priority Matrix

Counts **independent reports** ke hain. "SF total" mein Tier A+B+C hain, de-duplicate karke. Confidence ka matlab: main kitna sure hoon ki ye question SMTS par sach mein repeat hota hai. Ye nahi ki aapko ye milne ke kitne chances hain.

### Group A: SMTS par strongly verified (2 ya zyaada Tier A reports)

| Rank | LLD question | Salesforce evidence | Reports (SMTS / SF total) | Most recent | Confidence | Priority |
|---|---|---|---|---|---|---|
| 1 | **Notification service** (multi-channel, rules/filters, Observer) | A01, A15, A19, A22 | 4 / 4 (+B4 pub/sub discussion) | Jul 2026 | High | **Must** |
| 2 | **Pub-sub / message queue** (Kafka-like) | A03, A08, (A06 partial) | 2–3 / 3 | Jul 2026 | Medium-High | **Must** |
| 3 | **Elevator system** | A02, A10, A14 | 3 / 3 | Aug 2026 | High | **Must** |
| 4 | **Parking lot** | A17, A20, A26 | 3 / 4 | May 2025 | High (purana) | **Must** |
| 5 | **Food delivery** | A04, A18 | 2 / 3 | May 2026 | Medium | **Must** |
| 6 | Board game (Snake & Ladder / Monopoly) | A21, A27 | 2 / 7 | Mar 2025 | Medium (MTS par zyaada) | Should |

### Group B: SMTS level, single report, ya SMTS jiska level/round unclear

| Rank | LLD question | Evidence | Reports (SMTS / SF total) | Most recent | Confidence | Priority |
|---|---|---|---|---|---|---|
| 7 | **Thread-safe task / job scheduler** | A06; B2; C: LMTS, full-stack ×2, MTS HM | 1 / 6 | Aug 2026 | Medium (sab levels par strong) | **Must** |
| 8 | **Stock trading / broker app** | A05; B4 | 1 (+1 B) / 2 | Apr 2026 | Medium | Should |
| 9 | **Seat/slot booking** (movie, meeting room, bike/car rental, inventory hold) | A24, A25; B3; C ×8 | 2 / 11 | Oct 2026 (MTS) | *Family* ke roop mein Medium-High | **Must** (family ke roop mein) |
| 10 | **Splitwise** | B1; C ×2 | 0–1 / 3 | Aug 2026 | Medium | Should |
| 11 | **LRU / LFU cache** (pluggable policy) | A11, A26 (non-LLD round); B4; C ×7 | 1–2 / 10 | Sep 2026 | Salesforce par overall High | Should |
| 12 | Cab booking / ride sharing | A12; C 7568444 | 1 / 2 | Feb 2026 | Low-Medium | Should |
| 13 | Service-dependency impact analyzer | A07 | 1 / 1 | Feb 2026 | Low | Good |
| 14 | Logging framework (state-transition logger sahit) | A23; C 7785889 | 1 / 2 | Apr 2026 | Low | Good |

### Group C: Salesforce par reported, SMTS confirm nahi (one-offs)

Connection pool (LMTS), Watch Party, Ludo, Tic-tac-toe, Meeting scheduler, IRCTC, Search bar, Cron parser, Maze, Library management, Spotify (A09, single), Stack Overflow (A16, single), E-commerce cart (A27, single), B2B marketplace (A13, vague). **Priority:** sirf "Good to prepare", aur wo bhi §7 ke underlying concepts ke through.

### Group D: Generic, Salesforce evidence nahi mila

Vending machine, ATM, chess (sirf ek comment mein), hotel booking, coffee machine (ek multi-company post mein Amazon par dikha, Salesforce par nahi), Amazon Locker (sirf comment). Sirf-LLD rate limiter Salesforce par **HLD** ke roop mein aaya hai (`A05`, `A04` ka loop) aur ek **DSA/concurrency token-bucket** problem ke roop mein (`8286427` R2), standalone LLD round mein kabhi nahi. **Priority:** low. Inhe sirf state machines aur strategies ki practice reps ki tarah use karein.

### Har top question kyun important hai

| Q | Kyun relevant | Kya evaluate hota hai | Nature | Prep time |
|---|---|---|---|---|
| Notification | SMTS par sabse zyaada repeat hone wala LLD; naya version jaan-boojh kar ambiguous | Requirements ko shape dena, extensible channel/filter design, async delivery, retries, idempotency | LLD + concurrency (+ thoda HLD) | 5–6 h |
| Pub-sub / MQ | 2026 ki do SMTS reports mein **offsets ke saath working, thread-safe code** maanga | Locking, conditions, ordering, delivery semantics | LLD + heavy concurrency | 5 h |
| Elevator | Teen SMTS reports; naya wala dispatch algorithm mein ghusta hai | State modelling, Strategy, algorithmic reasoning | LLD + algorithm | 3–4 h |
| Parking lot | Teen SMTS reports, concurrency follow-ups ke saath (in-process **aur** distributed) | Allocation atomicity, Strategy, pricing extensibility, DB schema | LLD + concurrency | 3 h |
| Task scheduler | Sabse tough concurrency question; ek rejection ki wajah bana (A06) | Condition variables, heap, cancellation, worker isolation | Concurrency-heavy | 4 h |
| Food delivery | Do SMTS reports (2025, 2026), real trade-offs ke saath | State machine, assignment strategy, idempotency, Observer | LLD + light concurrency + HLD | 3 h |
| Seat booking | Sab levels mila kar sabse common *family* | All-or-nothing reservation, TTL wale holds, lock granularity | LLD + concurrency | 3 h |
| Stock trading | SMTS LLD (Feb 2026) + USA SMTS design talk | Order book data structures, matching rules, per-symbol serialisation | LLD + algorithm | 3 h |
| Splitwise | MTS par common, ek SMTS-titled report; strategy aur money correctness jaldi check hoti hai | Strategy, exact arithmetic, validation, simplification | LLD + chhota algorithm | 2 h |
| LRU/LFU | Salesforce par har level par common; SMTS par "design thinking" ki wajah se fail hua | O(1) structures **plus** clean abstraction (pluggable policy), locking | DSA-flavoured LLD | 2 h |

---

## 6. Top 10 Questions ka Detailed Analysis

Neeche ki har Java listing `javac --release 17 -Xlint:all` se compile ki gayi hai (0 warnings) aur run ki gayi hai. Har ek ka `main` method ek chhota self-check hai, jaise threads ko race karwa kar dikhana ki koi seat ya spot do baar allocate nahi hota. Interview mein aap shayad har ek ka ~60% likhenge, isliye "Interview cut" line batati hai ki time kam ho to kya chhod sakte hain.

---

### Q1. Notification Service (multi-channel, event-driven)

**Evidence:** A01 (Jul 2026), A15 (Sep 2025), A19 (Mar 2025), A22 (Jan 2025). Chaar independent SMTS reports, kisi bhi question se zyaada.

**1. Problem statement (reconstructed, A01 ke style mein)**
> Salesforce jaisa platform: client businesses (e-commerce app, food-delivery app) apne end users ke events bhejte hain ("order shipped", "cart abandoned"). Har client **rules** configure karta hai: event type X jo condition C satisfy kare, uspar user ko template T se channels {email, SMS, push} par notify karo. Users ki preferences hain (opt-outs, quiet hours). Aisi service design karo jo events ingest kare, decide kare kya bhejna hai, aur reliably deliver kare. Naye channels aur rule types add karna aasaan hona chahiye.

**2. Functional requirements**
- Event ingest karna (tenant, type, user, priority, attributes).
- Har tenant + event type ke rules, ek condition (filtering logic) ke saath.
- Ek rule mein multiple channels, har channel ka apna template.
- User preferences: channel opt-out, non-critical messages ke liye quiet hours (DND).
- Transient failure par retry ke saath async delivery, plus delivery-status query.

**3. Non-functional requirements**
- **Ingestion delivery par block nahi honi chahiye**, kyunki providers slow hote hain.
- **Idempotent ingestion** (clients retry karte hain) aur **koi duplicate send nahi**.
- **Priority isolation**: OTP aur transactional messages marketing blast ke peeche wait na karein.
- **Extensibility**: naya channel (WhatsApp, Slack) ya naya filter, core mein koi change nahi (OCP).
- Shared state (rule repository, status map) ki thread safety.

**4. Clarifying questions jo poochne chahiye**
- Events kaun produce karta hai? Push API hai ya queue se pull karte hain? Volume kitna hai?
- Rules static config hain ya tenant runtime par edit kar sakta hai? Conditions kitni complex hain (equality vs expressions)?
- Delivery guarantee: at-least-once chalega? Per user per event de-duplicate karna hai?
- Kaunse channels scope mein hain? Templates hum own karte hain? Localisation?
- Priority classes? DND hard rule hai ya sirf marketing ke liye?
- Scheduling ("local time 9 am par bhejo"), batching/digests, ya per-user rate limits chahiye?
- Delivery-status / audit API chahiye?

**5. Core entities**

| Type | Kind | Responsibility |
|---|---|---|
| `Event` | record | Immutable inbound event |
| `NotificationRule` | record | tenant + eventType + `EventCondition` + channels + templateId |
| `EventCondition` | functional interface | Filtering predicate, `and()` se composable |
| `DeliveryFilter` | interface | Per-user/channel gate: `PreferenceFilter`, `QuietHoursFilter` |
| `NotificationChannel` | interface | Har provider ka adapter (email/SMS/push) |
| `TemplateRenderer` | class | Template+channel ke hisaab se `{{placeholder}}` substitution |
| `RetryPolicy` | record | Max attempts, exponential backoff |
| `NotificationService` | class | Orchestration: dedupe → rules match → filter → render → async dispatch → retry → status |
| `ChannelType`, `Priority`, `DeliveryStatus` | enums | |

**6. SOLID**
- **S:** rendering, filtering, rule lookup aur transport alag-alag classes hain.
- **O:** naya channel = naya `NotificationChannel`; naya suppression rule = naya `DeliveryFilter`. `NotificationService` mein koi edit nahi.
- **L:** koi bhi channel adapter dusre ki jagah le sakta hai; sab same `DeliveryException` contract follow karte hain (retryable ya nahi).
- **I:** channel adapter ko rules ya preferences ke baare mein kuch nahi pata.
- **D:** service interfaces (`NotificationChannel`, `DeliveryFilter`) par depend karti hai, jo constructor se inject hote hain; isse fakes ke saath unit-test karna aasaan hai.

**7. Design patterns (aur kyun)**
- **Strategy / Adapter:** har provider ka `NotificationChannel`.
- **Chain of Responsibility (sab pass hone chahiye wala variant):** `DeliveryFilter` list.
- **Observer / Pub-Sub:** rules event types ko subscribe karte hain. "YouTube notifications" (A15) yahi framing hai: channel/creator ke subscribers ko upload par notify karna.
- **Specification:** `EventCondition` composition.
- **Builder:** `Event` ke liye tabhi jab bahut saare optional fields hon. Yahan zaroorat nahi.
- **Use nahi kiya:** Singleton. DI-managed single instance kaafi hai.

**8. Class diagram**
```mermaid
classDiagram
    class NotificationService {
      +ingest(Event)
      +status(eventId, ChannelType) Optional~DeliveryStatus~
      -attemptDelivery(id, Message, attempt, Priority)
    }
    class NotificationChannel {
      <<interface>>
      +type() ChannelType
      +send(Message)
    }
    class DeliveryFilter {
      <<interface>>
      +allow(Event, ChannelType) boolean
    }
    class EventCondition {
      <<interface>>
      +matches(Event) boolean
    }
    class NotificationRule {
      tenantId
      eventType
      channels
      templateId
    }
    NotificationService --> RuleRepository
    NotificationService --> "many" DeliveryFilter
    NotificationService --> "many" NotificationChannel
    NotificationService --> TemplateRenderer
    NotificationService --> RetryPolicy
    RuleRepository --> "many" NotificationRule
    NotificationRule --> EventCondition
    DeliveryFilter <|.. PreferenceFilter
    DeliveryFilter <|.. QuietHoursFilter
    PreferenceFilter --> UserPreferenceStore
    QuietHoursFilter --> UserPreferenceStore
    NotificationChannel <|.. EmailChannel
    NotificationChannel <|.. SmsChannel
    NotificationChannel <|.. PushChannel
```

**9. Java implementation**

*Interview cut:* `Event`, `NotificationRule`, dono interfaces, ek filter, ek channel aur `ingest` + `attemptDelivery` rakhein. Templates aur quiet hours verbally bata dein.

```java
import java.time.LocalTime;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Supplier;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

// ---------- Domain ----------
enum ChannelType { EMAIL, SMS, PUSH }
enum Priority { HIGH, LOW }
enum DeliveryStatus { QUEUED, SENT, SUPPRESSED, FAILED }

/** Event ingested from a client platform (tenant), e.g. ORDER_SHIPPED from an e-commerce app. */
record Event(String eventId, String tenantId, String type, String userId,
             Priority priority, Map<String, String> attributes) {
    Event {
        Objects.requireNonNull(eventId, "eventId");
        Objects.requireNonNull(tenantId, "tenantId");
        Objects.requireNonNull(type, "type");
        Objects.requireNonNull(userId, "userId");
        Objects.requireNonNull(priority, "priority");
        attributes = Map.copyOf(attributes);
    }
}

record Message(String eventId, String userId, ChannelType channel, String body) {}

/** Filtering logic: which events should trigger a rule. Composable. */
@FunctionalInterface
interface EventCondition {
    boolean matches(Event event);

    static EventCondition always() { return e -> true; }
    static EventCondition attributeEquals(String key, String value) {
        return e -> value.equals(e.attributes().get(key));
    }
    static EventCondition numericAtLeast(String key, double min) {
        return e -> {
            String v = e.attributes().get(key);
            try { return v != null && Double.parseDouble(v) >= min; }
            catch (NumberFormatException ex) { return false; }
        };
    }
    default EventCondition and(EventCondition other) { return e -> matches(e) && other.matches(e); }
}

/** Tenant-configured rule: "when event X matching condition C happens, notify on these channels using template T". */
record NotificationRule(String tenantId, String eventType, EventCondition condition,
                        Set<ChannelType> channels, String templateId) {}

// ---------- Ports (Strategy) ----------
interface NotificationChannel {
    ChannelType type();
    void send(Message message) throws DeliveryException;
}

class DeliveryException extends Exception {
    private static final long serialVersionUID = 1L;
    private final boolean retryable;
    DeliveryException(String message, boolean retryable) { super(message); this.retryable = retryable; }
    boolean isRetryable() { return retryable; }
}

/** Per-user, per-channel gate (Chain of Responsibility: every filter must allow). */
interface DeliveryFilter {
    boolean allow(Event event, ChannelType channel);
}

// ---------- Repositories ----------
final class RuleRepository {
    private final Map<String, List<NotificationRule>> rulesByKey = new ConcurrentHashMap<>();

    void add(NotificationRule rule) {
        rulesByKey.computeIfAbsent(key(rule.tenantId(), rule.eventType()), k -> new CopyOnWriteArrayList<>()).add(rule);
    }
    List<NotificationRule> find(String tenantId, String eventType) {
        return rulesByKey.getOrDefault(key(tenantId, eventType), List.of());
    }
    private static String key(String tenant, String type) { return tenant + "|" + type; }
}

final class UserPreferenceStore {
    private final Map<String, Set<ChannelType>> optOuts = new ConcurrentHashMap<>();
    private final Map<String, LocalTime[]> quietHours = new ConcurrentHashMap<>();

    void optOut(String userId, ChannelType channel) {
        optOuts.computeIfAbsent(userId, k -> ConcurrentHashMap.newKeySet()).add(channel);
    }
    boolean isOptedOut(String userId, ChannelType channel) {
        return optOuts.getOrDefault(userId, Set.of()).contains(channel);
    }
    void setQuietHours(String userId, LocalTime from, LocalTime to) { quietHours.put(userId, new LocalTime[]{from, to}); }
    boolean inQuietHours(String userId, LocalTime now) {
        LocalTime[] w = quietHours.get(userId);
        if (w == null) return false;
        return w[0].isBefore(w[1]) ? !now.isBefore(w[0]) && now.isBefore(w[1])
                                   : !now.isBefore(w[0]) || now.isBefore(w[1]); // window crosses midnight
    }
}

final class PreferenceFilter implements DeliveryFilter {
    private final UserPreferenceStore prefs;
    PreferenceFilter(UserPreferenceStore prefs) { this.prefs = prefs; }
    public boolean allow(Event e, ChannelType ch) { return !prefs.isOptedOut(e.userId(), ch); }
}

/** Do-Not-Disturb: low-priority (marketing) messages are suppressed in quiet hours; transactional ones go through. */
final class QuietHoursFilter implements DeliveryFilter {
    private final UserPreferenceStore prefs;
    private final Supplier<LocalTime> clock;
    QuietHoursFilter(UserPreferenceStore prefs, Supplier<LocalTime> clock) { this.prefs = prefs; this.clock = clock; }
    public boolean allow(Event e, ChannelType ch) {
        return e.priority() == Priority.HIGH || !prefs.inQuietHours(e.userId(), clock.get());
    }
}

final class TemplateRenderer {
    private static final Pattern PLACEHOLDER = Pattern.compile("\\{\\{(\\w+)}}");
    private final Map<String, String> templates = new ConcurrentHashMap<>();

    void register(String templateId, ChannelType channel, String template) { templates.put(templateId + "|" + channel, template); }

    String render(String templateId, ChannelType channel, Event event) {
        String template = templates.get(templateId + "|" + channel);
        if (template == null) throw new IllegalStateException("No template " + templateId + " for " + channel);
        Matcher m = PLACEHOLDER.matcher(template);
        StringBuilder sb = new StringBuilder();
        while (m.find()) {
            m.appendReplacement(sb, Matcher.quoteReplacement(event.attributes().getOrDefault(m.group(1), "")));
        }
        m.appendTail(sb);
        return sb.toString();
    }
}

record RetryPolicy(int maxAttempts, long baseDelayMillis) {
    long delayForAttempt(int attempt) { return baseDelayMillis * (1L << (attempt - 1)); } // exponential backoff
}

// ---------- Service ----------
final class NotificationService implements AutoCloseable {
    private final RuleRepository rules;
    private final List<DeliveryFilter> filters;
    private final TemplateRenderer renderer;
    private final Map<ChannelType, NotificationChannel> channels = new EnumMap<>(ChannelType.class);
    private final RetryPolicy retryPolicy;
    // Separate pools so a marketing blast cannot delay OTPs/transactional messages (no head-of-line blocking).
    private final ScheduledExecutorService highPriorityPool = Executors.newScheduledThreadPool(4);
    private final ScheduledExecutorService lowPriorityPool = Executors.newScheduledThreadPool(2);
    private final Set<String> seenEventIds = ConcurrentHashMap.newKeySet();
    private final Map<String, DeliveryStatus> statusByDelivery = new ConcurrentHashMap<>();

    NotificationService(RuleRepository rules, List<DeliveryFilter> filters, TemplateRenderer renderer,
                        Collection<NotificationChannel> channelAdapters, RetryPolicy retryPolicy) {
        this.rules = rules;
        this.filters = List.copyOf(filters);
        this.renderer = renderer;
        this.retryPolicy = retryPolicy;
        channelAdapters.forEach(c -> channels.put(c.type(), c));
    }

    /** Ingestion entry point. Idempotent on eventId (clients retry). Returns quickly; delivery is async. */
    void ingest(Event event) {
        if (!seenEventIds.add(event.eventId())) return; // duplicate submission
        for (NotificationRule rule : rules.find(event.tenantId(), event.type())) {
            if (!rule.condition().matches(event)) continue;
            for (ChannelType channel : rule.channels()) {
                String deliveryId = event.eventId() + ":" + channel;
                if (!filters.stream().allMatch(f -> f.allow(event, channel))) {
                    statusByDelivery.put(deliveryId, DeliveryStatus.SUPPRESSED);
                    continue;
                }
                Message message = new Message(event.eventId(), event.userId(), channel,
                        renderer.render(rule.templateId(), channel, event));
                // putIfAbsent: two rules targeting the same channel for one event produce one delivery.
                if (statusByDelivery.putIfAbsent(deliveryId, DeliveryStatus.QUEUED) == null) {
                    poolFor(event.priority()).execute(() -> attemptDelivery(deliveryId, message, 1, event.priority()));
                }
            }
        }
    }

    private void attemptDelivery(String deliveryId, Message message, int attempt, Priority priority) {
        NotificationChannel channel = channels.get(message.channel());
        try {
            if (channel == null) throw new DeliveryException("No adapter for " + message.channel(), false);
            channel.send(message);
            statusByDelivery.put(deliveryId, DeliveryStatus.SENT);
        } catch (DeliveryException ex) {
            if (ex.isRetryable() && attempt < retryPolicy.maxAttempts()) {
                poolFor(priority).schedule(() -> attemptDelivery(deliveryId, message, attempt + 1, priority),
                        retryPolicy.delayForAttempt(attempt), TimeUnit.MILLISECONDS);
            } else {
                statusByDelivery.put(deliveryId, DeliveryStatus.FAILED); // in production: dead-letter queue
            }
        } catch (RuntimeException ex) {
            statusByDelivery.put(deliveryId, DeliveryStatus.FAILED); // never let one bad message kill a worker
        }
    }

    private ScheduledExecutorService poolFor(Priority p) { return p == Priority.HIGH ? highPriorityPool : lowPriorityPool; }

    Optional<DeliveryStatus> status(String eventId, ChannelType channel) {
        return Optional.ofNullable(statusByDelivery.get(eventId + ":" + channel));
    }

    @Override public void close() {
        for (ScheduledExecutorService pool : List.of(highPriorityPool, lowPriorityPool)) {
            pool.shutdown();
            try { pool.awaitTermination(5, TimeUnit.SECONDS); }
            catch (InterruptedException e) { Thread.currentThread().interrupt(); pool.shutdownNow(); }
        }
    }
}

// ---------- Adapters (stand-ins for SMTP / SMS gateway / FCM-APNS) ----------
final class LoggingChannel implements NotificationChannel {
    private final ChannelType type;
    private final int failuresBeforeSuccess;
    private final Map<String, Integer> attempts = new ConcurrentHashMap<>();
    LoggingChannel(ChannelType type, int failuresBeforeSuccess) { this.type = type; this.failuresBeforeSuccess = failuresBeforeSuccess; }
    public ChannelType type() { return type; }
    public void send(Message m) throws DeliveryException {
        int n = attempts.merge(m.eventId(), 1, Integer::sum);
        if (n <= failuresBeforeSuccess) throw new DeliveryException(type + " provider timeout", true);
        System.out.printf("[%s] to %s: %s%n", type, m.userId(), m.body());
    }
}

public class NotificationServiceDemo {
    public static void main(String[] args) throws Exception {
        RuleRepository rules = new RuleRepository();
        rules.add(new NotificationRule("shopco", "ORDER_SHIPPED", EventCondition.always(),
                EnumSet.of(ChannelType.EMAIL, ChannelType.PUSH), "shipped"));
        rules.add(new NotificationRule("shopco", "CART_ABANDONED", EventCondition.numericAtLeast("cartValue", 1000),
                EnumSet.of(ChannelType.SMS), "abandoned"));

        TemplateRenderer renderer = new TemplateRenderer();
        renderer.register("shipped", ChannelType.EMAIL, "Hi {{name}}, order {{orderId}} has shipped.");
        renderer.register("shipped", ChannelType.PUSH, "Order {{orderId}} shipped");
        renderer.register("abandoned", ChannelType.SMS, "{{name}}, items worth {{cartValue}} are waiting!");

        UserPreferenceStore prefs = new UserPreferenceStore();
        prefs.optOut("u2", ChannelType.SMS);

        try (NotificationService service = new NotificationService(rules,
                List.of(new PreferenceFilter(prefs), new QuietHoursFilter(prefs, LocalTime::now)), renderer,
                List.of(new LoggingChannel(ChannelType.EMAIL, 1), new LoggingChannel(ChannelType.PUSH, 0),
                        new LoggingChannel(ChannelType.SMS, 0)),
                new RetryPolicy(3, 50))) {
            Event shipped = new Event("e1", "shopco", "ORDER_SHIPPED", "u1", Priority.HIGH, Map.of("name", "Asha", "orderId", "O-42"));
            service.ingest(shipped);
            service.ingest(shipped); // duplicate, ignored
            service.ingest(new Event("e2", "shopco", "CART_ABANDONED", "u2", Priority.LOW, Map.of("name", "Ravi", "cartValue", "1500")));
            service.ingest(new Event("e3", "shopco", "CART_ABANDONED", "u3", Priority.LOW, Map.of("name", "Mei", "cartValue", "200")));
            Thread.sleep(400);
            System.out.println("e1 EMAIL -> " + service.status("e1", ChannelType.EMAIL).orElseThrow());
            System.out.println("e2 SMS   -> " + service.status("e2", ChannelType.SMS).orElseThrow());
            System.out.println("e3 SMS   -> " + service.status("e3", ChannelType.SMS).map(Enum::name).orElse("NO RULE MATCHED"));
        }
    }
}
```

**10. Concurrency aur edge cases**
- **Duplicate ingestion race:** concurrent set par `seenEventIds.add()` atomic hai, to sirf ek thread aage badhta hai. Production mein TTL ya persistent store chahiye, kyunki unbounded set memory leak karta hai.
- **Per channel duplicate:** `statusByDelivery.putIfAbsent` ki wajah se same channel ke liye do matching rules sirf ek send banate hain.
- **Slow provider:** delivery executors par chalti hai, to ingestion fast rehti hai. Retries **schedule** hote hain, `sleep` se nahi, to backoff ke dauraan worker threads block nahi hote.
- **Poison message:** koi bhi `RuntimeException` pakad kar FAILED mark hoti hai, to worker nahi marta. Production mein DLQ mein jaata hai.
- **Head-of-line blocking:** HIGH aur LOW ke alag pools.
- **"QUEUED" aur "SENT" ke beech crash:** in-memory state chali jaati hai. Asli fix hai durable outbox/queue, at-least-once delivery aur provider-level idempotency key.
- **Template ka placeholder missing:** empty render hota hai. Discuss karein ki fail fast karna chahiye ya nahi.

**11. Follow-up questions aur strong answers**
1. *WhatsApp kaise add karoge?* `NotificationChannel` implement karke register karo. Service mein change nahi (OCP).
2. *User ko instant ki jagah daily digest chahiye.* Ek `DigestFilter` add karo jo `DigestBuffer` mein divert kare, aur ek scheduled job jo per user flush kare. Delivery waisi hi rehti hai.
3. *Marketing ko per user per day 3 tak limit karo.* Per-user counter (token bucket) wala `DeliveryFilter`. Atomic hona chahiye: `ConcurrentHashMap.compute`, ya distributed ho to Redis INCR+EXPIRE.
4. *Exactly-once guarantee?* SMS ya email par end-to-end nahi ho sakta. At-least-once plus de-duplication rakho, `eventId:channel` key par, apni side aur jahan supported ho provider idempotency key se.
5. *Provider 10 minute down hai?* Jitter ke saath exponential backoff, har provider ka circuit breaker, aur critical traffic ke liye secondary provider par failover (ek aur Strategy).
6. *Tenant runtime par rules update kare?* `CopyOnWriteArrayList` lock-free consistent reads deta hai; updates kam hote hain. Versioned rules ke liye `AtomicReference` se immutable snapshot swap karo.
7. *Complex conditions (`cartValue > 1000 AND country = IN`)?* `EventCondition`s compose karo (Specification). Tenant-authored expressions ke liye ek baar AST mein parse karke har event par evaluate karo.
8. *Per user ordering?* Delivery queue ko `userId` se partition karo (har partition ka ek consumer). Ye Q2 ka design hai.
9. *Har minute millions events tak scale?* Ingestion API → Kafka, tenant/user se partitioned. Stateless rule evaluators consume karein. Phir per-channel queues aur workers, preferences cached. LLD classes wahi rehti hain, bas consumers ke andar chalti hain.
10. *Localisation?* Template key = (templateId, channel, locale), fallback chain ke saath.
11. *Isko test kaise karoge?* N baar fail hone wale fake channels, quiet hours ke liye fixed clock, status map par assertions. Real providers nahi.
12. *Ek bada `switch(channel)` kyun nahi?* OCP todta hai, har naya channel tested code ko chhoota hai, aur channels ko alag se test nahi kar sakte.

**12. Trade-offs**
- In-process push executors (ye design) vs durable queue. LLD ke liye in-process theek hai; clearly bolo ki production mein durability ke liye queue chahiye.
- Filters list vs poora rule engine: list simple hai aur tab tak kaafi hai jab tak tenants arbitrary logic na likhein.
- Status memory mein vs DB: audit aur querying ke liye DB chahiye. Ise `DeliveryStatusRepository` interface ke peeche rakho.

**13. MTS vs SMTS answer**
- **MTS:** `Notification` base class, `Email`/`SMS` subclasses, loop mein `send()`, Observer ka naam.
- **SMTS:**
  - pehle ambiguous prompt ko shape karta hai (tenants, rules, preferences, priority);
  - *decide* ko *deliver* se alag karta hai;
  - delivery ko retries aur idempotency ke saath async banata hai;
  - priorities isolate karta hai;
  - durability gap ka naam leta hai aur batata hai kaise band hoga;
  - code chhota aur extensible rakhta hai.
- A19 ka rejection (hints chahiye the aur design mein structure kam tha) dikhata hai ki structure hi grade hota hai.

---

### Q2. Pub-Sub / In-Memory Message Queue (Kafka-like)

**Evidence:** A03 (Jul 2026, offer), A08 (Jan 2026: producers, consumers, topics, multiple consumers, offsets, thread-safe, working code), A06 (Mar 2026: Observer ko Kafka producer/consumer tak extend karna).

**1. Problem statement**
> Ek in-memory message broker library banao. Producers named topics par messages publish karte hain. Consumers subscribe karke messages padhte hain. Multiple consumers support hone chahiye. Broker har consumer ka offset track kare taaki consumer wahin se resume kar sake jahan chhoda tha. Concurrent producers aur consumers ke saath thread-safe hona chahiye. Working code do.

**2. Functional requirements:** topic create; publish (optional key ke saath); consumer subscribe (group ke saath); messages poll; offsets commit; multiple independent consumer groups har message dekhein; group ke andar har message ek hi member process kare.

**3. Non-functional requirements:** thread safety; per-key ordering; busy-waiting nahi (consumers efficiently block karein); bounded contention (alag partitions ke producers aapas mein contend na karein); clear delivery semantics (at-least-once).

**4. Clarifying questions**
- Fan-out (har subscriber ko har message) ya competing consumers, ya dono? Kafka-like matlab dono, consumer groups ke through.
- Ordering guarantee: global, per topic, ya per key?
- Pull ya push delivery? Long-polling?
- Retention: hamesha rakhna, size se, ya time se? Offset X se replay chahiye?
- Delivery semantics: at-most-once, at-least-once? Offsets kaun commit karega?
- Backpressure: topic size bounded hai? Full hone par producers ka kya?
- Dead-letter ya retry topic chahiye?

**5. Core entities**

| Type | Responsibility |
|---|---|
| `Broker` | Facade: topics, groups, publish, subscribe |
| `Topic` | `Partition`s ka fixed set |
| `Partition` | Append-only log; long-poll ke liye lock + `Condition` |
| `Partitioner` (interface) / `KeyHashPartitioner` | Key → partition (per key ordering) |
| `ConsumerGroup` | Membership + partition assignment (rebalance) |
| `Consumer` | Assigned partitions own karta hai; local positions; `poll`, `commitSync` |
| `OffsetStore` | Har (group, partition) ka committed offset, monotonic |
| `Record`, `TopicPartition` | Value objects |

**6. SOLID:**
- **S:** log storage (Partition), assignment (ConsumerGroup), offsets (OffsetStore) aur routing (Partitioner) alag-alag hain.
- **O/D:** `Partitioner` inject hota hai, to round-robin ya sticky partitioning swap kar sakte hain.
- **I:** producers ko sirf `publish` dikhta hai, consumers ko sirf `poll`/`commit`.

**7. Patterns:**
- **Observer / Pub-Sub:** core idea.
- **Strategy:** `Partitioner`, aur extend karo to assignment strategy.
- **Facade:** `Broker`.
- **Producer-Consumer, Guarded Suspension ke saath** (condition wait).
- Singleton *nahi*. Tests ko kai brokers chahiye.

**8. Class diagram**
```mermaid
classDiagram
    class Broker {
      +createTopic(name, partitions)
      +publish(topic, key, value) TopicPartition
      +subscribe(groupId, consumerId, topic) Consumer
    }
    class Topic {
      +partition(i) Partition
    }
    class Partition {
      -List~Record~ log
      -ReentrantLock lock
      -Condition dataAvailable
      +append(key, value) long
      +read(from, max, timeoutMs) List~Record~
    }
    class Partitioner {
      <<interface>>
      +partitionFor(key, n) int
    }
    class ConsumerGroup {
      +join(Consumer)
      +leave(Consumer)
      -rebalance()
    }
    class Consumer {
      +poll(max, timeoutMs) List~Record~
      +commitSync()
    }
    class OffsetStore {
      +committed(group, tp) long
      +commit(group, tp, next)
    }
    Broker --> "many" Topic
    Broker --> Partitioner
    Broker --> OffsetStore
    Broker --> "many" ConsumerGroup
    Topic *-- "many" Partition
    ConsumerGroup o-- "many" Consumer
    Consumer --> OffsetStore
    Partitioner <|.. KeyHashPartitioner
```

**9. Java implementation**

*Interview cut:* agar interviewer sirf "topics + multiple consumers + offsets" chahta hai, to partitions aur groups hata do, har topic ka ek log aur `Map<consumerId, offset>` rakho. Phir khud se partitions ko scale-out step ke roop mein offer karo.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.ReentrantLock;

record Record(String topic, int partition, long offset, String key, String value) {}
record TopicPartition(String topic, int partition) {}

/** Append-only log. One lock per partition: producers to different partitions never contend. */
final class Partition {
    private final String topic;
    private final int id;
    private final List<Record> log = new ArrayList<>();
    private final ReentrantLock lock = new ReentrantLock();
    private final Condition dataAvailable = lock.newCondition();

    Partition(String topic, int id) { this.topic = topic; this.id = id; }

    long append(String key, String value) {
        lock.lock();
        try {
            long offset = log.size();
            log.add(new Record(topic, id, offset, key, value));
            dataAvailable.signalAll(); // wake long-polling consumers; no busy polling
            return offset;
        } finally { lock.unlock(); }
    }

    /** Long-poll: returns up to max records starting at fromOffset, waiting up to timeoutMs if none exist yet. */
    List<Record> read(long fromOffset, int max, long timeoutMs) throws InterruptedException {
        lock.lock();
        try {
            long nanos = TimeUnit.MILLISECONDS.toNanos(timeoutMs);
            while (fromOffset >= log.size()) {
                if (nanos <= 0) return List.of();
                nanos = dataAvailable.awaitNanos(nanos);
            }
            int end = (int) Math.min(log.size(), fromOffset + max);
            return List.copyOf(log.subList((int) fromOffset, end));
        } finally { lock.unlock(); }
    }
}

final class Topic {
    private final String name;
    private final List<Partition> partitions;
    Topic(String name, int partitionCount) {
        if (partitionCount <= 0) throw new IllegalArgumentException("partitionCount must be > 0");
        this.name = name;
        List<Partition> ps = new ArrayList<>();
        for (int i = 0; i < partitionCount; i++) ps.add(new Partition(name, i));
        this.partitions = List.copyOf(ps);
    }
    String name() { return name; }
    int partitionCount() { return partitions.size(); }
    Partition partition(int i) { return partitions.get(i); }
}

/** Strategy: which partition a record goes to. Same key -> same partition -> per-key ordering. */
interface Partitioner { int partitionFor(String key, int partitionCount); }

final class KeyHashPartitioner implements Partitioner {
    private final AtomicInteger roundRobin = new AtomicInteger();
    public int partitionFor(String key, int n) {
        return key == null ? Math.floorMod(roundRobin.getAndIncrement(), n) : Math.floorMod(key.hashCode(), n);
    }
}

/** Committed offsets per (group, partition). The "next offset to read". */
final class OffsetStore {
    private final Map<String, Map<TopicPartition, Long>> committed = new ConcurrentHashMap<>();
    long committed(String group, TopicPartition tp) {
        return committed.getOrDefault(group, Map.of()).getOrDefault(tp, 0L);
    }
    void commit(String group, TopicPartition tp, long nextOffset) {
        // merge with max: a delayed commit from a consumer that lost the partition can never move the offset backwards
        committed.computeIfAbsent(group, g -> new ConcurrentHashMap<>()).merge(tp, nextOffset, Math::max);
    }
}

/** Each partition is owned by exactly one consumer of the group -> no two members process the same record concurrently. */
final class ConsumerGroup {
    private final String groupId;
    private final Topic topic;
    private final List<Consumer> members = new ArrayList<>();

    ConsumerGroup(String groupId, Topic topic) { this.groupId = groupId; this.topic = topic; }
    String groupId() { return groupId; }
    Topic topic() { return topic; }

    synchronized void join(Consumer c) { members.add(c); rebalance(); }
    synchronized void leave(Consumer c) { members.remove(c); rebalance(); }

    private void rebalance() { // round-robin assignment
        Map<Consumer, List<Integer>> assignment = new HashMap<>();
        members.forEach(m -> assignment.put(m, new ArrayList<>()));
        for (int p = 0; p < topic.partitionCount() && !members.isEmpty(); p++) {
            assignment.get(members.get(p % members.size())).add(p);
        }
        assignment.forEach(Consumer::assign);
    }
}

final class Consumer {
    private final String id;
    private final ConsumerGroup group;
    private final OffsetStore offsets;
    private volatile Map<Integer, Long> positions = Map.of(); // partition -> next offset to fetch (local, uncommitted)

    Consumer(String id, ConsumerGroup group, OffsetStore offsets) { this.id = id; this.group = group; this.offsets = offsets; }
    String id() { return id; }

    void assign(List<Integer> partitions) {
        Map<Integer, Long> fresh = new ConcurrentHashMap<>();
        for (int p : partitions) fresh.put(p, offsets.committed(group.groupId(), new TopicPartition(group.topic().name(), p)));
        positions = fresh; // a newly assigned partition resumes from the group's last commit
    }

    List<Record> poll(int maxPerPartition, long timeoutMs) throws InterruptedException {
        Map<Integer, Long> snapshot = positions;
        if (snapshot.isEmpty()) { Thread.sleep(timeoutMs); return List.of(); }
        long perPartitionWait = Math.max(1, timeoutMs / snapshot.size());
        List<Record> out = new ArrayList<>();
        for (Map.Entry<Integer, Long> e : snapshot.entrySet()) {
            List<Record> batch = group.topic().partition(e.getKey()).read(e.getValue(), maxPerPartition, out.isEmpty() ? perPartitionWait : 0);
            if (!batch.isEmpty()) {
                snapshot.put(e.getKey(), batch.get(batch.size() - 1).offset() + 1);
                out.addAll(batch);
            }
        }
        return out;
    }

    /** At-least-once: call after processing. A crash before commit means redelivery to the next owner. */
    void commitSync() {
        positions.forEach((p, next) -> offsets.commit(group.groupId(), new TopicPartition(group.topic().name(), p), next));
    }
}

final class Broker {
    private final Map<String, Topic> topics = new ConcurrentHashMap<>();
    private final Map<String, ConsumerGroup> groups = new ConcurrentHashMap<>();
    private final OffsetStore offsetStore = new OffsetStore();
    private final Partitioner partitioner;

    Broker(Partitioner partitioner) { this.partitioner = partitioner; }

    void createTopic(String name, int partitions) {
        if (topics.putIfAbsent(name, new Topic(name, partitions)) != null) throw new IllegalStateException("Topic exists: " + name);
    }

    TopicPartition publish(String topicName, String key, String value) {
        Topic topic = requireTopic(topicName);
        int p = partitioner.partitionFor(key, topic.partitionCount());
        topic.partition(p).append(key, value);
        return new TopicPartition(topicName, p);
    }

    Consumer subscribe(String groupId, String consumerId, String topicName) {
        Topic topic = requireTopic(topicName);
        ConsumerGroup group = groups.computeIfAbsent(groupId + "|" + topicName, k -> new ConsumerGroup(groupId, topic));
        Consumer consumer = new Consumer(consumerId, group, offsetStore);
        group.join(consumer);
        return consumer;
    }

    private Topic requireTopic(String name) {
        Topic t = topics.get(name);
        if (t == null) throw new NoSuchElementException("Unknown topic " + name);
        return t;
    }
}

public class MessageQueueDemo {
    public static void main(String[] args) throws Exception {
        Broker broker = new Broker(new KeyHashPartitioner());
        broker.createTopic("orders", 4);

        Consumer billingA = broker.subscribe("billing", "A", "orders");
        Consumer billingB = broker.subscribe("billing", "B", "orders");
        Consumer analytics = broker.subscribe("analytics", "X", "orders"); // independent group sees everything

        ExecutorService producers = Executors.newFixedThreadPool(4);
        for (int i = 0; i < 100; i++) {
            int n = i;
            producers.submit(() -> broker.publish("orders", "customer-" + (n % 10), "order-" + n));
        }
        producers.shutdown();
        producers.awaitTermination(5, TimeUnit.SECONDS);

        Set<String> billingSeen = ConcurrentHashMap.newKeySet();
        int fromA = drain(billingA, billingSeen), fromB = drain(billingB, billingSeen);
        int analyticsCount = drain(analytics, ConcurrentHashMap.newKeySet());
        System.out.printf("billing: A=%d B=%d unique=%d | analytics=%d%n", fromA, fromB, billingSeen.size(), analyticsCount);
    }

    private static int drain(Consumer c, Set<String> seen) throws InterruptedException {
        int count = 0;
        List<Record> batch;
        while (!(batch = c.poll(50, 20)).isEmpty()) {
            for (Record r : batch) { seen.add(r.value()); count++; }
            c.commitSync();
        }
        return count;
    }
}
```

Run print karta hai `billing: A=50 B=50 unique=100 | analytics=100`. Do billing consumers partitions bina overlap ke baant lete hain, aur independent analytics group ko sab milta hai.

**10. Concurrency aur edge cases**
- **Append atomicity:** offset assignment aur append partition lock ke andar hote hain, to offsets dense aur unique hain.
- **Busy polling nahi:** `Condition.awaitNanos` aur append par `signalAll`. Spurious wakeups `while` loop handle karta hai.
- **Rebalance race:** jo consumer partition P kho deta hai wo purani position commit kar sakta hai. `OffsetStore.commit` `merge(..., Math::max)` use karta hai, to offsets kabhi peeche nahi jaate. Rebalance se pehle process hua par commit nahi hua record naye owner ko dobara milta hai (at-least-once).
- **Visibility:** har assignment par `positions` ek nayi map ka `volatile` reference hai (safe publication).
- **Unknown topic / duplicate topic:** explicit exceptions.
- **Memory growth:** log unbounded hai. Retention (time/size segments) aur producer backpressure ke saath bounded capacity (`notFull` condition) discuss karo.

**11. Follow-ups aur answers**
1. *Partitions kyun?* Group ke andar parallelism plus per-key ordering. Ek partition ko group ka zyaada se zyaada ek member consume karta hai.
2. *At-most-once vs at-least-once vs exactly-once?* Processing se pehle commit = at-most-once. Baad mein commit = at-least-once (ye design). Exactly-once ke liye idempotent consumers ya same store mein transactional "process + commit offset" chahiye.
3. *Batch ke beech consumer crash ho jaaye?* Uske uncommitted records next owner last commit se dobara padhta hai.
4. *Pull ki jagah push?* Har group ka dispatcher thread padh kar `MessageHandler.onMessage` call kare. Pull mein backpressure naturally milta hai; push mein bounded in-flight counts chahiye.
5. *Bounded queue aur slow consumers?* Log ke liye retention lagao aur slow consumers ko peeche rehne do (lag metric). Queue ke liye full hone par producers ko block ya reject karo.
6. *Retry aur DLQ?* Handler fail ho to attempt header ke saath `topic.retry` par republish karo. N attempts ke baad `topic.dlq`.
7. *Partitions ke across ordering?* Guarantee nahi. Global order chahiye to 1 partition aur throughput limit accept karo.
8. *Lock-free alternative?* Volatile write index ke saath single-writer append (Disruptor-style ring buffer). Fast hai par mushkil; interview scale par lock theek hai.
9. *Test kaise?* N messages wale concurrent producers; assert karo ki har group ko exactly N unique records milein aur per-key order bana rahe.
10. *Delayed messages?* Saamne ek delay queue (Q5 ka scheduler) jo due hone par publish kare.
11. *Timestamp se replay?* Har partition ka timestamp→offset index (sparse, binary search).
12. *Distributed kaise banayein?* Brokers par partition leaders, replicated logs (ISR), offsets ek internal topic mein. Ye HLD discussion hai; LLD interfaces wahi rehte hain.

**12. Trade-offs:**
- Per-partition lock vs global lock: per-partition mein code zyaada hai par partitions ke across producer contention nahi.
- Log (replayable, multiple groups) vs destructive queue (`BlockingQueue`): queue simple hai par multiple groups ya replay support nahi kar sakti. Ye choice shuru mein bata do.

**13. MTS vs SMTS:**
- **MTS:** `Map<topic, List<Subscriber>>` aur synchronous callback loop.
- **SMTS:**
  - fan-out (groups) ko competing consumers (partitions) se alag karta hai;
  - offsets aur delivery semantics samjhata hai;
  - sahi condition-variable code likhta hai;
  - rebalance aur commit race handle karta hai.
- A08 ne explicitly thread safety, offsets aur working code maanga tha.

---

### Q3. Elevator System

**Evidence:** A02 (Aug 2026: objects, state, wait time kam karna, dispatch algorithm par deep dive), A10 (Dec 2025), A14 (Nov 2025: direction-change option).

**1. Problem statement**
> N floors aur M elevators wali building ka control system design karo. Log floor par UP/DOWN dabate hain (hall call) ya car ke andar floor button (car call). System decide kare kaunsa elevator har hall call serve karega aur har car floors kis order mein visit karegi, waiting time kam se kam rakhte hue. Elevators ko service se bahar kiya ja sakta hai.

**2. Functional requirements:** direction ke saath hall calls; car calls; best car ko dispatch; stops efficiently serve karna (zig-zag nahi); position aur direction report karna; maintenance mode.

**3. Non-functional requirements:** responsiveness (average wait kam); starvation nahi; concurrent button presses ke saath safe; dispatch algorithm replaceable; real time ke bina testable (tick-based simulation).

**4. Clarifying questions:** floors aur cars kitne; capacity/weight limits; express zones; peak modes (subah ka up-peak); doors aur timing model karne hain; "direction change" ka matlab kya (manual override ya algorithm reversal); emergency/fire mode; door ki taraf se door jaati car par car call allowed hai (haan, queue hogi).

**5. Core entities:**
- `Direction`, `ElevatorMode` (enums)
- `HallCall` (record)
- `Elevator`: state + apne stop sets + LOOK stepping + `estimatedCost`
- `DispatchStrategy` (interface), `LeastCostDispatchStrategy`
- `ElevatorController`: buttons ka facade, cars own karta hai, simulation tick karta hai

**6. SOLID:**
- **S:** car ko pata hai kaise chalna hai; strategy ko pata hai kaise choose karna hai; controller dono ko jodta hai.
- **O:** naye dispatch algorithms cars ko change nahi karte.
- **D:** controller `DispatchStrategy` par depend karta hai.

**7. Patterns:**
- **Strategy** (dispatch).
- **State:** direction/mode. Har mode ka State object tab worth hai jab doors, overload aur fire mode aa jaayein. Usse pehle over-engineering hai; enum kaafi hai.
- **Command:** optional, requests queue karne ke liye.
- **Observer:** floor displays ke liye.

**8. Class diagram**
```mermaid
classDiagram
    class ElevatorController {
      +requestPickup(HallCall) Elevator
      +selectFloor(elevatorId, floor)
      +tick()
    }
    class Elevator {
      -int currentFloor
      -Direction direction
      -ElevatorMode mode
      -TreeSet upStops
      -TreeSet downStops
      +addStop(floor)
      +step()
      +estimatedCost(HallCall) int
    }
    class DispatchStrategy {
      <<interface>>
      +select(List~Elevator~, HallCall) Elevator
    }
    class HallCall {
      floor
      direction
    }
    ElevatorController --> "many" Elevator
    ElevatorController --> DispatchStrategy
    DispatchStrategy <|.. LeastCostDispatchStrategy
    Elevator --> Direction
    Elevator --> ElevatorMode
```

**9. Java implementation**

*Interview cut:* do `TreeSet`s ke saath `Elevator.addStop/step`, `DispatchStrategy` + ek implementation, aur controller. Maintenance chhod do.

```java
import java.util.*;

enum Direction { UP, DOWN, IDLE }
enum ElevatorMode { IN_SERVICE, MAINTENANCE }

record HallCall(int floor, Direction direction) {
    HallCall {
        if (direction == Direction.IDLE) throw new IllegalArgumentException("Hall call must be UP or DOWN");
    }
}

/**
 * One car. Uses the LOOK algorithm: keep moving in the current direction while stops remain ahead,
 * then reverse. Invariant: upStops are always above the car, downStops always below it.
 */
final class Elevator {
    private final int id;
    private final int minFloor, maxFloor;
    private int currentFloor;
    private Direction direction = Direction.IDLE;
    private ElevatorMode mode = ElevatorMode.IN_SERVICE;
    private final TreeSet<Integer> upStops = new TreeSet<>();
    private final TreeSet<Integer> downStops = new TreeSet<>();

    Elevator(int id, int minFloor, int maxFloor, int startFloor) {
        this.id = id; this.minFloor = minFloor; this.maxFloor = maxFloor; this.currentFloor = startFloor;
    }

    int id() { return id; }
    synchronized int currentFloor() { return currentFloor; }
    synchronized Direction direction() { return direction; }
    synchronized boolean inService() { return mode == ElevatorMode.IN_SERVICE; }

    synchronized void setMode(ElevatorMode newMode) {
        if (newMode == ElevatorMode.MAINTENANCE && !(upStops.isEmpty() && downStops.isEmpty()))
            throw new IllegalStateException("Drain pending stops before maintenance");
        mode = newMode;
    }

    synchronized void addStop(int floor) {
        if (floor < minFloor || floor > maxFloor) throw new IllegalArgumentException("Invalid floor " + floor);
        if (mode != ElevatorMode.IN_SERVICE) throw new IllegalStateException("Elevator " + id + " is under maintenance");
        if (floor > currentFloor) upStops.add(floor);
        else if (floor < currentFloor) downStops.add(floor);
        else System.out.printf("E%d doors open at %d%n", id, floor); // already there
        if (direction == Direction.IDLE) direction = floor > currentFloor ? Direction.UP : floor < currentFloor ? Direction.DOWN : Direction.IDLE;
    }

    /** Advance one floor (one simulation tick). */
    synchronized void step() {
        switch (direction) {
            case UP -> {
                currentFloor++;
                if (upStops.remove(currentFloor)) System.out.printf("E%d stops at %d%n", id, currentFloor);
                if (upStops.isEmpty()) direction = downStops.isEmpty() ? Direction.IDLE : Direction.DOWN;
            }
            case DOWN -> {
                currentFloor--;
                if (downStops.remove(currentFloor)) System.out.printf("E%d stops at %d%n", id, currentFloor);
                if (downStops.isEmpty()) direction = upStops.isEmpty() ? Direction.IDLE : Direction.UP;
            }
            case IDLE -> { /* nothing to do */ }
        }
    }

    /** Estimated floors travelled before reaching the caller. Used by the dispatcher. */
    synchronized int estimatedCost(HallCall call) {
        int f = call.floor();
        int load = upStops.size() + downStops.size(); // each stop costs extra time (doors)
        return switch (direction) {
            case IDLE -> Math.abs(currentFloor - f);
            case UP -> (f >= currentFloor && call.direction() == Direction.UP)
                    ? f - currentFloor + load
                    : (upStops.isEmpty() ? currentFloor : upStops.last()) - currentFloor
                      + Math.abs((upStops.isEmpty() ? currentFloor : upStops.last()) - f) + load;
            case DOWN -> (f <= currentFloor && call.direction() == Direction.DOWN)
                    ? currentFloor - f + load
                    : currentFloor - (downStops.isEmpty() ? currentFloor : downStops.first())
                      + Math.abs((downStops.isEmpty() ? currentFloor : downStops.first()) - f) + load;
        };
    }

    synchronized boolean hasWork() { return !upStops.isEmpty() || !downStops.isEmpty(); }
}

/** Strategy: swap in zone-based, energy-saving or ML-based dispatching without touching Elevator or Controller. */
interface DispatchStrategy {
    Elevator select(List<Elevator> candidates, HallCall call);
}

final class LeastCostDispatchStrategy implements DispatchStrategy {
    public Elevator select(List<Elevator> candidates, HallCall call) {
        return candidates.stream()
                .min(Comparator.comparingInt((Elevator e) -> e.estimatedCost(call)).thenComparingInt(Elevator::id))
                .orElseThrow(() -> new IllegalStateException("No elevator in service"));
    }
}

final class ElevatorController {
    private final List<Elevator> elevators;
    private final DispatchStrategy strategy;

    ElevatorController(List<Elevator> elevators, DispatchStrategy strategy) {
        this.elevators = List.copyOf(elevators);
        this.strategy = strategy;
    }

    /** Button pressed in the lobby/hallway. Returns the assigned car. */
    Elevator requestPickup(HallCall call) {
        List<Elevator> available = elevators.stream().filter(Elevator::inService).toList();
        // Costs are computed from a moving snapshot; a slightly stale choice is acceptable (re-dispatch can fix it).
        Elevator chosen = strategy.select(available, call);
        chosen.addStop(call.floor());
        return chosen;
    }

    /** Button pressed inside a car. */
    void selectFloor(int elevatorId, int floor) {
        elevators.stream().filter(e -> e.id() == elevatorId).findFirst()
                .orElseThrow(() -> new NoSuchElementException("Elevator " + elevatorId)).addStop(floor);
    }

    void tick() { elevators.forEach(Elevator::step); }
    boolean busy() { return elevators.stream().anyMatch(Elevator::hasWork); }
}

public class ElevatorDemo {
    public static void main(String[] args) {
        Elevator e1 = new Elevator(1, 0, 15, 0);
        Elevator e2 = new Elevator(2, 0, 15, 10);
        ElevatorController controller = new ElevatorController(List.of(e1, e2), new LeastCostDispatchStrategy());

        System.out.println("Call at 2 UP -> E" + controller.requestPickup(new HallCall(2, Direction.UP)).id());
        System.out.println("Call at 9 DOWN -> E" + controller.requestPickup(new HallCall(9, Direction.DOWN)).id());
        controller.selectFloor(1, 7);
        int ticks = 0;
        while (controller.busy() && ticks++ < 50) controller.tick();
        System.out.printf("Done in %d ticks. E1 at %d, E2 at %d%n", ticks, e1.currentFloor(), e2.currentFloor());
    }
}
```

**10. Concurrency aur edge cases**
- Button presses kai threads par aate hain, isliye `Elevator` ka har method `synchronized` hai. Controller koi global lock nahi rakhta.
- Dispatch chalti hui kai cars se costs padhta hai. Choice thodi stale ho sakti hai, jo acceptable hai; unserved hall calls ka periodic **re-dispatch** mention karo.
- LOOK ko sahi banane wala **invariant**: `upStops` hamesha car ke upar aur `downStops` hamesha neeche. Insertion current floor ke relative classify hota hai, isliye car kabhi stop skip nahi karti.
- Same floor par call → doors turant khulte hain. Range se bahar floor → `IllegalArgumentException`. Pending stops ke saath maintenance → reject, taaki riders atke nahi.
- Starvation: LOOK tabhi reverse hota hai jab aage kuch nahi bacha, isliye har stop zyaada se zyaada do sweeps mein pahunch jaata hai.

**11. Follow-ups aur answers**
1. *LOOK kyun, FCFS ya nearest-first kyun nahi?* FCFS zig-zag karta hai. Nearest-first door ke floors ko starve kar sakta hai. LOOK (elevator algorithm) wait time bound karta hai aur reversals kam karta hai.
2. *Cost function kaise kaam karta hai?* Car idle ho ya same direction mein call ki taraf ja rahi ho to distance. Warna current sweep ke end tak distance plus wapas. Plus har pending stop ka load penalty.
3. *Subah ka peak?* Aisi strategy jo idle cars ko lobby par park kare, ya zoning (car 1–2 floors 1–10 serve karein). Ye ek naya `DispatchStrategy` hai.
4. *Floor 9 par DOWN hall call jab car 9 ke paas se upar ja rahi ho?* Ye simple model wahan ruk jaata hai. Refined model hall calls direction ke saath rakhta hai aur tabhi serve karta hai jab car ki direction match kare. Trade-off batao.
5. *Capacity/overload?* `Elevator` mein load add karo. Bhari car hall calls skip kare, aur cost function use infinite cost maane.
6. *Fire/emergency mode?* Ye ek State hai: saare stops cancel, ground floor par jao, hall calls ignore. Yahan State pattern ka fayda dikhta hai.
7. *Door timing?* Dwell-tick counter ke saath DOORS_OPEN state. Doors khule hon to `step()` move nahi karta.
8. *Ticks ki jagah real time?* Ek scheduler thread har N ms par `tick()` call kare (Q5). Tick-based se tests deterministic rehte hain.
9. *Raaste mein car kharab ho jaaye?* Use maintenance mein daalo aur uske hall calls dusri cars ko **re-dispatch** karo. Car calls kho jaate hain, riders dobara dabaate hain.
10. *Energy kaise bachayein?* Cost function idle car start karne par penalty add kare, taaki pehle se chal rahi cars prefer hon.
11. *`step` ke dauraan `estimatedCost` ki thread safety?* Dono car par synchronized hain, to cost ek consistent snapshot use karta hai.
12. *Testing?* Deterministic ticks: calls ke given sequence ke liye stop order aur final floors assert karo.

**12. Trade-offs:**
- Har car ke stop sets vs ek global request queue: per-car sets simple hain aur LOOK ke saath fit hote hain; global queue smart re-assignment deta hai par central lock maangta hai.
- Enum direction vs State-pattern class: enum tab tak jab tak har state ka behaviour alag na ho jaaye.

**13. MTS vs SMTS:**
- **MTS:** Elevator, Floor, Button, Door ki classes, plus ek request list.
- **SMTS:**
  - scheduling algorithm aur uski fairness property ka naam leta hai;
  - cost function define karke use Strategy banata hai;
  - invariant batata hai;
  - concurrent presses handle karta hai;
  - peak modes aur failure re-dispatch discuss karta hai.
- A02 dikhata hai ki interviewer seedha algorithm par jaata hai.

---

### Q4. Parking Lot

**Evidence:** A17 (May 2025, USA: class, sequence aur DB design), A20 (Feb 2025: Factory/Strategy/Singleton; concurrency in-process **aur** distributed; HM ne constraints badhaye), A26 (Jul 2024). Saath mein C-7299688 (MTS onsite, SMTS interviewer ke saath: whiteboard + code + concurrency).

**1. Problem statement**
> Multi-floor parking lot design karo. Vehicles (motorcycle, car, truck) kai gates se aate hain, sabse paas wala compatible spot aur ticket paate hain, aur exit par duration aur vehicle type ke hisaab se pay karte hain. Kai gates ek saath chalte hain. Pricing rules badalte rahenge.

**2. Functional requirements:** spot sizes aur compatibility; nearest-first allocation; ticket issue; fee calculation; release ke saath exit; har size ki availability; full hone par reject.

**3. Non-functional requirements:** concurrent gates ke saath **koi spot do baar allocate na ho**; ek plate ka ek hi active ticket; ticket ek hi baar redeem ho; pricing replaceable; testable time.

**4. Clarifying questions:** spot types aur compatibility (kya car large spot use kar sakti hai?); allocation preference (entrance ke paas ya lift ke paas?); pricing model (hourly, first-hour, daily cap, weekend); payment methods scope mein hain; reservations; EV charging spots; multiple entrances/exits; entrance par kya display hota hai; ticket kho jaaye to.

**5. Core entities:**
- `Vehicle`, `ParkingSpot`, `Ticket`, `Receipt` (records)
- `VehicleType`, `SpotSize` (enums)
- `SpotInventory`: har size ke free spots; atomic take/release
- `SpotAssignmentStrategy` (interface), `SmallestFitStrategy`
- `PricingStrategy` (interface), `HourlyPricingStrategy`
- `ParkingLot`: `park()` aur `unpark()` wala facade
- `Clock`: injected

**6. SOLID:**
- **S:** occupancy sirf `SpotInventory` mein rehti hai (single source of truth), spots par flag ke roop mein nahi.
- **O:** nayi pricing ya allocation rules `ParkingLot` ko nahi chhoote.
- **D:** `ParkingLot` strategies aur `Clock` constructor se leta hai.

**7. Patterns:**
- **Strategy** ×2.
- **Factory:** sirf tab jab vehicle/spot creation ke rules hon, jaise config se.
- **Singleton:** A20 ne use kiya. Behtar ye kehna hai ki "har lot ka ek instance, DI se managed", kyunki static Singleton testing aur multi-lot support ko nuksaan karta hai. Interviewers ko ye nuance pasand aata hai.
- **Observer:** entrance display boards.

**8. Class diagram**
```mermaid
classDiagram
    class ParkingLot {
      +park(Vehicle) Ticket
      +unpark(ticketId) Receipt
      +available(SpotSize) int
    }
    class SpotInventory {
      -Map free
      +take(SpotSize) Optional~ParkingSpot~
      +release(ParkingSpot)
    }
    class SpotAssignmentStrategy {
      <<interface>>
      +assign(VehicleType, SpotInventory)
    }
    class PricingStrategy {
      <<interface>>
      +feeInCents(Ticket, Instant) long
    }
    class Ticket {
      id
      vehicle
      spot
      entryTime
    }
    ParkingLot --> SpotInventory
    ParkingLot --> SpotAssignmentStrategy
    ParkingLot --> PricingStrategy
    ParkingLot --> Clock
    ParkingLot --> "many" Ticket
    SpotAssignmentStrategy <|.. SmallestFitStrategy
    PricingStrategy <|.. HourlyPricingStrategy
    Ticket --> Vehicle
    Ticket --> ParkingSpot
```

**9. Java implementation**

*Interview cut:* `MutableClock` aur demo ke alawa sab rakho. Ye itna chhota hai ki poora likh sakte ho.

```java
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;

enum VehicleType { MOTORCYCLE, CAR, TRUCK }
enum SpotSize { SMALL, MEDIUM, LARGE }

record Vehicle(String licensePlate, VehicleType type) {}

/** Immutable spot description. Occupancy lives in SpotInventory, not here, so there is one source of truth. */
record ParkingSpot(String id, int floor, int number, SpotSize size) {}

record Ticket(String id, Vehicle vehicle, ParkingSpot spot, Instant entryTime) {}
record Receipt(String ticketId, String licensePlate, Duration parkedFor, long feeInCents) {}

class ParkingFullException extends RuntimeException {
    private static final long serialVersionUID = 1L;
    ParkingFullException(VehicleType type) { super("No spot available for " + type); }
}

/** Free spots per size, ordered nearest-first (floor, then number). poll() is atomic -> a spot is never handed out twice. */
final class SpotInventory {
    private static final Comparator<ParkingSpot> NEAREST_FIRST =
            Comparator.comparingInt(ParkingSpot::floor).thenComparingInt(ParkingSpot::number);
    private final Map<SpotSize, PriorityBlockingQueue<ParkingSpot>> free = new EnumMap<>(SpotSize.class);

    SpotInventory(Collection<ParkingSpot> spots) {
        for (SpotSize s : SpotSize.values()) free.put(s, new PriorityBlockingQueue<>(16, NEAREST_FIRST));
        spots.forEach(this::release);
    }
    Optional<ParkingSpot> take(SpotSize size) { return Optional.ofNullable(free.get(size).poll()); }
    void release(ParkingSpot spot) { free.get(spot.size()).offer(spot); }
    int available(SpotSize size) { return free.get(size).size(); }
}

/** Strategy: which spot a vehicle gets. Smallest-fitting-first keeps large spots for trucks. */
interface SpotAssignmentStrategy {
    Optional<ParkingSpot> assign(VehicleType type, SpotInventory inventory);
}

final class SmallestFitStrategy implements SpotAssignmentStrategy {
    private static final Map<VehicleType, List<SpotSize>> COMPATIBLE = Map.of(
            VehicleType.MOTORCYCLE, List.of(SpotSize.SMALL, SpotSize.MEDIUM, SpotSize.LARGE),
            VehicleType.CAR, List.of(SpotSize.MEDIUM, SpotSize.LARGE),
            VehicleType.TRUCK, List.of(SpotSize.LARGE));

    public Optional<ParkingSpot> assign(VehicleType type, SpotInventory inventory) {
        for (SpotSize size : COMPATIBLE.get(type)) {
            Optional<ParkingSpot> spot = inventory.take(size);
            if (spot.isPresent()) return spot;
        }
        return Optional.empty();
    }
}

/** Strategy: pricing varies by lot, time of day, vehicle type, membership... */
interface PricingStrategy {
    long feeInCents(Ticket ticket, Instant exitTime);
}

final class HourlyPricingStrategy implements PricingStrategy {
    private final Map<VehicleType, Long> centsPerHour;
    HourlyPricingStrategy(Map<VehicleType, Long> centsPerHour) { this.centsPerHour = Map.copyOf(centsPerHour); }

    public long feeInCents(Ticket ticket, Instant exitTime) {
        long minutes = Math.max(1, Duration.between(ticket.entryTime(), exitTime).toMinutes());
        long hours = (minutes + 59) / 60; // any started hour is billed
        return hours * centsPerHour.get(ticket.vehicle().type());
    }
}

final class ParkingLot {
    private final SpotInventory inventory;
    private final SpotAssignmentStrategy assignment;
    private final PricingStrategy pricing;
    private final Clock clock;
    private final AtomicLong ticketSeq = new AtomicLong();
    private final ConcurrentHashMap<String, Ticket> activeByPlate = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, Ticket> activeByTicketId = new ConcurrentHashMap<>();

    ParkingLot(Collection<ParkingSpot> spots, SpotAssignmentStrategy assignment, PricingStrategy pricing, Clock clock) {
        this.inventory = new SpotInventory(spots);
        this.assignment = assignment;
        this.pricing = pricing;
        this.clock = clock;
    }

    /** Entry gate. Atomic per licence plate: the same car cannot be parked twice by two gates racing. */
    Ticket park(Vehicle vehicle) {
        Ticket ticket = activeByPlate.compute(vehicle.licensePlate(), (plate, existing) -> {
            if (existing != null) throw new IllegalStateException(plate + " is already parked at " + existing.spot().id());
            ParkingSpot spot = assignment.assign(vehicle.type(), inventory)
                    .orElseThrow(() -> new ParkingFullException(vehicle.type()));
            return new Ticket("T" + ticketSeq.incrementAndGet(), vehicle, spot, clock.instant());
        });
        activeByTicketId.put(ticket.id(), ticket);
        return ticket;
    }

    /** Exit gate. remove() is atomic, so a ticket can only be redeemed once. */
    Receipt unpark(String ticketId) {
        Ticket ticket = activeByTicketId.remove(ticketId);
        if (ticket == null) throw new IllegalArgumentException("Unknown or already used ticket " + ticketId);
        activeByPlate.remove(ticket.vehicle().licensePlate(), ticket);
        Instant exit = clock.instant();
        long fee = pricing.feeInCents(ticket, exit);
        inventory.release(ticket.spot()); // release last: spot becomes visible only after bookkeeping is done
        return new Receipt(ticketId, ticket.vehicle().licensePlate(), Duration.between(ticket.entryTime(), exit), fee);
    }

    int available(SpotSize size) { return inventory.available(size); }
}

public class ParkingLotDemo {
    public static void main(String[] args) throws Exception {
        List<ParkingSpot> spots = new ArrayList<>();
        for (int floor = 0; floor < 2; floor++) {
            for (int n = 0; n < 5; n++) spots.add(new ParkingSpot("F" + floor + "-M" + n, floor, n, SpotSize.MEDIUM));
            spots.add(new ParkingSpot("F" + floor + "-L0", floor, 9, SpotSize.LARGE));
        }
        MutableClock clock = new MutableClock(Instant.parse("2026-11-18T09:00:00Z"));
        ParkingLot lot = new ParkingLot(spots, new SmallestFitStrategy(),
                new HourlyPricingStrategy(Map.of(VehicleType.MOTORCYCLE, 100L, VehicleType.CAR, 300L, VehicleType.TRUCK, 800L)), clock);

        // 20 cars race for 12 car-compatible spots across 8 gates.
        ExecutorService gates = Executors.newFixedThreadPool(8);
        List<Future<Ticket>> results = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            int n = i;
            results.add(gates.submit(() -> lot.park(new Vehicle("KA-" + n, VehicleType.CAR))));
        }
        int parked = 0, rejected = 0;
        Set<String> usedSpots = new HashSet<>();
        Ticket any = null;
        for (Future<Ticket> f : results) {
            try { Ticket t = f.get(); parked++; usedSpots.add(t.spot().id()); any = t; }
            catch (ExecutionException e) { rejected++; }
        }
        gates.shutdown();
        System.out.printf("parked=%d rejected=%d distinctSpots=%d%n", parked, rejected, usedSpots.size());

        clock.advance(Duration.ofMinutes(130));
        System.out.println(lot.unpark(any.id()));
        try { lot.unpark(any.id()); } catch (IllegalArgumentException e) { System.out.println("Second exit blocked: " + e.getMessage()); }
    }
}

final class MutableClock extends Clock {
    private volatile Instant now;
    MutableClock(Instant start) { this.now = start; }
    void advance(Duration d) { now = now.plus(d); }
    @Override public ZoneOffset getZone() { return ZoneOffset.UTC; }
    @Override public Clock withZone(java.time.ZoneId zone) { return this; }
    @Override public Instant instant() { return now; }
}
```

Run mein 20 cars 8 threads par 12 compatible spots ke liye race karti hain: `parked=12 rejected=8 distinctSpots=12`. Same ticket se dusra exit block hota hai.

**10. Concurrency aur edge cases**
- **Double allocation:** `PriorityBlockingQueue.poll()` atomic hai, to do gates ko kabhi same spot nahi milta. Boolean flag par check-then-act nahi hai.
- **Same car do gates par:** plate par `ConcurrentHashMap.compute` per key atomic hai. Allocation throw kare (full), to koi mapping nahi banti.
- **Double exit:** `activeByTicketId.remove()` sirf ek baar succeed karta hai.
- **Release ka order:** spot bookkeeping ke *baad*, sabse last mein release karo, taaki purane ticket se jude rehte hue wo kabhi visible na ho.
- **Distributed version (A20 ka follow-up):** kai gate servers aur ek DB ke saath:
  - `UPDATE spot SET status='OCCUPIED', ticket_id=? WHERE id=? AND status='FREE'` (optimistic, affected rows check karo), ya
  - `SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1`, taaki dusron ko block kiye bina agla free spot mil jaaye;
  - plus (plate, active) par unique index.

**11. Follow-ups aur answers**
1. *`synchronized park()` kyun nahi?* Sahi hai, par saare gates ko serialise karta hai. Concurrent queue plus per-plate atomicity scale karta hai aur phir bhi simple hai.
2. *Kisi specific entrance ke sabse paas?* Har entrance ki ordering wali strategy (har spot ka precomputed distance) aur har entrance ki ek priority queue, ya spatial index.
3. *Charging fee ke saath EV spots?* Naya `SpotSize`/feature flag, strategy mein compatibility rule, aur charging cost add karne wala pricing decorator.
4. *Pricing: pehla ghanta ₹50, phir ₹30/h, daily cap ₹300?* Naya `PricingStrategy`, ya Decorator (cap) se compose karo. Fixed clock se unit-test karo.
5. *Reservations?* Expiry ke saath spot hold karo (Q7 pattern). Strategy held spots skip kare; background sweep ya lazy check release kare.
6. *Ticket kho gaya?* Plate se lookup (`activeByPlate`) aur lost-ticket fee policy lagao.
7. *Har floor ke free counts dikhane hain?* Take/release par Observer, ya har floor har size ka `available()` (har floor ki queue rakho).
8. *DB schema?* `spot(id, floor, size, status, version)`, `ticket(id, plate, spot_id, entry_ts, exit_ts, fee, status)`, `vehicle(plate, type)`. `ticket(plate) WHERE status='ACTIVE'` par unique index.
9. *Server restart?* DB (`status='FREE'`) se inventory dobara banao. In-memory structures DB ka cache hain.
10. *Exit par payment fail?* Ticket active rehta hai (release nahi) aur user retry karta hai. Ya audit trail ke saath pay-later record aur barrier override.
11. *Strategy vs Factory: Factory kahan chahiye thi?* Sirf external input se vehicles/spots banate waqt; yahan core nahi hai. Batao ki kyun add nahi kiya.
12. *Testing?* Mutable clock inject karo; demo jaisa concurrency test; property: `parked + rejected = requests` aur koi duplicate spot nahi.

**12. Trade-offs:**
- Free-list queues: O(log n) take, simple. Floors scan karna: O(n), aur locks ke bina racy.
- `ParkingSpot` object par occupancy flag: CAS (`AtomicBoolean`) aur scan chahiye. Chal jaata hai, par free-list cleaner hai.
- Static Singleton vs DI: DI testable hai.

**13. MTS vs SMTS:**
- **MTS:** class hierarchy aur loop wala `findSpot()`.
- **SMTS:**
  - occupancy ka single source of truth;
  - global lock ke bina atomic allocation;
  - idempotent exit;
  - cap ke saath pricing strategy;
  - in-process **aur** DB-level concurrency ke answers;
  - Singleton par clear stance.

---

### Q5. Thread-Safe Task / Job Scheduler

**Evidence:**
- A06 (Mar 2026, SMTS): candidate implement karte waqt atak gaya aur question badal diya gaya. Rejected.
- B2 (Aug 2026): polling ki jagah delay-based wait expected tha. Rejected.
- LMTS 6857467: creation, persistence, dispatch, execution.
- Full-stack SF 6874283: cron jaise jobs.
- Full-stack 6803349: cron parser.
- MTS 7568444 (HM): capacity ke saath jobs ko workers par.

**1. Problem statement**
> Ek in-process task scheduler implement karo. Clients ek `Runnable` ko delay ke baad, ya fixed delay ke saath baar-baar chalne ke liye schedule karte hain, aur tasks cancel kar sakte hain. Tasks worker pool par, due time ke jitna paas ho sake, bina busy-waiting ke chalne chahiye. Kai threads se call karna safe hona chahiye.

**2. Functional requirements:** `schedule(task, delay)`; `scheduleWithFixedDelay(task, initialDelay, delay)`; `cancel(id)`; `state(id)`; `shutdown`.

**3. Non-functional requirements:** polling loop nahi (agle due task tak hi soye); baad mein submit hua par pehle due hone wala task dispatcher ko jagaye; slow task baaki ko delay na kare; ek failing task scheduler ko na maare; recurring runs overlap na karein.

**4. Clarifying questions:** sirf one-shot, ya recurring bhi? Fixed-rate ya fixed-delay? Cron expressions? Restart ke baad persistence? Priorities? Max concurrency? Failure par retry? Distributed (kai nodes, ek hi baar chale)? Kitni precision chalegi?

**5. Core entities:**
- `ScheduledTask`: id, action, nextRunAt, period, state (`AtomicReference<TaskState>`), sequence
- `TaskState` (enum)
- `TaskScheduler`: min-heap + `ReentrantLock`/`Condition` + dispatcher thread + worker `ExecutorService`

**6. SOLID:**
- **S:** dispatcher decide karta hai *kab*; workers decide karte hain *kaise chalana*.
- **D:** `ExecutorService` par depend (injectable).
- **O:** dispatcher badle bina `RetryPolicy` ya `Trigger` (cron) add karo.

**7. Patterns:**
- **Command:** task ek encapsulated action hai.
- **Producer-Consumer:** dispatcher → worker pool.
- **Strategy:** next-run calculation ke liye `Trigger` (fixed delay, cron) natural extension hai.
- **State:** CAS transitions se task lifecycle.

**8. Class diagram**
```mermaid
classDiagram
    class TaskScheduler {
      -PriorityQueue~ScheduledTask~ queue
      -ReentrantLock lock
      -Condition queueChanged
      -ExecutorService workers
      -Thread dispatcher
      +schedule(Runnable, Duration) String
      +scheduleWithFixedDelay(Runnable, Duration, Duration) String
      +cancel(id) boolean
      +state(id) Optional~TaskState~
      +close()
    }
    class ScheduledTask {
      id
      action
      periodNanos
      nextRunAtNanos
      AtomicReference~TaskState~ state
    }
    class TaskState {
      <<enumeration>>
      SCHEDULED
      RUNNING
      COMPLETED
      FAILED
      CANCELLED
    }
    TaskScheduler --> "many" ScheduledTask
    ScheduledTask --> TaskState
```

**9. Java implementation**

*Interview cut:* heap, lock/condition, dispatch loop, `schedule` aur `cancel`. Time ho to recurring tasks aur states.

```java
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.ReentrantLock;

enum TaskState { SCHEDULED, RUNNING, COMPLETED, FAILED, CANCELLED }

final class ScheduledTask {
    private static final AtomicLong SEQ = new AtomicLong();
    final String id;
    final Runnable action;
    final long periodNanos;      // 0 = one-shot; >0 = fixed-delay recurring
    final long sequence = SEQ.incrementAndGet(); // FIFO tie-break for equal run times
    volatile long nextRunAtNanos;
    final AtomicReference<TaskState> state = new AtomicReference<>(TaskState.SCHEDULED);
    final AtomicInteger runs = new AtomicInteger();

    ScheduledTask(String id, Runnable action, long nextRunAtNanos, long periodNanos) {
        this.id = id; this.action = action; this.nextRunAtNanos = nextRunAtNanos; this.periodNanos = periodNanos;
    }
    boolean recurring() { return periodNanos > 0; }
}

/**
 * Single dispatcher thread + worker pool.
 * The dispatcher sleeps on a Condition until exactly the earliest due time (no polling loop);
 * scheduling an earlier task signals it to re-evaluate. Workers run tasks so a slow task never delays dispatch.
 */
final class TaskScheduler implements AutoCloseable {
    private final PriorityQueue<ScheduledTask> queue = new PriorityQueue<>(
            Comparator.comparingLong((ScheduledTask t) -> t.nextRunAtNanos).thenComparingLong(t -> t.sequence));
    private final ReentrantLock lock = new ReentrantLock();
    private final Condition queueChanged = lock.newCondition();
    private final Map<String, ScheduledTask> tasks = new ConcurrentHashMap<>();
    private final ExecutorService workers;
    private final Thread dispatcher;
    private final AtomicLong idSeq = new AtomicLong();
    private volatile boolean running = true;

    TaskScheduler(int workerThreads) {
        this.workers = Executors.newFixedThreadPool(workerThreads);
        this.dispatcher = new Thread(this::dispatchLoop, "scheduler-dispatcher");
        this.dispatcher.start();
    }

    String schedule(Runnable action, Duration delay) { return submit(action, delay, Duration.ZERO); }

    /** Fixed-delay: the next run is scheduled after the previous one finishes, so runs never overlap. */
    String scheduleWithFixedDelay(Runnable action, Duration initialDelay, Duration delay) {
        if (delay.isZero() || delay.isNegative()) throw new IllegalArgumentException("delay must be positive");
        return submit(action, initialDelay, delay);
    }

    private String submit(Runnable action, Duration delay, Duration period) {
        Objects.requireNonNull(action);
        if (!running) throw new RejectedExecutionException("Scheduler is shut down");
        String id = "task-" + idSeq.incrementAndGet();
        ScheduledTask task = new ScheduledTask(id, action, System.nanoTime() + delay.toNanos(), period.toNanos());
        tasks.put(id, task);
        enqueue(task);
        return id;
    }

    /** Returns true only if the task will not run again. A RUNNING one-shot task cannot be cancelled. */
    boolean cancel(String taskId) {
        ScheduledTask task = tasks.get(taskId);
        if (task == null) return false;
        // Recurring tasks may be cancelled even while running: the worker will see CANCELLED and not re-enqueue.
        boolean cancelled = task.state.compareAndSet(TaskState.SCHEDULED, TaskState.CANCELLED)
                || (task.recurring() && task.state.compareAndSet(TaskState.RUNNING, TaskState.CANCELLED));
        if (cancelled) {
            lock.lock();
            try { queue.remove(task); queueChanged.signal(); } finally { lock.unlock(); }
        }
        return cancelled;
    }

    Optional<TaskState> state(String taskId) {
        return Optional.ofNullable(tasks.get(taskId)).map(t -> t.state.get());
    }

    private void enqueue(ScheduledTask task) {
        lock.lock();
        try {
            queue.add(task);
            queueChanged.signal(); // the new task may be earlier than the one the dispatcher is waiting for
        } finally { lock.unlock(); }
    }

    private void dispatchLoop() {
        while (running) {
            ScheduledTask due;
            lock.lock();
            try {
                ScheduledTask head = queue.peek();
                if (head == null) { queueChanged.await(); continue; }
                long waitNanos = head.nextRunAtNanos - System.nanoTime();
                if (waitNanos > 0) { queueChanged.awaitNanos(waitNanos); continue; }
                due = queue.poll();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;
            } finally { lock.unlock(); }

            if (!due.state.compareAndSet(TaskState.SCHEDULED, TaskState.RUNNING)) continue; // cancelled meanwhile
            try {
                workers.execute(() -> runTask(due));
            } catch (RejectedExecutionException e) {
                due.state.set(TaskState.CANCELLED); // shutting down
            }
        }
    }

    private void runTask(ScheduledTask task) {
        boolean failed = false;
        try {
            task.action.run();
            task.runs.incrementAndGet();
        } catch (RuntimeException ex) {
            failed = true; // isolate failures: one bad task must not kill the worker or the scheduler
            System.out.println(task.id + " failed: " + ex.getMessage());
        }
        if (task.recurring() && running) {
            task.nextRunAtNanos = System.nanoTime() + task.periodNanos;
            if (task.state.compareAndSet(TaskState.RUNNING, TaskState.SCHEDULED)) enqueue(task); // not if cancelled
        } else {
            task.state.compareAndSet(TaskState.RUNNING, failed ? TaskState.FAILED : TaskState.COMPLETED);
        }
    }

    @Override public void close() {
        running = false;
        dispatcher.interrupt();
        workers.shutdown();
        try {
            dispatcher.join();
            workers.awaitTermination(5, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            workers.shutdownNow();
        }
    }
}

public class TaskSchedulerDemo {
    public static void main(String[] args) throws Exception {
        try (TaskScheduler scheduler = new TaskScheduler(4)) {
            long start = System.nanoTime();
            List<String> order = new CopyOnWriteArrayList<>();
            scheduler.schedule(() -> order.add("C@300"), Duration.ofMillis(300));
            scheduler.schedule(() -> order.add("A@100"), Duration.ofMillis(100));
            scheduler.schedule(() -> order.add("B@200"), Duration.ofMillis(200));
            String cancelled = scheduler.schedule(() -> order.add("NEVER"), Duration.ofMillis(150));
            AtomicInteger heartbeats = new AtomicInteger();
            String hb = scheduler.scheduleWithFixedDelay(heartbeats::incrementAndGet, Duration.ZERO, Duration.ofMillis(50));
            scheduler.schedule(() -> { throw new IllegalStateException("boom"); }, Duration.ofMillis(10));

            System.out.println("cancel -> " + scheduler.cancel(cancelled));
            Thread.sleep(400);
            scheduler.cancel(hb);
            System.out.println("order=" + order + " heartbeats~" + heartbeats.get()
                    + " elapsedMs=" + (System.nanoTime() - start) / 1_000_000
                    + " hbState=" + scheduler.state(hb).orElseThrow());
        }
    }
}
```

Run output: tasks time order mein chalte hain `[A@100, B@200, C@300]`; cancelled task kabhi nahi chalta; failing task isolated rehta hai; recurring heartbeat cancel ke baad ruk jaata hai.

**10. Concurrency aur edge cases**
- **Polling nahi, delay (B2):** `awaitNanos(head.nextRun - now)`. `schedule()` par `signal()` dispatcher ko jagata hai taaki wo head dobara check kare. Isse current head se pehle due hone wala naya task handle hota hai.
- **Lost-wakeup safety:** check-and-wait usi lock ke andar hota hai jisse `enqueue` signal karta hai, aur har wake ke baad loop dobara evaluate karta hai.
- **Cancel vs dispatch race:** dono state par CAS use karte hain (`SCHEDULED→CANCELLED` vs `SCHEDULED→RUNNING`), to exactly ek jeetta hai.
- **Recurring run ke dauraan cancel:** CAS `RUNNING→CANCELLED`. Phir worker ka `RUNNING→SCHEDULED` CAS fail hota hai, to task dobara enqueue nahi hota.
- **Mutable heap key:** `nextRunAtNanos` sirf tab badalta hai jab task queue ke *bahar* ho. `PriorityQueue` ke andar key badalna use corrupt karta hai; ye classic bug mention karne layak hai.
- **Clock:** `System.nanoTime()` (monotonic) use karo, wall-clock nahi, jo jump kar sakta hai.
- **Shutdown:** naye tasks lena band, dispatcher interrupt, workers drain.

**11. Follow-ups aur answers**
1. *Seedha `ScheduledThreadPoolExecutor`/`DelayQueue` kyun nahi?* Production mein wahi use karunga. Interviewer mechanism dekhna chahta hai: heap + condition, jo `DelayQueue` jaisa hi hai. Ye kehna judgment dikhata hai.
2. *Fixed-rate vs fixed-delay?* Fixed-rate pichhle *start* se schedule karta hai aur overlap ya catch-up kar sakta hai. Fixed-delay pichhle *end* se schedule karta hai (yahan implemented) aur overlap nahi kar sakta.
3. *Million tasks, zyaadatar door future mein?* Hierarchical **timing wheel**: O(1) insert vs heap ka O(log n). Kafka aur Netty ise use karte hain.
4. *Backoff ke saath retries?* Task par `RetryPolicy`. Failure par `now + backoff(attempt)` ke saath re-enqueue, max attempts tak, phir FAILED (+ DLQ/alert).
5. *Restart ke baad persist?* Tasks DB mein (`next_run_at` indexed). Startup par due aur future tasks load karo. Heap ek cache hai.
6. *5 nodes ke across har job exactly once?* Lease-based claiming: `UPDATE job SET owner=?, lease_until=now()+30s WHERE id=? AND (owner IS NULL OR lease_until<now())`. Jobs idempotent hone chahiye kyunki lease beech mein expire ho sakti hai.
7. *Same time due tasks mein priority?* Comparator mein time ke baad priority add karo, ya har priority ka alag worker pool.
8. *Cron support?* `nextFireTime(lastFire)` wala `Trigger` interface; `CronTrigger` expression parse kare (C-6803349 se related).
9. *Task apne period se lamba chale?* Fixed-delay mein naturally skip ho jaata hai. Fixed-rate mein choose karo: missed runs skip, ya turant ek baar chalao (coalesce).
10. *Worker pool saturated ho jaaye?* Pool par rejection policy ke saath bounded queue (caller-runs, ya task ko delayed mark karo). Lag metric expose karo.
11. *Ek hi dispatcher thread kyun?* Heap-ordering decisions ka ek hi owner hone se simple rehta hai; dispatch sasta hai. Execution workers mein parallel hota hai.
12. *Time-based code test kaise?* `Ticker`/clock aur synchronous executor inject karo; virtual time aage badha kar order assert karo. Tests mein `sleep` se bacho.

**12. Trade-offs:**
- Heap + condition: simple, O(log n). Timing wheel: O(1), coarse granularity.
- Lazy cancel (heap mein chhod do, pop par skip): O(1) cancel, zyaada memory. Eager `remove`: O(n). Ye code eager removal plus state check karta hai; dono defend ho sakte hain.

**13. MTS vs SMTS:**
- **MTS:** `while(true) { for each task if due run; sleep(100) }`. Ye polling hai, imprecise hai, aur yahi approach B2 ke interviewer ne chhudwayi.
- **SMTS:**
  - sabse pehli deadline par wait/notify;
  - cancel races ke liye CAS state machine;
  - worker isolation aur failure isolation;
  - fixed-delay semantics;
  - timing wheels aur distributed leases discuss kar sakta hai.

---

### Q6. Food Delivery (Zomato/Swiggy-style)

**Evidence:** A04 (May 2026, SMTS: entities, order state machine, agent assignment, idempotent payment retries, push vs poll, schema), A18 (Feb 2025, SMTS: order tracking, notifications, nearest partner). C-6062720 (LMTS: restaurant naam, cuisine, dish se search).

**1. Problem statement**
> Food-delivery app ka core design karo. Customers restaurants browse karte hain, ek restaurant ke items se order place karke pay karte hain. Restaurant accept karke prepare karta hai. Ready hone par system ek delivery agent assign karta hai, jo pick up karke deliver karta hai. Customers ko status updates milte hain aur pickup se pehle cancel kar sakte hain.

**2. Functional requirements:** menu/items; order place karna (validated, priced, paid); order lifecycle; food ready hone par agent assignment; cancel rules; status notifications; agent unavailable ho to reassign.

**3. Non-functional requirements:** illegal transitions impossible hon; ek order ka ek agent aur ek agent ka ek order; client retry par **double charge nahi**; assignment policy swappable; listeners decoupled.

**4. Clarifying questions:** ek order mein ek hi restaurant? Cancel window aur refund policy? Placement par assign karein ya ready par (trade-off: agent ka idle time vs pickup delay)? Ek agent ko multiple orders batch karna? Surge pricing/ETA scope mein? Payment pre-auth vs capture? Ratings? Search scope mein hai (C-6062720 mein search hi focus tha)?

**5. Core entities:**
- `Restaurant`, `MenuItem`, `OrderLine`, `Location` (records)
- `OrderStatus`: **allowed-transition table wala** enum
- `Order`: synchronized `transition()`
- `DeliveryAgent`: `AtomicBoolean` availability, `tryReserve()`
- `AgentAssignmentStrategy` (interface), `NearestAvailableAgentStrategy`
- `PaymentGateway` (interface, idempotent)
- `OrderEventListener` (Observer)
- `OrderService`: use-case orchestration aur pending-assignment queue

**6. SOLID:**
- **S:** order apni state khud guard karta hai; service orchestrate karti hai.
- **O:** naya assignment ya notification behaviour = nayi strategy ya listener.
- **L:** har `PaymentGateway` ko idempotency follow karni hogi.
- **D:** strategy, gateway aur listeners constructor se inject.

**7. Patterns:**
- **State:** enum par transition table. Har state ki class overkill hai jab tak states ka apna behaviour na ho.
- **Strategy:** agent assignment.
- **Observer:** status listeners.
- **Idempotency key:** API pattern.
- Aage chal kar har bounded context ka **Facade** (OrderService, DeliveryService).

**8. Class diagram**
```mermaid
classDiagram
    class OrderService {
      +placeOrder(idemKey, customerId, restaurantId, items) Order
      +accept(orderId)
      +markReady(orderId)
      +pickUp(orderId, agentId)
      +deliver(orderId)
      +cancel(orderId)
    }
    class Order {
      -OrderStatus status
      -String agentId
      +transition(OrderStatus) OrderStatus
    }
    class OrderStatus {
      <<enumeration>>
      PLACED
      ACCEPTED
      PREPARING
      READY_FOR_PICKUP
      PICKED_UP
      DELIVERED
      CANCELLED
    }
    class AgentAssignmentStrategy {
      <<interface>>
      +assign(Restaurant, agents) Optional~DeliveryAgent~
    }
    class PaymentGateway {
      <<interface>>
      +charge(idemKey, customerId, amount) String
    }
    class OrderEventListener {
      <<interface>>
      +onStatusChanged(Order, from, to)
    }
    class DeliveryAgent {
      -AtomicBoolean available
      +tryReserve() boolean
      +release()
    }
    OrderService --> "many" Order
    OrderService --> AgentAssignmentStrategy
    OrderService --> PaymentGateway
    OrderService --> "many" OrderEventListener
    OrderService --> "many" DeliveryAgent
    Order --> OrderStatus
    Order --> "many" OrderLine
    AgentAssignmentStrategy <|.. NearestAvailableAgentStrategy
```

**9. Java implementation**

*Interview cut:* enum transition table, `Order.transition`, CAS wali assignment strategy, idempotency ke saath `placeOrder`, aur `markReady`.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicLong;

record Location(double lat, double lon) {
    double distanceTo(Location o) { return Math.hypot(lat - o.lat, lon - o.lon); } // good enough for a sketch; Haversine in prod
}
record MenuItem(String id, String name, long priceCents, boolean available) {}
record Restaurant(String id, String name, Location location, Map<String, MenuItem> menu) {}
record OrderLine(MenuItem item, int quantity) {
    long totalCents() { return item.priceCents() * quantity; }
}

/** Explicit state machine: the only way to change status is a legal transition. */
enum OrderStatus {
    PLACED, ACCEPTED, PREPARING, READY_FOR_PICKUP, PICKED_UP, DELIVERED, CANCELLED;

    private Set<OrderStatus> next;
    static {
        PLACED.next = EnumSet.of(ACCEPTED, CANCELLED);
        ACCEPTED.next = EnumSet.of(PREPARING, CANCELLED);
        PREPARING.next = EnumSet.of(READY_FOR_PICKUP, CANCELLED);
        READY_FOR_PICKUP.next = EnumSet.of(PICKED_UP);
        PICKED_UP.next = EnumSet.of(DELIVERED);
        DELIVERED.next = EnumSet.noneOf(OrderStatus.class);
        CANCELLED.next = EnumSet.noneOf(OrderStatus.class);
    }
    boolean canMoveTo(OrderStatus target) { return next.contains(target); }
}

final class Order {
    private final String id, customerId, restaurantId;
    private final List<OrderLine> lines;
    private final long totalCents;
    private OrderStatus status = OrderStatus.PLACED;
    private String agentId;

    Order(String id, String customerId, String restaurantId, List<OrderLine> lines) {
        this.id = id; this.customerId = customerId; this.restaurantId = restaurantId;
        this.lines = List.copyOf(lines);
        this.totalCents = lines.stream().mapToLong(OrderLine::totalCents).sum();
    }
    String id() { return id; }
    String restaurantId() { return restaurantId; }
    long totalCents() { return totalCents; }
    synchronized OrderStatus status() { return status; }
    synchronized Optional<String> agentId() { return Optional.ofNullable(agentId); }
    synchronized void assignAgent(String agentId) { this.agentId = agentId; }

    /** Compare-and-set style transition: callers state what they expect, so two racing actors cannot both win. */
    synchronized OrderStatus transition(OrderStatus target) {
        if (!status.canMoveTo(target)) throw new IllegalStateException("Order " + id + ": " + status + " -> " + target + " not allowed");
        OrderStatus previous = status;
        status = target;
        return previous;
    }
}

final class DeliveryAgent {
    private final String id;
    private volatile Location location;
    private final AtomicBoolean available = new AtomicBoolean(true);
    DeliveryAgent(String id, Location location) { this.id = id; this.location = location; }
    String id() { return id; }
    Location location() { return location; }
    void moveTo(Location l) { location = l; }
    boolean tryReserve() { return available.compareAndSet(true, false); } // atomic: one order per agent
    void release() { available.set(true); }
    boolean isAvailable() { return available.get(); }
}

/** Strategy: nearest-first today; load-balanced, rating-aware or batched tomorrow. */
interface AgentAssignmentStrategy {
    Optional<DeliveryAgent> assign(Restaurant pickup, Collection<DeliveryAgent> agents);
}

final class NearestAvailableAgentStrategy implements AgentAssignmentStrategy {
    public Optional<DeliveryAgent> assign(Restaurant pickup, Collection<DeliveryAgent> agents) {
        return agents.stream()
                .filter(DeliveryAgent::isAvailable)
                .sorted(Comparator.comparingDouble(a -> a.location().distanceTo(pickup.location())))
                .filter(DeliveryAgent::tryReserve) // lazy: stops at the first agent we actually win
                .findFirst();
    }
}

interface PaymentGateway {
    /** Must be idempotent on the key: a client retry must not double-charge. */
    String charge(String idempotencyKey, String customerId, long amountCents);
}

final class InMemoryPaymentGateway implements PaymentGateway {
    private final Map<String, String> chargesByKey = new ConcurrentHashMap<>();
    private final AtomicLong seq = new AtomicLong();
    public String charge(String key, String customerId, long amountCents) {
        return chargesByKey.computeIfAbsent(key, k -> "PAY-" + seq.incrementAndGet());
    }
}

/** Observer: notifications, analytics, ETA service subscribe without OrderService knowing them. */
interface OrderEventListener {
    void onStatusChanged(Order order, OrderStatus from, OrderStatus to);
}

final class OrderService {
    private final Map<String, Restaurant> restaurants;
    private final Map<String, DeliveryAgent> agents;
    private final Map<String, Order> orders = new ConcurrentHashMap<>();
    private final Map<String, String> orderIdByIdempotencyKey = new ConcurrentHashMap<>();
    private final Queue<String> awaitingAgent = new ConcurrentLinkedQueue<>();
    private final AgentAssignmentStrategy assignmentStrategy;
    private final PaymentGateway payments;
    private final List<OrderEventListener> listeners = new CopyOnWriteArrayList<>();
    private final AtomicLong seq = new AtomicLong();

    OrderService(Collection<Restaurant> restaurants, Collection<DeliveryAgent> agents,
                 AgentAssignmentStrategy strategy, PaymentGateway payments) {
        this.restaurants = new ConcurrentHashMap<>();
        restaurants.forEach(r -> this.restaurants.put(r.id(), r));
        this.agents = new ConcurrentHashMap<>();
        agents.forEach(a -> this.agents.put(a.id(), a));
        this.assignmentStrategy = strategy;
        this.payments = payments;
    }

    void addListener(OrderEventListener l) { listeners.add(l); }

    Order placeOrder(String idempotencyKey, String customerId, String restaurantId, Map<String, Integer> itemQty) {
        String existing = orderIdByIdempotencyKey.get(idempotencyKey);
        if (existing != null) return orders.get(existing); // client retried after a timeout
        Restaurant r = Optional.ofNullable(restaurants.get(restaurantId))
                .orElseThrow(() -> new NoSuchElementException("Restaurant " + restaurantId));
        List<OrderLine> lines = new ArrayList<>();
        itemQty.forEach((itemId, qty) -> {
            MenuItem item = r.menu().get(itemId);
            if (item == null || !item.available()) throw new IllegalArgumentException("Item unavailable: " + itemId);
            if (qty <= 0) throw new IllegalArgumentException("Quantity must be positive");
            lines.add(new OrderLine(item, qty));
        });
        if (lines.isEmpty()) throw new IllegalArgumentException("Empty order");
        Order order = new Order("O" + seq.incrementAndGet(), customerId, restaurantId, lines);
        if (orderIdByIdempotencyKey.putIfAbsent(idempotencyKey, order.id()) != null) {
            return orders.get(orderIdByIdempotencyKey.get(idempotencyKey)); // lost a race with an identical retry
        }
        orders.put(order.id(), order);
        // Same key reaches the gateway on every retry, so a crash-and-retry cannot double-charge.
        payments.charge(idempotencyKey, customerId, order.totalCents());
        listeners.forEach(l -> l.onStatusChanged(order, null, OrderStatus.PLACED));
        return order;
    }

    void accept(String orderId)        { move(orderId, OrderStatus.ACCEPTED); }
    void startPreparing(String orderId){ move(orderId, OrderStatus.PREPARING); }

    void markReady(String orderId) {
        Order order = move(orderId, OrderStatus.READY_FOR_PICKUP);
        if (!tryAssign(order)) awaitingAgent.add(orderId); // retried when an agent frees up
    }

    void pickUp(String orderId, String agentId) {
        Order order = get(orderId);
        if (!order.agentId().filter(agentId::equals).isPresent()) throw new IllegalStateException("Agent " + agentId + " not assigned to " + orderId);
        move(orderId, OrderStatus.PICKED_UP);
    }

    void deliver(String orderId) {
        Order order = move(orderId, OrderStatus.DELIVERED);
        order.agentId().map(agents::get).ifPresent(DeliveryAgent::release);
        drainAwaitingQueue();
    }

    void cancel(String orderId) {
        Order order = move(orderId, OrderStatus.CANCELLED); // state machine rejects cancel after pickup
        order.agentId().map(agents::get).ifPresent(DeliveryAgent::release);
        // refund via payments (omitted)
    }

    private boolean tryAssign(Order order) {
        Restaurant r = restaurants.get(order.restaurantId());
        Optional<DeliveryAgent> agent = assignmentStrategy.assign(r, agents.values());
        agent.ifPresent(a -> order.assignAgent(a.id()));
        return agent.isPresent();
    }

    private void drainAwaitingQueue() {
        String next;
        while ((next = awaitingAgent.peek()) != null) {
            Order o = orders.get(next);
            if (o.status() != OrderStatus.READY_FOR_PICKUP) { awaitingAgent.remove(next); continue; }
            if (!tryAssign(o)) return;
            awaitingAgent.remove(next);
        }
    }

    private Order move(String orderId, OrderStatus target) {
        Order order = get(orderId);
        OrderStatus from = order.transition(target);
        listeners.forEach(l -> l.onStatusChanged(order, from, target));
        return order;
    }

    Order get(String orderId) {
        return Optional.ofNullable(orders.get(orderId)).orElseThrow(() -> new NoSuchElementException("Order " + orderId));
    }
}

public class FoodDeliveryDemo {
    public static void main(String[] args) {
        Restaurant r = new Restaurant("R1", "Dosa Point", new Location(0, 0),
                Map.of("m1", new MenuItem("m1", "Masala Dosa", 12000, true), "m2", new MenuItem("m2", "Coffee", 4000, true)));
        DeliveryAgent near = new DeliveryAgent("A1", new Location(0.1, 0.1));
        DeliveryAgent far = new DeliveryAgent("A2", new Location(5, 5));
        OrderService svc = new OrderService(List.of(r), List.of(near, far), new NearestAvailableAgentStrategy(), new InMemoryPaymentGateway());
        svc.addListener((o, from, to) -> System.out.printf("notify: %s %s -> %s%n", o.id(), from, to));

        Order o1 = svc.placeOrder("key-1", "c1", "R1", Map.of("m1", 2, "m2", 1));
        Order retry = svc.placeOrder("key-1", "c1", "R1", Map.of("m1", 2, "m2", 1));
        System.out.println("idempotent retry returns same order: " + (o1 == retry) + ", total=" + o1.totalCents());

        svc.accept(o1.id()); svc.startPreparing(o1.id()); svc.markReady(o1.id());
        System.out.println("assigned agent: " + o1.agentId().orElse("none"));
        svc.pickUp(o1.id(), "A1");
        try { svc.cancel(o1.id()); } catch (IllegalStateException e) { System.out.println("Rejected: " + e.getMessage()); }
        svc.deliver(o1.id());
        System.out.println("A1 available again: " + near.isAvailable());
    }
}
```

**10. Concurrency aur edge cases**
- **Agent pick up kar raha ho aur restaurant cancel kare:** dono `transition` call karte hain, jo synchronized aur validated hai, to ek succeed karta hai aur dusre ko `IllegalStateException` milta hai.
- **Do orders same agent ko pakdein:** `tryReserve()` ek CAS hai. Strategy ka stream agents ko distance order mein try karta hai aur pehla jeeta hua CAS par ruk jaata hai.
- **Timeout ke baad client placeOrder retry kare:** idempotency key same order par map hoti hai. Gateway ko same key se call kiya jaata hai, to double charge nahi.
- **Koi agent available nahi:** order queue hota hai aur jab koi agent free ho tab retry (`drainAwaitingQueue`). Production mein timer par bhi retry.
- **Delivery ke beech agent offline (A04):** naya transition `PICKED_UP → REASSIGNING` ya ops flow. Dhyan rahe food restaurant se dobara pick nahi ho sakta, to ye business decision hai; poochho.

**11. Follow-ups aur answers**
1. *PLACED ki jagah READY par assign kyun?* Agents restaurants par idle nahi baithte. Trade-off pickup delay hai. Hybrid: `prepTime - travelTime` par assign.
2. *Load-balanced assignment?* Nayi strategy jo `distance + w × ordersToday` ya rating se score kare. Core change nahi.
3. *Same restaurant ke do orders batch karna?* Agent capacity > 1 (boolean ki jagah CAS wala counter) aur aisi strategy jo wahan pehle se ja rahe agents ko prefer kare.
4. *Real-time tracking: push ya poll?* Active orders ke liye push (WebSocket/SSE). Agent app har kuch second location service ko location bhejta hai. Poll fallback hai.
5. *Payment consistency?* Placement par pre-authorise, delivery par capture, cancel par void. Har call par idempotency keys. Outbox use karo taaki "order placed" event aur DB write saath commit hon.
6. *Order ke baad restaurant offline?* Acceptance timeout ke baad auto-cancel (scheduler, Q5) aur refund.
7. *Schema?* `orders(id, customer_id, restaurant_id, status, agent_id, total, idem_key UNIQUE, version)`, `order_items`, tracking ke liye `order_status_history(order_id, from, to, ts)` (A18 ka follow-up).
8. *DB mein optimistic locking?* `UPDATE orders SET status=?, version=version+1 WHERE id=? AND status=? AND version=?`. Zero rows matlab conflict; dobara padho.
9. *Paas ke agents jaldi kaise dhundhein?* Geohash ya quadtree buckets, ya Redis GEO. Strategy sirf aas-paas ki cells ke candidates query kare.
10. *Notifications?* Ek `OrderEventListener` notification service (Q1) ko publish kare. Decoupled hai, to slow SMS state changes ko block nahi karta. Production mein listeners async karo.
11. *Cart vs order?* Cart mutable hai aur per user (single restaurant enforce). Checkout par price snapshots ke saath immutable `Order` ban jaata hai.
12. *State machine test kaise?* Table-driven test jo har (from, to) pair cover kare: allowed vs rejected.

**12. Trade-offs:**
- Enum mein transition table: compact aur testable. Har status ki State class: zyaada files, par tab behtar jab har state ka alag behaviour ho (timeouts, refunds).
- Synchronous listener calls simple hain par latency jod dete hain. Production mein async karo.

**13. MTS vs SMTS:**
- **MTS:** entity list aur `status` setter.
- **SMTS:**
  - enforced state machine;
  - CAS-safe assignment;
  - idempotent payment;
  - explicit async boundaries;
  - optimistic locking ke saath schema;
  - reassignment aur timing trade-offs ke answers, jo A04 mein actual discussion points the.

---

### Q7. Movie / Seat Booking (expiry wala seat hold)

**Evidence:**
- A25 (Sep 2024, SMTS: concurrency handling, schema, indices, sharding)
- A24 (Sep 2024, SMTS bike rental: search implement karna)
- C: MTS par BookMyShow ×3 (latest Oct 2026, seat locking, failed payments, expired holds ke saath), meeting scheduler ×2, IRCTC, office-seat booking
- B3 (inventory reserve/confirm/release)

**Reserve-then-confirm** pattern Salesforce ke saare levels mila kar sabse common concept hai.

**1. Problem statement**
> Cinema chain ke liye ticket booking design karo. Users show aur seats choose karte hain. System seats ko 5 minute hold karta hai jab tak user pay kare, phir booking confirm karta hai. Time par payment complete na ho to seats wapas available ho jaati hain. Kai users same seats ek saath book karne ki koshish kar sakte hain.

**2. Functional requirements:** har show ka seat map; N seats atomically hold; payment ke saath confirm; hold cancel; holds ki expiry; seat category ke hisaab se pricing.

**3. Non-functional requirements:** **double booking nahi**; all-or-nothing holds; user gayab ho jaaye tab bhi holds expire hon; alag shows mein contention nahi; testable time.

**4. Clarifying questions:** hold duration; ek booking mein max seats; kya user do shows mein ek saath seats hold kar sakta hai; pricing (category, dynamic); payment flow (redirect? async callback?); booking ke baad cancellation/refund; akeli bachi seats rokni hain; waitlist chahiye.

**5. Core entities:**
- `Seat`, `Hold`, `Booking` (records)
- `SeatStatus` (enum)
- `ShowInventory`: per-show lock + status + seat→hold map
- `BookingService`: hold / confirm / cancel / seatMap
- `PaymentProcessor` (interface)
- `Clock`

**6. SOLID:**
- **S:** inventory state vs orchestration.
- **D:** clock aur payment injected.
- **O:** har category ki pricing strategy add ho sakti hai.

**7. Patterns:**
- **Two-phase reservation** (hold + confirm).
- **Lazy expiry**, sweeper thread ki jagah.
- **Strategy:** pricing.
- **Observer:** seat-map live updates.

**8. Class diagram**
```mermaid
classDiagram
    class BookingService {
      +addShow(showId, seats)
      +holdSeats(showId, userId, seatIds) Hold
      +confirm(holdId) Booking
      +cancelHold(holdId)
      +seatMap(showId) Map
    }
    class ShowInventory {
      showId
      ReentrantLock lock
      Map seats
      Map status
      Map holdIdBySeat
    }
    class Hold {
      id
      showId
      userId
      seatIds
      expiresAt
      amountCents
    }
    class Booking {
      id
      showId
      userId
      seatIds
      amountCents
      paymentRef
    }
    class PaymentProcessor {
      <<interface>>
      +pay(holdId, amount) String
    }
    BookingService --> "many" ShowInventory
    BookingService --> "many" Hold
    BookingService --> "many" Booking
    BookingService --> PaymentProcessor
    BookingService --> Clock
```

**9. Java implementation**

*Interview cut:* per-show lock aur lazy expiry ke saath `holdSeats` aur `confirm`.

```java
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.locks.ReentrantLock;

enum SeatCategory { REGULAR, PREMIUM }
enum SeatStatus { AVAILABLE, HELD, BOOKED }

record Seat(String id, SeatCategory category, long priceCents) {}
record Hold(String id, String showId, String userId, List<String> seatIds, Instant expiresAt, long amountCents) {}
record Booking(String id, String showId, String userId, List<String> seatIds, long amountCents, String paymentRef) {}

class SeatUnavailableException extends RuntimeException {
    private static final long serialVersionUID = 1L;
    SeatUnavailableException(String msg) { super(msg); }
}

/**
 * All seat state for one show behind one lock. Holding several seats must be all-or-nothing,
 * and shows are independent, so a per-show lock gives correctness with no cross-show contention.
 */
final class ShowInventory {
    final String showId;
    final ReentrantLock lock = new ReentrantLock();
    final Map<String, Seat> seats;
    final Map<String, SeatStatus> status = new HashMap<>();
    final Map<String, String> holdIdBySeat = new HashMap<>();

    ShowInventory(String showId, Collection<Seat> seats) {
        this.showId = showId;
        Map<String, Seat> m = new LinkedHashMap<>();
        seats.forEach(s -> { m.put(s.id(), s); status.put(s.id(), SeatStatus.AVAILABLE); });
        this.seats = Collections.unmodifiableMap(m);
    }
}

interface PaymentProcessor { String pay(String holdId, long amountCents); }

final class BookingService {
    private final Map<String, ShowInventory> shows = new ConcurrentHashMap<>();
    private final Map<String, Hold> holds = new ConcurrentHashMap<>();
    private final Map<String, Booking> bookings = new ConcurrentHashMap<>();
    private final Duration holdTtl;
    private final Clock clock;
    private final PaymentProcessor payments;
    private final AtomicLong seq = new AtomicLong();

    BookingService(Duration holdTtl, Clock clock, PaymentProcessor payments) {
        this.holdTtl = holdTtl; this.clock = clock; this.payments = payments;
    }

    void addShow(String showId, Collection<Seat> seats) { shows.put(showId, new ShowInventory(showId, seats)); }

    /** Step 1: temporarily lock the seats while the user pays. All requested seats or none. */
    Hold holdSeats(String showId, String userId, List<String> seatIds) {
        if (seatIds.isEmpty() || new HashSet<>(seatIds).size() != seatIds.size()) throw new IllegalArgumentException("Bad seat list");
        ShowInventory inv = show(showId);
        inv.lock.lock();
        try {
            expireStaleHolds(inv, seatIds);
            for (String seatId : seatIds) {
                SeatStatus s = inv.status.get(seatId);
                if (s == null) throw new IllegalArgumentException("No seat " + seatId);
                if (s != SeatStatus.AVAILABLE) throw new SeatUnavailableException(seatId + " is " + s);
            }
            long amount = seatIds.stream().mapToLong(id -> inv.seats.get(id).priceCents()).sum();
            Hold hold = new Hold("H" + seq.incrementAndGet(), showId, userId, List.copyOf(seatIds),
                    clock.instant().plus(holdTtl), amount);
            for (String seatId : seatIds) { inv.status.put(seatId, SeatStatus.HELD); inv.holdIdBySeat.put(seatId, hold.id()); }
            holds.put(hold.id(), hold);
            return hold;
        } finally { inv.lock.unlock(); }
    }

    /** Step 2: pay and convert the hold into a booking, unless it already expired. */
    Booking confirm(String holdId) {
        Hold hold = Optional.ofNullable(holds.get(holdId)).orElseThrow(() -> new IllegalArgumentException("Unknown hold " + holdId));
        ShowInventory inv = show(hold.showId());
        inv.lock.lock();
        try {
            if (!ownsAllSeats(inv, hold) || clock.instant().isAfter(hold.expiresAt())) {
                releaseIfOwned(inv, hold);
                throw new SeatUnavailableException("Hold " + holdId + " expired");
            }
            // Paying inside the lock keeps the sketch simple; in production pay outside it (see trade-offs).
            String paymentRef = payments.pay(holdId, hold.amountCents());
            hold.seatIds().forEach(id -> { inv.status.put(id, SeatStatus.BOOKED); inv.holdIdBySeat.remove(id); });
            holds.remove(holdId);
            Booking booking = new Booking("B" + seq.incrementAndGet(), hold.showId(), hold.userId(), hold.seatIds(), hold.amountCents(), paymentRef);
            bookings.put(booking.id(), booking);
            return booking;
        } finally { inv.lock.unlock(); }
    }

    void cancelHold(String holdId) {
        Hold hold = holds.remove(holdId);
        if (hold == null) return;
        ShowInventory inv = show(hold.showId());
        inv.lock.lock();
        try { releaseIfOwned(inv, hold); } finally { inv.lock.unlock(); }
    }

    Map<String, SeatStatus> seatMap(String showId) {
        ShowInventory inv = show(showId);
        inv.lock.lock();
        try { expireStaleHolds(inv, inv.seats.keySet()); return Map.copyOf(inv.status); } finally { inv.lock.unlock(); }
    }

    // Lazy expiry under the show lock: no background sweeper needed for correctness.
    private void expireStaleHolds(ShowInventory inv, Collection<String> seatIds) {
        Instant now = clock.instant();
        for (String seatId : seatIds) {
            String holdId = inv.holdIdBySeat.get(seatId);
            if (holdId == null) continue;
            Hold h = holds.get(holdId);
            if (h == null || now.isAfter(h.expiresAt())) {
                if (h != null) { holds.remove(holdId); releaseIfOwned(inv, h); }
                else { inv.holdIdBySeat.remove(seatId); inv.status.put(seatId, SeatStatus.AVAILABLE); }
            }
        }
    }

    private boolean ownsAllSeats(ShowInventory inv, Hold h) {
        return h.seatIds().stream().allMatch(id -> h.id().equals(inv.holdIdBySeat.get(id)));
    }

    private void releaseIfOwned(ShowInventory inv, Hold h) {
        for (String id : h.seatIds()) {
            if (h.id().equals(inv.holdIdBySeat.get(id))) { inv.holdIdBySeat.remove(id); inv.status.put(id, SeatStatus.AVAILABLE); }
        }
    }

    private ShowInventory show(String showId) {
        return Optional.ofNullable(shows.get(showId)).orElseThrow(() -> new NoSuchElementException("Show " + showId));
    }
}

public class MovieBookingDemo {
    public static void main(String[] args) throws Exception {
        TestClock clock = new TestClock(Instant.parse("2026-11-18T18:00:00Z"));
        BookingService svc = new BookingService(Duration.ofMinutes(5), clock, (holdId, amt) -> "PAY-" + holdId);
        List<Seat> seats = new ArrayList<>();
        for (int i = 1; i <= 10; i++) seats.add(new Seat("A" + i, i > 8 ? SeatCategory.PREMIUM : SeatCategory.REGULAR, i > 8 ? 50000 : 25000));
        svc.addShow("S1", seats);

        // 50 users race for the same two seats: exactly one should win.
        ExecutorService users = Executors.newFixedThreadPool(16);
        List<Future<Hold>> attempts = new ArrayList<>();
        for (int u = 0; u < 50; u++) {
            String user = "u" + u;
            attempts.add(users.submit(() -> svc.holdSeats("S1", user, List.of("A4", "A5"))));
        }
        int wins = 0; Hold winner = null;
        for (Future<Hold> f : attempts) {
            try { winner = f.get(); wins++; } catch (ExecutionException ignored) { }
        }
        users.shutdown();
        System.out.println("holds granted for A4+A5: " + wins);

        Hold slowPayer = svc.holdSeats("S1", "slow", List.of("A9"));
        clock.advance(Duration.ofMinutes(6));
        try { svc.confirm(slowPayer.id()); } catch (SeatUnavailableException e) { System.out.println(e.getMessage()); }
        System.out.println("A9 after expiry: " + svc.seatMap("S1").get("A9"));

        Hold fresh = svc.holdSeats("S1", winner.userId(), List.of("A6"));
        System.out.println(svc.confirm(fresh.id()));
    }
}

final class TestClock extends Clock {
    private volatile Instant now;
    TestClock(Instant now) { this.now = now; }
    void advance(Duration d) { now = now.plus(d); }
    @Override public ZoneId getZone() { return ZoneOffset.UTC; }
    @Override public Clock withZone(ZoneId zone) { return this; }
    @Override public Instant instant() { return now; }
}
```

Run mein 50 threads A4+A5 seats ke liye race karte hain: exactly **1** hold milta hai. Expired hold confirm par reject hota hai aur seat AVAILABLE ho jaati hai.

**10. Concurrency aur edge cases**
- **All-or-nothing:** maangi gayi har seat ka validation aur mutation ek per-show lock ke andar hota hai, to partial holds nahi hote.
- **Lock granularity:** per-show lock ka matlab alag shows ki seats kabhi contend nahi karti. Alternative hai per-seat locks, deadlock se bachne ke liye **sorted seat order** mein lena. Ye finer-grained hai par complex, aur kam hi chahiye kyunki ek show mein 500 se kam seats hoti hain.
- **Expiry race:** `confirm` lock ke andar ownership *aur* expiry dobara check karta hai. Ek millisecond pehle expire hua aur kisi aur ne dobara hold kiya, to cleanly fail hota hai.
- **Lock ke andar payment** (sirf sketch ke liye): production mein payment lock ke *bahar* karo. Finalise karne ke liye dobara lock lo, aur agar hold beech mein expire ho gaya to refund. Ya payment shuru hote hi hold extend karo.
- Request mein **duplicate seat IDs** reject hote hain.

**11. Follow-ups aur answers**
1. *Do app servers?* In-memory lock kaam nahi karega. DB use karo: `UPDATE show_seat SET status='HELD', hold_id=?, expires_at=? WHERE show_id=? AND seat_id IN (...) AND (status='AVAILABLE' OR expires_at<now())` aur transaction ke andar check karo ki affected rows N ke barabar hain. Ya har seat par Redis `SET seat:{show}:{seat} hold NX PX 300000`, rollback ke saath.
2. *Optimistic vs pessimistic locking?* Contention kam ho (typical shows) to optimistic (version column). Hot shows jaise blockbuster opening ke liye pessimistic (`SELECT … FOR UPDATE`) ya queue.
3. *Bina sweeper ke holds expire?* Access par lazy check (yahan implemented), plus accurate seat-map counts ke liye optional periodic sweeper.
4. *1M users wala hot show?* Admission control: virtual waiting room/queue, rate limiting, aur ek partition (Q2) se per show serialise karna.
5. *Payment ho gaya par confirm fail (crash)?* Idempotency key ke saath payment-callback-driven confirm; reconciliation job orphaned payments refund kare.
6. *Akeli khaali seat chhodna rokna hai?* `holdSeats` mein validation rule (Strategy/Specification).
7. *Schema aur indices (A25)?* `show_seat(show_id, seat_id, status, hold_id, expires_at, version)` PK(show_id, seat_id); `booking(id, user_id, show_id, …)` jismein `user_id` par index. `show_id` se shard karo taaki ek show ki saari seats atomic updates ke liye saath rahein.
8. *Meeting-room variant?* Same pattern: resource room hai aur slot time interval hai. Conflict check interval overlap ban jaata hai; har room ka `TreeMap<start, booking>` aur `floorEntry`/`ceilingEntry` check.
9. *Bike rental `searchBikes(filters, location)` (A24)?* Composable Specifications ke roop mein filters (`TypeFilter`, `PriceFilter`, `AvailabilityFilter`), location ke paas spatial index se mile candidates par apply. Yahi OCP answer hai.
10. *Inventory reserve/confirm/release (B3)?* Same two-phase model, seat IDs ki jagah quantities. `reserve` available ghatata hai aur expiry ke saath hold record karta hai; `release` wapas karta hai; `confirm` hold delete karta hai.
11. *Testing?* Racing threads (demo jaisa); expiry test ke liye fixed clock; property: booked + held + available = total.

**12. Trade-offs:**
- Per-show coarse lock simple aur sahi hai. Per-seat locks zyaada parallelism dete hain par deadlock ka risk hai.
- Lazy expiry mein background thread nahi, par seat map access hone tak approximate rehta hai (`seatMap()` pehle expire karke ise fix karta hai).

**13. MTS vs SMTS:**
- **MTS:** `synchronized bookSeat(seat)`; hold phase nahi; payment ignore.
- **SMTS:**
  - two-phase hold/confirm;
  - all-or-nothing atomicity;
  - expiry race handle;
  - compensation ke saath payment lock ke bahar;
  - DB-level aur Redis alternatives;
  - meeting rooms aur inventory tak generalise karta hai.

---

### Q8. Stock Trading App (order book)

**Evidence:** A05 (Feb 2026, SMTS; interviewer ne feature list di thi), B4 (Nov 2025, USA SMTS offer: stock-broker app par design talk, historical prices, ticker changes, pub/sub vs polling).

*Note:* A05 ne feature list nahi batayi. Trading-app LLD aam taur par ya to **order placement + matching (order book)** par hota hai, ya **brokerage app** (portfolio, watchlist, price alerts) par. Pehle clarify karo kaunsa. Code matching core cover karta hai; follow-ups brokerage side cover karte hain.

**1. Problem statement**
> Stock trading platform ka core design karo. Users kisi symbol ke liye BUY/SELL orders (limit ya market) place karte hain. Orders price-time priority se match hote hain. Partially filled limit orders book par rehte hain; unfilled market orders cancel hote hain. Users open orders cancel kar sakte hain. Trades interested services (portfolio, notifications) ko publish hote hain.

**2. Functional requirements:** limit/market orders place; price-time priority se match; partial fills; cancel; trade events; best bid/ask.

**3. Non-functional requirements:** deterministic matching; concurrent order entry mein correctness; symbols independent aur parallel; extensible order types.

**4. Clarifying questions:**
- Exchange (matching) ya broker (exchange par route karna)?
- Kaunse order types: limit, market, stop, IOC/FOK?
- Pre-trade risk checks (funds, holdings)?
- Price units aur tick size?
- Portfolio/P&L, watchlists, price alerts, historical charts chahiye?
- Market hours?

**5. Core entities:**
- `Order`: status, remaining, sequence
- `Side`, `OrderType`, `OrderStatus` (enums)
- `Trade` (record)
- `OrderBook`: har symbol ka, do priority queues ke saath
- `Exchange`: facade, symbol→book
- `TradeListener` (Observer)

**6. SOLID:**
- **S:** book match karta hai; exchange route aur notify karta hai.
- **O:** naya order type (stop) ek pre-processor hai jo trigger hone par market/limit ban jaata hai.
- **D:** listeners injected.

**7. Patterns:**
- **Observer:** trades aur price ticks.
- **Strategy:** matching policy (price-time vs pro-rata), agar poocha jaaye.
- **Command:** order ek request; har symbol ki queue.
- **Single-writer principle** (per-symbol serialisation).

**8. Class diagram**
```mermaid
classDiagram
    class Exchange {
      +listSymbol(symbol)
      +place(userId, symbol, side, type, limit, qty) Order
      +cancel(orderId) boolean
      +addListener(TradeListener)
    }
    class OrderBook {
      -PriorityQueue~Order~ bids
      -PriorityQueue~Order~ asks
      +submit(Order) List~Trade~
      +cancel(Order) boolean
      +bestBid() Optional~Long~
      +bestAsk() Optional~Long~
    }
    class Order {
      id
      side
      type
      limitPriceCents
      quantity
      filled
      status
      sequence
    }
    class Trade {
      id
      symbol
      buyOrderId
      sellOrderId
      priceCents
      quantity
    }
    class TradeListener {
      <<interface>>
      +onTrade(Trade)
    }
    Exchange --> "many" OrderBook
    Exchange --> "many" TradeListener
    OrderBook --> "many" Order
    OrderBook ..> Trade
```

**9. Java implementation**

*Interview cut:* `OrderBook.submit` (matching loop) aur `Exchange.place`. Time ho to market-order aur cancel handling.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;

enum Side { BUY, SELL }
enum OrderType { LIMIT, MARKET }
enum OrderStatus { OPEN, PARTIALLY_FILLED, FILLED, CANCELLED, REJECTED }

record Trade(String id, String symbol, String buyOrderId, String sellOrderId, long priceCents, long quantity) {}

final class Order {
    private static final AtomicLong SEQ = new AtomicLong();
    final String id;
    final String userId, symbol;
    final Side side;
    final OrderType type;
    final long limitPriceCents; // ignored for MARKET
    final long quantity;
    final long sequence = SEQ.incrementAndGet(); // time priority
    private long filled;
    private OrderStatus status = OrderStatus.OPEN;

    Order(String id, String userId, String symbol, Side side, OrderType type, long limitPriceCents, long quantity) {
        if (quantity <= 0) throw new IllegalArgumentException("quantity must be positive");
        if (type == OrderType.LIMIT && limitPriceCents <= 0) throw new IllegalArgumentException("limit price must be positive");
        this.id = id; this.userId = userId; this.symbol = symbol; this.side = side; this.type = type;
        this.limitPriceCents = limitPriceCents; this.quantity = quantity;
    }
    long remaining() { return quantity - filled; }
    OrderStatus status() { return status; }
    boolean isActive() { return status == OrderStatus.OPEN || status == OrderStatus.PARTIALLY_FILLED; }

    // Mutated only by the owning OrderBook while it holds its lock.
    void fill(long qty) {
        filled += qty;
        status = remaining() == 0 ? OrderStatus.FILLED : OrderStatus.PARTIALLY_FILLED;
    }
    void cancel() { if (isActive()) status = OrderStatus.CANCELLED; }
    void reject() { status = OrderStatus.REJECTED; }
    boolean crosses(Order resting) {
        if (type == OrderType.MARKET) return true;
        return side == Side.BUY ? limitPriceCents >= resting.limitPriceCents : limitPriceCents <= resting.limitPriceCents;
    }
}

/** Observer: portfolio service, notifications, market-data feed. */
interface TradeListener { void onTrade(Trade trade); }

/**
 * Price-time priority matching for ONE symbol. Single-writer per symbol (one lock) keeps matching
 * deterministic; different symbols match in parallel.
 */
final class OrderBook {
    private final String symbol;
    private final PriorityQueue<Order> bids = new PriorityQueue<>( // highest price first, then earliest
            Comparator.comparingLong((Order o) -> -o.limitPriceCents).thenComparingLong(o -> o.sequence));
    private final PriorityQueue<Order> asks = new PriorityQueue<>( // lowest price first, then earliest
            Comparator.comparingLong((Order o) -> o.limitPriceCents).thenComparingLong(o -> o.sequence));
    private final AtomicLong tradeSeq = new AtomicLong();

    OrderBook(String symbol) { this.symbol = symbol; }

    synchronized List<Trade> submit(Order incoming) {
        PriorityQueue<Order> opposite = incoming.side == Side.BUY ? asks : bids;
        List<Trade> trades = new ArrayList<>();
        while (incoming.remaining() > 0) {
            Order best = opposite.peek();
            if (best == null) break;
            if (!best.isActive()) { opposite.poll(); continue; } // lazily drop cancelled orders
            if (!incoming.crosses(best)) break;
            long qty = Math.min(incoming.remaining(), best.remaining());
            long price = best.limitPriceCents; // trade at the resting order's price
            incoming.fill(qty);
            best.fill(qty);
            trades.add(new Trade(symbol + "-T" + tradeSeq.incrementAndGet(), symbol,
                    incoming.side == Side.BUY ? incoming.id : best.id,
                    incoming.side == Side.SELL ? incoming.id : best.id, price, qty));
            if (best.remaining() == 0) opposite.poll();
        }
        if (incoming.remaining() > 0) {
            if (incoming.type == OrderType.MARKET) {
                if (incoming.status() == OrderStatus.OPEN) incoming.reject(); else incoming.cancel(); // IOC semantics
            } else {
                (incoming.side == Side.BUY ? bids : asks).add(incoming); // rest on the book
            }
        }
        return trades;
    }

    synchronized boolean cancel(Order order) {
        if (!order.isActive()) return false;
        order.cancel(); // removed lazily during matching: O(1) cancel instead of O(n) heap removal
        return true;
    }

    synchronized Optional<Long> bestBid() { return activeTop(bids); }
    synchronized Optional<Long> bestAsk() { return activeTop(asks); }
    private Optional<Long> activeTop(PriorityQueue<Order> q) {
        while (!q.isEmpty() && !q.peek().isActive()) q.poll();
        return Optional.ofNullable(q.peek()).map(o -> o.limitPriceCents);
    }
}

final class Exchange {
    private final Map<String, OrderBook> books = new ConcurrentHashMap<>();
    private final Map<String, Order> orders = new ConcurrentHashMap<>();
    private final List<TradeListener> listeners = new CopyOnWriteArrayList<>();
    private final AtomicLong orderSeq = new AtomicLong();

    void listSymbol(String symbol) { books.putIfAbsent(symbol, new OrderBook(symbol)); }
    void addListener(TradeListener l) { listeners.add(l); }

    Order place(String userId, String symbol, Side side, OrderType type, long limitPriceCents, long qty) {
        OrderBook book = Optional.ofNullable(books.get(symbol)).orElseThrow(() -> new NoSuchElementException("Unknown symbol " + symbol));
        // Pre-trade risk checks (buying power, position limits) would go here, before matching.
        Order order = new Order("O" + orderSeq.incrementAndGet(), userId, symbol, side, type, limitPriceCents, qty);
        orders.put(order.id, order);
        List<Trade> trades = book.submit(order);
        trades.forEach(t -> listeners.forEach(l -> l.onTrade(t))); // notify outside the book lock
        return order;
    }

    boolean cancel(String orderId) {
        Order o = orders.get(orderId);
        return o != null && books.get(o.symbol).cancel(o);
    }

    OrderBook book(String symbol) { return books.get(symbol); }
}

public class StockTradingDemo {
    public static void main(String[] args) throws Exception {
        Exchange ex = new Exchange();
        ex.listSymbol("CRM");
        List<Trade> tape = new CopyOnWriteArrayList<>();
        ex.addListener(tape::add);

        ex.place("s1", "CRM", Side.SELL, OrderType.LIMIT, 30_000, 100);
        ex.place("s2", "CRM", Side.SELL, OrderType.LIMIT, 30_100, 50);
        Order cancelled = ex.place("s3", "CRM", Side.SELL, OrderType.LIMIT, 29_900, 10);
        ex.cancel(cancelled.id);
        Order buy = ex.place("b1", "CRM", Side.BUY, OrderType.LIMIT, 30_050, 120);
        System.out.println("buy status=" + buy.status() + " remaining=" + buy.remaining());
        Order mkt = ex.place("b2", "CRM", Side.BUY, OrderType.MARKET, 0, 80);
        System.out.println("market status=" + mkt.status() + " remaining=" + mkt.remaining());
        tape.forEach(System.out::println);
        System.out.println("best bid=" + ex.book("CRM").bestBid().orElse(null) + " best ask=" + ex.book("CRM").bestAsk().orElse(null));

        // Concurrency check: many threads trading the same symbol; total bought must equal total sold.
        ex.listSymbol("ABC");
        ExecutorService pool = Executors.newFixedThreadPool(8);
        for (int i = 0; i < 2_000; i++) {
            int n = i;
            pool.submit(() -> ex.place("u" + n, "ABC", n % 2 == 0 ? Side.BUY : Side.SELL, OrderType.LIMIT, 100 + (n % 5), 1 + n % 3));
        }
        pool.shutdown();
        pool.awaitTermination(10, TimeUnit.SECONDS);
        long abcVolume = tape.stream().filter(t -> t.symbol().equals("ABC")).mapToLong(Trade::quantity).sum();
        System.out.println("ABC trades volume=" + abcVolume);
    }
}
```

**10. Concurrency aur edge cases**
- **Har symbol ka single writer:** `OrderBook` methods synchronized hain; alag symbols parallel chalte hain.
- **Listeners book lock ke bahar fire hote hain**, taaki slow listener matching ko na roke.
- **Lazy cancel:** O(1) cancel; cancelled orders top par aane par hata diye jaate hain. Trade-off memory hai, to periodic compaction mention karo.
- **Trade price** = resting order ka price (standard).
- **Liquidity ke bina market order → REJECTED**; partially filled → baaki CANCELLED (IOC semantics). Ye assumption bolo.
- Dusre threads se `Order.status()` padhna stale ho sakta hai. Public API ke liye book lock ke andar liya gaya immutable snapshot DTO return karo.

**11. Follow-ups aur answers**
1. *`TreeMap<price, Deque<Order>>` ki jagah heap kyun?* Price levels ka TreeMap hi real books use karte hain: har level O(log P), level ke andar O(1) FIFO, depth queries aasaan, aur order→node index se O(1) cancel. Heap 45 minute mein likhna jaldi hai. Dono batao.
2. *Stop-loss orders?* Stop price se keyed ek alag trigger book. Har trade par triggers check karke unhe market/limit ke roop mein submit karo.
3. *Pre-trade risk (cash kaafi hai?)?* Submit se pehle funds/holdings atomically reserve karo (`AccountService.reserve`), cancel ya fill par baaki release karo.
4. *Portfolio updates?* Ek `TradeListener` positions aur average cost update kare. Per-user locks ya event-sourced ledger.
5. *1M app users ko live price (B4)?* Pub/sub fan-out: matching engine ticks ek topic par publish kare, edge servers WebSocket par push karein. Har tick ki jagah conflate karo (har 100 ms latest bhejo).
6. *Historical charts (B4)?* Ticks time-series DB mein; OHLC candles (1m/5m/1d) pre-aggregate; cache se serve.
7. *Price alerts ("CRM < 250 ho to batao")?* Har symbol ke alerts do sorted structures mein (above/below thresholds). Har tick par triggered wale pop karo, O(k log n). Phir notification service (Q1).
8. *Ek lock se zyaada throughput?* Har symbol shard ka ek thread, lock-free inbound queue ke saath (LMAX-style). Design se hi har book ka matching single-threaded hai.
9. *Persistence aur recovery?* Har accepted order aur trade event-source karo (append-only log). Replay se book dobara banao.
10. *Threads ke across fairness / time priority?* Sequence lock se pehle construction par assign hota hai. Strict fairness ke liye sequence book lock ke andar assign karo.
11. *Testing?* Deterministic scenarios (crossing, partial fill, cancel); invariant: Σ buy fills = Σ sell fills; demo jaisa concurrency smoke test.

**12. Trade-offs:** heap (simple) vs price-level TreeMap (production jaisa); lazy vs eager cancel; har book synchronized vs har symbol ka actor/queue.

**13. MTS vs SMTS:**
- **MTS:** entities (User, Stock, Order, Portfolio), CRUD jaisa.
- **SMTS:**
  - exchange vs broker clarify karta hai;
  - partial fills ke saath price-time matching implement karta hai;
  - single-writer concurrency;
  - downstream services ke liye Observer;
  - price-level structures, event sourcing aur price updates ka fan-out discuss kar sakta hai.

---

### Q9. Splitwise

**Evidence:** B1 (Mar 2026; SMTS-titled, MTS-3 offer: equal aur percentage splits), C-8461169 (MTS, Aug 2026: production-level code, input/output diya gaya), C-6883899 (MTS, Jun 2025: entities, schema, classes).

**1. Problem statement**
> Expense-sharing service banao. Users expenses add karte hain jo ek insaan ne pay kiye aur participants mein baante gaye: barabar, exact amounts se, ya percentages se. Dikhao kaun kisko kitna owe karta hai, aur settle karne ke liye transfers ka minimal set suggest karo.

**2. Functional requirements:** users add; split type ke saath expense add; splits validate; har user ke balances; settle up; simplified settlement.

**3. Non-functional requirements:** exact money arithmetic (floating point nahi); shares ka total exactly amount ke barabar; concurrent expense additions mein ledger consistent; naye split types add karna aasaan.

**4. Clarifying questions:** currency (ek)? Groups? Payer ko split se bahar rakh sakte hain? Na batne wale amounts ka rounding rule? Expenses edit/delete (reversal chahiye)? Ek expense ke multiple payers? Debt simplification chahiye, group ke andar ya globally?

**5. Core entities:**
- `SplitType` (enum)
- `SplitStrategy` (interface), `EqualSplit` / `ExactSplit` / `PercentSplit` ke saath
- `Expense`, `Transfer` (records)
- `ExpenseService`: ledger, pairwise net map, simplification

**6. SOLID:**
- **S:** har strategy apna split khud validate aur compute karti hai.
- **O:** service chhoye bina `ShareSplit` (ratio se) add karo.
- **L:** har strategy guarantee karti hai `Σ shares == amount`.
- **D:** strategies injected.

**7. Patterns:**
- **Strategy:** split types.
- **Factory/Registry:** `EnumMap<SplitType, SplitStrategy>`.
- *Zaroorat nahi:* Observer (jab tak notifications scope mein na hon), Singleton.

**8. Class diagram**
```mermaid
classDiagram
    class ExpenseService {
      +addUser(id)
      +addExpense(group, paidBy, amount, type, participants, values, note) Expense
      +settle(from, to, amount)
      +balancesOf(user) List~Transfer~
      +simplifiedSettlements() List~Transfer~
    }
    class SplitStrategy {
      <<interface>>
      +type() SplitType
      +split(amount, participants, values) Map
    }
    class Expense {
      id
      paidBy
      amountMinor
      type
      shares
    }
    ExpenseService --> "many" SplitStrategy
    ExpenseService --> "many" Expense
    SplitStrategy <|.. EqualSplit
    SplitStrategy <|.. ExactSplit
    SplitStrategy <|.. PercentSplit
```

**9. Java implementation**

*Interview cut:* strategies, `addExpense` aur `balancesOf`. Poocha jaaye to simplification.

```java
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

enum SplitType { EQUAL, EXACT, PERCENT }

/** Money is always long minor units (paise/cents). Never double. */
record Expense(String id, String groupId, String paidBy, long amountMinor, SplitType type, Map<String, Long> shares, String note) {}
record Transfer(String from, String to, long amountMinor) {
    @Override public String toString() { return String.format("%s pays %s %.2f", from, to, amountMinor / 100.0); }
}

/** Strategy per split type. Each validates its own input and must return shares that sum exactly to the amount. */
interface SplitStrategy {
    SplitType type();
    /** values: ignored for EQUAL, exact minor amounts for EXACT, basis points (1% = 100) for PERCENT. */
    Map<String, Long> split(long amountMinor, List<String> participants, List<Long> values);
}

final class EqualSplit implements SplitStrategy {
    public SplitType type() { return SplitType.EQUAL; }
    public Map<String, Long> split(long amount, List<String> participants, List<Long> ignored) {
        long base = amount / participants.size();
        long remainder = amount % participants.size(); // first `remainder` people pay one extra paisa
        Map<String, Long> shares = new LinkedHashMap<>();
        for (int i = 0; i < participants.size(); i++) shares.put(participants.get(i), base + (i < remainder ? 1 : 0));
        return shares;
    }
}

final class ExactSplit implements SplitStrategy {
    public SplitType type() { return SplitType.EXACT; }
    public Map<String, Long> split(long amount, List<String> participants, List<Long> values) {
        requireSameSize(participants, values);
        if (values.stream().mapToLong(Long::longValue).sum() != amount) throw new IllegalArgumentException("Exact shares must sum to total");
        if (values.stream().anyMatch(v -> v < 0)) throw new IllegalArgumentException("Negative share");
        Map<String, Long> shares = new LinkedHashMap<>();
        for (int i = 0; i < participants.size(); i++) shares.put(participants.get(i), values.get(i));
        return shares;
    }
    static void requireSameSize(List<String> p, List<Long> v) {
        if (v == null || p.size() != v.size()) throw new IllegalArgumentException("One value per participant required");
    }
}

final class PercentSplit implements SplitStrategy {
    public SplitType type() { return SplitType.PERCENT; }
    public Map<String, Long> split(long amount, List<String> participants, List<Long> basisPoints) {
        ExactSplit.requireSameSize(participants, basisPoints);
        if (basisPoints.stream().mapToLong(Long::longValue).sum() != 10_000) throw new IllegalArgumentException("Percentages must sum to 100");
        Map<String, Long> shares = new LinkedHashMap<>();
        long allocated = 0;
        for (int i = 0; i < participants.size(); i++) {
            long s = amount * basisPoints.get(i) / 10_000;
            shares.put(participants.get(i), s);
            allocated += s;
        }
        shares.merge(participants.get(0), amount - allocated, Long::sum); // rounding residue goes to one person
        return shares;
    }
}

/**
 * Ledger of pairwise debts. balances.get(a).get(b) > 0 means a owes b.
 * One lock for the ledger: an expense touches many pairs and must be applied atomically.
 */
final class ExpenseService {
    private final Map<SplitType, SplitStrategy> strategies = new EnumMap<>(SplitType.class);
    private final Map<String, Map<String, Long>> balances = new HashMap<>();
    private final List<Expense> expenses = new ArrayList<>();
    private final Set<String> users = ConcurrentHashMap.newKeySet();
    private final AtomicLong seq = new AtomicLong();

    ExpenseService(Collection<SplitStrategy> splitStrategies) { splitStrategies.forEach(s -> strategies.put(s.type(), s)); }

    void addUser(String userId) { users.add(userId); }

    synchronized Expense addExpense(String groupId, String paidBy, long amountMinor, SplitType type,
                                    List<String> participants, List<Long> values, String note) {
        if (amountMinor <= 0) throw new IllegalArgumentException("Amount must be positive");
        if (participants.isEmpty() || new HashSet<>(participants).size() != participants.size()) throw new IllegalArgumentException("Bad participants");
        if (!users.contains(paidBy) || !users.containsAll(participants)) throw new IllegalArgumentException("Unknown user");
        Map<String, Long> shares = Optional.ofNullable(strategies.get(type))
                .orElseThrow(() -> new UnsupportedOperationException("No strategy for " + type))
                .split(amountMinor, participants, values);
        shares.forEach((user, share) -> { if (!user.equals(paidBy)) addDebt(user, paidBy, share); });
        Expense e = new Expense("E" + seq.incrementAndGet(), groupId, paidBy, amountMinor, type, Map.copyOf(shares), note);
        expenses.add(e);
        return e;
    }

    synchronized void settle(String from, String to, long amountMinor) { addDebt(to, from, amountMinor); } // reverse direction

    private void addDebt(String debtor, String creditor, long amount) {
        // keep a single net number per pair: a owes b X  <=>  b owes a -X
        long current = balances.getOrDefault(debtor, Map.of()).getOrDefault(creditor, 0L);
        long net = current + amount;
        put(debtor, creditor, net);
        put(creditor, debtor, -net);
    }

    private void put(String a, String b, long v) {
        Map<String, Long> row = balances.computeIfAbsent(a, k -> new HashMap<>());
        if (v == 0) row.remove(b); else row.put(b, v);
    }

    /** Positive entries only: who owes whom. */
    synchronized List<Transfer> balancesOf(String userId) {
        List<Transfer> out = new ArrayList<>();
        balances.getOrDefault(userId, Map.of()).forEach((other, v) -> {
            if (v > 0) out.add(new Transfer(userId, other, v));
            else out.add(new Transfer(other, userId, -v));
        });
        return out;
    }

    /** Minimise number of transfers (greedy on net positions; optimal min is NP-hard, greedy is <= n-1 transfers). */
    synchronized List<Transfer> simplifiedSettlements() {
        Map<String, Long> net = new HashMap<>();
        balances.forEach((a, row) -> row.forEach((b, v) -> { if (v > 0) { net.merge(a, -v, Long::sum); net.merge(b, v, Long::sum); } }));
        PriorityQueue<Map.Entry<String, Long>> creditors = new PriorityQueue<>((x, y) -> Long.compare(y.getValue(), x.getValue()));
        PriorityQueue<Map.Entry<String, Long>> debtors = new PriorityQueue<>(Comparator.comparingLong(Map.Entry::getValue));
        net.forEach((u, v) -> { if (v > 0) creditors.add(new AbstractMap.SimpleEntry<>(u, v)); else if (v < 0) debtors.add(new AbstractMap.SimpleEntry<>(u, v)); });
        List<Transfer> plan = new ArrayList<>();
        while (!creditors.isEmpty() && !debtors.isEmpty()) {
            var c = creditors.poll(); var d = debtors.poll();
            long amt = Math.min(c.getValue(), -d.getValue());
            plan.add(new Transfer(d.getKey(), c.getKey(), amt));
            if (c.getValue() - amt > 0) creditors.add(new AbstractMap.SimpleEntry<>(c.getKey(), c.getValue() - amt));
            if (d.getValue() + amt < 0) debtors.add(new AbstractMap.SimpleEntry<>(d.getKey(), d.getValue() + amt));
        }
        return plan;
    }
}

public class SplitwiseDemo {
    public static void main(String[] args) {
        ExpenseService svc = new ExpenseService(List.of(new EqualSplit(), new ExactSplit(), new PercentSplit()));
        List.of("u1", "u2", "u3", "u4").forEach(svc::addUser);

        svc.addExpense("trip", "u1", 100_000, SplitType.EQUAL, List.of("u1", "u2", "u3", "u4"), null, "Dinner");
        svc.addExpense("trip", "u2", 1_000, SplitType.EQUAL, List.of("u1", "u2", "u3"), null, "Tea"); // 10.00 / 3
        svc.addExpense("trip", "u3", 50_000, SplitType.PERCENT, List.of("u1", "u3", "u4"), List.of(2_000L, 5_000L, 3_000L), "Cab");
        svc.addExpense("trip", "u4", 30_000, SplitType.EXACT, List.of("u1", "u2"), List.of(10_000L, 20_000L), "Snacks");

        System.out.println("u1: " + svc.balancesOf("u1"));
        System.out.println("simplified: " + svc.simplifiedSettlements());
        try {
            svc.addExpense("trip", "u1", 1_000, SplitType.PERCENT, List.of("u1", "u2"), List.of(5_000L, 4_000L), "bad");
        } catch (IllegalArgumentException e) { System.out.println("Rejected: " + e.getMessage()); }
    }
}
```

Demo output maine haath se check kiya. ₹10 ko 3 mein baantne par 3.34 / 3.33 / 3.33 aata hai. Simplified plan ke net positions ka total zero hai.

**10. Concurrency aur edge cases**
- Ek expense kai pairs update karta hai, to atomic hona chahiye. Ek `synchronized` ledger sahi aur simple hai. Scale ke liye: har group par lock striping, ya append-only expense log jisse balances async derive hon.
- **Rounding:** minor units (paise) use karo aur remainder deterministically pehle participants ko do. Shares ka total hamesha exact.
- Validation:
  - percentages ka total 100% (basis points);
  - exact shares ka total amount ke barabar;
  - negatives nahi;
  - duplicate participants nahi;
  - unknown users reject.
- Split mein shamil payer khud ka owe karta hua record nahi hota.

**11. Follow-ups aur answers**
1. *`double` kyun nahi?* Binary floating point 0.1 represent nahi kar sakta. Errors jama hote hain aur balances drift karte hain. `long` minor units ya explicit rounding mode ke saath `BigDecimal` use karo.
2. *"Shares se" split (2:1:1) add karna?* Naya `SplitStrategy`; register karo. Ho gaya.
3. *Expense edit ya delete?* Expense aur uske shares store karo; ek lock ya transaction ke andar ledger par inverse lagao, phir naya lagao.
4. *Debt simplification: optimal hai?* Transfers ki ginti minimise karna NP-hard hai (subset-sum jaisa). Greedy max-creditor/max-debtor zyaada se zyaada n−1 transfers deta hai, aur yahi expected hai.
5. *Multiple payers?* Expense mein `Map<payer, paidAmount>`. Har insaan ka net contribution = paid − share.
6. *Groups?* Ledger ko group se key karo. Simplification har group mein, ya user opt-in kare to groups ke across global.
7. *Schema?* `expense(id, group_id, paid_by, amount_minor, type, created_at)`, `expense_share(expense_id, user_id, share_minor)`, aur materialised `balance(group_id, user_a, user_b, net)` jismein `user_a < user_b`, taaki har pair ek baar store ho.
8. *DB mein concurrency?* Expense aur shares ek transaction mein insert karo. Balance rows `net = net + ?` se update karo (atomic increment), deadlocks se bachne ke liye pair updates ko order karke.
9. *Multi-currency?* Har currency ke balances alag; sirf settlement par recorded FX rate se convert.
10. *Testing?* Property tests: random inputs ke liye Σ shares = amount; kisi bhi sequence ke baad global Σ net = 0.

**12. Trade-offs:**
- Pairwise net map se "main X ka kitna owe karta hoon?" query fast hoti hai. Sirf per-user net se simplification simple hota hai.
- Synchronized ledger vs striped locks: pehle simplicity, baad mein scale.

**13. MTS vs SMTS:**
- **MTS:** `double` amounts, split type par if-else, shayad rounding bug.
- **SMTS:**
  - self-validation ke saath Strategy;
  - exact arithmetic;
  - atomic ledger;
  - clear rounding policy;
  - edit/delete aur simplification ki complexity discuss karta hai.

---

### Q10. Pluggable Eviction wala LRU / LFU Cache (thread-safe)

**Evidence:**
- A11 (Dec 2025, SMTS "LLD" round: LFU; SMTS-level design thinking kam hone par **rejected**)
- A26 (Jul 2024, SMTS problem-solving round: LRU, dusri policies tak extensible banane ki taareef)
- B4 (USA SMTS: LRU/LFU Q&A)
- C: AMTS, MTS ×5, PMTS (LFU working code)

**[Inference]** A11 aur A26 saath mein kuch sikhaate hain. Same data-structure problem pass hua jab *extensible design* ki tarah likha gaya, aur fail hua jab sirf algorithm ki tarah likha gaya.

**1. Problem statement**
> Fixed capacity wala in-memory key-value cache implement karo. Full hone par policy ke hisaab se evict karo: abhi LRU, baad mein LFU, shayad aur bhi. `get` aur `put` O(1) hone chahiye. Cache kai threads se use hoga.

**2. Functional requirements:** `get`, `put` (insert/update), `remove`, `size`; LRU aur LFU policies; stats.

**3. Non-functional requirements:** O(1) operations; cache ko chhoye bina policy swappable; thread-safe; memory leak nahi (capacity bound).

**4. Clarifying questions:** capacity ki unit (entries ya bytes)? TTL? Null values allowed? Read-heavy ya write-heavy (lock choice)? LFU tie-break (frequency ke andar LRU)? Update ko access maana jaaye? Loader/read-through chahiye? Eviction listener?

**5. Core entities:**
- `Cache<K,V>` (interface)
- `BoundedCache<K,V>`: storage + lock + stats
- `EvictionPolicy<K>` (interface)
- `LruPolicy<K>` (`LinkedHashSet`)
- `LfuPolicy<K>` (freq map + frequency buckets + `minFreq`)

**6. SOLID:**
- **S:** storage vs eviction bookkeeping.
- **O:** FIFO ya ARC naye policy ke roop mein add karo.
- **L:** har policy `victim()` contract follow karti hai.
- **I:** policy ko sirf keys dikhti hain, values kabhi nahi.
- **D:** cache `EvictionPolicy` par depend karta hai.

**7. Patterns:**
- **Strategy:** eviction.
- **Decorator:** `Cache` ko wrap karke TTL, stats ya loader add karo.
- **Proxy:** DB ke saamne read-through cache.

**8. Class diagram**
```mermaid
classDiagram
    class Cache {
      <<interface>>
      +get(K) Optional~V~
      +put(K, V)
      +remove(K) boolean
      +size() int
    }
    class BoundedCache {
      -int capacity
      -Map store
      -ReentrantLock lock
    }
    class EvictionPolicy {
      <<interface>>
      +onInsert(K)
      +onAccess(K)
      +onRemove(K)
      +victim() K
    }
    Cache <|.. BoundedCache
    BoundedCache --> EvictionPolicy
    EvictionPolicy <|.. LruPolicy
    EvictionPolicy <|.. LfuPolicy
```

**9. Java implementation**

*Interview cut:* poora likho. ~100 lines hai, aur A11 se exactly yahi maanga gaya tha. Shuruaat interface aur policy split se karo, phir data structures bharo.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.LongAdder;
import java.util.concurrent.locks.ReentrantLock;

/** Strategy for eviction. Not thread-safe by itself: the cache serialises calls to it. */
interface EvictionPolicy<K> {
    void onInsert(K key);
    void onAccess(K key);
    void onRemove(K key);
    /** Key to evict next; never called on an empty policy. */
    K victim();
}

/** O(1) LRU: LinkedHashSet keeps insertion order; re-inserting moves a key to the tail. */
final class LruPolicy<K> implements EvictionPolicy<K> {
    private final LinkedHashSet<K> order = new LinkedHashSet<>();
    public void onInsert(K key) { order.add(key); }
    public void onAccess(K key) { order.remove(key); order.add(key); }
    public void onRemove(K key) { order.remove(key); }
    public K victim() { return order.iterator().next(); }
}

/** O(1) LFU with LRU tie-break inside a frequency bucket. */
final class LfuPolicy<K> implements EvictionPolicy<K> {
    private final Map<K, Integer> freq = new HashMap<>();
    private final Map<Integer, LinkedHashSet<K>> buckets = new HashMap<>();
    private int minFreq = 0;

    public void onInsert(K key) {
        freq.put(key, 1);
        buckets.computeIfAbsent(1, f -> new LinkedHashSet<>()).add(key);
        minFreq = 1;
    }
    public void onAccess(K key) {
        int f = freq.get(key);
        LinkedHashSet<K> bucket = buckets.get(f);
        bucket.remove(key);
        if (bucket.isEmpty()) { buckets.remove(f); if (minFreq == f) minFreq = f + 1; }
        freq.put(key, f + 1);
        buckets.computeIfAbsent(f + 1, x -> new LinkedHashSet<>()).add(key);
    }
    public void onRemove(K key) {
        Integer f = freq.remove(key);
        if (f == null) return;
        LinkedHashSet<K> bucket = buckets.get(f);
        bucket.remove(key);
        if (bucket.isEmpty()) {
            buckets.remove(f);
            if (minFreq == f) minFreq = buckets.keySet().stream().min(Integer::compare).orElse(0); // rare path (explicit delete)
        }
    }
    public K victim() { return buckets.get(minFreq).iterator().next(); }
}

interface Cache<K, V> {
    Optional<V> get(K key);
    void put(K key, V value);
    boolean remove(K key);
    int size();
}

/**
 * A single lock, not a ReadWriteLock: in LRU/LFU even get() mutates the policy, so reads are writes.
 * For high concurrency, shard: N independent caches selected by key hash (see trade-offs).
 */
final class BoundedCache<K, V> implements Cache<K, V> {
    private final int capacity;
    private final Map<K, V> store = new HashMap<>();
    private final EvictionPolicy<K> policy;
    private final ReentrantLock lock = new ReentrantLock();
    private final LongAdder hits = new LongAdder(), misses = new LongAdder(), evictions = new LongAdder();

    BoundedCache(int capacity, EvictionPolicy<K> policy) {
        if (capacity <= 0) throw new IllegalArgumentException("capacity must be > 0");
        this.capacity = capacity;
        this.policy = Objects.requireNonNull(policy);
    }

    public Optional<V> get(K key) {
        lock.lock();
        try {
            V v = store.get(key);
            if (v == null) { misses.increment(); return Optional.empty(); }
            policy.onAccess(key);
            hits.increment();
            return Optional.of(v);
        } finally { lock.unlock(); }
    }

    public void put(K key, V value) {
        Objects.requireNonNull(key); Objects.requireNonNull(value);
        lock.lock();
        try {
            if (store.containsKey(key)) {
                store.put(key, value);
                policy.onAccess(key);
                return;
            }
            if (store.size() == capacity) {
                K victim = policy.victim();
                policy.onRemove(victim);
                store.remove(victim);
                evictions.increment();
            }
            store.put(key, value);
            policy.onInsert(key);
        } finally { lock.unlock(); }
    }

    public boolean remove(K key) {
        lock.lock();
        try {
            if (store.remove(key) == null) return false;
            policy.onRemove(key);
            return true;
        } finally { lock.unlock(); }
    }

    public int size() { lock.lock(); try { return store.size(); } finally { lock.unlock(); } }

    String stats() { return "hits=" + hits.sum() + " misses=" + misses.sum() + " evictions=" + evictions.sum(); }
}

public class CacheDemo {
    public static void main(String[] args) throws Exception {
        BoundedCache<String, Integer> lru = new BoundedCache<>(2, new LruPolicy<>());
        lru.put("a", 1); lru.put("b", 2); lru.get("a"); lru.put("c", 3);
        System.out.println("LRU keeps a? " + lru.get("a").isPresent() + ", b evicted? " + lru.get("b").isEmpty());

        BoundedCache<String, Integer> lfu = new BoundedCache<>(2, new LfuPolicy<>());
        lfu.put("a", 1); lfu.put("b", 2); lfu.get("a"); lfu.get("a"); lfu.get("b"); lfu.put("c", 3);
        System.out.println("LFU keeps a? " + lfu.get("a").isPresent() + ", b evicted? " + lfu.get("b").isEmpty());

        BoundedCache<Integer, Integer> shared = new BoundedCache<>(100, new LfuPolicy<>());
        ExecutorService pool = Executors.newFixedThreadPool(8);
        List<Future<?>> fs = new ArrayList<>();
        for (int t = 0; t < 8; t++) {
            int seed = t;
            fs.add(pool.submit(() -> {
                Random r = new Random(seed);
                for (int i = 0; i < 50_000; i++) {
                    int k = r.nextInt(300);
                    if (shared.get(k).isEmpty()) shared.put(k, k * k);
                }
            }));
        }
        for (Future<?> f : fs) f.get();
        pool.shutdown();
        System.out.println("concurrent size=" + shared.size() + " (cap 100) " + shared.stats());
    }
}
```

**10. Concurrency aur edge cases**
- **`ReadWriteLock` kyun nahi?** `get` recency ya frequency badalta hai, to har operation policy par write hai. Ek lock use karo, ya sharding.
- **Sirf `ConcurrentHashMap` kyun nahi?** Map aur policy ko saath badalna hai; do thread-safe structures milkar ek atomic operation nahi bante.
- **Scaling:** N shards (`hash(key) % N`), har ek capacity/N wala `BoundedCache`. Contention lagbhag N guna kam; eviction approximately global ho jaata hai. Caffeine-style: reads ko ring buffer mein buffer karke batches mein apply karo.
- Stats ke liye `LongAdder` counters par contention se bachata hai.
- **LFU edge cases:** nayi key `minFreq` ko 1 kar deti hai; explicit removal `minFreq` dobara compute karta hai (rare path); capacity 0 reject.

**11. Follow-ups aur answers**
1. *TTL add karna?* Value ke saath `expiresAt` store karo; `get` par check (lazy) aur periodic sweep ya timer wheel. Ya `TtlCacheDecorator`.
2. *LFU ki cache-pollution problem?* Purani popular keys kabhi nahi niklti. Frequency decay ya aging (counts periodically aadhe karo), ya W-TinyLFU.
3. *Thundering herd ke bina read-through loading?* `computeIfAbsent`-style per-key futures: pehla caller load kare, baaki same `CompletableFuture` par wait karein.
4. *Eviction listener (write-back)?* Callback lock release karne ke **baad** call karo, taaki I/O ke dauraan lock na pakda rahe.
5. *Bytes mein capacity?* Weigher function, aur byte limit se neeche aane tak evict karo.
6. *LRU ke liye haath se likhi doubly linked list ki jagah `LinkedHashSet` kyun?* Same O(1) behaviour, kam code. Interviewer mechanics dekhna chahe to DLL version dikhao.
7. *Distributed cache?* Nodes ke across consistent hashing; ye class har node ka store ban jaati hai.
8. *Testing?* Har policy ke deterministic eviction-order tests; `size <= capacity` check karta concurrent stress test (demo jaisa); aur cache ke bina policy unit test.

**12. Trade-offs:**
- Global lock: simple aur sahi, throughput limited. Sharding: scalable, approximate.
- `LinkedHashMap(accessOrder=true)` 10 line ka LRU hai par policy ko storage se jod deta hai. "Sirf LRU" ke liye theek, "pluggable policies" ke liye galat.

**13. MTS vs SMTS:**
- **MTS:** ek class mein sahi O(1) LRU.
- **SMTS:**
  - interface + policy split taaki LFU drop-in ho;
  - thread-safety argument (RW lock kyun nahi);
  - stats;
  - scaling plan (sharding);
  - TTL aur loader follow-ups.

---

### Dusre Salesforce SMTS questions par chhote notes (single reports)

| Question | Strong answer ka core |
|---|---|
| **Cab booking** (A12) | `Ride` state machine (REQUESTED→ACCEPTED→IN_PROGRESS→COMPLETED/CANCELLED); `DriverMatchingStrategy` (nearest available, Q6 jaisa CAS reserve); `FareStrategy` (base + distance×rate(type) + time×rate, surge decorator); cancellation fee policy. Concurrent ride-sharing variant (C-7568444): waiting passengers ki BlockingQueue aur available-driver pool, ek passenger ek driver atomically enforce. |
| **Service Dependency Impact Analyzer** (A07) | `ServiceGraph` (*dependents* ki adjacency); `impactOf(service)` = reverse edges par BFS, affected services depth ke saath; `findCycles()` = WHITE/GRAY/BLACK colouring wala DFS; traversal ko interface ke peeche rakho taaki weighted/critical-path analysis add ho sake. |
| **Logging framework** (A23) | `Logger` → `LogLevel` filter → `Appender`s (console/file/remote, Strategy) `Formatter`s ke saath; drop/block policy wali bounded `BlockingQueue` par async appender; logger hierarchy aur configuration; thread-safe file appender. C-7785889 variant same hai, plus state transitions ka persistence. |
| **Snake & Ladder / Monopoly / Ludo** (A21, A27; C ×5) | `Board` (jumps map wale cells), `Player`, `Dice` (Strategy, tests mein fixed dice ke liye), turn order aur win condition ke saath `Game` loop; Ludo mein **har player ka path ek list** ki tarah model karo (C-8508596 ki seekh: 2D grid se movement mushkil hota hai). |
| **Bike rental search** (A24) | Q7 ke follow-up 9 mein cover: composable filter Specifications + geo lookup. |
| **Spotify** (A09) | User/Artist/Album/Track/Playlist; State (PLAYING/PAUSED) aur queue wala `Player`; `PlaybackStrategy` (shuffle/repeat); subscription tiers features gate karte hain (Strategy). Security side-question expect karo: passwords per-user salt ke saath slow adaptive hash (bcrypt/argon2) se hashed hote hain, kabhi encrypted nahi. |
| **Stack Overflow** (A16) | Question/Answer/Comment/Tag/User/Vote; reputation rules ek Strategy table; vote idempotency (unique user+post); accepted answer; tag se search. |
| **E-commerce cart** (A27) | Cart (line items, checkout par price snapshot ka single source); `DiscountStrategy` chain (coupon, bulk, member); checkout par inventory reservation (Q7 pattern); cart→order conversion. Working, shippable code expected tha. |
| **Connection pool** (C, LMTS) | Bounded pool (idle connections ki `BlockingQueue` + created count); `borrow(timeout)`; `release` validate karke wapas; max tak lazy creation; health checks; borrowed-at timestamp se leak detection. |

---

## 7. Common Design Patterns aur Engineering Concepts

| Underlying concept | Related Salesforce questions (evidence) | Important classes / patterns | Priority |
|---|---|---|---|
| **Event-driven / pub-sub / Observer** | Notification ×4 (A01, A15, A19, A22), pub-sub/MQ ×2–3 (A03, A08, A06), stock price fan-out (B4), Watch Party (C) | Observer, Strategy (channels), filters ki chain, partitions, consumer groups, offsets, `Condition` | **Sabse high**: sabse bada SMTS cluster, sabse recent |
| **LLD code mein concurrency correctness** | MQ (A08), task scheduler (A06, B2), parking (A20), movie booking (A25, C ×3), ride sharing (C), token-bucket DSA (8286427) | `ReentrantLock` + `Condition`, CAS (`AtomicReference`/`AtomicBoolean`), `ConcurrentHashMap.compute`, `BlockingQueue`, per-entity locks, lock ordering | **Sabse high**: SMTS ko alag karne wala factor |
| **State machines aur legal transitions** | Elevator ×3, food delivery ×2, trading orders, workflow logger (C), ride lifecycle | Enum transition table, behaviour alag ho to State pattern, CAS transitions | **High** |
| **Pluggable decision algorithms (Strategy)** | Elevator dispatch, agent assignment, parking spot + pricing, split types, eviction policies, cab fare | Strategy, Specification (filters), Decorator (pricing caps, TTL) | **High**: A02 aur A04 mein explicitly poocha |
| **Reservation aur double-booking prevention** | Movie booking (A25 + C ×3), bike rental (A24), meeting scheduler (C ×2), office seats, IRCTC, inventory hold (B3) | Two-phase hold/confirm, TTL holds, all-or-nothing locking, optimistic DB update, `SKIP LOCKED` | Family ke roop mein **High** (zyaadatar MTS-level evidence) |
| **Scheduling aur time** | Task/job scheduler (A06, B2, LMTS, full-stack ×2), elevator scheduling | Min-heap + condition wait, timing wheel, fixed-delay vs fixed-rate, leases | **High** |
| **Caching aur eviction** | LFU (A11), LRU (A26 + C ×6), PMTS LFU | O(1) structures, Strategy, sharding, Decorator | Medium-High (bahut common, aksar DSA-flavoured) |
| **LLD ke andar graph modelling** | Service dependency analyzer (A07), maze (C), LMTS LLD round mein family-tree DSA | Adjacency lists, BFS depth, DFS cycle colouring | Medium |
| **Game aur board modelling** | Snake & Ladder, Monopoly (SMTS); Ludo, Tic-tac-toe, 2-player game (MTS) | Board/Cell/Player/Dice, turn loop, dice/rules ke liye Strategy | Medium (zyaada MTS) |
| **Money aur business rules** | Splitwise, cart, cab fare, parking pricing, payments idempotency (A04) | Minor units, Strategy, idempotency keys | Medium |
| **Pipelines aur frameworks** | Logging framework (A23), notification filters | Chain of Responsibility, async appender | Medium-Low |
| **LLD-to-HLD bridging** | Notification LLD+HLD (A01, A22), food delivery (A04, A18), parking with DB (A17, A20), movie booking with sharding (A25) | Schema, indices, optimistic locking, idempotency, queues | **High**: aadhi SMTS reports mein HLD mila hua hai |

**[Inference] Evidence kya dikhata hai vs general advice.**
- *Evidence-backed:* event-driven cluster, concurrency, Strategy ke saath state machines, reservations, aur LLD-to-HLD bridging. Har ek ki kai firsthand SMTS reports hain.
- *General recommendation:* SMTS evidence kamzor hai. Caching common hai par zyaadatar DSA-framed; games aur graph modelling zyaadatar MTS par dikhte hain. Inhe concepts ke through padho, problems ratt kar nahi.

---

## 8. SMTS-Level Interview Expectations

### 8a. Publicly kya documented hai

Mujhe Salesforce ka koi **official document nahi mila** jo SMTS LLD rubric define karta ho. Neeche ki sab baatein candidate reports se hain, yaani firsthand par anecdotal:

- **Thread safety aur SOLID explicitly test hote hain.** Ek SMTS offer-holder (Medium, Nov 2025) LLD round ka focus batate hain: OOD, interfaces aur abstractions, thread safety, clean API signatures, extensibility aur SOLID. A08 mein thread-safe working code maanga gaya; A06 thread-safe scheduler se shuru hua.
- **Design ki gehraai level decide karti hai.**
  - A11 ko poora working LFU likhne ke baad bhi written feedback ke saath reject kiya gaya: SMTS-level design thinking kam thi.
  - C-5416333 ko LLD feedback ke baad SMTS se MTS par le aaye.
  - A05 ko LMTS se SMTS par laaya gaya (reason nahi bataya).
  - A06 ke HM ne candidate ke YOE ko team ke (~7) se compare kiya.
- **Working code aksar expected hai.** A08, A15 aur A27 ne explicitly maanga, aur A07 aur A06 "LLD + coding" the. Kuch whiteboard-only the (A09, A17).
- **Ambiguity jaan-boojh kar hoti hai.** A01 ke mutabik round ka bada hissa problem samajhne mein gaya. A05 ke interviewer ne requirement list di.
- **Choices defend karna zaroori hai.** C-5869377 design choices defend na kar paane par reject hua. A20 ne har step par options samjhaye aur end mein koi open question nahi bacha. A04 aur A20 mein trade-offs aur failure handling par follow-ups the.
- **Page par communication.** C-8596242 (MTS) ko kaha gaya ki jo bol rahe ho wo zyaada likho, kyunki document hi answer hai.

### 8b. SMTS bar par meri informed raay

**1. Ambiguous requirements.**
- Scope par 5–8 minute lagao.
- Problem dobara bolo, 4–6 core use cases likho, baaki ko explicitly park karo ("out of scope: payments, search").
- Scale, concurrency (kitne actors ek saath?) aur delivery ya consistency guarantees ke baare mein poochho. Ye teen answers design badalte hain; buttons ke rang nahi.

**2. Extensibility.**
- Poochho: "sabse zyaada kya badlega?" Aam taur par pricing, channels, policies, assignment rules ya naye entity types.
- Interface exactly wahin lagao aur kahin nahi.
- Zor se bolo: "WhatsApp add karna = ek class; existing code mein koi change nahi."

**3. Sahi abstractions dhoondhna.**
- Nouns tabhi entities bante hain jab unka behaviour ya identity ho.
- Jo verbs badalte hain wo strategies bante hain.
- Lifecycles state machines bante hain.
- Har state ka ek *source of truth*: jaise occupancy inventory mein, spot aur floor dono par nahi.

**4. Over-engineering se bachna.**
- Singleton, Factory, Abstract Factory, Visitor ya Builder "kyunki LLD hai" ke naam par mat daalo.
- Har pattern ko kisi bataayi gayi requirement ka jawab dena chahiye. "Main Factory add nahi kar raha kyunki construction trivial hai" kehna, Factory add karne se zyaada score karta hai.

**5. Thread-safe operations.**
- **Invariant** pehchano: koi seat double-booked nahi, offsets dense, ek order ka ek agent.
- Use bachane wali **atomicity ki sabse chhoti unit** chuno: CAS < per-key compute < per-entity lock < global lock.
- Samjhao ki kamzor option kyun fail hota hai (check-then-act).

**6. Concurrent requests.**
Ek race explicitly walk karo: "do gates ek saath `park` call karte hain, ye interleaving hai, isliye sirf ek jeetta hai." Phir distributed equivalents ke naam lo:
- conditional `UPDATE … WHERE status='FREE'`;
- `SELECT … FOR UPDATE SKIP LOCKED`;
- Redis `SET NX PX`;
- idempotency keys;
- leases.

**7. Failures aur invalid transitions.**
- Transitions ek hi jagah enforce karo.
- Illegal operations par specific exceptions throw karo.
- Retries idempotent banao.
- Failures isolate karo: ek bura task ya message worker ko na maare.
- Compensations ke naam lo (refund, hold release).

**8. Testable, maintainable code.**
- `Clock`, strategies aur executors inject karo.
- Pure logic (pricing, splitting, matching) ko I/O se door rakho.
- 2–3 concrete tests batao, jismein ek property assertion wala concurrency test ho.

**9. Trade-offs samjhana.** Format: *option A vs B → kya milta hai → kya chukaana padta hai → in requirements ke liye A kyun fit hai → kab switch karoge.* Examples: per-show lock vs per-seat lock; heap vs timing wheel; lazy vs eager cancel.

**10. Design ko evolve karna.** Interviewers beech round mein requirements add karte hain, jaise A06 (Observer → Kafka) aur A20 (HM ne constraints add kiye). Delta dikhao:
- kaunsi class badalti hai aur kaunsi nayi class aati hai;
- existing tests ab bhi pass hote hain.

Agar ek change 5 classes mein phailta hai, to batao kya refactor karoge.

### In rounds ke liye 45–60 minute ka script

| Minutes | Kya karo |
|---|---|
| 0–7 | Clarify; doc par FR/NFR aur out-of-scope list likho |
| 7–15 | Entities, interfaces, enums, relationships (jaldi class diagram) |
| 15–20 | 1–2 core flows walk karo (sequence); invariant aur race ka naam lo |
| 20–45 | Code: interfaces → core class → concurrency-critical method → chhota `main`/test |
| 45–55 | Extensions, failure modes, distributed version, trade-offs |
| 55–60 | Summarise karo ki aage kya karoge |

---

## 9. 7-Day Preparation Roadmap

**Must Prepare** (sabse strong direct SMTS evidence): Notification service · Pub-sub/MQ · Elevator · Parking lot · Food delivery · Thread-safe task scheduler (sab levels par strong; SMTS candidates ke fail hone ka point).
**Should Prepare** (credible par patla evidence): Seat/slot booking family · Stock trading app · Splitwise · Pluggable policy wala LRU/LFU · Cab booking · Snake & Ladder.
**Good to Prepare** (fundamentals ya single reports): Service dependency analyzer · Logging framework · Connection pool · Spotify/Stack Overflow modelling · state-machine drills ke roop mein Vending machine/ATM.

Time evidence ke hisaab se baanta gaya hai. Lagbhag 60% event-driven aur concurrency cluster ko.

| Din | Solve karne ki problem(s) | Revise karne ke concepts | Practice ke patterns | Java implementation exercise | Mock-interview exercise |
|---|---|---|---|---|---|
| **1** | **Notification service** (Q1) | Async vs sync boundaries, idempotency, retries/backoff, priority isolation | Strategy, Chain of Responsibility, Observer, Specification | Q1 scratch se 50 min mein likho; phir per-user daily rate-limit filter add karo | A01 ki ambiguous framing ke saath 60-min mock (Klaviyo-style ingestion aur filtering). Partner details tabhi de jab poocha jaaye |
| **2** | **Pub-sub / message queue** (Q2) | `ReentrantLock`/`Condition`, spurious wakeups, offsets, at-least-once, rebalancing | Producer-Consumer, Observer, Strategy (partitioner) | Pehle single-log + per-consumer-offset version (25 min), phir partitions + groups. Stress test likho jo har group mein no loss/duplication assert kare | A08 hu-ba-hu mock karo ("thread-safe, offsets, working code"). Phir follow-up: "DLQ aur retries add karo" |
| **3** | **Task scheduler** (Q5) + Java concurrency drill | Heap + timed wait, CAS state machines, fixed-delay vs fixed-rate, `ExecutorService` lifecycle, interruption | Command, State | Bina notes ke scheduler implement karo; phir `DelayQueue`-based version banakar compare karo. Drill: `BlockingQueue` producer/consumer, `CountDownLatch`, `AtomicInteger` vs `LongAdder` | A06 wala switch: 20 min mein Observer implement → Kafka producer/consumer tak extend |
| **4** | **Elevator** (Q3) + **Parking lot** (Q4) | LOOK/SCAN, cost functions, starvation; atomic allocation, DB-level locking (`FOR UPDATE SKIP LOCKED`, optimistic version) | Strategy, State (enum vs class), Singleton ki jagah DI | Elevator: stop order ke tests ke saath tick simulation. Parking: race test (20 cars, 12 spots) aur daily cap wali pricing strategy | Do 30-min mocks. Elevator: interviewer sirf dispatch algorithm drill kare (A02). Parking: "ab ek DB ke saath distributed banao" (A20) |
| **5** | **Food delivery** (Q6) + **Seat booking** (Q7) | State machines, assignment races, idempotent payments, hold/confirm, TTL expiry, interval overlap | State, Strategy, Observer | Food: transition table + CAS agent reservation. Booking: per-show lock + lazy expiry + racing test. Variant: `TreeMap` overlap check ke saath meeting-room booking (≤20 min) | A04 ki list ke saath mock: order state machine → assignment → agent gayab → idempotent retry → push vs poll |
| **6** | **Stock trading** (Q8) + **Splitwise** (Q9) + **LRU/LFU** (Q10) | Price-time priority, partial fills, single writer; minor-unit money, rounding; O(1) LRU/LFU, RW lock kyun nahi | Observer, Strategy, Decorator | 40 min mein order book (heap), phir price-level `TreeMap` variant sketch. 30 min mein Splitwise. 30 min mein pluggable-policy cache | LFU mock jo sirf correctness nahi, "SMTS design thinking" par judge ho (A11). Shuruaat interface aur policy split se |
| **7** | Breadth + rehearsal: cab booking, service dependency analyzer, logging framework, Snake & Ladder (15 min each, sirf design) | Section 8 ki checklist; apne code se har letter ka ek example dekar SOLID | Har pattern dobara dekho: kab *nahi* use karna | Har Must problem ka critical method yaad se dobara type karo (IDE autocomplete ke bina): `Partition.read`, `dispatchLoop`, `park`, `holdSeats`, `OrderBook.submit` | Random Must problem par beech-round requirement change ke saath full 60-min mock. Record karke §8 ke 10 points se review karo |

---

## 10. Source Audit aur Research Limitations

### 10a. Source audit

LeetCode URLs `https://leetcode.com/discuss/post/<ID>/` hain, jo full slug par redirect karte hain. "Accessible?" ka matlab: is research (18 Nov 2026) ke dauraan maine original khol kar padha.

**Tier A: identifiable design round wali firsthand SMTS reports**

| Src | Original URL | Published | Role | Actual LLD question | Tier | Accessible? |
|---|---|---|---|---|---|---|
| A02 | https://leetcode.com/discuss/post/8480387/ | 2026-08-24 | SMTS, ~5 YOE, India | Elevator system + dispatch algorithm | A | Haan |
| A01 | https://leetcode.com/discuss/post/8428080/ | 2026-07-29 | SMTS, hiring drive Jul 2026 | Notification service (ingestion, filtering, extensibility) | A | Haan |
| A03 | https://leetcode.com/discuss/post/8399267/ | 2026-07-15 | SMTS offer | Kafka jaisa pub-sub system | A | Haan |
| A04 | https://leetcode.com/discuss/post/8286427/ | 2026-05-22 | SMTS Backend | Food delivery app (HM round mein) | A | Haan |
| A05 | https://leetcode.com/discuss/post/7840794/ | 2026-04-09 (interview Feb 2026) | LMTS→SMTS offer, 9+ YOE, Hyderabad | Stock trading app | A | Haan |
| A06 | https://leetcode.com/discuss/post/7619394/ | 2026-03-02 | SMTS, 5 YOE | Thread-safe task scheduler → Observer → Kafka producer/consumer | A | Haan |
| A07 | https://leetcode.com/discuss/post/7576912/ | 2026-02-13 | SMTS | Service dependency impact analyzer | A | Haan |
| A08 | https://leetcode.com/discuss/post/7532230/ | 2026-01-28 | SMTS | In-memory message queue, offsets, thread-safe, working code | A | Haan |
| A09 | https://leetcode.com/discuss/post/7455964/ | 2026-01-01 | SMTS | Spotify (class diagram) | A | Haan |
| A10 | https://leetcode.com/discuss/post/7432536/ | 2025-12-23 | SMTS, 5 YOE | Elevator system | A | Haan |
| A11 | https://leetcode.com/discuss/post/7431440/ | 2025-12-22 | SMTS | LFU cache (LLD round) | A | Haan |
| A12 | https://leetcode.com/discuss/post/7398700/ | 2025-12-07 | SMTS | Cab booking (Uber jaisa) | A | Haan |
| A13 | https://leetcode.com/discuss/post/7397939/ | 2025-12-07 | SMTS (multi-company post) | B2B marketplace (HLD-LLD combined) | A | Haan |
| A14 | https://leetcode.com/discuss/post/7330763/ | 2025-11-06 | SMTS | Elevator service, N floors | A | Haan |
| A15 | https://leetcode.com/discuss/post/7189433/ | 2025-09-14 | SMTS offer | YouTube notifications (Observer), working code | A | Haan |
| A16 | https://leetcode.com/discuss/post/6799583/ | 2025-05-31 (interview Feb 2025) | SMTS | Stack Overflow | A | Haan |
| A17 | https://leetcode.com/discuss/post/6787802/ | 2025-05-27 | SMTS, 7 YOE, USA | Parking lot (class/sequence/DB) | A | Haan |
| A18 | https://leetcode.com/discuss/post/6741980/ | 2025-05-13 (interview Feb 2025) | SMTS, 5.5 YOE | Zomato food delivery | A | Haan |
| A21 | https://leetcode.com/discuss/post/6577642/ | 2025-03-25 | SMTS, 4+ YOE | Snake & Ladder | A | Haan |
| A19 | https://roundz.substack.com/p/interview-experience-salesforce-smts | 2025-03-14 | SMTS, 5.5 YOE, Bangalore | Notification library (email/SMS/push) | A (page ke hisaab se firsthand; kisi original se cross-check nahi) | Haan |
| A20 | https://leetcode.com/discuss/post/6454818/ | 2025-02-22 | SMTS, 6.5 YOE, Hyderabad | Parking lot + concurrency (local aur distributed) | A | Haan |
| A22 | https://leetcode.com/discuss/post/6321318/ | 2025-01-23 | SMTS, 6.5 YOE, Bangalore | Notification service (HLD→LLD) | A | Haan |
| A23 | https://leetcode.com/discuss/post/6162551/ | 2024-12-19 | SMTS | Logging framework | A | Haan |
| A24 | https://leetcode.com/discuss/post/5794116/ | 2024-09-16 | SMTS, 6 YOE | Bike rental + `searchBikes` | A | Haan |
| A25 | https://leetcode.com/discuss/post/5757562/ | 2024-09-08 | SMTS, 6 YOE | Movie booking + concurrency, schema | A | Haan |
| A26 | https://leetcode.com/discuss/post/5444975/ | 2024-07-09 | SMTS, 8 YOE | Parking lot | A | Haan |
| A27 | https://leetcode.com/discuss/post/5325599/ | 2024-06-17 | SMTS, Hyderabad | Monopoly (class diagram); e-commerce cart (code) | A | Haan |
| Padma | https://medium.com/@padma.iitpatna/my-salesforce-smts-interview-experience-and-how-i-cracked-it-ea5f4e4796c6 | 2025-11-15 | SMTS offer | Question ka naam nahi (sirf focus areas) | A (sirf process) | Haan |

**Tier B: level ya round unclear**

| Src | Original URL | Published | Role | Actual LLD question | Tier | Accessible? |
|---|---|---|---|---|---|---|
| B1 | https://leetcode.com/discuss/post/7696934/ | 2026-03-26 | Title SMTS, offer "MTS-3", 6 YOE | Splitwise | B | Haan |
| B2 | https://leetcode.com/discuss/post/8477884/ | 2026-08-23 | Level nahi bataya, 7 YOE | Job scheduler (delay, polling nahi) | B | Haan |
| B3 | https://leetcode.com/discuss/post/8497172/ | 2026-09-02 | Nahi bataya | Blinkit inventory reserve/confirm/release | B | Haan |
| B4 | https://leetcode.com/discuss/post/7368056/ | 2025-11-22 | SMTS, USA (Coding/Design Q&A round) | LRU/LFU Q&A; stock-broker app design talk | B | Haan |

**Tier C: Salesforce, dusre levels ya hearsay.** Ye sab khole gaye. LeetCode IDs: 8596242, 8508596, 8514030, 8461169, 8500258, 8354296, 8325797, 8247304, 7785889, 7568444, 7561138, 7501200, 7333207, 7340729, 7299688 (= Medium https://medium.com/@tanushreeb2607/my-salesforce-interview-experience-mts-selected-dc9a12c230bf, duplicate), 7276999, 6934266, 6883899, 6875243, 6874283, 6857467, 6803349, 6500428, 6368269, 5815567, 6062720, 5869377, 5732465 (= 5727294), 5526715, 5494430, 7076921, 7650288, 7385630, 5416333, 7607551 (comments). Details §4b mein.

**LLD evidence se excluded** (khole gaye; sirf HLD, DSA ya frontend): 7369785 (frontend Slack), 7049872 (LLD round HLD ban gaya), 7330654 (queue getMax = DSA), 8300824 / 7312636 / 7318734 / 7006325 / 6936603 / 6289130 (sirf DSA experiences), 6297389 (sirf HLD), 7636388 / 5747604 (HLD flash sale), 5487879 (HLD).

**Secondary sources jo evidence ki tarah use nahi ho sake**

| Source | URL | Status |
|---|---|---|
| Medium "Salesforce LLD questions from recent interviews" (aggregator) | https://medium.com/@prashant558908/salesforce-low-level-design-questions-from-recent-interviews-3009c3a58f78 | **Inaccessible**: HTTP 410, account suspended. Waise bhi Tier C hota |
| DEV.to "How I prepared for and cleared the Salesforce SMTS interview" | https://dev.to/dakshin_g/how-i-prepared-for-and-cleared-the-salesforce-smts-interview-2c6i | **Inaccessible**: HTTP 404. Search snippet mein thread safety aur seat-booking core logic ka zikr, **count nahi kiya** |
| Blind threads (jaise "salesforce smts interview questions") | https://www.teamblind.com/post/salesforce-smts-interview-questions-ube1iggr | **Padha nahi**: consent wall, jise maine accept nahi kiya. Search snippets count nahi |
| 1point3acres Salesforce interview list | https://www.1point3acres.com/interview/company/Salesforce | **Inaccessible**: bot-verification challenge (bypass nahi kiya). Snippets mein SMTS "HLD rate limiter and LLD" post aur "LLD workflow and memory task scheduling" post ka zikr; **unverified** |
| enginebogie SMTS experiences #128, #735 | https://enginebogie.com/interview/experience/salesforce-senior-member-of-technical-staff/735 | **Inaccessible**: content render nahi hua |
| Glassdoor Salesforce SMTS/MTS interview pages | https://www.glassdoor.com.au/Interview/Salesforce-Senior-Member-of-Technical-Staff-Interview-Questions-EI_IE11159.0,10_KO11,43.htm | **Khola nahi** (login-gated). Snippets mein koi specific LLD question nahi; **count nahi** |
| Reddit | — | Built-in browser reddit.com block karta hai; web search mein koi relevant Reddit thread nahi mila |
| techscreen.app / interviewlegend / codingkaro (prep guides, aggregators) | alag-alag | Zyaada se zyaada Tier C (firsthand reports nahi); **count nahi** |

### 10b. Limitations

1. **Self-reported, chhota data.** Zyaadatar posts question ka naam ek line mein batati hain. Requirements, follow-ups aur grading aksar missing hote hain. §6 ke problem statements mere reconstructions hain.
2. **Chhota sample.** ~30 mahino mein 27 SMTS Tier-A reports. Is scale par 3–4 ka count meaningful signal hai, par frequency estimate nahi. Teams (Service Cloud, Industries, GCP, MuleSoft, Tableau, Slack) alag loops chalati hain.
3. **India-heavy.** Sirf A17 aur B4 clearly US ke hain. US loops HLD aur coding ko alag weight de sakte hain.
4. **Search scope.** LeetCode coverage un posts ki hai jinke title mein "Salesforce" hai, LeetCode ke apne keyword search se mili (1,000 sabse recent results). Jo posts generic title ke saath Salesforce discuss karti hain, ya jinhe search ne neeche rank kiya, wo chhoot sakti hain. Comments sample kiye, poore nahi padhe.
5. **Level labels candidates ke diye hain.** Downlevelling (A05) aur title se alag offer wali posts (B1) dikhati hain ki title mein "SMTS" perfect signal nahi hai.
6. **Koi official rubric nahi.** §8b meri informed raay hai, Salesforce policy nahi.
7. **Har snippet khola nahi gaya.** Jo source khul nahi saka, uska search-engine snippet maine evidence ki tarah use nahi kiya.
