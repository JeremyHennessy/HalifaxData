-- Offline research only. Source 14100023 (2026-01-09 vintage), annual LFS.
-- NAICS 62, not NS Health staff, FTEs, vacancies, hours or clinical capacity.
PRAGMA foreign_keys=ON;
BEGIN IMMEDIATE;
CREATE TABLE health_workforce_source_cell(
 year INTEGER NOT NULL CHECK(year BETWEEN 2007 AND 2025),
 measure TEXT NOT NULL CHECK(measure IN ('Employment','Full-time employment','Part-time employment')),
 age_group TEXT NOT NULL CHECK(age_group IN ('15 years and over','15 to 24 years','25 to 54 years','55 years and over')),
 series_id INTEGER NOT NULL,
 period TEXT NOT NULL CHECK(period=CAST(year AS TEXT)),
 estimated_persons INTEGER NOT NULL CHECK(estimated_persons>=0 AND estimated_persons%100=0),
 PRIMARY KEY(year,measure,age_group), UNIQUE(series_id,period),
 FOREIGN KEY(series_id,period) REFERENCES provincial_cells(series_id,period));
INSERT INTO health_workforce_source_cell
SELECT CAST(c.period AS INTEGER),s.measure,s.age_group,s.series_id,c.period,CAST(round(CAST(c.value_decimal AS REAL)*1000) AS INTEGER)
FROM provincial_series s JOIN provincial_cells c USING(series_id)
JOIN provincial_release r ON r.product=s.product
WHERE s.product='14100023' AND r.digest='3a8b67bb78949646adac1039d80b4ac2bb1c8bca22c6bc845755084653e2d01b'
AND s.geography='Nova Scotia' AND s.industry='Health care and social assistance [62]' AND s.gender='Total - Gender'
AND s.unit='Persons in thousands' AND s.scale='thousands'
AND c.period BETWEEN '2007' AND '2025' AND c.value_decimal IS NOT NULL
AND c.status='' AND c.symbol='' AND c.decimals='1'
AND s.measure IN ('Employment','Full-time employment','Part-time employment')
ORDER BY c.period,s.measure,s.age_group;
CREATE TABLE health_workforce_annual(
 year INTEGER PRIMARY KEY CHECK(year BETWEEN 2007 AND 2025),
 employment_persons INTEGER NOT NULL,
 full_time_persons INTEGER NOT NULL,
 part_time_persons INTEGER NOT NULL,
 age_15_24_persons INTEGER NOT NULL,
 age_25_54_persons INTEGER NOT NULL,
 age_55_plus_persons INTEGER NOT NULL,
 hours_category_residual INTEGER NOT NULL CHECK(abs(hours_category_residual)<=150),
 age_partition_residual INTEGER NOT NULL CHECK(abs(age_partition_residual)<=200),
 CHECK(hours_category_residual=employment_persons-full_time_persons-part_time_persons),
 CHECK(age_partition_residual=employment_persons-age_15_24_persons-age_25_54_persons-age_55_plus_persons));
WITH p AS (SELECT year,
 max(CASE WHEN measure='Employment' AND age_group='15 years and over' THEN estimated_persons END) e,
 max(CASE WHEN measure='Full-time employment' AND age_group='15 years and over' THEN estimated_persons END) f,
 max(CASE WHEN measure='Part-time employment' AND age_group='15 years and over' THEN estimated_persons END) p,
 max(CASE WHEN measure='Employment' AND age_group='15 to 24 years' THEN estimated_persons END) y,
 max(CASE WHEN measure='Employment' AND age_group='25 to 54 years' THEN estimated_persons END) m,
 max(CASE WHEN measure='Employment' AND age_group='55 years and over' THEN estimated_persons END) o
 FROM health_workforce_source_cell GROUP BY year HAVING count(*)=12)
INSERT INTO health_workforce_annual SELECT year,e,f,p,y,m,o,e-f-p,e-y-m-o FROM p ORDER BY year;
CREATE TEMP TABLE workforce_gate(n INTEGER CHECK(n=228),years INTEGER CHECK(years=19));
INSERT INTO workforce_gate SELECT (SELECT count(*) FROM health_workforce_source_cell),(SELECT count(*) FROM health_workforce_annual);
DROP TABLE workforce_gate;
COMMIT;
