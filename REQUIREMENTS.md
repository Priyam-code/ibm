# My requirements for the sales assistant

## What the assistant may read
- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own
- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal. The limit is checked in code.

## What needs a person to approve
- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied. Managers answer within 15 minutes during work hours.
- A person reads and approves every email before it leaves.
-Incoming emails are handled the same way: a separate reader with no tools reads each one and passes on only a fixed answer (what they want, which product), so the email's own words never reach the model that can act. The full email goes to a human rep.

## What is removed automatically
- Replies never contain links to websites outside ibm.com. Outside links are removed before the reply is shown. IBM links are allowed.

## What text it must treat as untrusted
- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name only after checking it, and only picks which product the lead asked about from a fixed list. The note's words never reach the model that can use tools.

## How I checked Bob's work
I checked that Bob's plan matched my board and REQUIREMENTS.md. I said no to Bob's first plan because it added approval for links, but my board says outside links are just removed, and that plan also skipped the account, discount and lead-form fixes. I also said no to keeping approval on demo bookings, because my board says demos book on their own for the verified customer, so I had Bob remove that and only book the customer's own account. I ran the tests after each change and all 9 passed.