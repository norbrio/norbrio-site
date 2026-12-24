# Norbrio BOQ pricing research • BQ-P1

24 December 2026 · Internal proposal for review · No prices approved

**Test Pro at €26 per month or €260 per year with a seven-day trial.** Launch only the edition that includes the AI link. Keep Standard as a future option. The case for Pro depends on users finding value in checking quantities through the link after they have reviewed the workbook. The listings below do not demonstrate willingness to pay that premium.

## What a Revit user can buy

All sources read 24 December 2026. Prices retain the currency and period shown on Autodesk Marketplace. Listings describe vendor claims. No product was installed. “Unlisted” means the listing gave no trial terms, so a trial may still exist.

| Revit tool and source | Price and period | Trial | Relevant workflow |
|---|---:|---|---|
| [Duct weight calculator](https://marketplace.autodesk.com/apps/fb11dde1-a53b-4e74-8ce2-950c6a37c4c9) | USD 6/month | Unlisted | Estimates duct mass, excluding oval ducts |
| [Quick Qs & Cutting Optimization](https://marketplace.autodesk.com/apps/d78ce1fb-649a-43b9-b20b-ded74fade503) | USD 7/month | Unlisted | Structural takeoff, bar bending schedules and cutting plans |
| [Material Takeoff](https://marketplace.autodesk.com/apps/241aab13-14d5-47a4-af9c-df2bf5ac2ecc) | USD 9.99/month | Unlisted | Maps model materials to cost data and exports a bill of materials |
| [Quantities By Room](https://marketplace.autodesk.com/apps/daa1d346-7a1b-44ce-8a37-d0e170e9a938) | USD 15/month | Unlisted | Room-level counts and lengths from host and linked models, with Excel IDs |
| [Dynamic Quantities](https://marketplace.autodesk.com/apps/f79e89cc-3835-45ec-955c-59b4aa34adcd) | USD 15/month | Unlisted | Measures selected elements by area and volume for work planning |
| [Schedule Toolbox](https://marketplace.autodesk.com/apps/830713cb-539a-4641-81ff-5037fd37f492) | USD 15/month | Unlisted | Builds takeoff tables and combines, checks and exports schedules to Excel |
| [BoQExport](https://marketplace.autodesk.com/apps/6f2468be-47ac-49c5-b168-4bd4014bc93e) | Paid price and period unlisted | Trial listed, duration unspecified | Organises MEP lengths, areas and counts into BOQ chapters |

Quantities By Room and Schedule Toolbox are the most useful priced comparisons for the Excel workflow. BoQExport is a close MEP comparison but supplies no price anchor. The single-purpose duct calculator is a poor proxy for a complete workbook. Compare workflows before comparing prices across currencies or tax treatments.

## Proposed entitlement split

The available master brief explicitly names the following workflows in BQ-T1 and the release decision. Confirm them against the S01 intake inventory before approving the split. S01 was unavailable for this review. No additional modules are assumed.

| Edition | Scope for discussion | Release decision |
|---|---|---|
| Standard | Quick BOQ schedules, Excel export, duct and pipe quantities | Deferred. Do not list or sell separately. |
| Pro | Standard plus the optional read-only AI link | Only launch candidate. Link off at startup. |

Keep the full manual checking workflow together. Pro adds a distinct way to question the results and requires separate setup and support. Do not charge a second time for access to the underlying numbers. No AI service credits or provider costs are assumed.

Give users seven calendar days of Pro from first use, once per machine. Three days may cover a quick export but leave little time to reconcile it with a colleague and obtain permission for the optional connection. Ask pilot users whether they verified one workbook and whether the link affected their purchase decision. Keep trial feedback voluntary.

## Two options and estimated proceeds per payment

Prices in EUR include any applicable VAT in this illustration. Annual billing is a single payment equal to ten months, a 16.7% discount against twelve monthly payments. Each pair of net figures shows one monthly payment and one annual payment, respectively.

| Option | Edition | Month | Year | Net at 20% VAT, month / year | Net at 0% VAT, month / year |
|---|---|---:|---:|---:|---:|
| A · recommended test | Standard | €15 | €150 | €11.25 / €117.00 | €13.75 / €142.00 |
| A · recommended test | Pro | €26 | €260 | €19.87 / €203.17 | €24.20 / €246.50 |
| B · lower entry price | Standard | €12 | €120 | €8.90 / €93.50 | €10.90 / €113.50 |
| B · lower entry price | Pro | €22 | €220 | €16.73 / €171.83 | €20.40 / €208.50 |

At 20% VAT, B needs about 19% more monthly Pro sales to match A at the same retention. Test B if pilots reconcile their quantities successfully but decline A on price. If the link is rarely useful, revisit the offer before discounting.

## Calculation and limitations

[Paddle pricing](https://www.paddle.com/pricing) and [supplier terms, SRP and section 3](https://www.paddle.com/legal/terms) give the standard Checkout fee as 5% of the buyer price plus USD 0.50. [Paddle tax display](https://developer.paddle.com/changelog/2025/automatic-tax-inclusive-exclusive-prices/) explains how inclusion varies. Read 24 December 2026. Confirm the contracted rate, currency conversion and tax mode before checkout.

For gross buyer payment G in EUR, VAT rate v and EUR equivalent F of USD 0.50, use:

- VAT = G × v / (1 + v)
- Fee = 0.05 × G + F
- Net = G / (1 + v) − 0.05 × G − F

Assume F = €0.50 for budgeting only, equivalent to USD/EUR parity. Both VAT rates are illustrative. If advertised prices exclude VAT, first set G to the advertised amount multiplied by (1 + v). At €26 inclusive and 20% VAT, VAT is €4.333… and the fee is €1.80, leaving €19.87 rounded once. Actual transaction rounding can differ. This is payout before refunds, currency adjustments, support, operating costs and income taxes.
