-- 001_dedupe_locations.sql
--
-- Fixes duplicate rows in `locations` caused by NULLs in the UNIQUE key.
--
-- In SQL, NULL = NULL is UNKNOWN, not TRUE. A UNIQUE constraint therefore cannot
-- detect a duplicate when any key column is NULL, so `ON CONFLICT DO NOTHING`
-- never fired and every article with an unmatched district/municipality created
-- its own locations row.


BEGIN;

-- 1. Map every location row to the surviving (lowest) id for its combo.
--    IS NOT DISTINCT FROM is used instead of = so that two NULLs count as a match.
CREATE TEMP TABLE loc_dedupe_map ON COMMIT DROP AS
SELECT l.id AS old_id,
       (SELECT min(k.id)
          FROM locations k
         WHERE k.region       IS NOT DISTINCT FROM l.region
           AND k.district     IS NOT DISTINCT FROM l.district
           AND k.municipality IS NOT DISTINCT FROM l.municipality
       ) AS keep_id
FROM locations l;

CREATE INDEX ON loc_dedupe_map (old_id);


-- 2. Repoint articles at the surviving row. Must happen before the DELETE,
--    otherwise the foreign key blocks it.
UPDATE articles a
   SET location_id = m.keep_id
  FROM loc_dedupe_map m
 WHERE a.location_id = m.old_id
   AND m.old_id <> m.keep_id;


-- 3. Drop the duplicates.
DELETE FROM locations l
 USING loc_dedupe_map m
 WHERE l.id = m.old_id
   AND m.old_id <> m.keep_id;


-- 4. Verify no duplicate combos remain before adding the constraint.
DO $$
DECLARE dupes int;
BEGIN
    SELECT count(*) INTO dupes FROM (
        SELECT 1 FROM locations
         GROUP BY region, district, municipality
        HAVING count(*) > 1
    ) d;
    IF dupes > 0 THEN
        RAISE EXCEPTION 'Dedupe incomplete: % duplicate combos remain', dupes;
    END IF;
END $$;


-- 5. Swap the constraint. The old name is Postgres' auto-generated default;
--    confirm with \d locations if this errors.
ALTER TABLE locations
    DROP CONSTRAINT locations_region_district_municipality_key;

ALTER TABLE locations
    ADD CONSTRAINT locations_region_district_municipality_key
    UNIQUE NULLS NOT DISTINCT (region, district, municipality);

COMMIT;

-- RUN!
--# 1. backup
--docker exec <container> pg_dump -U postgres herostratic > ~/herostratic_backup.sql
--
--# 2. stop the scraper/cron
--
--# 3. dry run on a copy (recommended)
--docker exec <container> psql -U postgres -c "CREATE DATABASE hero_test;"
--docker exec -i <container> psql -U postgres -d hero_test < ~/herostratic_backup.sql
--docker exec -i <container> psql -U postgres -d hero_test -v ON_ERROR_STOP=1 < db/migrations/001_dedupe_locations.sql
--
--# 4. for real
--docker exec -i <container> psql -U postgres -d herostratic -v ON_ERROR_STOP=1 < db/migrations/001_dedupe_locations.sql