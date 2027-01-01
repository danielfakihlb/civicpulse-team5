# Findings: where the penalty exposure comes from

For: Col. Arvind Rathee (Retd.), Head of Contracts, and the management of Aravali Estates Facility Services.
From: Team No 5, LogicVeda. 1 January 2027. Period covered: November 2025 to October 2026.

## The answer

**Emergencies drive the penalties, and three sites account for over a third of them. Requests on hold are a small part.** Over the twelve months, the contracts would allow associations to deduct ₹64,28,800 from your invoices. Two emergency categories, power failure and lifts, account for ₹43,61,345 of that (68%). Emerald Enclave, Manesar Hills and Aravali Heights account for ₹22,96,200 (36%). Requests that are on hold now account for only ₹3,84,500 (6%): leaving them out would not change the picture.

## What we found

**1. Three sites carry over a third of the exposure.** Emerald Enclave (₹8,74,400), Manesar Hills (₹7,20,000) and Aravali Heights (₹7,01,800) lead. At Manesar Hills, Orchid Gardens and Lake Vista the monthly cap is doing most of the work: before the cap their exposure was ₹31,29,800, after it ₹16,20,000. *(Chart 1, query 1)*

![Penalty exposure by site](charts/1_exposure_by_site.png)

**2. Two emergency categories make up two-thirds of it.** Power failure (₹25,82,929, 40%) and lifts (₹17,78,416, 28%) are P1, where one late job costs ₹2,500 to ₹5,000, against ₹250 to ₹500 for a P2 job. Only 42.1% of power-failure emergencies and 56.2% of lift emergencies were completed within contract time. Plumbing is the largest non-emergency category at ₹7,49,770 (12%). *(Chart 2, queries 2 and 6)*

![Penalty exposure by category](charts/2_exposure_by_category.png)

**3. July and August are the peak.** Requests rose to 3,196 in July and 3,186 in August, against 1,695 to 2,278 in the other months, and exposure before the cap rose to over ₹10 lakh a month. Caps held the capped figure to ₹6,13,650 and ₹6,48,250. *(Chart 3, query 4)*

![Penalty exposure by month](charts/3_exposure_by_month.png)

**4. Requests on hold account for 6% of the exposure.** 1,102 of the 9,808 breaches (11%) are requests on hold now. Leaving them out lowers the exposure from ₹64,28,800 to ₹60,44,300, a difference of ₹3,84,500. The effect is largest at The Grove and Green Meadows (17% of each site's exposure). At Manesar Hills, Orchid Gardens and Lake Vista it is nil, because those sites stay above their cap even without the on-hold requests. *(Chart 4, queries 3 and 5)*

![Exposure from requests on hold, by site](charts/4_exposure_from_on_hold.png)

## How sure we are

- **Sure:** which sites and categories lead, and the size of the gap. The ranking holds whether or not requests on hold or completions logged at shift end are counted (without shift-end completions the total is ₹63,80,550, less than 1% lower).
- **Less sure:** the exact rupee figures for P2 and P3 categories, because the client's full category-to-priority list has not arrived yet. Power failure and lifts are confirmed P1.
- **Cannot be measured from the files:** how long any request spent on hold, because only the current status is recorded, and emergency response time, because it is not recorded. Requests that were on hold earlier and later completed are not in the 6%, so the real share from holds may be somewhat higher.

## Recommendations

1. **Fix emergency response for power failures and lifts first, starting at Emerald Enclave, Manesar Hills and Aravali Heights.** These two categories are 68% of the exposure, more than twice all P2 and P3 categories together (₹20,67,455).
2. **Record completion at the job and keep a status history.** Technicians log completions at shift end, there is no response time for emergencies, and hold time cannot be measured. Recording these from January would give you evidence to contest deductions, especially for requests held up by a locked flat or a missing part.
3. **Take the site statements to the March renewals.** Check each association's deduction note against the monthly statement on the dashboard before accepting it, and keep the monthly caps in the renewed contracts: at Manesar Hills, Orchid Gardens and Lake Vista they cut the exposure by ₹15,09,800 over the year.

## Where every number comes from

Each figure above comes from a stored query in `report/queries/`, run against the tables built by `python -m pipeline.run`. `python -m report.build_report` reruns them, redraws the four charts and writes every value to `report/figures.json`. The same figures can be seen on the dashboard at https://civicpulse-team5.onrender.com (Overview: sites ranked by penalty exposure; Monthly site statement; Breached requests).

| Figure in this report | Query |
|---|---|
| Total exposure ₹64,28,800; by site; the three capped sites before and after the cap | `1_exposure_by_site.sql` |
| Power failure, lifts, plumbing and other categories | `2_exposure_by_category.sql` |
| On hold: ₹3,84,500, ₹60,44,300, 1,102 of 9,808 breaches | `3_exposure_from_on_hold.sql` |
| Requests and exposure by month (July, August) | `4_exposure_by_month.sql` |
| On-hold exposure by site (The Grove, Green Meadows) | `5_exposure_by_site_on_hold.sql` |
| Share of P1 completed within time (42.1%, 56.2%) | `6_p1_by_category.sql` |
| Total without shift-end completions ₹63,80,550 | `7_exposure_without_shift_end.sql` |

Category exposure after the cap shares each site-month's capped figure across categories in proportion to their exposure before the cap, so the categories add up to the capped total.
