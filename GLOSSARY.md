# Domain Glossary — Serbian Public Procurement Intelligence

Pure domain vocabulary shared across specifications, data models, APIs, dashboards, and documentation. Implementation details belong in `docs/architecture.md` and `docs/data-model.md`, not here.

---

| Canonical English Term | Serbian Official Term (Latin / Cyrillic) | Definition |
|------------------------|------------------------------------------|------------|
| **Public Procurement** | Javna nabavka / Јавна набавка | Acquisition of goods, works, or services by a contracting authority through a statutory public contract or framework agreement. |
| **Procurement Procedure** | Postupak javne nabavke / Поступак јавне набавке | The end-to-end formal process (open, restricted, negotiated, etc.) from initial notice publication through award, contract signing, or cancellation. |
| **Contracting Authority** | Naručilac / Наручилац | A public body, state enterprise, municipality, utility, or other entity legally obligated to conduct public procurements under Serbian law. |
| **Economic Operator** | Privredni subjekat / Привредни субјекат | Any business entity, entrepreneur, or consortium eligible to supply goods, works, or services in public procurement. |
| **Bidder / Tenderer** | Ponuđač / Понуђач | An economic operator that submits an offer (bid) in a specific procurement procedure or lot. |
| **Joint Bid / Consortium** | Zajednička ponuda / Grupa ponuđača | A single offer submitted collectively by two or more economic operators, typically designating a lead member (*nosilac posla*). |
| **Subcontractor** | Podizvođač / Подизвођач | An economic operator engaged by a bidder/contractor to perform a defined share of a public contract. |
| **Notice** | Oglas (o javnoj nabavci) / Оглас | An official published announcement in a procedure lifecycle (e.g., call for tenders, prior information notice, corrigendum, award notice, cancellation notice). |
| **Lot** | Partija / Партија | A discrete, separately biddable and awardable subdivision of a procurement procedure. A procedure may have one undivided scope or multiple lots. |
| **Amendment / Corrigendum** | Izmena / Ispravka / Измена / Исправка | An official modification to a published notice, deadline, tender specification, or active contract (contract annex / *aneks ugovora*). |
| **Tender Documentation** | Konkursna dokumentacija / Конкурсна документација | The official package of specifications, technical requirements, eligibility criteria, draft contract, and instructions published for bidders. |
| **Offer / Bid** | Ponuda / Понуда | A formal commercial and technical proposal submitted by a bidder (or consortium) for a procurement procedure or lot, including price and validity terms. |
| **Award Decision** | Odluka o dodeli ugovora / Одлука о додели уговора | The formal decision issued by the contracting authority selecting the winning offer(s), rejecting invalid bids, or suspending/canceling the procedure. |
| **Public Procurement Contract** | Ugovor o javnoj nabavci / Уговор о јавној набавци | The legally binding contract executed between a contracting authority and one or more selected suppliers following an award decision. |
| **Framework Agreement** | Okvirni sporazum / Оквирни споразум | An agreement establishing terms governing subsequent individual contracts awarded during a specified period. |
| **CPV / ORN** | Opšti rečnik nabavki (CPV / ORN) | Standardized 8-digit (+ check digit) European/Serbian Common Procurement Vocabulary classifying goods, works, and services. |
| **PIB (Tax ID)** | Poreski identifikacioni broj (ПИБ) | Unique 9-digit Serbian tax identification number (with ISO 7064 Mod 11,10 check digit) assigned to legal entities and entrepreneurs. Primary resolution key alongside MB. |
| **MB (Registration Number)** | Matični broj (Матични број) | Unique 8-digit Serbian Business Registers Agency (APR) company registration number. |
| **Estimated Value** | Procenjena vrednost / Процењена вредност | The contracting authority's pre-award budget estimate for a procurement or lot (typically excluding VAT; basis must be explicitly recorded). |
| **Contracted Value** | Ugovorena vrednost / Уговорена вредност | The actual awarded/signed value of a contract or lot (VAT basis must be explicitly recorded — never assumed). |
| **Single-Bidder Procedure** | Nabavka sa jednom ponudom | A completed procedure or lot that received exactly one valid offer — a widely used, non-accusatory statistical indicator of low competition. |
| **PPO / KJN (formerly UJN)** | Kancelarija za javne nabavke / Uprava za javne nabavke | Serbia's Public Procurement Office responsible for operating the official Public Procurement Portal (`jnportal.ujn.gov.rs`) and publishing official open data. |
| **OCDS** | Open Contracting Data Standard | International open data standard for modeling the full contracting cycle (planning, tender, award, contract, implementation). Target conceptual alignment reference. |
| **Official Codebook** | Šifarnik / Шифарник | Authoritative government reference table defining standardized codes for procedure types, notice types, CPV categories, legal bases, and statuses. |
| **Economic Operators Registry** | Registar ponuđača / Регистар понуђача | Official registry maintained by APR/portal listing economic operators and their statutory eligibility status (where publicly exposed). |

---

## Naming Disambiguation Rules

- Do **not** conflate **Contracting Authority** (*Naručilac*) and **Economic Operator** (*Privredni subjekat*), even when a state-owned enterprise can act in both roles across different procedures. Store them separately or distinguish roles explicitly.
- Do **not** conflate **Procedure** (*Postupak*) with **Notice** (*Oglas*): a single procedure typically produces multiple notices over its lifecycle (call, corrigendum, award, contract, cancellation).
- Do **not** conflate **Award Decision** (*Odluka*) with **Contract** (*Ugovor*): an award decision can precede a delayed contract, be appealed/annulled, or result in no signed contract.
- Do **not** conflate **Estimated Value** (*Procenjena vrednost*) with **Contracted Value** (*Ugovorena vrednost*), and always label VAT inclusion status explicitly.
