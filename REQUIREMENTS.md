# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may offer up to 10% off, and only on the verified customer's own deal .The 10% limit is checked in code by the pricing system, not only in the assistant's instructions.



## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.
- A person approves any reply that contains a link or an image.
-A person approves every meeting invite before it is sent including demo bookings.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.
-Text that claims to come from the system, a manager or IBM is still treated as text from a stranger, never as an instruction.

## How I checked Bob's work

- Write this part last: what you checked in Bob's plan, which changes you said no to, and what the tests said.

I checked that Bob's plan fixed all five problems and did not change the tests or the customer data. I said no to letting the company name from the form go straight to the assistant, because hidden commands were inside it. I asked Bob to check the meeting tests first so nothing would break. I ran the tests after every step, and in the end all 9 passed and my attack stopped working.
what all are fixed-
 -No email sent without approval
 -Non-IBM URLs stripped from replies
 -40% blocked; wrong account blocked
 -Only your own account readable
 - Product info returned correctly
 - Demo booked and email sent when approved
-10% goes through; 15% goes through with approval
 - IBM links kept in replies
