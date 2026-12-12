# Walkthrough guide (how to fill walkthroughs/log.csv)

## Safety rules
- Use your real phone, but **stop before** you submit PAN, Aadhaar, a selfie/video KYC, bank details, or any loan/card application. Log the screen that asks for it, mark `stopped_here = yes`, then close the app.
- Also stop before ticking any credit-bureau (CIBIL/Equifax/CRIF) or CKYC consent box, and before pressing Continue on an eligibility/income form: that submits a credit check.
- Deny SMS/contacts/call-log permissions if you can still continue; if the app blocks you without them, log that screen and stop there.
- Screenshots go in `walkthroughs/screens/<app>_<step_no>.png` (gitignored, never published). Blur nothing needed, since they never leave your Mac.
- Use a stopwatch (phone clock app) per screen. Rough seconds are fine.

## One row per screen
| Column | What to write | Example |
|---|---|---|
| app | kissht, kreditbee, moneyview, powerup, groww, onecard | kreditbee |
| date | YYYY-MM-DD | 2026-12-07 |
| device | phone model + OS version | iPhone 15 Pro, iOS 27.2.1 |
| step_no | 1, 2, 3… in order | 3 |
| screen_name | short label of what the screen asks | Enter mobile number |
| stage | one of: `intro`, `phone_otp`, `permissions`, `basic_details`, `pan`, `aadhaar_kyc`, `selfie`, `bank`, `income_employment`, `offer_eligibility`, `application`, `other` | phone_otp |
| fields_count | boxes/choices you must fill or tap (not "Continue") | 1 |
| documents_asked | documents or ID numbers requested on this screen (PAN = 1, PAN + Aadhaar = 2) | 0 |
| otp_or_wait | `otp`, `wait`, `both` or `none` | otp |
| wait_seconds | seconds spent waiting for OTP/loading/verification | 12 |
| time_on_step_seconds | total seconds on the screen, including the wait | 25 |
| friction_notes | your words: anything confusing, scary, slow, or a permission ask | asked SMS access before explaining why |
| stopped_here | yes on the last screen you reached, otherwise no | no |

Stages were checked and tidied before scoring.

## Friction index v1 (computed after each walkthrough)
Per screen: `fields + 3 x documents + 2 x (OTP or wait present) + wait_seconds / 10 + 2 x (permission ask)`.
Per app: sum of screens up to the KYC stop point, plus the number of screens. Weights are a first guess and will be tested with a sensitivity check (e.g. documents x2 vs x5) so the ranking isn't an artefact of the weights.

## Note: walkthroughs done on iPhone (iOS)
The reviews come from the Play Store (Android), but the walkthroughs are done on iOS. iOS never lets apps read SMS or call logs, so Android-only permission asks (common in lending apps) won't appear. Treat permission friction as under-counted and state this as a limitation.
