-- Derived planning denominators only; no forecast, care demand or capacity claim.
-- Run against authenticated cumulative warehouse, with foreign_keys ON.
BEGIN IMMEDIATE;
CREATE TABLE ns_age_context_input (
 digest TEXT NOT NULL, year INTEGER NOT NULL, vector TEXT NOT NULL,
 age_label TEXT NOT NULL, persons INTEGER NOT NULL CHECK(persons>=0),
 PRIMARY KEY(digest,year,age_label),
 FOREIGN KEY(digest,year,vector) REFERENCES statcan_ns_cells(digest,year,vector)
);
INSERT INTO ns_age_context_input
SELECT c.digest,c.year,c.vector,c.measure,CAST(c.value_decimal AS INTEGER)
FROM statcan_ns_cells c JOIN statcan_series s USING(digest,vector)
WHERE c.digest='fe0199629d63a98b410d8a2a9300a1a94fe7f575d55f7dd99f27d49993ad45b9'
AND c.dguid='2021A000212' AND c.geography='Nova Scotia' AND s.gender='Total - gender'
AND c.unit='Persons' AND c.scale='units' AND c.decimals=0
AND c.value_decimal=CAST(CAST(c.value_decimal AS INTEGER) AS TEXT)
AND COALESCE(c.terminated,'')='' AND COALESCE(c.status,'')=''
AND c.measure IN ('All ages','0 to 14 years','15 to 64 years','65 years and older','65 to 69 years','70 to 74 years','75 to 79 years','80 to 84 years','85 to 89 years','90 years and older');
CREATE TABLE ns_age_context (
 digest TEXT NOT NULL REFERENCES statcan_vintages(digest), year INTEGER NOT NULL CHECK(year BETWEEN 1971 AND 2026),
 population INTEGER NOT NULL CHECK(population>0), under15 INTEGER NOT NULL CHECK(under15>=0),
 age15_64 INTEGER NOT NULL CHECK(age15_64>0), age65plus INTEGER NOT NULL CHECK(age65plus>=0),
 age65_79 INTEGER NOT NULL CHECK(age65_79>=0), age80plus INTEGER NOT NULL CHECK(age80plus>=0),
 estimate_status TEXT NOT NULL CHECK(estimate_status IN ('final intercensal','final postcensal','updated postcensal','preliminary postcensal')),
 PRIMARY KEY(digest,year), CHECK(population=under15+age15_64+age65plus), CHECK(age65plus=age65_79+age80plus)
);
INSERT INTO ns_age_context
SELECT digest,year,
 MAX(CASE WHEN age_label='All ages' THEN persons END),
 MAX(CASE WHEN age_label='0 to 14 years' THEN persons END),
 MAX(CASE WHEN age_label='15 to 64 years' THEN persons END),
 MAX(CASE WHEN age_label='65 years and older' THEN persons END),
 SUM(CASE WHEN age_label IN ('65 to 69 years','70 to 74 years','75 to 79 years') THEN persons ELSE 0 END),
 SUM(CASE WHEN age_label IN ('80 to 84 years','85 to 89 years','90 years and older') THEN persons ELSE 0 END),
 CASE WHEN year<=2020 THEN 'final intercensal' WHEN year<=2023 THEN 'final postcensal' WHEN year<=2025 THEN 'updated postcensal' ELSE 'preliminary postcensal' END
FROM ns_age_context_input GROUP BY digest,year HAVING COUNT(*)=10;
CREATE TEMP TABLE age_assertion (pass INTEGER NOT NULL CHECK(pass=1));
INSERT INTO age_assertion SELECT COUNT(*)=560 FROM ns_age_context_input;
INSERT INTO age_assertion SELECT COUNT(*)=56 FROM ns_age_context;
INSERT INTO age_assertion SELECT COUNT(*)=1 FROM statcan_metadata_notes WHERE digest='fe0199629d63a98b410d8a2a9300a1a94fe7f575d55f7dd99f27d49993ad45b9' AND note_id=2 AND publisher_note='Estimates are final intercensal up to 2020, final postcensal for 2021, 2022 and 2023, updated postcensal for 2024 and 2025, and preliminary postcensal for 2026.';
DROP TABLE age_assertion;
COMMIT;
