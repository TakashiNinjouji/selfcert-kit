# M4 OpenChain checklist correspondence

The English OpenChain self-certification checklists were retrieved from the
commit in [SOURCES](https://github.com/TakashiNinjouji/selfcert-example/blob/main/compliance/SOURCES.md) on 2026-12-02 JST. Both say
**Generation 2, Version 1, 2025-08-18**. The sections and question numbers below
are checklist locators. Numbers count checkbox prompts from the start of each
document. They correspond to the `checklistOrdinal` in the
[kit Guidance Catalog](https://github.com/TakashiNinjouji/selfcert-kit/blob/main/guidance/openchain-guidance-catalog.json).

- ISO/IEC 5230:2020, SHA-256 `01b6d746897974b2f4c90f0d4a1d0b607d92696df2aedb58ef55b97c09970152`. [Pinned OpenChain checklist](https://github.com/OpenChain-Project/Reference-Material/blob/53c2d2122f3cede7668917e65ff194db77c26a0c/OpenChain-Standards-Self-Certification/Checklist/ISO-IEC-5230/en/iso-5230-2020-Self-Certification-Checklist.md)
- ISO/IEC 18974:2023, SHA-256 `b73eb08b59791ff01c26983b07034a95e4327192aced8bf0221d2069b34f4c0c`. [Pinned OpenChain checklist](https://github.com/OpenChain-Project/Reference-Material/blob/53c2d2122f3cede7668917e65ff194db77c26a0c/OpenChain-Standards-Self-Certification/Checklist/ISO-IEC-18974/en/iso-18974-2023-Self-Certification-Checklist.md)

**Match** means the local entry addresses the same subject. **Gap** highlights
an omitted or weaker condition in the local summary, instruction or evidence.
**Scope** requires an explicit boundary or applicability decision. The evidence
and checks in these tables describe what a future evaluation would need.
All 69 local review decisions remain `pending`.

All official questions have one distinct local entry in the same order. No
unmapped or duplicated official questions were found. Shared evidence serves
distinct questions. For example, ISO/IEC 5230 items 03, 15 and 18 address role
design, actual staffing assignments and the assignment procedure respectively.
ISO/IEC 18974 items 03, 05, 26 and 29 distinguish role design, the roster,
supporting functions and the procedure. Across the two standards, shared records
must cover the separate license compliance and security assurance scopes.
The binary procedure, post-release monitoring, notification and risk disclosure
conditions still need maintainer scope decisions.

## ISO/IEC 5230

| Checklist section and question | Local ID | Correspondence | Evidence needed | Machine checks | Human review |
| --- | --- | --- | --- | --- | --- |
| 1, Q01 | `OC-5230-01` | Match | Versioned supplied-software license policy | Locate policy and revision | Confirm policy applies to the program scope |
| 1, Q02 | `OC-5230-02` | Gap: instruction checks notices, while the question asks for a documented communication procedure | Communication procedure and onboarding records | Check links and roster coverage | Confirm who receives policy notices and when |
| 1, Q03 | `OC-5230-03` | Match | Role and responsibility matrix | Check duties have role IDs | Confirm roles cover program effectiveness |
| 1, Q04 | `OC-5230-04` | Match | Competence criteria per role | Match criteria to role IDs | Judge suitability of the criteria |
| 1, Q05 | `OC-5230-05` | Match | Dated individual assessment against role criteria | Check assessments cover the roster | Judge demonstrated competence |
| 1, Q06 | `OC-5230-06` | Match | Participant acknowledgment of policy and location | Match acknowledgments to roster | Confirm awareness of the current policy and location |
| 1, Q07 | `OC-5230-07` | Match | Acknowledgments of applicable objectives | Check roster and objective references | Confirm understanding of objectives |
| 1, Q08 | `OC-5230-08` | Match | Acknowledgments of expected contributions | Check roster and acknowledgment fields | Confirm understanding of duties |
| 1, Q09 | `OC-5230-09` | Match | Acknowledgments of consequences | Check roster and acknowledgment fields | Confirm understanding of consequences |
| 1, Q10 | `OC-5230-10` | Match | Procedure and dated scope-change decision | Check policy references and revision history | Confirm how limits and changes are decided |
| 1, Q11 | `OC-5230-11` | Scope: source wording needs reconciliation with the proposed binary scope | Versioned scope statement and exclusions | Compare listed variants with build and release metadata | Approve boundaries and applicability |
| 1, Q12 | `OC-5230-12` | Gap: review of texts does not explicitly require a written review and recording procedure | License procedure, original terms and decision record | Check lockfile coverage and license IDs | Assess obligations, restrictions, rights and license choice |
| 2, Q13 | `OC-5230-13` | Match | Published public contact and test record | Check link and dated test record | Confirm any third party can inquire and reach a responder |
| 2, Q14 | `OC-5230-14` | Match | Response procedure and worked example | Check documented routing and references | Assess timeliness, escalation and closure |
| 2, Q15 | `OC-5230-15` | Match | Current staff or function assignments | Check assigned parties against role IDs | Confirm actual staffing separately from role design in item 03 |
| 2, Q16 | `OC-5230-16` | Match | Resourcing record for staff and funding | Check ownership and review date | Assess adequacy of staffing and funds |
| 2, Q17 | `OC-5230-17` | Scope: the bar association route is one candidate | Identified legal expertise and access route | Check record and dated contact reference | Confirm actual access for internal and external issues |
| 2, Q18 | `OC-5230-18` | Match | Documented responsibility and escalation procedure | Check referenced roles are defined | Confirm assignment and handoff work in practice |
| 2, Q19 | `OC-5230-19` | Match | Remediation procedure and case or exercise | Check case state and closure evidence references | Assess review, correction and closure authority |
| 3, Q20 | `OC-5230-20` | Gap: explicitly cover identification and tracking for each supplied release | Versioned component intake, tracking, approval and archive procedure | Check lifecycle stages and archive links | Confirm procedure covers the release boundary |
| 3, Q21 | `OC-5230-21` | Gap: release inventory alone does not show the procedure was followed | Actual component, approval and archive records per release | Reconcile SBOM, lockfile and archive hashes | Confirm provenance, completeness and procedure execution |
| 3, Q22 | `OC-5230-22` | Scope: resolve applicability if no binary is supplied | Binary delivery procedure and scoped obligations | Inspect candidate contents and inventory when available | Judge sufficiency and scope, including conditional procedures |
| 3, Q23 | `OC-5230-23` | Match | Source delivery procedure and materials list | Check actual source package contents when available | Confirm procedure covers source distribution obligations |
| 3, Q24 | `OC-5230-24` | Match | Integration review procedure and example | Check recorded integration and dependency links | Determine obligations triggered by integration or linkage |
| 3, Q25 | `OC-5230-25` | Gap: detection is only part of the inclusion procedure | Modification procedure, patches and retained notices | Compare upstream revision with local diff | Review terms, changes and notices for modified code |
| 3, Q26 | `OC-5230-26` | Gap: license selection alone misses interactions and disposition | Incompatibility procedure, interaction record and disposition | Flag declared combinations for review | Determine whether interacting terms conflict and approve treatment |
| 3, Q27 | `OC-5230-27` | Match | Attribution procedure and notices for delivery | Compare inventoried components and notice files | Judge adequacy of license-specific attribution |
| 4, Q28 | `OC-5230-28` | Match | Artifact preparation and delivery procedure with sample manifest | Inspect files and verify digests when available | Confirm recipients receive the required materials |
| 4, Q29 | `OC-5230-29` | Gap: instruction omits the longer of last-offer-based and license-required retention | Retention procedure, last offer evidence and applicable periods | Check dates, computed expiry and retrieval | Decide applicable license periods and validate retention basis |
| 5, Q30 | `OC-5230-30` | Match | Versioned upstream contribution policy | Locate published policy and revision | Confirm scope and authorization |
| 5, Q31 | `OC-5230-31` | Match | Contribution procedure and approval record | Check approval references and contribution records | Judge rights and approval process |
| 5, Q32 | `OC-5230-32` | Gap: awareness alone misses the documented process for informing all participants | Awareness procedure and roster acknowledgments | Check acknowledgment coverage and versions | Confirm the procedure reaches all participants |
| 6, Q33 | `OC-5230-33` | Scope: affirmation needs evidence for all requirements | Approved evidence index and dated affirmation | Check completeness, dates and digest references | Review sufficiency and authority |
| 6, Q34 | `OC-5230-34` | Gap: next review date alone does not prove periodic review | Latest actual review and next due date | Check elapsed time at evaluation date, as for `OC-18974-35` | Confirm substance and scope of completed reviews and that they recur |

## ISO/IEC 18974

| Checklist section and question | Local ID | Correspondence | Evidence needed | Machine checks | Human review |
| --- | --- | --- | --- | --- | --- |
| 4.1.1, Q01 | `OC-18974-01` | Match | Versioned assurance policy for supplied software | Locate policy and check scope reference | Confirm coverage of supplied software |
| 4.1.1, Q02 | `OC-18974-02` | Gap: proof of communication must be paired with a documented procedure | Communication procedure and participant acknowledgments | Check roster coverage and version links | Confirm documented process reaches all participants |
| 4.1.2, Q03 | `OC-18974-03` | Match | Roles and security responsibility matrix | Check defined role IDs and duty references | Confirm coverage and effectiveness of roles |
| 4.1.2, Q04 | `OC-18974-04` | Match | Competence criteria per security role | Check each role has criteria | Judge whether criteria suit duties |
| 4.1.2, Q05 | `OC-18974-05` | Match | Current participant roster linked to roles | Check roster and assignment references | Confirm actual participants and assignments |
| 4.1.2, Q06 | `OC-18974-06` | Match | Dated individual competence assessments | Check coverage and criteria references | Judge practical competence |
| 4.1.2, Q07 | `OC-18974-07` | Match | Process for recording reviews and changes, with dated history | Check dates and revision links | Confirm process records changes and rationale |
| 4.1.2, Q08 | `OC-18974-08` | Gap: alignment review needs a repeatable verification method | Method and record comparing practices and assignments | Compare process revisions and role references | Judge actual alignment with current practices and staff |
| 4.1.3, Q09 | `OC-18974-09` | Gap: explicitly check participants know where to find the policy | Current policy link and participant acknowledgments | Check link and roster coverage | Confirm participants know how to find it |
| 4.1.3, Q10 | `OC-18974-10` | Match | Participant objective acknowledgments | Check roster and objective versions | Confirm understanding of relevant objectives |
| 4.1.3, Q11 | `OC-18974-11` | Match | Expected contributions and acknowledgments | Check roster and duty references | Confirm participants understand expectations |
| 4.1.3, Q12 | `OC-18974-12` | Match | Consequence acknowledgments | Check roster and record coverage | Confirm understanding of consequences |
| 4.1.4, Q13 | `OC-18974-13` | Match | Written program scope and limits | Compare scope with release variants | Approve scope and exclusions |
| 4.1.4, Q14 | `OC-18974-14` | Match | Metrics definitions with data and cadence | Validate formulas and time series inputs | Decide whether metrics measure performance |
| 4.1.4, Q15 | `OC-18974-15` | Gap: record each review, update or audit and its resulting action | Dated event register and improvement evidence | Check event coverage and action references | Judge whether changes demonstrate improvement |
| 4.1.5, Q16 | `OC-18974-16` | Scope: local source and CI wording may omit supplied binary threats | Threat identification method and versioned threat model | Compare releases, assets and threat references | Review structural and technical threat coverage |
| 4.1.5, Q17 | `OC-18974-17` | Match | Detection method, advisory snapshots and scan records | Match scans, advisory snapshot and versions to scope. [Development evidence check](https://github.com/self-assessment-automation/lab/blob/main/milestones/M4-VULNERABILITY-DETECTION.md) | Assess coverage and known blind spots |
| 4.1.5, Q18 | `OC-18974-18` | Match | Triage and follow-up method with case evidence | Check status transitions and dates | Evaluate severity, actions and escalation |
| 4.1.5, Q19 | `OC-18974-19` | Scope: notification to a customer base when warranted | Notification criteria, audience and case records | Check trigger and dispatch timestamps when applicable | Decide when notice is warranted and who receives it |
| 4.1.5, Q20 | `OC-18974-20` | Scope: define universe of supplied versions after release | Monitoring method, release list and recurring advisory runs | Match scheduled scans to inventory and dates | Confirm supported scope and treatment of older releases |
| 4.1.5, Q21 | `OC-18974-21` | Scope: cover repeated testing for all supplied software | Test strategy, repeated run history and exact subjects | Verify run cadence, digests and variant coverage | Assess security relevance of tests and scope |
| 4.1.5, Q22 | `OC-18974-22` | Match | Risk treatment method, decisions and release gate logs | Check open-risk handling and decision links | Judge adequacy of treatments before release |
| 4.1.5, Q23 | `OC-18974-23` | Scope: specify when third-party export is appropriate | Export procedure, example and recipient criteria | Validate report shape and redaction rules where defined | Approve appropriate audience, content and confidentiality |
| 4.2.1, Q24 | `OC-18974-24` | Gap: explicitly cover known and newly discovered issues | Monitored public channel and controlled test record | Check published endpoint and test timestamps | Confirm access, monitoring and both inquiry types |
| 4.2.1, Q25 | `OC-18974-25` | Gap: name both third-party inquiry categories in response scope | Documented response procedure and exercises | Check routing and escalation references | Assess confidential response for both categories |
| 4.2.2, Q26 | `OC-18974-26` | Match | Named people, groups or functions with assignments | Match role IDs to parties | Confirm actual support distinct from role design and roster |
| 4.2.2, Q27 | `OC-18974-27` | Gap: instruction mentions resources without explicit funding | Staffing and funding evidence | Check dated resource allocation records | Judge adequacy of both staff and funding |
| 4.2.2, Q28 | `OC-18974-28` | Match | Expertise roster and availability or escalation record | Check skills and dated contact evidence | Confirm available expertise for known vulnerabilities |
| 4.2.2, Q29 | `OC-18974-29` | Match | Documented assignment procedure and examples | Check role references and handoffs | Judge scope and ownership of security responsibilities |
| 4.3.1, Q30 | `OC-18974-30` | Scope: continuous recording and archive for full supplied lifecycle | Lifecycle inventory procedure, full archive and change records | Reconcile SBOM snapshots and archive digests | Confirm archives cover supplied OSS throughout the lifecycle |
| 4.3.1, Q31 | `OC-18974-31` | Gap: inventory existence alone does not show procedure execution | Dated component change and archive records | Compare versions, hashes and release IDs | Review actual execution of lifecycle procedure |
| 4.3.2, Q32 | `OC-18974-32` | Gap: generic resolution workflow should explicitly cover detection for supplied OSS | Documented detection and resolution procedure | Check detection inputs, routing and action links | Assess applicability to supplied OSS components |
| 4.3.2, Q33 | `OC-18974-33` | Match | Vulnerability records with actions or explicit no-action decisions | Link advisories, components and dispositions | Judge whether actions or no-action rationales are adequate |
| 4.4.1, Q34 | `OC-18974-34` | Scope: affirmation needs evidence for all requirements | Approved evidence index and dated affirmation | Check coverage and record references | Review sufficiency and authority |
| 4.4.2, Q35 | `OC-18974-35` | Gap: next date alone does not prove review within last 18 months | Latest actual review and referenced evidence | Check elapsed time at evaluation date | Confirm completed review covered this standard |
