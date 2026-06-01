# Halla Health Intended Use and Classification Determination

Status: draft controlled document for human regulatory review
Owner: Regulatory / Product
Applies to: hh-app, hh-llm, hh-studio, hh-infra, hh-wallet
Jurisdictions: India, United States FDA, European Union MDR
Effective date: TBD
Decision record: TBD

## 1. Purpose

This document records the first-pass intended-use statement and software classification determination for the Halla Health product family. It decides which bounded-context projects require full medical-device software treatment and which projects are supporting software under the controlled quality system.

This is a working determination, not legal or notified-body advice. Human regulatory approval is required before requirements freeze, validation planning, or market submission.

## 2. Source Basis

- FDA, "How to Determine if Your Product is a Medical Device"
  https://www.fda.gov/medicaldevices/deviceregulationandguidance/overview/classifyyourdevice/ucm051512.htm
- FDA, "Policy for Device Software Functions and Mobile Medical Applications", September 2022
  https://www.fda.gov/regulatory-information/search-fda-guidance-documents/policy-device-software-functions-and-mobile-medical-applications
- FDA, "Clinical Decision Support Software" final guidance / FAQ
  https://www.fda.gov/medical-devices/software-medical-device-samd/clinical-decision-support-software-frequently-asked-questions-faqs
- Regulation (EU) 2017/745 on medical devices
  https://eur-lex.europa.eu/eli/reg/2017/745/oj
- MDCG 2019-11 rev.1, "Qualification and classification of software", June 2025
  https://health.ec.europa.eu/latest-updates/update-mdcg-2019-11-rev1-qualification-and-classification-software-regulation-eu-2017745-and-2025-06-17_en
- CDSCO, Medical Devices and Diagnostics, including Medical Devices Rules, 2017 and software classification references
  https://www.cdsco.gov.in/opencms/opencms/en/Medical-Device-Diagnostics/

## 3. Working Intended Use

Halla Health is intended to provide digital health support by collecting user-provided health, context, and preference data; generating personalized health education, care-navigation, and decision-support outputs; and supporting authorized care or operations users in reviewing, configuring, and monitoring those outputs.

The software is not intended to autonomously diagnose, prescribe, treat, or replace qualified clinical judgment unless a later approved intended-use revision explicitly adds those claims.

Any claim that the product prevents, diagnoses, monitors, predicts, prognoses, treats, alleviates, compensates for, or mitigates disease or injury moves the affected function into medical device software scope for all three jurisdictions.

## 4. Classification Principles

Use one controlled spine with jurisdiction-specific projections:

- FDA: classify by intended use and by whether each software function meets the device definition and is the focus of FDA oversight. CDS exclusions require independent reviewability by the intended user; opaque patient-facing or LLM-driven recommendations should not be assumed excluded.
- EU MDR: software with a medical purpose qualifies as medical device software. Rule 11 is the primary software classification rule when software provides information used for diagnostic or therapeutic decisions.
- India: classify under the Medical Devices Rules, 2017 risk classes and CDSCO software classification route. Until product-specific CDSCO confirmation is obtained, build to the stricter FDA/EU side.

Internal engineering default: if a software failure could contribute to serious injury, treat the affected software item and its risk controls as IEC 62304 Class C for the de-risk spike.

## 5. Per-Project Determination

| Project | Function | Draft regulatory treatment | Rationale |
| --- | --- | --- | --- |
| hh-app | User-facing health experience and output delivery | Full SaMD / medical-device software treatment when outputs make medical-purpose claims or influence user care decisions | Patient-facing outputs may affect health decisions and are unlikely to satisfy independent-review CDS assumptions. |
| hh-llm | LLM extraction, reasoning, generation, safety filters, and evaluator stack | Full medical-device software treatment as a software item supporting hh-app medical functions | Model behavior can directly affect regulated outputs, risk controls, and verification evidence. |
| hh-studio | Content, prompt, policy, rules, review, and configuration workspace | Controlled supporting software; full treatment for configuration paths that change regulated behavior | If studio changes prompts/rules/content used by hh-app or hh-llm, it becomes part of the controlled production and risk-control pathway. |
| hh-infra | Deployment, identity, observability, security, data stores, CI/CD | Supporting software under QMS, cybersecurity, validation, configuration management, and SOUP controls | Not medical device software by intended use alone, but failures can affect availability, integrity, privacy, and released regulated behavior. |
| hh-wallet | Identity, consent, payments, entitlements, records, or data exchange | Supporting software unless it makes or gates medical decisions | Treat as privacy/security critical. Escalate to full treatment if it controls access to safety-critical care workflows or clinical outputs. |

## 6. Jurisdiction Projection

| Jurisdiction | Draft position | Immediate action |
| --- | --- | --- |
| FDA | hh-app and hh-llm likely contain device software functions if medical-purpose claims are retained. Documentation level should be enhanced when failure could cause serious injury. | Run FDA device-function and CDS decision analysis per function before requirements freeze. |
| EU MDR | hh-app/hh-llm likely qualify as medical device software when they provide information used for diagnosis, treatment, prevention, prediction, prognosis, monitoring, or alleviation. Rule 11 likely applies. | Draft Rule 11 rationale per function; assume at least Class IIa for diagnostic/therapeutic decision information unless risk analysis justifies otherwise. |
| India | Likely regulated if intended medical-purpose software falls within CDSCO medical software classification. | Map to CDSCO risk class A/B/C/D after intended-use claims are frozen; use stricter EU/FDA controls meanwhile. |

## 7. Controlled Requirement Origin Rule

Every controlled requirement must carry exactly one origin:

- `origin: user-need` with `origin_ref: UN-*`
- `origin: risk-derived` with `origin_ref: HAZ-*` or `RISK-*`
- `origin: regulatory` with `origin_ref: GSPR-*`

Acceptance criteria must link to verification or validation evidence. The trace proves linkage only; adequacy remains a human gate decision.

## 8. First De-Risk Spike

Before expanding the toolchain, run one real Class C path end to end:

- one user-need requirement from intended use to AC to Allure-tagged verification
- one risk-derived requirement from HAZ/RISK to risk control to AC to Allure-tagged verification
- one human review record judging whether the evidence is defensible
- measured human effort in hours for authoring, review, correction, and approval

Go/no-go criterion: if the review burden is higher than the team can sustain, stop expanding automation and narrow the regulated claims.

## 9. Open Questions

- Which exact medical claims will be made in labeling, onboarding, app copy, and clinician-facing materials?
- Are outputs educational, navigational, triage-like, diagnostic, therapeutic, or monitoring outputs?
- Can intended professional users independently review the basis of recommendations, or are outputs opaque/model-dependent?
- What is the maximum credible harm from an incorrect, missing, delayed, or hallucinated output?
- Which prompts, rules, datasets, and model versions are risk controls or verification evidence?
- Which hh-studio configuration changes require formal change control before release?
- Is hh-wallet only identity/consent/payment support, or can it alter access to safety-critical outputs?

## 10. Current Determination

Proceed as if hh-app and hh-llm are in regulated medical-device software scope. Treat hh-studio, hh-infra, and hh-wallet as controlled supporting software, escalating any safety-impacting workflow or configuration path into full design-control and 62304 treatment.

This conservative determination can be relaxed only after intended-use claims, user population, clinical workflow, risk analysis, and jurisdiction-specific classification rationales are approved by the human regulatory owner.
