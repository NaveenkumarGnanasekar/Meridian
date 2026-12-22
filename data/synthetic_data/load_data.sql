-- Load synthetic data (run from the folder that contains synthetic_data/). Requires nbfc_schema.sql applied first.
SET search_path = nbfc;
\copy nbfc.pincodes (pincode, city, district, state, city_tier, lat, lon) FROM 'synthetic_data/pincodes.csv' CSV HEADER
\copy nbfc.pincode_stats (pincode, stat_year, population, households, income_index, business_density, vehicle_density) FROM 'synthetic_data/pincode_stats.csv' CSV HEADER
\copy nbfc.branches (branch_id, branch_code, name, pincode, opened_on, closed_on, branch_type, lat, lon) FROM 'synthetic_data/branches.csv' CSV HEADER
\copy nbfc.employees (employee_id, branch_id, full_name, role, joined_on, left_on, max_active_leads, is_active) FROM 'synthetic_data/employees.csv' CSV HEADER
\copy nbfc.products (product_id, code, name, category, min_amount, max_amount, min_tenure_m, max_tenure_m, is_active) FROM 'synthetic_data/products.csv' CSV HEADER
\copy nbfc.employee_skills (employee_id, product_id) FROM 'synthetic_data/employee_skills.csv' CSV HEADER
\copy nbfc.eligibility_rules (rule_id, product_id, rule_name, params, valid_from, valid_to) FROM 'synthetic_data/eligibility_rules.csv' CSV HEADER
\copy nbfc.pricing_grid (grid_id, product_id, segment, min_amount, max_amount, min_rate, max_rate, processing_fee_pct, valid_from, valid_to) FROM 'synthetic_data/pricing_grid.csv' CSV HEADER
\copy nbfc.policy_documents (doc_id, product_id, title, version, status, effective_from, file_path) FROM 'synthetic_data/policy_documents.csv' CSV HEADER
\copy nbfc.policy_chunks (chunk_id, doc_id, chunk_index, content) FROM 'synthetic_data/policy_chunks.csv' CSV HEADER
\copy nbfc.competitors (competitor_id, name, competitor_type) FROM 'synthetic_data/competitors.csv' CSV HEADER
\copy nbfc.competitor_rates (rate_id, competitor_id, product_category, pincode, city, rate_min, rate_max, tenure_min_m, tenure_max_m, processing_fee_pct, observed_on, source, verification_status, verified_by) FROM 'synthetic_data/competitor_rates.csv' CSV HEADER
\copy nbfc.campaigns (campaign_id, name, channel, product_id, starts_on, ends_on, spend) FROM 'synthetic_data/campaigns.csv' CSV HEADER
\copy nbfc.customers (customer_id, full_name, mobile, email, birth_year, employment_type, monthly_income, pincode, home_branch_id, rm_id, onboarded_on, marketing_consent, consent_updated_at) FROM 'synthetic_data/customers.csv' CSV HEADER
\copy nbfc.leads (lead_id, created_at, campaign_id, source, full_name, mobile, email, pincode, product_interest, requested_amount, employment_type, income_band, consent_to_contact, customer_id, duplicate_of, conversion_score, assigned_to, assigned_at, status, lost_reason) FROM 'synthetic_data/leads.csv' CSV HEADER
\copy nbfc.loans (loan_id, customer_id, product_id, branch_id, sourced_by, lead_id, sanctioned_amount, disbursed_amount, interest_rate, tenure_months, processing_fee, disbursed_on, status, closed_on) FROM 'synthetic_data/loans.csv' CSV HEADER
\copy nbfc.loan_installments (loan_id, installment_no, due_date, due_amount, paid_on, paid_amount, dpd) FROM 'synthetic_data/loan_installments.csv' CSV HEADER
\copy nbfc.customer_snapshots (customer_id, snapshot_month, products_held, active_loans, outstanding, max_dpd_12m, revenue_month, servicing_cost, last_contact_on, pd_12m, lgd, is_active) FROM 'synthetic_data/customer_snapshots.csv' CSV HEADER
\copy nbfc.lead_stage_events (event_id, lead_id, stage, occurred_at, actor_type) FROM 'synthetic_data/lead_stage_events.csv' CSV HEADER
\copy nbfc.interactions (interaction_id, lead_id, customer_id, occurred_at, channel, direction, actor_type, message) FROM 'synthetic_data/interactions.csv' CSV HEADER
\copy nbfc.appointments (appointment_id, lead_id, customer_id, employee_id, branch_id, appt_type, scheduled_at, status) FROM 'synthetic_data/appointments.csv' CSV HEADER
\copy nbfc.copilot_sessions (session_id, employee_id, lead_id, customer_id, started_at, question, inputs, rule_result, answer, cited_chunks, feedback) FROM 'synthetic_data/copilot_sessions.csv' CSV HEADER
\copy nbfc.offers (offer_id, customer_id, product_id, offered_on, channel, offered_by, is_control, outcome, outcome_on, loan_id) FROM 'synthetic_data/offers.csv' CSV HEADER
\copy nbfc.quotes (quote_id, lead_id, customer_id, product_id, branch_id, employee_id, quoted_on, amount, tenure_months, our_rate, competitor_id, competitor_rate, outcome, lost_reason, loan_id) FROM 'synthetic_data/quotes.csv' CSV HEADER
\copy nbfc.branch_monthly_ops (branch_id, month, staff_count, footfall, operating_cost) FROM 'synthetic_data/branch_monthly_ops.csv' CSV HEADER
-- reset identity sequences after loading explicit ids
DO $$ DECLARE r record; BEGIN
 FOR r IN SELECT c.table_name, c.column_name FROM information_schema.columns c WHERE c.table_schema='nbfc' AND c.is_identity='YES' LOOP
  EXECUTE format('SELECT setval(pg_get_serial_sequence(%L,%L), COALESCE((SELECT max(%I) FROM nbfc.%I),1))', 'nbfc.'||r.table_name, r.column_name, r.column_name, r.table_name);
 END LOOP; END $$;