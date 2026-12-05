# ReachPilot — methodology (draft for personal review)

## Approach
The problem is not sending as many cold emails as possible; it is helping an early-career engineer choose the right founders and write a credible introduction. The workflow is profile → discover → inspect evidence → generate → review → test → track. Mapped's public FAQ informed the principle of relevance and review (https://mpped.com/faq). The interface and implementation are original. The authenticated Mapped walkthrough remains a task for the candidate; do not claim it was completed until you have personally tried it.

The prototype prioritizes a complete local workflow over authentication, automated mass outreach or complex infrastructure. It captures an email in a downloadable MIME file by default and can optionally send an actual test to the user's own mailbox, never to the selected founder.

## Data sourcing
The current dataset contains 22 Indian startup companies and 41 founder profiles. Public accelerator profiles were searched and manually summarized, rather than scraping authenticated sites. The shortlist emphasizes engineering opportunities relevant to software development, AI agents, data infrastructure and fintech APIs. It covers seven Indian cities, with a Bengaluru concentration, and is not a comprehensive ranking of all startups or a representation of confirmed hiring.

The dataset stores company, founder, role, city, sector, description, professional background, editorial skill/interest tags, source URL, optional company website and contact evidence. The tags describe likely relevance to the company's product; they are not independently verified technical skills of the founder.

Sources (public profiles checked during preparation on 5 December 2026):
- Redapto: https://www.ycombinator.com/companies/redapto
- Ressl AI: https://www.ycombinator.com/companies/ressl-ai
- CORE: https://www.ycombinator.com/companies/heysol
- Bolna AI: https://www.ycombinator.com/companies/bolna-ai/jobs
- Infinity: https://www.ycombinator.com/companies/infinity
- OneFin: https://www.ycombinator.com/companies/onefin
- 100x: https://www.ycombinator.com/founders/shardul-lavekar
- Infer: https://www.ycombinator.com/companies/infer/jobs/1DhbYdF-applied-ai-engineer
- Clear: https://www.ycombinator.com/companies/cleartax

Additional public sources:
- Craze: https://www.ycombinator.com/companies/craze
- Kaagaz: https://kaagaz.app/joinus
- Fieldproxy: https://www.ycombinator.com/companies/fieldproxy
- InferEdge: https://www.ycombinator.com/companies/inferedge
- Kosh: https://www.ycombinator.com/companies/kosh
- EduRev: https://www.ycombinator.com/companies/edurev
- Optifye.ai: https://www.ycombinator.com/companies/optifye-ai
- zingbus: https://www.ycombinator.com/companies/zingbus
- Swipe: https://www.ycombinator.com/companies/swipe-2/jobs
- Writesonic: https://www.ycombinator.com/companies/writesonic/jobs
- Paasa: https://www.ycombinator.com/companies/paasa/jobs
- xPay: https://www.ycombinator.com/companies/xpay
- Yenmo: https://www.ycombinator.com/companies/yenmo

## Email-finding method
Use public, deliberately published professional contact channels. Begin with the company's website and investor/accelerator listing; inspect contact, press and careers pages for published business addresses or founder-team aliases. Retain the source URL, date, contact type, and whether the address is explicitly attributable to a founder or a general team. If no public address is found, mark the record unknown and offer the official contact page instead. Do not generate guessed personal addresses or bypass website restrictions.

Verification pipeline: normalize and deduplicate addresses → syntax check → optional DNS MX lookup → classify domain mail routing → verify attribution against the published source. DNS cannot prove that an individual mailbox exists or will accept a message. An independent verifier could improve coverage if authorized and available, but should not be represented as conclusive. Avoid SMTP probing and unsolicited test sends.

Real sample: the dataset includes three distinct publicly published professional contact addresses: Infinity's founder-team alias, Kaagaz's careers inbox and Fieldproxy's founder inquiry address, with source links. All three passed syntax checks; six founder records have a contact channel, while 35 records have no collected contact. Shared inboxes are deduplicated, and generic careers inboxes are not represented as direct founder addresses. MX and actual mailbox deliverability remain unverified; the audit utility supports MX checks when DNS access is available. No real founder was emailed.

Estimate for 1,000 founder records (illustrative planning assumptions, not observed results or vendor quotes):
- Public-source discovery and basic attribution: 3 minutes/founder × 1,000 = 50 hours.
- Review and quality audit: 1 minute/founder × 1,000 = 16.7 hours.
- Labor assumption: ₹200/hour; 66.7 hours × ₹200 ≈ ₹13,333.
- Syntax/DNS software fees: ₹0 using open-source code and existing internet connectivity; hosting/network marginal cost excluded.
- Estimated labor-inclusive cost: approximately ₹13,333 per 1,000 attempted profiles, not 1,000 verified mailboxes. At an illustrative 40% public-contact coverage, cost per collected contact would be roughly ₹33.33. Measure actual coverage and time on a pilot before extrapolating.

## Matching and personalisation
The extractor produces editable facts from resume text: name, education, experience, recognized skills, interests and project evidence. It uses bounded keyword and line matching rather than inventing facts. The candidate explicitly confirms and saves the profile.

The ranker normalizes related technical skills (e.g. Node.js implies backend/API relevance). Scores equal 12 points per skill overlap + 7 per stated interest overlap + 8 for preferred city + 18 per exact education or employer keyword match, capped at 100. Exact keyword matches are prompts to confirm, not proof of common attendance or employment. Results are sorted deterministically, with source evidence and readable reasons. This is a heuristic relevance score, not a prediction of hiring likelihood.

Drafts combine the user's approved name, goal, relevant skills and project evidence with a sourced company description. Optional local Qwen rewriting is instructed to preserve facts and avoid invented claims. The user can edit and must approve before even a test capture. Template mode provides a predictable, auditable fallback, and the UI identifies whether a model actually ran. Education or employment connections are not automatically asserted in a draft.

## Tools and AI used
ChatGPT/Codex-assisted development was used to interpret the brief, design the architecture, generate initial code, curate public source records and write tests and documentation. The candidate should review, customize and explain this work accurately; the document is a draft, not a claim of independently performed work.

Runtime tools: Python standard library, SQLite, vanilla JavaScript, CSS, optional pypdf for PDF extraction, optional dnspython for MX checks and optional Ollama with Qwen2.5:1.5b (Apache 2.0; model documentation https://ollama.com/library/qwen2.5:1.5b). No paid API or API key is required. The local model is not bundled with the project. The candidate reports successfully installing Qwen locally and testing generation in ReachPilot. The deterministic implementation and model-unavailable fallback were tested in the development environment.

## Tech stack and architecture
The client is a responsive vanilla JS web app. The backend exposes JSON endpoints for profile extraction and saving, ranking, draft generation, test capture and outreach persistence. Python handles MIME creation and optional SSL SMTP. The SQLite store keeps browser-session-specific profiles and outreach records; the founder dataset is source-backed JSON.

The separation between engine, API, persistent data, and UI makes ranking and message generation independently testable. Eight automated tests passed, including one full HTTP workflow with session isolation, approval guard, MIME capture and persistence. JavaScript syntax passed. Browser rendering could not be tested in the development environment, but the candidate reports successfully completing the workflow on her laptop, including profile extraction, founder matching, AI drafting, outreach tracking, and receipt of a real self-addressed Gmail test.

## Costs
Local mode costs ₹0 in software and API fees, excluding the existing computer, electricity and internet. The optional local Qwen 1.5B quantized model is approximately 986 MB and runs on the user's own hardware, so the marginal API charge is zero. pypdf and SQLite have no usage charges.

At scale, costs depend on workload. As an illustrative budget, if a hosted CPU instance costs ₹1,500/month and a database costs ₹500/month, infrastructure would be ₹2,000/month before AI compute, email verification and maintenance. For 10,000 monthly drafts that is ₹0.20 per draft in allocated baseline infrastructure, not a full production cost. Benchmark tokens, latency and model throughput before choosing GPU or CPU hosting; add the measured acquisition and verification costs from the previous section.

## Limitations and trade-offs
The database is intentionally small; names, roles and facts need periodic verification. The pilot has three publicly sourced professional contact channels, not a set of verified direct mailboxes. Ranking uses editorial tags and exact terms rather than embeddings. PDF extraction works with text-based PDFs, not scanned documents without OCR. The local LLM may hallucinate or be unavailable; drafts must be reviewed. Actual SMTP delivery requires the candidate’s own credentials; the candidate reports a successful self-addressed Gmail inbox test. No real founders were contacted. Test capture is not delivery. Outreach statuses are manually updated, not inferred from inbox events.

The HTTP server is suited to a local demo, not production hosting. No full authentication, inbound email sync, bounce tracking, automated campaigns or follow-up scheduling. These are deliberate scope cuts, not hidden features.

## Beyond the product
Focus on quality of conversations rather than volume. Add evidence provenance at the sentence level, candidate-confirmed shared background, a semantic retrieval model with interpretable feature weights, public-source refresh and duplicate detection. Introduce consent-aware contact channels and suppression lists, user-controlled follow-up reminders, inbox integration with least-privilege permissions, and explicit human approval before sending.

Scale through API authentication, PostgreSQL, a background queue for ingestion/model jobs, encrypted secret handling, rate limiting and monitoring. Build an evaluation dataset of candidate/founder pairs and measure relevance precision at K, factual error rate, edit distance, contact-source coverage and time saved. Real reply rate should be evaluated with consent and small pilots, not simulated as observed evidence.
