-- NBFC Sales & Branch Distribution platform: PostgreSQL schema (v0.1, proposal)
-- Conventions: ids are bigint identity; all event tables carry timestamps so
-- features can be built "as of" a date (no leakage); money in INR;
-- all personal data is synthetic. Enumerations use CHECK constraints.
-- Optional extensions (enable when the module needs them):
--   CREATE EXTENSION IF NOT EXISTS postgis;   -- territory module
--   CREATE EXTENSION IF NOT EXISTS vector;    -- co-pilot retrieval

CREATE SCHEMA IF NOT EXISTS nbfc;
SET search_path = nbfc;

-- ============ 1. Geography and organisation ============
CREATE TABLE pincodes (
  pincode       char(6) PRIMARY KEY,
  city          text NOT NULL,
  district      text,
  state         text NOT NULL,
  city_tier     smallint NOT NULL CHECK (city_tier BETWEEN 1 AND 4),
  lat           numeric(9,6) NOT NULL,
  lon           numeric(9,6) NOT NULL
);

-- Demographic and market data by year (territory demand model)
CREATE TABLE pincode_stats (
  pincode           char(6) REFERENCES pincodes,
  stat_year         smallint,
  population        integer,
  households        integer,
  income_index      numeric(5,2),      -- 0-100, relative
  business_density  numeric(8,2),      -- establishments per sq km
  vehicle_density   numeric(8,2),
  PRIMARY KEY (pincode, stat_year)
);

CREATE TABLE branches (
  branch_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_code  text UNIQUE NOT NULL,
  name         text NOT NULL,
  pincode      char(6) NOT NULL REFERENCES pincodes,
  opened_on    date NOT NULL,
  closed_on    date,
  branch_type  text NOT NULL CHECK (branch_type IN ('metro','urban','semi_urban','rural')),
  lat          numeric(9,6),
  lon          numeric(9,6)
);

-- Fields only the branch can report (volumes are derived from loans/leads)
CREATE TABLE branch_monthly_ops (
  branch_id       bigint REFERENCES branches,
  month           date,                -- first day of month
  staff_count     smallint NOT NULL,
  footfall        integer,
  operating_cost  numeric(14,2),
  PRIMARY KEY (branch_id, month)
);

CREATE TABLE employees (
  employee_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_id        bigint NOT NULL REFERENCES branches,
  full_name        text NOT NULL,
  role             text NOT NULL CHECK (role IN ('loan_officer','relationship_manager','branch_manager','regional_head','telecaller')),
  joined_on        date NOT NULL,
  left_on          date,
  max_active_leads smallint DEFAULT 40,
  is_active        boolean NOT NULL DEFAULT true
);

-- ============ 2. Products, rules, policy knowledge ============
CREATE TABLE products (
  product_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code           text UNIQUE NOT NULL,   -- e.g. GOLD, PERSONAL, BUSINESS
  name           text NOT NULL,
  category       text NOT NULL,
  min_amount     numeric(14,2),
  max_amount     numeric(14,2),
  min_tenure_m   smallint,
  max_tenure_m   smallint,
  is_active      boolean NOT NULL DEFAULT true
);

CREATE TABLE employee_skills (
  employee_id bigint REFERENCES employees,
  product_id  bigint REFERENCES products,
  PRIMARY KEY (employee_id, product_id)
);

-- Versioned, rule-based eligibility (one copy used by both agents)
CREATE TABLE eligibility_rules (
  rule_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  product_id   bigint NOT NULL REFERENCES products,
  rule_name    text NOT NULL,
  params       jsonb NOT NULL,           -- e.g. {"min_age":21,"min_income":15000}
  valid_from   date NOT NULL,
  valid_to     date
);

CREATE TABLE pricing_grid (
  grid_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  product_id   bigint NOT NULL REFERENCES products,
  segment      text,                     -- e.g. income band or risk band
  min_amount   numeric(14,2),
  max_amount   numeric(14,2),
  min_rate     numeric(5,2) NOT NULL,    -- % per annum
  max_rate     numeric(5,2) NOT NULL,
  processing_fee_pct numeric(4,2),
  valid_from   date NOT NULL,
  valid_to     date
);

CREATE TABLE policy_documents (
  doc_id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  product_id     bigint REFERENCES products,
  title          text NOT NULL,
  version        text NOT NULL,
  status         text NOT NULL CHECK (status IN ('draft','approved','retired')),
  effective_from date,
  file_path      text
);

CREATE TABLE policy_chunks (
  chunk_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  doc_id      bigint NOT NULL REFERENCES policy_documents,
  chunk_index integer NOT NULL,
  content     text NOT NULL
  -- , embedding vector(384)   -- enable with pgvector
);

-- ============ 3. Customers and lending ============
CREATE TABLE customers (
  customer_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  full_name        text NOT NULL,
  mobile           text NOT NULL,
  email            text,
  birth_year       smallint NOT NULL,
  employment_type  text NOT NULL CHECK (employment_type IN ('salaried','self_employed','business','farmer','other')),
  monthly_income   numeric(12,2),
  pincode          char(6) NOT NULL REFERENCES pincodes,
  home_branch_id   bigint REFERENCES branches,
  rm_id            bigint REFERENCES employees,
  onboarded_on     date NOT NULL,
  marketing_consent boolean NOT NULL DEFAULT false,
  consent_updated_at timestamptz
);

CREATE TABLE loans (
  loan_id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id      bigint NOT NULL REFERENCES customers,
  product_id       bigint NOT NULL REFERENCES products,
  branch_id        bigint NOT NULL REFERENCES branches,
  sourced_by       bigint REFERENCES employees,
  lead_id          bigint,               -- FK added after leads exists
  sanctioned_amount numeric(14,2) NOT NULL,
  disbursed_amount  numeric(14,2),
  interest_rate    numeric(5,2) NOT NULL,
  tenure_months    smallint NOT NULL,
  processing_fee   numeric(12,2),
  disbursed_on     date,
  status           text NOT NULL CHECK (status IN ('sanctioned','active','closed','written_off')),
  closed_on        date
);

CREATE TABLE loan_installments (
  loan_id        bigint REFERENCES loans,
  installment_no smallint,
  due_date       date NOT NULL,
  due_amount     numeric(12,2) NOT NULL,
  paid_on        date,
  paid_amount    numeric(12,2),
  dpd            smallint,                -- days past due when paid or at last check
  PRIMARY KEY (loan_id, installment_no)
);

-- Monthly feature snapshots (cross-sell and lifetime value); built "as of" month end
CREATE TABLE customer_snapshots (
  customer_id     bigint REFERENCES customers,
  snapshot_month  date,
  products_held   smallint,
  active_loans    smallint,
  outstanding     numeric(14,2),
  max_dpd_12m     smallint,
  revenue_month   numeric(12,2),
  servicing_cost  numeric(12,2),
  last_contact_on date,
  pd_12m          numeric(5,4),           -- probability of default, from credit-risk estimate
  lgd             numeric(4,3),
  is_active       boolean,
  PRIMARY KEY (customer_id, snapshot_month)
);

-- ============ 4. Leads and sales funnel ============
CREATE TABLE campaigns (
  campaign_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name         text NOT NULL,
  channel      text NOT NULL CHECK (channel IN ('web','social','search','referral','dsa','walk_in','whatsapp','email')),
  product_id   bigint REFERENCES products,
  starts_on    date,
  ends_on      date,
  spend        numeric(14,2)
);

CREATE TABLE leads (
  lead_id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  created_at       timestamptz NOT NULL,
  campaign_id      bigint REFERENCES campaigns,
  source           text NOT NULL,
  full_name        text,
  mobile           text,
  email            text,
  pincode          char(6) REFERENCES pincodes,
  product_interest bigint REFERENCES products,
  requested_amount numeric(14,2),
  employment_type  text,
  income_band      text,
  consent_to_contact boolean NOT NULL DEFAULT false,
  customer_id      bigint REFERENCES customers,        -- set when matched to an existing customer
  duplicate_of     bigint REFERENCES leads(lead_id),
  conversion_score numeric(5,4),
  assigned_to      bigint REFERENCES employees,
  assigned_at      timestamptz,
  status           text NOT NULL CHECK (status IN ('new','contacted','qualified','appointment_set','visited','sanctioned','disbursed','lost','duplicate')),
  lost_reason      text
);
ALTER TABLE loans ADD FOREIGN KEY (lead_id) REFERENCES leads;

CREATE TABLE lead_stage_events (       -- every status change, time-stamped
  event_id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  lead_id    bigint NOT NULL REFERENCES leads,
  stage      text NOT NULL,
  occurred_at timestamptz NOT NULL,
  actor_type text CHECK (actor_type IN ('agent','employee','customer','system'))
);

CREATE TABLE interactions (            -- chats, calls, messages
  interaction_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  lead_id        bigint REFERENCES leads,
  customer_id    bigint REFERENCES customers,
  occurred_at    timestamptz NOT NULL,
  channel        text NOT NULL CHECK (channel IN ('web_chat','whatsapp','call','sms','email','visit')),
  direction      text NOT NULL CHECK (direction IN ('inbound','outbound')),
  actor_type     text NOT NULL CHECK (actor_type IN ('agent','employee','customer')),
  message        text,
  CHECK (lead_id IS NOT NULL OR customer_id IS NOT NULL)
);

CREATE TABLE appointments (
  appointment_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  lead_id        bigint REFERENCES leads,
  customer_id    bigint REFERENCES customers,
  employee_id    bigint NOT NULL REFERENCES employees,
  branch_id      bigint REFERENCES branches,
  appt_type      text NOT NULL CHECK (appt_type IN ('branch_visit','field_visit','call')),
  scheduled_at   timestamptz NOT NULL,
  status         text NOT NULL CHECK (status IN ('booked','completed','no_show','cancelled'))
);

CREATE TABLE copilot_sessions (
  session_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  employee_id   bigint NOT NULL REFERENCES employees,
  lead_id       bigint REFERENCES leads,
  customer_id   bigint REFERENCES customers,
  started_at    timestamptz NOT NULL,
  question      text,
  inputs        jsonb,                   -- customer details entered
  rule_result   jsonb,                   -- eligibility and indicative figures
  answer        text,
  cited_chunks  bigint[],
  feedback      smallint CHECK (feedback IN (-1,0,1))
);

-- ============ 5. Cross-sell history ============
CREATE TABLE offers (
  offer_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id  bigint NOT NULL REFERENCES customers,
  product_id   bigint NOT NULL REFERENCES products,
  offered_on   date NOT NULL,
  channel      text,
  offered_by   bigint REFERENCES employees,
  is_control   boolean NOT NULL DEFAULT false,   -- held-out group, needed for uplift
  outcome      text CHECK (outcome IN ('accepted','declined','no_response')),
  outcome_on   date,
  loan_id      bigint REFERENCES loans
);

-- ============ 6. Market and pricing ============
CREATE TABLE competitors (
  competitor_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name          text UNIQUE NOT NULL,
  competitor_type text CHECK (competitor_type IN ('bank','nbfc','fintech','other'))
);

CREATE TABLE competitor_rates (
  rate_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  competitor_id bigint NOT NULL REFERENCES competitors,
  product_category text NOT NULL,
  pincode       char(6) REFERENCES pincodes,
  city          text,
  rate_min      numeric(5,2),
  rate_max      numeric(5,2),
  tenure_min_m  smallint,
  tenure_max_m  smallint,
  processing_fee_pct numeric(4,2),
  observed_on   date NOT NULL,
  source        text NOT NULL,
  verification_status text NOT NULL DEFAULT 'unverified' CHECK (verification_status IN ('unverified','verified','rejected')),
  verified_by   bigint REFERENCES employees
);

CREATE TABLE quotes (
  quote_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  lead_id        bigint REFERENCES leads,
  customer_id    bigint REFERENCES customers,
  product_id     bigint NOT NULL REFERENCES products,
  branch_id      bigint NOT NULL REFERENCES branches,
  employee_id    bigint REFERENCES employees,
  quoted_on      date NOT NULL,
  amount         numeric(14,2) NOT NULL,
  tenure_months  smallint NOT NULL,
  our_rate       numeric(5,2) NOT NULL,
  competitor_id  bigint REFERENCES competitors,
  competitor_rate numeric(5,2),          -- best known rival offer at quote time
  outcome        text NOT NULL CHECK (outcome IN ('won','lost','pending')),
  lost_reason    text,
  loan_id        bigint REFERENCES loans
);

-- ============ 7. Model outputs and governance ============
CREATE TABLE model_runs (
  run_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  model_name   text NOT NULL,            -- lead_conversion, cross_sell, branch_expected, ...
  version      text NOT NULL,
  trained_at   timestamptz NOT NULL,
  data_cutoff  date NOT NULL,            -- latest data used for training
  metrics      jsonb,
  UNIQUE (model_name, version)
);

CREATE TABLE predictions (
  prediction_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id        bigint NOT NULL REFERENCES model_runs,
  entity_type   text NOT NULL CHECK (entity_type IN ('lead','customer','branch','pincode','quote')),
  entity_id     text NOT NULL,           -- id as text (pincode is a string)
  product_id    bigint REFERENCES products,
  score         numeric(12,6) NOT NULL,
  rank_in_group integer,
  explanation   jsonb,                   -- SHAP top reasons
  scored_at     timestamptz NOT NULL
);

CREATE TABLE app_users (
  user_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  employee_id bigint REFERENCES employees,
  email       text UNIQUE NOT NULL,
  role        text NOT NULL CHECK (role IN ('admin','officer','rm','branch_manager','regional_head','strategy','analyst')),
  is_active   boolean NOT NULL DEFAULT true
);

CREATE TABLE audit_log (
  audit_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id     bigint REFERENCES app_users,
  action      text NOT NULL,
  entity_type text,
  entity_id   text,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  details     jsonb
);

-- ============ Indexes ============
CREATE INDEX ON leads (created_at);
CREATE INDEX ON leads (mobile);
CREATE INDEX ON leads (assigned_to, status);
CREATE INDEX ON lead_stage_events (lead_id, occurred_at);
CREATE INDEX ON interactions (lead_id, occurred_at);
CREATE INDEX ON loans (customer_id);
CREATE INDEX ON loans (branch_id, disbursed_on);
CREATE INDEX ON offers (customer_id, offered_on);
CREATE INDEX ON quotes (branch_id, quoted_on);
CREATE INDEX ON competitor_rates (product_category, pincode, observed_on);
CREATE INDEX ON predictions (run_id, entity_type, entity_id);

-- ============ Derived view: branch monthly performance ============
CREATE VIEW v_branch_monthly AS
SELECT b.branch_id, o.month, o.staff_count, o.footfall, o.operating_cost,
       COALESCE(l.disbursed_amount,0) AS disbursed_amount,
       COALESCE(l.loans_count,0)      AS loans_count
FROM branch_monthly_ops o
JOIN branches b USING (branch_id)
LEFT JOIN (
  SELECT branch_id, date_trunc('month', disbursed_on)::date AS month,
         sum(disbursed_amount) AS disbursed_amount, count(*) AS loans_count
  FROM loans WHERE disbursed_on IS NOT NULL
  GROUP BY 1,2) l ON l.branch_id = o.branch_id AND l.month = o.month;
