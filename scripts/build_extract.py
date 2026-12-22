"""Pull Hyderabad's cafes, restaurants, offices, area names and main roads out of the OpenStreetMap file for South India.

    python scripts/build_extract.py path/to/southern-zone-latest.osm.pbf [work.duckdb]

Give a second path to keep the slow first step, so that later runs take seconds. Needs DuckDB's `spatial` add-on.
The rest of the project does not. No phone numbers, websites or addresses are kept.
"""

import sys
from pathlib import Path

import duckdb
import pandas as pd

SOURCE = Path(sys.argv[1]).as_posix()
OUT = Path(__file__).resolve().parents[1] / "data"
BOX = "lat between 17.25 and 17.60 and lon between 78.25 and 78.65"
EMPLOYER = ("company", "it", "coworking", "financial", "insurance", "consulting", "research", "telecommunication", "advertising_agency")

con = duckdb.connect(sys.argv[2] if len(sys.argv) > 2 else ":memory:")
con.execute("load spatial; set memory_limit = '1500MB'; set threads = 4; set preserve_insertion_order = false")
if not con.execute("select count(*) from duckdb_tables() where table_name = 'places'").fetchall()[0][0]:
    con.execute(f"create table nodes as select id, lat, lon from st_readosm('{SOURCE}') where kind = 'node' and {BOX}")
    con.execute(f"""create table things as select kind::varchar as type, id, lat, lon, refs, tags from st_readosm('{SOURCE}')
        where tags is not null and kind in ('node', 'way') and (kind = 'way' or ({BOX}))
          and (tags['amenity'] in ('cafe', 'restaurant') or tags['office'] is not null or tags['place'] = 'suburb'
               or (kind = 'way' and (tags['highway'] in ('motorway', 'trunk', 'primary', 'secondary') or tags['natural'] = 'water')))""")
    con.execute("""create table points as select t.id, u.i, n.lat, n.lon from things t, unnest(range(1, len(t.refs) + 1)) u(i)
        join nodes n on n.id = t.refs[u.i] where t.type = 'way'""")
    con.execute("""create table places as select t.type, t.id, coalesce(tags['name:en'], tags['name']) as name, tags, coalesce(t.lat, w.lat) as lat,
        coalesce(t.lon, w.lon) as lon from things t left join (select id, avg(lat) lat, avg(lon) lon from points group by 1) w
        on t.type = 'way' and w.id = t.id where coalesce(t.lat, w.lat) is not null""")


def save(name, query):
    table = con.sql(query).df()
    table.to_csv(OUT / name, index=False, lineterminator="\n")
    print(name, len(table))


save("leads.csv", f"""select type, id, trim(name) as name, case when tags['amenity'] in ('cafe', 'restaurant') then tags['amenity'] else 'office' end as kind,
        tags['brand'] is not null as branded, round(lat, 5) as lat, round(lon, 5) as lon
    from places where name is not null and (tags['amenity'] in ('cafe', 'restaurant') or tags['office'] in {EMPLOYER}) order by lower(trim(name)), id""")
save("areas.csv", """select name, round(lat, 5) as lat, round(lon, 5) as lon from places
    where type = 'node' and tags['place'] = 'suburb' and name is not null order by name, id""")


def thin(line, tolerance=0.0005):
    """Douglas-Peucker: drop points that move the line by less than about 50 m."""
    if len(line) < 3:
        return line
    (x1, y1), (x2, y2) = line[0], line[-1]
    span = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    far, at = 0, 0
    for i, (x, y) in enumerate(line[1:-1], 1):
        away = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / span if span else ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
        if away > far:
            far, at = away, i
    return [line[0], line[-1]] if far < tolerance else thin(line[: at + 1], tolerance)[:-1] + thin(line[at:], tolerance)


rows = con.sql("""select t.id, case when t.tags['natural'] = 'water' then 'water' when t.tags['highway'] = 'secondary' then 'small' else 'big' end as kind,
    list([p.lon, p.lat] order by p.i) as line from things t join points p using (id)
    where t.type = 'way' and (t.tags['natural'] = 'water' or t.tags['highway'] in ('motorway', 'trunk', 'primary', 'secondary'))
    group by all having count(*) > 1 order by 2, 1""").fetchall()
lines = []
for _, kind, line in rows:
    if kind == "water" and max(p[0] for p in line) - min(p[0] for p in line) < 0.004:
        continue
    lines.append({"kind": kind, "line": ",".join(f"{x:.4f} {y:.4f}" for x, y in thin(line))})
pd.DataFrame(lines).to_csv(OUT / "roads.csv", index=False, lineterminator="\n")
print("roads.csv", len(lines), (OUT / "roads.csv").stat().st_size)
