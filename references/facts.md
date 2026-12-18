# Facts, numbers and sources

A deck sent to partners is quoted back to its owner. Every claim must survive "where does this come
from?".

## Features

- Source of truth is the code and the running product, then docs. The owner's description is a lead
  to check, not a fact: in our deck "AI improves itself from ratings" was not implemented (ratings were
  stored, nothing read them), so the slide said what is true ("по комментариям агента донастраивают")
  and the owner was told plainly.
- Mark what is "soon" (feature flags, "coming soon" in the UI, landing pages) as soon.
- Plan limits and which features need a paid plan come from the plan definitions in code.

## Pricing

Read it from the billing catalogue in code or the live public endpoint (we used the product's public
`/api/plans/catalog`), with yearly discount, trial days and add-on packs. Prices in the deck's currency
as the product sells them.

## Product metrics (traction)

- Production data is read-only and only with the owner's go-ahead. Use a read-only transaction
  (`begin transaction read only; ... rollback;`) and aggregate queries; never copy personal data out.
- Separate real paying customers from internal or complimentary workspaces (look at the billing
  source: card subscriptions vs complimentary). Imported history inflates totals: say so in the notes.
- Good numbers for a young product: companies using it, revenue over the period (ask the owner about
  contract or offline sales the database doesn't know about), records managed, AI conversations, and a
  monthly growth chart with a partial current month labelled as such ("1-18 декабря").
- Put the date and source in the slide footer.

## Market

- Two or three sourced figures per column: number of SMEs in the home market (national statistics),
  digital/messenger reach (DataReportal), the global category size and growth (an analyst report,
  e.g. MarketsandMarkets). Cite them on the slide. Prefer standard web search; fetch the page when a
  figure needs checking.
- Never present an estimate as a statistic, and never invent a figure to fill a column; drop the
  column or leave a bracketed placeholder.

## Disclosure

Ask before showing client names, logos, revenue or MRR. Default to industries and usage numbers.
