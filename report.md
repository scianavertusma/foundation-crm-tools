# Foundation CRM pipeline report

This small sample contains **52 engagements**. Rates are illustrative rather than conclusive.

## 1. Data health

People records reviewed: **25**.

- Missing email: **4** (Isaac Tembo, Jean-Pierre Louis, Joseph Nguyen, Kofi Asante).
- No recorded nominator: **0** (none). Both People nominator fields must be blank.
- Possible duplicate name pairs: **0**.

The duplicate check ignores case, accents, punctuation, and extra spaces. It flags matching normalized names or matching last tokens and first initials. These are review candidates. The check can miss other spelling variants and does not merge records.

## 2. Funnel analysis

Status columns count each engagement once, at its latest status. Both inactive reasons are grouped under Inactive. The conversion estimates assume each active status implies reaching every earlier active stage. Inactive engagements are excluded from the conversion calculations because their earlier stages are unknown. The export cannot establish whether every applicant was formally nominated.

- **Nominated → Applicant** divides Applicant + Awarded by Nominated + Expression of Interest + Applicant + Awarded.
- **Applicant → Awarded** divides Awarded by Applicant + Awarded.
- **N/A** indicates a zero denominator.

| Program | Nominated | Expression of Interest | Applicant | Awarded | Inactive | Nominated → Applicant | Applicant → Awarded |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Catalyst Seed Fund | 2 | 4 | 13 | 4 | 3 | 73.9% (17/23) | 23.5% (4/17) |
| Harbor Light Prize | 6 | 1 | 6 | 4 | 0 | 58.8% (10/17) | 40.0% (4/10) |
| Neighborhood Leaders Fellowship | 0 | 1 | 6 | 1 | 1 | 87.5% (7/8) | 14.3% (1/7) |

## 3. Nominator analysis

Award rate divides awarded engagements by all engagements in the group, including Inactive. One person can earn awards in multiple engagements. Groups are sorted by awarded engagements, with ties sorted alphabetically.

Nominator uses the engagement-level Nominated By field. Blank values are shown under Unknown. The People export records one nomination source per person, so each engagement inherits that source through an exact Person-to-Name match after trimming whitespace. Blank sources and unmatched or ambiguous names fall under Unknown. This attribution may miss changes in source across programs or years.

### Nominated By

| Nominated By | Awarded | Engagements | Award rate |
| --- | --- | --- | --- |
| Unknown | 5 | 29 | 17.2% (5/29) |
| A. Patel (board) | 1 | 2 | 50.0% (1/2) |
| Climate Funders Circle | 1 | 2 | 50.0% (1/2) |
| East Africa Health Alliance | 1 | 2 | 50.0% (1/2) |
| J. Morales (board) | 1 | 2 | 50.0% (1/2) |
| Bogotá Food Bank | 0 | 1 | 0.0% (0/1) |
| D. Reyes (past awardee) | 0 | 2 | 0.0% (0/2) |
| Detroit Food Policy Council | 0 | 1 | 0.0% (0/1) |
| Flatbush Partners Collective | 0 | 1 | 0.0% (0/1) |
| G. Wanjiru (past awardee) | 0 | 1 | 0.0% (0/1) |
| Haiti Innovation Hub | 0 | 2 | 0.0% (0/2) |
| Lagos Education Network | 0 | 2 | 0.0% (0/2) |
| Latin America Ed Funders | 0 | 1 | 0.0% (0/1) |
| North Africa Women's Network | 0 | 2 | 0.0% (0/2) |
| S. Mensah (applicant) | 0 | 1 | 0.0% (0/1) |
| Southern Africa Health Forum | 0 | 1 | 0.0% (0/1) |

### Nomination Source

| Nomination Source | Awarded | Engagements | Award rate |
| --- | --- | --- | --- |
| Board Referral | 3 | 9 | 33.3% (3/9) |
| Open Call | 2 | 12 | 16.7% (2/12) |
| Partner Nomination | 2 | 17 | 11.8% (2/17) |
| Past Awardee Referral | 2 | 7 | 28.6% (2/7) |
| Staff Scouting | 0 | 7 | 0.0% (0/7) |
