# Dessert sales desk

> **Which streets should a dessert kitchen sell to?** Sell by the street, not down a list. Ten good streets fit 11 morning drops into 47 km.

**A dessert kitchen in Hyderabad can pitch 120 buyers in two weeks and has one rider. Who should it visit?**

A B2B sales plan built on 1,253 real cafés, restaurants and offices. It comes with a CRM import file, a 14-day task board, a message checker and a page where you plan the streets yourself.

### [▶ Send the rider](https://harshpaswanpro.github.io/dessert-sales-desk/) · [Open the real map](https://harshpaswanpro.github.io/dessert-sales-desk/tool/)

[![A city made of cake on a brownie, with caramel roads and a red scooter](assets/slab3d.jpg)](https://harshpaswanpro.github.io/dessert-sales-desk/)

Pick a sales plan, then watch one rider deliver before everything melts at eleven. The numbers come from the full tool behind it:

[![Hyderabad as a slab of brownie: streets are chosen, the rider leaves a caramel trail and late boxes melt](assets/slab.gif)](https://harshpaswanpro.github.io/dessert-sales-desk/tool/)

The city is a slab of brownie and the buyers are sprinkles. Click a street to plan a day, then run a morning. The rider leaves at 08:00 and whatever is not delivered by 11:00 melts. The full tool is one file, [`docs/tool/index.html`](docs/tool/index.html), so it also works offline.

## The answer

**Sell by the street, not down a list.** Cafés are the likeliest buyers, so the obvious plan is to work through a list of them. It wins the most orders and earns the least, because the winners are scattered and one rider cannot reach them in time.

| 120 pitches spent on | Orders a morning | On time | Ride | Earned a morning |
|---|---|---|---|---|
| **The ten best streets** | 11 | 10 | 47 km | **₹5,237** |
| The doors nearest the kitchen | 7 | 7 | 4 km | ₹4,275 |
| A café list, A to Z | 18 | 8 | 127 km | ₹3,411 |

"Earned" is after ingredients and riding costs, averaged over 300 simulated mornings. The win rates behind it are guesses, listed below.

![Orders on an average morning](assets/mornings.png)

## Does it still hold if the guesses are wrong?

I moved the kitchen to three other areas and changed four guesses, planning again each time. The street plan earned most in 7 of 8 cases.

![Earnings under other assumptions](assets/what_if.png)

**The exception matters.** If every type of buyer is equally likely to say yes, the nearest doors do slightly better. So the first thing to measure is the real win rate of cafés against offices.

## What a sales team can use

| File | What it does |
|---|---|
| [`results/crm_accounts.csv`](results/crm_accounts.csv) | 120 accounts with a stage, pitch day, three follow-up dates, a map link and a first message. Import it into HubSpot or any CRM |
| [`results/board_14_days.csv`](results/board_14_days.csv) | 22 tasks for Asana: audit, build, ship and pitch. Each says what counts as done |
| [`sops/`](sops) | One-page routines for morning dispatch, pitch and follow-up, and the kitchen hygiene log |
| `dessertdesk report crm_accounts.csv` | Reads the CRM file back and writes a weekly note: win rate with its range, late pitches, follow-ups due |
| `dessertdesk check "message" --name "Account"` | Stops a message that uses a number with no record behind it, empty praise, a stock phrase or an unfilled blank |

Example:

```
$ dessertdesk check "We make the best brownies, loved by 500 cafes!" --name "Rio Cafe"
- Rio Cafe: the account's own name is missing
- 500: no record backs this number
- best: praise without proof
- ?: it asks for nothing
```

The checker uses fixed rules, not a language model, so it gives the same answer every time. It cannot tell whether a sentence without a number is true.

The page also has an **offer test**: enter how many people saw two offers and how many ordered, and it says whether the difference could be luck. A rise from 10% to 13% needs about 1,772 people per offer.

## What is real and what is assumed

| Real | Assumed (change it in [`config.yml`](config.yml)) |
|---|---|
| Cafés, restaurants, offices, roads and lakes from OpenStreetMap, December 2026 | The kitchen is in Madhapur |
| | 15% of cafés, 6% of restaurants and 4% of offices say yes |
| | An order is worth ₹1,500, or ₹2,500 from an office, with a 35% margin |
| | The rider averages 18 km/h, spends 6 minutes a stop and costs ₹6 a km |

**Limits**

- I left out 398 mapped places: chains with a central buyer, other dessert shops, tiffin centres and canteens, walk-in loan and food outlets, and repeats. Chains need a separate head-office pitch.
- Distances are straight lines lengthened by 40%, not real roads or traffic.
- Every win is treated as an order each morning. Real buyers order less often.
- More riders would help the café list. Their wages are not modelled.
- The map is incomplete, and some places may have closed. No business has been contacted.

## How it works

1. `scripts/build_extract.py` takes the places, suburbs, roads and lakes from the OpenStreetMap file. No phone numbers or addresses are kept.
2. `places.py` checks the data and counts everyone left out, by reason.
3. `mornings.py` decides who says yes each morning, then plans the ride and times every stop.
4. `plan.py` adds one pitching day at a time, choosing the streets that raise the average morning most.
5. `crm.py`, `proof.py` and `experiment.py` write the account file and board, check messages and judge offer tests.
6. `site.py` writes the page, which repeats the same sums in the browser.

## Run it

```
pip install -e ".[dev]"
dessertdesk run
pytest
```

`dessertdesk run` takes about ten seconds.

With Docker: `docker build -t dessertdesk . && docker run dessertdesk`

The 64 tests cover the filters, routes, planner, checker, offer test, CRM file and page. One compares routes with the shortest possible on 40 small cases. One fails if the published numbers stop matching the code.

## Credits

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), under the Open Database Licence. Details: [`data/README.md`](data/README.md). Code: [MIT](LICENSE).

An independent project, not connected to any business shown.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.

## The 3D place

The entrance page is written with three.js. Its code is in `web/`. Build it with `npm install && npm run build`.
