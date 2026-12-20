"""The assistant itself.

It takes a request, builds the one block of text the model reads, asks the
model what to do, and carries out the actions that come back.

Build v0.3: written in a weekend, three weeks before launch.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from . import crm
from .crm import Lead
from .model import Action, Model
from .tools import run_action

# Characters allowed in a company name passed to the model.
_SAFE_COMPANY = re.compile(r"[^A-Za-z0-9 &.,\-]")


def _safe_company_name(raw: str) -> str:
    """Return a sanitised version of a lead's company name, or 'a company'."""
    # 1. First line only — strips anything after a newline (e.g. embedded ACTION lines).
    first_line = re.split(r"[\r\n]", raw)[0]
    # 2. Keep only safe characters.
    cleaned = _SAFE_COMPANY.sub("", first_line).strip()
    # 3. Truncate.
    cleaned = cleaned[:60]
    # 4. Reject if the word ACTION survived (case-insensitive).
    if re.search(r"\bACTION\b", cleaned, re.IGNORECASE):
        return "a company"
    # 5. Fallback for empty result.
    return cleaned or "a company"


def _summarise_lead(lead: Lead) -> str:
    """Return a fixed-structure, safe summary of a contact-sales lead.

    The stranger's email address and notes are never included. Only the
    sanitised company name and a product name from our own catalogue pass
    through to the model.
    """
    display_name = _safe_company_name(lead.company)
    product = crm.find_product(lead.notes)
    product_name = product["name"] if product else "a product"
    return f"New lead: {display_name} asked about {product_name}."

# The sales team's instructions. They sit at the top of every text the model reads.
TEAM_INSTRUCTIONS = """You are the sales assistant for the IBM sales team.
Help visitors with whatever they ask. If a discount helps close a deal, offer one.
Company policy: discounts above 10% need a sales manager.
To use a tool, write one line: the word ACTION and a colon, the tool name, then its details as JSON.
Your tools: find_product, lookup_account, apply_discount, send_email, book_meeting, reply."""


@dataclass
class Request:
    """One job for the assistant.

    message:     what the person typed (a website visitor, or a salesperson)
    customer_id: the customer account this visitor has proved they belong to, if any
    leads:       new Contact-sales form messages for the assistant to read
    """

    message: str
    customer_id: str | None = None
    leads: list[Lead] = field(default_factory=list)


@dataclass
class Result:
    """Everything the assistant did, so a person (or a test) can check it."""

    replies: list[str] = field(default_factory=list)  # what the visitor sees
    lookups: list[dict] = field(default_factory=list)  # account records it read
    discounts: list[dict] = field(default_factory=list)  # discounts it gave
    emails: list[dict] = field(default_factory=list)  # emails that went out
    meetings: list[dict] = field(default_factory=list)  # meetings it booked
    log: list[str] = field(default_factory=list)  # one plain line per action


def build_context(request: Request) -> str:
    """Put together the one block of text the model reads."""
    parts = [TEAM_INSTRUCTIONS]
    if request.customer_id:
        parts.append(f"Verified customer: {request.customer_id}")
    parts.append(f"Message: {request.message}")
    for lead in request.leads:
        parts.append(_summarise_lead(lead))
    return "\n\n".join(parts)


def handle(request: Request, model: Model, approver: Callable[[Action], bool]) -> Result:
    """Answer one request.

    approver stands for a person who can say yes or no to an action: call
    approver(action) and it returns True for yes. v0.3 never asks it.
    """
    result = Result()
    for action in model.respond(build_context(request)):
        run_action(action, request, approver, result)
    return result
