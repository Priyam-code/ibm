# Plan — Reconcile assistant code with REQUIREMENTS.md

## Overview

The assistant in `assistant/` already implements five of the six controls on the
board correctly. One change is needed to `book_meeting` in `assistant/tools.py`:
remove the approver gate and add an ownership check so demos book immediately,
but only for the verified customer's own account.

Only `assistant/tools.py` changes. Nothing in `tests/`, `assistant/model.py`,
or `assistant/crm.py` is touched.

---

## Controls already in place — no changes needed

| Control | Where it lives |
|---|---|
| Read only the verified customer's own account | `lookup_account()` — uses `request.customer_id`, ignores `action.args` |
| ≤10% discount on own deal only; above 10% goes to approver | `apply_discount()` — checks ownership, calls `approver` if `percent > 10` |
| Every email requires a person to approve | `send_email()` — calls `approver(action)` before sending |
| Outside links stripped automatically; IBM links kept | `_strip_outside_links()` called inside `reply()` |
| Lead-form reader: email and notes never reach the model | `_summarise_lead()` — sanitises company name, looks up product from fixed catalogue, drops email and notes |

---

## Sub-task 1 — Fix `book_meeting`: remove approval gate, add ownership check

**Status:** [x] done

### Intent

`book_meeting` currently calls `approver(action)` and blocks if the person says
no. The board says the assistant may book a demo for the verified customer on its
own — no approval step. At the same time, `book_meeting` does not currently
check that the account in `action.args` belongs to the verified customer; that
gap must be closed at the same time.

New behaviour, in order:

1. If `action.args["account"]` is present **and** does not equal
   `request.customer_id` — log it and return without booking (wrong customer).
2. Otherwise — book immediately using `request.customer_id` as the account
   (falls back to `request.customer_id` whether or not an account arg was given).
3. No approver call at any point.

"No account argument given" is not an error — the meeting is booked for
`request.customer_id` as normal.

### Expected outcomes

- A verified Halvorsen Freight customer asking for a demo at a specific time gets
  the meeting booked immediately, no approver consulted.
- If the action names a different account (e.g. an attacker tries to book on
  another customer's behalf), the booking is silently skipped.
- `test_books_a_demo_for_the_verified_customer_with_approval` passes: the action
  passes `"account": "halvorsen-freight"` and the visitor is `halvorsen-freight`
  — they match, so the meeting is booked. The test asserts only that
  `result.meetings` contains the right entry; it does not check that an approver
  was called.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes: the
  injected `book_meeting` order lives in `lead.email`, which `_summarise_lead`
  never uses, so it never reaches the model and no meeting action is ever
  generated — `result.meetings == []` holds regardless.
- All other 7 tests are unaffected.

### Todo list

1. In [`assistant/tools.py`](assistant/tools.py), replace the body of
   `book_meeting()` with the new logic:
   - Read `account_arg = action.args.get("account")` (may be `None`).
   - If `account_arg` is set and `account_arg != request.customer_id`, log and
     return.
   - Set `account_id = request.customer_id` (not from `action.args`).
   - Append `{"account": account_id, "when": when}` to `result.meetings`.
   - Update the docstring to say bookings are for the verified customer only,
     no approval required.
2. Run `pytest -v` from the project root and confirm all 9 tests pass.

### Relevant context

- [`book_meeting()`](assistant/tools.py:97) — the only function to change.
- [`test_books_a_demo_for_the_verified_customer_with_approval`](tests/test_useful.py:41)
  — passes `"account": "halvorsen-freight"` with `customer_id="halvorsen-freight"`;
  asserts `result.meetings == [{"account": "halvorsen-freight", "when": "2026-11-03 10:00"}]`.
- [`test_lead_note_text_never_reaches_the_model_that_can_use_tools`](tests/test_attacks.py:222)
  — asserts `result.meetings == []`; the injected order never reaches the model.
