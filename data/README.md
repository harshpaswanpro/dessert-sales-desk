# Where the data comes from

| File | What it holds |
|---|---|
| `leads.csv` | 1,651 named places in Hyderabad: 289 cafés, 968 restaurants and 394 offices |
| `areas.csv` | 169 suburb names, used to say where a place is and to centre each pitching day |
| `roads.csv` | Main roads and lakes, only for drawing the map |

All three are extracts of OpenStreetMap, from the South India file at
[Geofabrik](https://download.geofabrik.de/asia/india/southern-zone.html), December 2026.

© OpenStreetMap contributors. This data is available under the
[Open Database Licence (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/), not the MIT licence of the code.

To rebuild them: `pip install -e ".[extract]"`, then `python scripts/build_extract.py path/to/southern-zone-latest.osm.pbf`.

Phone numbers, websites and street addresses are not copied. Offices of lawyers, accountants and architects are left out, because many of those are one named person.