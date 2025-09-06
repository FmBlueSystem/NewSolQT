# Prompt Tuning Matrix (Historically‑Accurate Genre AI)

This table centralizes every prompt block we use so you can propose edits safely. Use the columns “Proposed Change” and “Rationale”. Keep JSON constraints intact (valid JSON only, no prose in model output).

| Component | Key/Section | Current Summary | Proposed Change | Rationale | Impact (Low/Med/High) | Owner | Status |
|---|---|---|---|---|---|---|---|
| System | Role | Historically‑accurate analyst; JSON‑only; strict chronology |  |  |  |  | Open |
| System | Constraints | Floats 0.00–1.00, null for N/A, ≥3 items in lists |  |  |  |  | Open |
| Temporal Rules | Rules 1–5 | Never assign future genres; decade blocks limits |  |  |  |  | Open |
| Timeline | GENRE_TIMELINE | First‑availability years for genres (e.g., Disco 1973, House 1985) |  |  |  |  | Open |
| Authentic Terms | AUTHENTIC_GENRE_TERMS 70s | Primary: Disco/Funk/Soul/…; Sub: Euro/Philly/Munich/Space Disco |  |  |  |  | Open |
| Authentic Terms | AUTHENTIC_GENRE_TERMS 80s | Primary: Pop/Rock/R&B/Hip‑Hop/House/Techno (year‑gated); Sub: Italo, Hi‑NRG, Freestyle… |  |  |  |  | Open |
| Authentic Terms | AUTHENTIC_GENRE_TERMS 90s | Primary: House/Techno/Trance/DnB; Sub: Deep/Tech/Prog House, Jungle, UKG… |  |  |  |  | Open |
| Historical Subgenres | 70s | Disco→ Philadelphia/Munich/Euro/Space Disco; Funk→ P‑Funk/Jazz‑Funk |  |  |  |  | Open |
| Historical Subgenres | 80s | House→ Chicago/Garage/Acid; Synthpop→ New Romantic/Darkwave |  |  |  |  | Open |
| Historical Subgenres | 90s | House→ Deep/Tech/Prog/Tribal; Techno→ Minimal/Hard/Acid |  |  |  |  | Open |
| Period Mood | 70s | Energy: groovy/funky/mellow…; Atmosphere: cosmic/sensual… |  |  |  |  | Open |
| Period Mood | 80s | Energy: synthetic/robotic…; Atmosphere: neon/romantic… |  |  |  |  | Open |
| Period Mood | 90s | Energy: euphoric/underground/rave; Atmosphere: warehouse/tribal… |  |  |  |  | Open |
| Period Mood | 2000s | Energy: minimal/electro/blog house; Atmosphere: digital/nostalgic… |  |  |  |  | Open |
| Lyrical Context | 70s | Themes: disco liberation, love & dancing…; Refs: Studio 54… |  |  |  |  | Open |
| Lyrical Context | 80s | Themes: material world, cold war anxiety…; Refs: MTV/Walkman… |  |  |  |  | Open |
| Lyrical Context | 90s | Themes: PLUR, rave culture…; Refs: warehouse parties… |  |  |  |  | Open |
| Output Schema | Classification | { classification, temporal_validation } JSON only |  |  |  |  | Open |
| Output Schema | Mood/Lyrics | Use period vocabulary; no modern slang before its time |  |  |  |  | Open |
| Normalizations | Mapping | Pop Disco→Disco; Dance Pop→Dance; rnb→R&B; Soft rock→Soft Rock |  |  |  |  | Open |

Notes
- Keep the model output strictly as JSON. The table above is only for human‑readable review.
- If you change taxonomy or rules, reflect them in both: prompt text and normalization maps in code.
- See also: `PR/prompt-tuning-matrix.csv` for spreadsheet editing.

## Review Checklist
- Does each decade forbid terms that didn’t exist yet?
- Do mood/lyrics descriptors fit the period?
- Are examples guiding the model away from retrospective labels?
- Do normalizations mirror the taxonomy (e.g., “Pop Disco” never as primary)?

