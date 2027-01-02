// Frozen exact historical projection and review Git identities.
export const CATALOG=Object.freeze([
  {
    "id": "ambulance-pay",
    "domain": "services",
    "title": "Ambulance contract compensation",
    "path": "data/ambulance/compensation.json",
    "reviewPath": "data/ambulance/compensation-review.json",
    "sections": [
      "facts",
      "contractEvents",
      "recommendationLinks"
    ],
    "artifactGitBlob": "04fcf4f9075cd64c9a81c926ce2ed8f88e72f3b4",
    "receiptGitBlob": "07d82c864f281e9496ed9ea9301e95341d2dadfb",
    "artifactBytes": 35169,
    "receiptBytes": 2053,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "ambulance-service",
    "domain": "services",
    "title": "Ambulance response and offloads",
    "path": "data/ambulance/service.json",
    "reviewPath": "data/ambulance/service-review.json",
    "sections": [
      "responseStandards",
      "responseResults",
      "offloadResults"
    ],
    "artifactGitBlob": "af1e40175d3ea7eab67f304beaf82327bd8fc6ed",
    "receiptGitBlob": "f6272c5dc717b6a29157436d83f0442737d6773e",
    "artifactBytes": 22547,
    "receiptBytes": 2108,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "provincial-audits",
    "domain": "assurance",
    "title": "Provincial audit follow-up",
    "path": "data/audits/records.json",
    "reviewPath": "data/audits/publication-review.json",
    "sections": [
      "records",
      "cohorts"
    ],
    "artifactGitBlob": "d08ec65e29f1c50af3e29bbc7ac55a2075853e49",
    "receiptGitBlob": "7635f840bcddecc135fcbc62f07153a8711def05",
    "artifactBytes": 20024,
    "receiptBytes": 1754,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "authorization-purpose",
    "domain": "money",
    "title": "Appropriation purpose",
    "path": "data/authorization-purpose/annotation.json",
    "reviewPath": "data/authorization-purpose/publication-review.json",
    "sections": [
      "@"
    ],
    "artifactGitBlob": "dd770b07aa2494e00c12a8890bcb09331d5d19ca",
    "receiptGitBlob": "f48d1dccf419e5820c72e3f7cf487896eed16ef5",
    "artifactBytes": 1738,
    "receiptBytes": 1333,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "authorizations",
    "domain": "money",
    "title": "Supplemental appropriations",
    "path": "data/authorizations/records.json",
    "reviewPath": "data/authorizations/publication-review.json",
    "sections": [
      "orders",
      "orders[].records"
    ],
    "artifactGitBlob": "607a4e5fe5e4824b0212064409fb715940d84e88",
    "receiptGitBlob": "bde34d28f16ce3daa8bf7fb058ca934941d8ef48",
    "artifactBytes": 28332,
    "receiptBytes": 1686,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "province-budget",
    "domain": "money",
    "title": "Provincial budget addendum",
    "path": "data/budget-tables/records.json",
    "reviewPath": "data/budget-tables/publication-review.json",
    "sections": [
      "records",
      "checks"
    ],
    "artifactGitBlob": "49ee9ae60aa0911da585a7379fa495fbe2ce03c5",
    "receiptGitBlob": "31085b13edc2f8dbb48e1968a9e17ce27835b1f8",
    "artifactBytes": 229325,
    "receiptBytes": 1166,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "capital-explanation",
    "domain": "money",
    "title": "Annapolis capital movement",
    "path": "data/capital-explanation/annotation.json",
    "reviewPath": "data/capital-explanation/publication-review.json",
    "sections": [
      "facts",
      "derivedFacts",
      "equations"
    ],
    "artifactGitBlob": "52900cba9a3ff4a86db93099619c01a775561045",
    "receiptGitBlob": "83de189079dd098894d8d48ab8183bb01968ff04",
    "artifactBytes": 28264,
    "receiptBytes": 1827,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "cash-bridge",
    "domain": "money",
    "title": "College cash and accrual bridge",
    "path": "data/cash-bridge/case.json",
    "reviewPath": "data/cash-bridge/publication-review.json",
    "sections": [
      "records",
      "checks"
    ],
    "artifactGitBlob": "1d4838d65f1c2053872c6ff9ef00401dac27c629",
    "receiptGitBlob": "281620a029c2f4228d3c22a3ac20c146c8be3528",
    "artifactBytes": 50222,
    "receiptBytes": 1671,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "fiscal-facts",
    "domain": "money",
    "title": "Reviewed fiscal facts",
    "path": "data/foundation.json",
    "reviewPath": "data/publication-review.json",
    "sections": [
      "moneyFacts",
      "evidenceRecords",
      "relationships",
      "investigations",
      "sources"
    ],
    "artifactGitBlob": "8dd87a98191306918d3af6517f8be2118596171f",
    "receiptGitBlob": "6bea7f2b10e31fab4a5b8c3f1aeda4533ae7eaf5",
    "artifactBytes": 222616,
    "receiptBytes": 1569,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "governance",
    "domain": "assurance",
    "title": "Order and budget relationship",
    "path": "data/governance/case.json",
    "reviewPath": "data/governance/publication-review.json",
    "sections": [
      "@"
    ],
    "artifactGitBlob": "dd1f807a18dd76468a156c3bf001ca1883dc871f",
    "receiptGitBlob": "dce3726bb3b525b69b1430f60faf9ad8f26b9260",
    "artifactBytes": 4303,
    "receiptBytes": 1496,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "housing-audit",
    "domain": "services",
    "title": "Housing service-contract audit",
    "path": "data/housing-audit/progression.json",
    "reviewPath": "data/housing-audit/publication-review.json",
    "sections": [
      "moneyFacts",
      "timeline",
      "auditorReportedObservations",
      "recommendations"
    ],
    "artifactGitBlob": "5467312f8a824aed665d6bb12ad6f14b7cef8edf",
    "receiptGitBlob": "866389e05121d2158d048c7e9d7f8273877c26f2",
    "artifactBytes": 14107,
    "receiptBytes": 1829,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "hrm-audit-context",
    "domain": "assurance",
    "title": "Annual audit implementation measure",
    "path": "data/hrm-audit-context/context.json",
    "reviewPath": "data/hrm-audit-context/publication-review.json",
    "sections": [
      "@"
    ],
    "artifactGitBlob": "e5eeaba465082bf8e1cf3d6ffb6b1779ed270c15",
    "receiptGitBlob": "55e3aabaaa41374ecf33199b35ad3d680e57020f",
    "artifactBytes": 2485,
    "receiptBytes": 4105,
    "reviewedOn": "2026-11-11"
  },
  {
    "id": "hrm-audits",
    "domain": "assurance",
    "title": "Municipal audit follow-up",
    "path": "data/hrm-audits/records.json",
    "reviewPath": "data/hrm-audits/publication-review.json",
    "sections": [
      "records",
      "audits"
    ],
    "artifactGitBlob": "b9fe4ea521fb06d9a403c6ed518f0ad04922e89a",
    "receiptGitBlob": "7b53d14f8b88960c907444ff336d72f018c8db92",
    "artifactBytes": 12101,
    "receiptBytes": 3609,
    "reviewedOn": "2026-11-11"
  },
  {
    "id": "capital-sample",
    "domain": "delivery",
    "title": "Municipal capital audit sample",
    "path": "data/hrm-capital/records.json",
    "reviewPath": "data/hrm-capital/publication-review.json",
    "sections": [
      "records",
      "documentationTests",
      "managementResponses"
    ],
    "artifactGitBlob": "d0c6a83dff8ed605300347d020d6fc07c8cc0b60",
    "receiptGitBlob": "933ba89347e8c0ca0b1db875d7211780b8e2169a",
    "artifactBytes": 7620,
    "receiptBytes": 4974,
    "reviewedOn": "2026-11-11"
  },
  {
    "id": "facilities",
    "domain": "services",
    "title": "Facility assessment evidence",
    "path": "data/hrm-facilities/records.json",
    "reviewPath": "data/hrm-facilities/publication-review.json",
    "sections": [
      "groups",
      "records"
    ],
    "artifactGitBlob": "2cb0db3aed1bba2452f43e7164a178d60e130cea",
    "receiptGitBlob": "e8db68f1836b3000e07e33f41fb91663f8ab2536",
    "artifactBytes": 7262,
    "receiptBytes": 5021,
    "reviewedOn": "2026-11-11"
  },
  {
    "id": "winter",
    "domain": "services",
    "title": "Winter operations",
    "path": "data/hrm-winter/records.json",
    "reviewPath": "data/hrm-winter/publication-review.json",
    "sections": [
      "records",
      "managementContext"
    ],
    "artifactGitBlob": "7cced76be64d11ef69db247c7b211ff2f2051c19",
    "receiptGitBlob": "9f0a96202530743b311a3a9bb1d721c8f123c088",
    "artifactBytes": 8381,
    "receiptBytes": 5528,
    "reviewedOn": "2026-11-11"
  },
  {
    "id": "municipal-finance",
    "domain": "money",
    "title": "Municipal operating records",
    "path": "data/municipal/records.json",
    "reviewPath": "data/municipal/publication-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "f5cf71211e5e7c73226c46544cbac47d86177104",
    "receiptGitBlob": "d2c3a2cb1885eeab46248d72549a29ab0b586bba",
    "artifactBytes": 1528628,
    "receiptBytes": 1405,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "capital-assets",
    "domain": "money",
    "title": "Municipal capital assets",
    "path": "data/municipal-capital/records.json",
    "reviewPath": "data/municipal-capital/publication-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "c9bf1a20b6a075426c9a7587b235e88e7ebc652d",
    "receiptGitBlob": "547c22dd6847579d424c8c67f29a32b965b3083b",
    "artifactBytes": 342191,
    "receiptBytes": 2009,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "college",
    "domain": "money",
    "title": "College consolidated financials",
    "path": "data/nscc/records.json",
    "reviewPath": "data/nscc/publication-review.json",
    "sections": [
      "records",
      "checks"
    ],
    "artifactGitBlob": "e2d937f7715ba915eebef9c1aa5b3971277c1827",
    "receiptGitBlob": "b175bfd3fd57aae28192564a6ef724fbfa9da99e",
    "artifactBytes": 61027,
    "receiptBytes": 1765,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "health-funding",
    "domain": "money",
    "title": "Health authority funding bridge",
    "path": "data/nshealth/funding-bridge.json",
    "reviewPath": "data/nshealth/funding-bridge-review.json",
    "sections": [
      "facts",
      "sameMeasureLinks",
      "calculations"
    ],
    "artifactGitBlob": "63cf7f6f458dbb6edbd184b0af0896a0cb3fed10",
    "receiptGitBlob": "74f85bfe7bac0c0b33431a8701864dd6589a0b8c",
    "artifactBytes": 19332,
    "receiptBytes": 1791,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "health-expenses",
    "domain": "services",
    "title": "Health authority expenses and budget",
    "path": "data/nshealth/records.json",
    "reviewPath": "data/nshealth/publication-review.json",
    "sections": [
      "facts",
      "equations",
      "budgetActualComparisons"
    ],
    "artifactGitBlob": "9b19b49e5d83695970fd64f0e2d0e12320782c5e",
    "receiptGitBlob": "bcac1eb29b493b97eafae67a3df9ae05665c9a3d",
    "artifactBytes": 88876,
    "receiptBytes": 1707,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "physicians",
    "domain": "services",
    "title": "Physician payment categories",
    "path": "data/physician-categories/records.json",
    "reviewPath": "data/physician-categories/publication-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "a49b5fd409bc75295a39c8f652c9d098f17ca9d0",
    "receiptGitBlob": "16eb5686a402a2bdb7231dca10068ec379deec92",
    "artifactBytes": 443488,
    "receiptBytes": 1796,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "procurement-method",
    "domain": "assurance",
    "title": "Tender source quality and limitations",
    "path": "data/procurement-methodology/records.json",
    "reviewPath": "data/procurement-methodology/publication-review.json",
    "sections": [
      "@"
    ],
    "artifactGitBlob": "65ef27dba1313af9992a6963f332afa5b2f25b69",
    "receiptGitBlob": "86a12b9cc3e89bf36e372645fd8474758bf1880c",
    "artifactBytes": 3633,
    "receiptBytes": 1679,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "reporting-question",
    "domain": "assurance",
    "title": "Municipal reporting question",
    "path": "data/reporting-question/case.json",
    "reviewPath": "data/reporting-question/publication-review.json",
    "sections": [
      "confirmedFacts",
      "evidence",
      "hypotheses"
    ],
    "artifactGitBlob": "b39ddcb3ea8dc884fc116f2643ba311a9d710838",
    "receiptGitBlob": "dd9b521edf271856f9cca0e9e977e5cf22402e55",
    "artifactBytes": 5916,
    "receiptBytes": 1689,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "richmond",
    "domain": "money",
    "title": "Richmond organization register",
    "path": "data/richmond-register/records.json",
    "reviewPath": "data/richmond-register/publication-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "6295b3691b4996a18372dbc2fec894d31f47f9cc",
    "receiptGitBlob": "fb0b72387b07ee1e4b85c33d170810fb76954179",
    "artifactBytes": 114872,
    "receiptBytes": 2062,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "shelburne-decisions",
    "domain": "money",
    "title": "Shelburne grant approvals",
    "path": "data/shelburne/decision.json",
    "reviewPath": "data/shelburne/decision-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "9ae2cbc1f2fb6f01f86113dc63f228acc4bf3717",
    "receiptGitBlob": "2b6ec153018d624c7910498a77f455e2af45489a",
    "artifactBytes": 39037,
    "receiptBytes": 1566,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "shelburne-payments",
    "domain": "money",
    "title": "Shelburne reported paid grants",
    "path": "data/shelburne/paid.json",
    "reviewPath": "data/shelburne/paid-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "328124ac51dc9f4fbc58709fb82f6f9209987440",
    "receiptGitBlob": "3c80b11af12cdb280d9e444236817817e37737cc",
    "artifactBytes": 50338,
    "receiptBytes": 1779,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "sources",
    "domain": "assurance",
    "title": "Original source inventory",
    "path": "data/source-references/records.json",
    "reviewPath": "data/source-references/publication-review.json",
    "sections": [
      "references",
      "reviewedEvidence",
      "priorityQueue"
    ],
    "artifactGitBlob": "5196037ab119317e2d445f76c01483e8e7b22831",
    "receiptGitBlob": "79abfaffb2aea0bb601cb92c57c94e443e4bfabf",
    "artifactBytes": 167777,
    "receiptBytes": 1842,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "suppliers",
    "domain": "delivery",
    "title": "Reviewed supplier-label associations",
    "path": "data/suppliers/labels.json",
    "reviewPath": "data/suppliers/publication-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "ff006e69b6342f07248fbd61c4c22d91782082ea",
    "receiptGitBlob": "1b257e497f37ecf9d6d3da4d92c12f8a09404c4b",
    "artifactBytes": 654978,
    "receiptBytes": 1433,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "tenders",
    "domain": "delivery",
    "title": "Tender observation archive",
    "path": "data/tenders/tender-index.json",
    "reviewPath": "data/tenders/publication-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "9437570e67a20e35a9817af7c11506943590ea02",
    "receiptGitBlob": "a3b4285d6a7de24b918befd4335ad1071e8b6a76",
    "artifactBytes": 6006,
    "receiptBytes": 1090,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "transfer-links",
    "domain": "money",
    "title": "Program funding comparison links",
    "path": "data/transfers/links.json",
    "reviewPath": "data/transfers/links-review.json",
    "sections": [
      "links"
    ],
    "artifactGitBlob": "0e770af10355008bf2f16bf577094e4cc27bb544",
    "receiptGitBlob": "0c3cbc3c28560a02485a67808f92b8de683533f5",
    "artifactBytes": 14049,
    "receiptBytes": 1914,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "federal-transfers",
    "domain": "money",
    "title": "Federal payment disclosures to Nova Scotia",
    "path": "data/transfers/records.json",
    "reviewPath": "data/transfers/publication-review.json",
    "sections": [
      "records",
      "summaries"
    ],
    "artifactGitBlob": "28673dff3ad2346f6d5b070b0c9975781be6c5ad",
    "receiptGitBlob": "62fff8b39695c60406ddf06495e396e03f02d17b",
    "artifactBytes": 369986,
    "receiptBytes": 1891,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "transit",
    "domain": "services",
    "title": "Transit reliability and accessible trips",
    "path": "data/transit/records.json",
    "reviewPath": "data/transit/publication-review.json",
    "sections": [
      "records"
    ],
    "artifactGitBlob": "8d2d822bb96524d6976653753b9821f7ad373728",
    "receiptGitBlob": "8b21efef3c6c0a9a42ef1f3db8d588413f865d3f",
    "artifactBytes": 9448,
    "receiptBytes": 3636,
    "reviewedOn": "2026-11-11"
  },
  {
    "id": "transit-finance",
    "domain": "money",
    "title": "Transit revenue and cost context",
    "path": "data/transit-finance/context.json",
    "reviewPath": "data/transit-finance/publication-review.json",
    "sections": [
      "revenueRecords",
      "costRecords"
    ],
    "artifactGitBlob": "ae462ca14bd50ca913eacd675093ff14cbde5102",
    "receiptGitBlob": "29fdea62551bc57acc43013d9b3310691f4dc8d6",
    "artifactBytes": 9269,
    "receiptBytes": 4838,
    "reviewedOn": "2026-11-11"
  },
  {
    "id": "akerley",
    "domain": "delivery",
    "title": "Akerley reservoir approval",
    "path": "data/water-approvals/akerley.json",
    "reviewPath": "data/water-approvals/akerley-review.json",
    "sections": [
      "facts"
    ],
    "artifactGitBlob": "a2711d3fda05ec9e7aaee4ad27ffdd612c13beae",
    "receiptGitBlob": "e70f57425495b41870eadf3e8a49b61a59c2194b",
    "artifactBytes": 6806,
    "receiptBytes": 1786,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "cowie",
    "domain": "delivery",
    "title": "Cowie Hill reservoir approval chain",
    "path": "data/water-approvals/cowie.json",
    "reviewPath": "data/water-approvals/cowie-review.json",
    "sections": [
      "facts"
    ],
    "artifactGitBlob": "e84975398ec8828160d57c44e43d73b2bc1dfc89",
    "receiptGitBlob": "4d738936406cee818305fc7812c086fe54b09c00",
    "artifactBytes": 7493,
    "receiptBytes": 1915,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "churchill-prior",
    "domain": "delivery",
    "title": "Churchill prior retained context",
    "path": "data/water-projects/m10687-v1.json",
    "reviewPath": "data/water-projects/m10687-v1-review.json",
    "sections": [
      "facts"
    ],
    "artifactGitBlob": "5c9b18ac8069dadae7a6704e6e496e126010c7a3",
    "receiptGitBlob": "314e02a9afedd9fdc7c4f4174d3ff4cc89ffb1bc",
    "artifactBytes": 6594,
    "receiptBytes": 2309,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "churchill",
    "domain": "delivery",
    "title": "Churchill decision context",
    "path": "data/water-projects/m10687.json",
    "reviewPath": "data/water-projects/m10687-review.json",
    "sections": [
      "facts"
    ],
    "artifactGitBlob": "6ec6970fdadba43c3012aa20a9f81258e9d39cd2",
    "receiptGitBlob": "9a2541e3c5a57b124f87de22e4f1dcdd97f7db45",
    "artifactBytes": 12456,
    "receiptBytes": 1812,
    "reviewedOn": "2026-10-28"
  },
  {
    "id": "water-projects",
    "domain": "delivery",
    "title": "Halifax Water selected closeouts",
    "path": "data/water-projects/records.json",
    "reviewPath": "data/water-projects/publication-review.json",
    "sections": [
      "records",
      "reconciliations"
    ],
    "artifactGitBlob": "c93c03f14cbceab1f83178c8cb8841227a153252",
    "receiptGitBlob": "1f6882df6de2300fd1b6fdca08afe62aeb0075db",
    "artifactBytes": 18115,
    "receiptBytes": 2244,
    "reviewedOn": "2026-10-28"
  }
].map(e=>Object.freeze({...e,sections:Object.freeze(e.sections)})));
export const DOMAINS=Object.freeze({services:'Services & communities',money:'Treasury & funding',delivery:'Assets & delivery',assurance:'Assurance & evidence'});
export const entry=id=>CATALOG.find(e=>e.id===id);
