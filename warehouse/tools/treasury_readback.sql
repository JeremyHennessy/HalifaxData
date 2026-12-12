-- Read-only queries against the exact offline Treasury research successor.
-- CAD. Retained-data arithmetic, not current budget, payments or legal authority.
SELECT check_id, fiscal_year, computed_cad, reported_cad, residual_cad
FROM treasury_equation ORDER BY fiscal_year, check_id;
SELECT t.check_id, t.side, SUM(f.value_cad*t.coefficient) AS recomputed_cad
FROM treasury_equation_term AS t JOIN fiscal_facts AS f ON f.fact_id=t.fact_id
GROUP BY t.check_id,t.side ORDER BY t.check_id,t.side;
SELECT o.order_number,r.fiscal_year,r.reported_cad,r.summed_column_ii_cad,r.residual_cad
FROM treasury_order_reconciliation AS r JOIN appropriation_orders AS o USING(order_id)
ORDER BY r.fiscal_year;
SELECT a.appropriated_entity,c.fiscal_year,c.numeric_status,c.column_i_cad,c.budget_cell_cad,
       c.column_i_minus_budget_cad,c.supplemental_cad,b.source_locator,o.source_url
FROM treasury_appropriation_comparison AS c
JOIN appropriation_clauses AS a USING(clause_id)
JOIN appropriation_orders AS o ON o.order_id=a.order_id
LEFT JOIN budget_cells AS b ON b.id=c.budget_cell_id
ORDER BY c.fiscal_year,a.clause;
