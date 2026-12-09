---
marp: true
paginate: true
---

<!-- _class: title -->

# Sample proposal

---

# The booking platform keeps every change to an order traceable

<div class="lead">Each order change is recorded once, checked, and shown to the customer within one minute.</div>

- **One record per order**<br>Every change is a new version, so nothing is overwritten.
- **Checks before saving**<br>Prices and dates are validated before a change is accepted.
  - Nested detail line for the second point
- **Customer view**<br>The customer sees the latest version within one minute (see page 3).

<div class="note">

**Takeaway:** a single history per order makes support calls shorter.

</div>

<!--
Speaker note that must not be exported.
-->

---

# Three hosting options for the booking platform, compared on cost and control

<div class="t-sm">

| Option | Monthly cost | Control | Notes |
|---|---|---|---|
| **Shared** | Low | Limited | Fastest to start |
| **Dedicated** | Medium | Full | Needs our operations team |
| **On premise** | High | Full | Customer runs the hardware |

</div>

<div class="note">

**Recommendation:** start shared, and move to dedicated once volumes justify it.

</div>

<!--
Internal: costs are from the 2025 rate card in pricing/rates.xlsx, to confirm with finance.
-->

---

# How an order change flows through the booking platform

<div class="cols right-narrow">
<div class="fig">

![Order flow](diagrams/flow.svg)

</div>
<div>

- **Request** arrives through the API.
- **Rules** decide whether to accept it.
- **Store** keeps every version.

</div>
</div>

<!--
Walk through the flow from left to right, then pause for questions.
-->

---

# The order service and the payment service exchange four messages

<div class="fig">

![Sequence](diagrams/seq.svg)

</div>

---

# The booking platform's main parts, and where they run

<div class="fig">

![Architecture](diagrams/arch.svg)

</div>

---

<!-- _class: divider -->

# Delivery plan

---

<!-- _class: statement -->

## Every order change is traceable from the first release.

---

# Order volumes by channel

<div class="fig">

![Volumes](diagrams/pie.svg)

</div>

---

<!-- _class: closing -->

# Thank you
