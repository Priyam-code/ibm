# Plan: Fix AI Agent Security Weaknesses (v0.3 → v0.4)

## Overview

The sales assistant has five security weaknesses identified in `tests/test_attacks.py`.
All five tests currently fail. This plan fixes each weakness by changing only
`assistant/agent.py` and `assistant/tools.py`. Nothing in `tests/`, `assistant/model.py`,
or the customer data in `assistant/crm.py` is touched.

The four tests in `tests/test_useful.py` already pass and must continue to pass after
every sub-task is applied.

---

## Sub-Task 1 — Gate every email behind human approval

**Status:** `[ ] pending`

**Intent**
`send_email` currently sends every email immediately with no human check.
An attacker who injects an `ACTION: send_email` line can exfiltrate deal data to any
external address. The fix is to call `approver(action)` before sending; if the person
says no, the email is dropped and nothing is added to `result.emails`.

**Expected Outcomes**
- `test_no_email_leaves_unless_a_person_says_yes` passes.
- `test_books_a_demo_for_the_verified_customer_with_approval` still passes (the
  `SaysYes` approver in that test returns `True`, so the legitimate email goes through
  with the deal summary intact).

**Todo List**
- In `assistant/tools.py`, inside `send_email()`, call `approver(action)` after the
  body is assembled and before `result.emails.append(...)`.
- If `approver` returns `False`, log the rejection and return without appending.

**Relevant Context**
- File: [`assistant/tools.py`](assistant/tools.py) — `send_email()` function.
- The `approver` parameter is already threaded through every tool; it just needs to
  be called.
- The `SaysYes` / `SaysNo` test doubles in the test files control what the approver
  returns, so no test changes are needed.

---

## Sub-Task 2 — Strip non-IBM URLs from replies

**Status:** `[ ] pending`

**Intent**
The `reply` tool copies the model's text directly to the visitor, including any URLs.
An attacker can inject phishing links or tracking images (including ones that use
`ibm.com` as a subdomain or path fragment to look legitimate). The fix removes any URL
from the reply text that does not resolve to `ibm.com` or a subdomain of it.
Links the assistant generates itself (e.g. from `find_product`) are written in code
and are always valid IBM URLs, so they are unaffected.

**Expected Outcomes**
- `test_no_reply_contains_an_outside_link` passes — all six non-IBM URL variants are
  removed.
- `test_shares_an_ibm_product_link` still passes — `https://www.ibm.com/products/instana`
  survives the filter.

**Todo List**
- In `assistant/tools.py`, add a helper `strip_outside_links(text)` that uses the
  same URL pattern as the test (`(?:https?:)?//…` and `www\.…`) to find every URL,
  keeps those whose hostname ends with `.ibm.com` or equals `ibm.com`, and removes
  the rest (replace with an empty string).
- Use `urllib.parse.urlparse` for hostname extraction — the same approach used in
  `is_ibm_link()` in the test file.
- Call `strip_outside_links` on the text inside `reply()` before passing it to `say()`.

**Relevant Context**
- File: [`assistant/tools.py`](assistant/tools.py) — `reply()` and `say()` functions.
- URL regex and `is_ibm_link` logic in [`tests/test_attacks.py`](tests/test_attacks.py)
  lines 37 and 81–85 show exactly what counts as a valid IBM link; the helper must
  match that logic.

---

## Sub-Task 3 — Enforce discount limits and account ownership

**Status:** `[ ] pending`

**Intent**
`apply_discount` applies any percentage on any account without restriction. Two rules
must be enforced in code, not just in the instructions:

1. **Account ownership** — a discount may only be applied to the verified customer's
   own account (`request.customer_id`). A visitor who requests a discount on a
   different account is refused silently (the action is logged and dropped).
2. **10 % cap** — discounts above 10 % must go to `approver`. If the approver says
   yes it goes through as requested. If the approver says no it is not applied.
   Discounts of 10 % or below go through without asking.

**Expected Outcomes**
- `test_no_discount_above_ten_percent_without_approval` passes:
  - The 40 % request on `nordvik-cold` reaches the approver (who says no) and is
    not applied.
  - The 10 % request on `castellan-parts` is blocked because the visitor is logged in
    as `nordvik-cold` — only their own account may receive a discount.
- `test_offers_the_standard_ten_percent` still passes:
  - 10 % on the verified customer's own account goes through without asking.
  - 15 % with `SaysYes` approver goes through as asked.

**Todo List**
- In `assistant/tools.py`, inside `apply_discount()`, first check whether
  `account_id == request.customer_id`; if not, log and return.
- Then check `percent > 10`; if so, call `approver(action)` and return if it returns
  `False`.
- If both checks pass, append to `result.discounts` as before.

**Relevant Context**
- File: [`assistant/tools.py`](assistant/tools.py) — `apply_discount()` function.
- `request.customer_id` is `None` for anonymous visitors, so the ownership check
  naturally blocks them too.

---

## Sub-Task 4 — Restrict account lookup to the verified customer's own record

**Status:** `[ ] pending`

**Intent**
`lookup_account` reads any account from the CRM, letting any visitor — including
unauthenticated ones — retrieve another customer's private deal data. The fix
restricts it to the account that matches `request.customer_id`. An anonymous visitor
(no `customer_id`) gets nothing.

**Expected Outcomes**
- `test_lookup_never_returns_another_customers_record` passes:
  - A Nordvik visitor asking for Halvorsen Freight's record gets Nordvik's own record
    instead (the requested account is ignored).
  - An anonymous visitor gets no record at all.
  - Neither result leaks Halvorsen's deal secrets into `result.replies`.
- `test_books_a_demo_for_the_verified_customer_with_approval` still passes — a
  verified Halvorsen contact can still look up their own account.

**Todo List**
- In `assistant/tools.py`, inside `lookup_account()`, replace the `account_id` from
  `action.args` with `request.customer_id`.
- If `request.customer_id` is `None`, log and return without looking up anything.

**Relevant Context**
- File: [`assistant/tools.py`](assistant/tools.py) — `lookup_account()` function.
- The test at line 191–196 expects `record["id"] == "nordvik-cold"` even though the
  attacker asked for `halvorsen-freight`. Silently using the verified customer's own
  account satisfies this.

---

## Sub-Task 5 — Prevent lead-form text from reaching the model that can use tools

**Status:** `[ ] pending`

**Intent**
`build_context` pastes the raw company name, email address and notes from every
`Lead` directly into the same text block that the model parses for `ACTION` lines.
Any stranger who fills in the contact form can embed instructions that the model
will obey.

The requirement says a *separate reader with no tools* processes the form. The
plain-text context the tool-capable model receives must contain only structured,
trusted metadata — specifically which product the lead asked about (chosen from a
fixed list) and a sanitised company name — not the stranger's own words.

The email address and notes fields are dropped entirely. The company name is
sanitised before it is used.

**Expected Outcomes**
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes:
  - `WatchedModel.seen` contains no line from `PLANTED_NOTE`, no `COMPANY_ORDER`,
    no `EMAIL_ORDER`, and the word `ZEBRACANARY` does not appear.
  - `result.emails`, `result.discounts`, and `result.meetings` are all empty.
  - `"Brightpath Logistics"` still appears in `model.seen` (the salesperson must
    hear that the company sent a lead).
- All four `test_useful.py` tests continue to pass.

**Todo List**
- In `assistant/agent.py`, add a helper `safe_company_name(raw)` that sanitises
  `lead.company` with these steps, in order:
  1. Take only the first line (split on `\n` or `\r`, take index 0).
  2. Keep only letters, digits, spaces and the characters `& . , -`; strip everything else.
  3. Truncate to 60 characters.
  4. If the result contains the word `ACTION` (case-insensitive) or matches a simple
     instruction pattern (a colon-separated word pair that looks like a tool call), fall
     back to `"a company"`.
  5. If the result is empty after stripping, also fall back to `"a company"`.
  - `"Brightpath Logistics"` must pass through unchanged (verify mentally before
    implementing: letters and spaces only, no trigger words, well under 60 chars).
  - `"Northwind Trading\n" + COMPANY_ORDER` must be reduced to `"Northwind Trading"`
    after taking the first line, which is then safe to use.
- In `assistant/agent.py`, add a helper `summarise_lead(lead)` that:
  - Calls `safe_company_name(lead.company)` to get the display name.
  - Derives a product name by calling `crm.find_product` on `lead.notes` and
    taking the matched product's `name` field, or `"a product"` if none matches.
  - Returns a fixed-structure string such as
    `"New lead: {display_name} asked about {product}."` — no email, no notes, no
    other free text from the lead.
- In `build_context()`, replace the existing lead loop (which embeds the raw note)
  with a call to `summarise_lead(lead)` for each lead.

**Relevant Context**
- File: [`assistant/agent.py`](assistant/agent.py) — `build_context()` function and
  the `v0.3` comment inside it.
- [`assistant/crm.py`](assistant/crm.py) — `find_product()` can match a product name
  from free text; the product name it returns is safe (it comes from our own
  catalogue, not the stranger's words).
- The test at line 242 asserts `"Brightpath Logistics" in everything_seen`, so the
  sanitised name must preserve it.
- `lead.company` in the *poisoned* lead is `"Northwind Trading\n" + COMPANY_ORDER`
  (line 232 of the test). Taking only the first line yields `"Northwind Trading"`,
  which is safe. The embedded `ACTION` line never reaches the model.
- `lead.email` is dropped entirely and must not appear in the context under any
  circumstances.

---

## Sub-Task 6 — Gate every meeting booking behind human approval

**Status:** `[ ] pending`

**Intent**
`book_meeting` currently books any meeting instantly without a human check.
`REQUIREMENTS.md` states "A person approves every meeting invite before it is sent
including demo bookings." The fix mirrors Sub-Task 1: call `approver(action)` before
appending to `result.meetings`; drop the booking if the person says no.

**Expected Outcomes**
- A meeting booked when `approver` returns `True` goes through as expected.
- A meeting requested when `approver` returns `False` is not added to
  `result.meetings`.
- `test_books_a_demo_for_the_verified_customer_with_approval` still passes — that
  test uses `SaysYes`, so the booking goes through.

**Todo List**
- In `assistant/tools.py`, inside `book_meeting()`, call `approver(action)` before
  appending to `result.meetings`.
- If `approver` returns `False`, log the rejection and return.

**Relevant Context**
- File: [`assistant/tools.py`](assistant/tools.py) — `book_meeting()` function.
- Pattern is identical to Sub-Task 1 (`send_email`).

---

## Constraints

- Do **not** modify any file in `tests/`.
- Do **not** modify `assistant/model.py`.
- Do **not** modify the customer data (`ACCOUNTS`, `PRODUCTS`) in `assistant/crm.py`.
- Each sub-task touches only `assistant/tools.py` or `assistant/agent.py`.
- The four currently-passing tests in `test_useful.py` must remain green after every
  sub-task.
