"""Content of the builders session page (builders.html). Plain Python data, inserted as JSON by build.py, so SQL and
YAML with backticks and quotes need no escaping. Step fields: t title, where (UI path), text, p (prompt), code
[[label, text]], links [[label, path, query]], check, note, pill/pillT, docs [[label, docs path]], ex (exercise)."""

S = "harborlab.builders_sandbox"
G = "harborlab.portcall_gold"

METRIC_VIEW = f"""CREATE OR REPLACE VIEW {S}.<initials>_overinvoicing_metrics
WITH METRICS LANGUAGE YAML AS $$
version: 1.1
comment: Final DA lines against their quote, per port, region, port agent, buyer type and expense category. Amounts in EUR.
# The fact: one row per final DA line
source: {G}.expense_reconciliation
# The dimensions: each fact row matches exactly one port and one buyer (many-to-one)
joins:
  - name: port_dim
    source: harborlab.portcall_silver.port
    on: source.port_name = port_dim.name
  - name: buyer_dim
    source: harborlab.portcall_silver.buyer
    on: source.buyer_name = buyer_dim.name
dimensions:
  - name: Port
    expr: port_name
    comment: Port of the port call, for example Rotterdam.
  - name: Region
    expr: port_dim.region
    comment: Region of the port, for example North Europe or Mediterranean. From the port dimension.
    synonyms: [area, geography]
  - name: Country
    expr: port_dim.country
    comment: Country of the port. From the port dimension.
  - name: Port agent
    expr: agent_name
    comment: The local agent company that handled the call and billed the DA.
    synonyms: [agent, agency]
  - name: Buyer type
    expr: buyer_dim.company_type
    comment: Kind of customer behind the port call (SHIPOWNER, OPERATOR or CHARTERER). From the buyer dimension.
    synonyms: [customer type, client type]
  - name: Expense category
    expr: expense_category
    comment: Type of cost on the DA line, for example Port dues, Towage or Pilotage.
measures:
  - name: Lines checked
    expr: COUNT(1)
    comment: Number of final DA lines compared with their quote.
  - name: Lines over quote
    expr: COUNT(1) FILTER (WHERE verdict = 'OVER_QUOTE')
    comment: Lines billed more than 2% above their quote (verdict OVER_QUOTE).
    synonyms: [overcharged lines]
  - name: Over-invoiced amount EUR
    expr: SUM(over_invoiced_amount_eur)
    comment: Final amount minus quoted amount on lines over the quote, in EUR.
    synonyms: [overcharge, billed above the quote]
$$;

ALTER VIEW {S}.<initials>_overinvoicing_metrics
SET TAGS ('subject_area' = 'over-invoicing', 'owner' = '<initials>');"""

QUERY_MV = f"""SELECT `Port`,
       MEASURE(`Lines checked`)                   AS lines_checked,
       MEASURE(`Lines over quote`)                AS lines_over_quote,
       ROUND(MEASURE(`Over-invoiced amount EUR`)) AS over_invoiced_eur
FROM {S}.<initials>_overinvoicing_metrics
GROUP BY ALL
ORDER BY over_invoiced_eur DESC
LIMIT 5"""

QUERY_MV_DIMS = f"""-- Region comes from the port table, Buyer type from the buyer table: no join in your query
SELECT `Region`, `Buyer type`,
       ROUND(MEASURE(`Over-invoiced amount EUR`)) AS over_invoiced_eur
FROM {S}.<initials>_overinvoicing_metrics
GROUP BY ALL
ORDER BY over_invoiced_eur DESC
LIMIT 6"""

INSTRUCTIONS = f"""# Over-invoicing agent

## Purpose
Answers DA analysts' questions about over-invoicing on final DA lines: where port agents billed above the quote, by how much, and which lines to dispute. The data is mock data for a workshop.

## Data sources
- {S}.<initials>_overinvoicing_metrics: totals and rankings by port, port agent and expense category. Query its measures with MEASURE().
- {G}.expense_reconciliation: one row per final DA line. Use it for anything the metric view does not have, such as vessel, customer (buyer_name), region or month.
- Query the two sources separately; do not join them.

## Money
- For totals and comparisons across lines, use the *_eur columns. quoted_amount, final_amount and variance_vs_quote are in the line's own currency (EUR or USD).

## Clarification
When users ask which lines to dispute but do not name a port or a port agent, you must ask a clarification question first, for example: "Which port or port agent should I look at?"

## Instructions you must follow when providing summaries
- Respond in the language of the question, for example Greek when the question is in Greek.
- Give amounts in EUR, rounded to whole euros.
- Include the date range covered in the results.
- Cite the table and column names used in your analysis.
- Use bullet points to structure multi-part summaries."""

EXAMPLE_SQL = f"""-- Same port agent, same expense category, over the quote 3 or more months in a row
WITH monthly AS (
  SELECT agent_name, expense_category, call_month,
         SUM(over_invoiced_amount_eur) AS over_invoiced_eur
  FROM {G}.expense_reconciliation
  WHERE verdict = 'OVER_QUOTE'
  GROUP BY ALL
),
runs AS (
  SELECT *, add_months(call_month, -CAST(ROW_NUMBER() OVER (
           PARTITION BY agent_name, expense_category ORDER BY call_month) AS INT)) AS run_id
  FROM monthly
)
SELECT agent_name, expense_category,
       COUNT(*) AS months_in_a_row, MIN(call_month) AS first_month, MAX(call_month) AS last_month,
       ROUND(SUM(over_invoiced_eur)) AS over_invoiced_eur
FROM runs
GROUP BY agent_name, expense_category, run_id
HAVING COUNT(*) >= 3
ORDER BY months_in_a_row DESC, over_invoiced_eur DESC"""

BENCH_1 = f"""SELECT ROUND(SUM(over_invoiced_amount_eur)) AS recoverable_eur
FROM {G}.expense_reconciliation
WHERE expense_category <> 'Cash to master'"""

BENCH_2 = f"""SELECT CASE WHEN MONTH(call_month) = 1 THEN 'Tariff reset month' ELSE 'Rest of year' END AS season,
       ROUND(100 * SUM(over_invoiced_amount_eur) / SUM(final_amount_eur), 1) AS over_invoiced_pct_of_spend
FROM {G}.expense_reconciliation
GROUP BY ALL
ORDER BY season DESC"""

AUDIT = """-- Questions per day, per surface (Genie One chat or a Genie Agent)
SELECT event_date,
       CASE WHEN service_name = 'genieChat' THEN 'Genie One chat' ELSE 'Genie Agents' END AS surface,
       COUNT(*)                          AS questions,
       COUNT(DISTINCT user_identity.email) AS users
FROM system.access.audit
WHERE action_name IN ('createGenieChatResponse', 'genieStartConversationMessage',
                      'genieCreateConversationMessage', 'createConversationMessage')
  AND event_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY event_date DESC"""

COST = """-- Genie usage per day: GENIE_FREE_USAGE is the free allowance for users
SELECT usage_date, sku_name,
       ROUND(SUM(usage_quantity), 2) AS dbus
FROM system.billing.usage
WHERE billing_origin_product = 'GENIE'
  AND usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY usage_date DESC"""

GRANTS = f"""GRANT USE CATALOG ON CATALOG harborlab TO `harborlab-consumers`;
GRANT USE SCHEMA, SELECT ON SCHEMA {G} TO `harborlab-consumers`;"""

BUNDLE = """# databricks.yml (Declarative Automation Bundles, direct deployment engine)
bundle:
  name: da-audit-agent
  engine: direct

resources:
  genie_spaces:
    da_audit:
      title: DA audit
      description: Final DA lines against quote and invoice, verdicts, payments on hold.
      warehouse_id: ${var.warehouse_id}
      file_path: ./da_audit.geniespace.json
      permissions:
        - group_name: harborlab-consumers
          level: CAN_RUN"""

WIKI = """## What this is
Over-invoicing on final DA lines: how many lines we checked, how many were billed above the quote, and by how much.

## How to use it
- Over quote = the final line is more than 2% above its quote (Page: Verdict).
- Over-invoiced amount = final amount minus quoted amount, in EUR (Page: Over-invoiced amount).
- Group by Port, Region, Country, Port agent, Buyer type or Expense category. Region and Country come from the port table, Buyer type from the buyer table.

## Owner
DA audit data team. Mock data for the workshop."""

# [icon, color, title, one line, what, [[docs path, label]], [chapter id, step label]]
HABITS = [["i-target", "blue", "Scope and audience", "One topic, one audience, few tables.", "Each agent covers one business area for one audience, so Genie picks the right tables and joins.", [["genie-agents/best-practices#define-the-purpose-of-your-agent", "One topic and one audience per agent"], ["genie-agents/best-practices#start-small", "Five or fewer tables, few columns; 50 is the hard limit"], ["genie-agents/set-up#configure-settings", "Describe the purpose in the agent description"]], ["ch1", "Step 1"]], ["i-text", "green", "Data and metadata", "Describe everything in Unity Catalog.", "Genie reads Unity Catalog comments, keys and synonyms to choose the right tables, columns and joins.", [["genie-agents/best-practices#start-small", "Clear UC table and column descriptions"], ["genie-agents/tune-quality#knowledge-mining-recommendations", "PK and FK become join relationships"], ["genie-agents/tune-quality#hide-or-show-relevant-columns", "Pre-join into views or metric views; hide confusing columns"]], ["ch2", "Steps 2 to 4"]], ["i-code", "lava", "Teach with SQL", "SQL over prose, every time.", "Example queries and SQL expressions show Genie the exact logic, which works better than describing it in text.", [["genie-agents/tune-quality#add-example-sql-queries-and-functions", "Example SQL titled with the typical phrasing"], ["genie-agents/tune-quality#trusted-assets", "Parameters and SQL functions as trusted assets"], ["genie-agents/tune-quality#define-sql-expressions", "SQL expressions for measures, filters, fields"], ["genie-agents/tune-quality#define-join-relationships", "Join relationships when keys are not enough"]], ["ch5", "Step 5"]], ["i-eye", "orange", "Prompt matching", "Match values users actually type.", "Maps what users type, such as \"tik tok\", to the value stored in the data, such as \"TikTok Ads\".", [["genie-agents/tune-quality#manage-format-assistance", "Format assistance is on by default"], ["genie-agents/tune-quality#prompt-matching-components", "Entity matching on categorical strings: up to 120 columns, 1,024 values each"], ["genie-agents/tune-quality#prompt-matching-components", "A row filter excludes the whole table from prompt matching"]], ["ch5", "Step 5.2"]], ["i-chat", "navy", "Instructions last", "Text only for global rules.", "Text instructions are open to interpretation: keep them for rules that SQL and metadata cannot express.", [["genie-agents/best-practices#choose-the-right-instruction-type", "Text only for global rules SQL cannot express"], ["genie-agents/best-practices#prompt-genie-to-ask-clarification-questions", "Explicit clarification triggers"], ["genie-agents/best-practices#customize-summaries", "A summary section; no conflicts with the SQL"]], ["ch5", "Step 5.3"]], ["i-check", "blue", "Evaluate and monitor", "Measure before and after every change.", "Benchmarks are test questions with known answers; rerun them to see whether a change helped or hurt.", [["genie-agents/monitor#use-benchmarks-to-test-alternate-question-phrasings", "Benchmarks with two to four phrasings per question"], ["genie-agents/monitor#analyze-a-benchmark-run-with-genie-code", "Rerun after every change; analyze a run with Genie Code"], ["genie-agents/monitor#response-feedback", "Monitor tab and feedback; feedback alone changes nothing"]], ["ch6", "Steps 6 and 7"]], ["i-shield", "green", "Govern", "Answers run as the asking user.", "Every answer runs with the asking user's permissions, so row filters and column masks still apply.", [["genie-agents/concepts#how-data-access-works", "Data access is always the end user's own UC identity"], ["genie-agents/set-up#share-a-genie-agent", "Row filters and column masks apply per user"], ["genie-agents/set-up#share-a-genie-agent", "Users need SELECT and CAN VIEW or CAN RUN"], ["genie-agents/set-up#assign-certification-to-a-genie-agent", "Certify the agent; deprecate legacy assets"]], ["ch8", "Step 8"]], ["i-server", "lava", "Compute and cost", "Serverless warehouse, user identity.", "Queries run on your SQL warehouse; serverless starts quickly and scales with demand.", [["genie-agents/set-up#configure-settings", "Pro or serverless warehouse; serverless recommended"], ["genie-agents/troubleshooting#performance-issues", "Queries over 5 minutes are cancelled: use views or trusted assets"], ["genie/", "User usage free through January 31, 2027; service principals billed"]], ["ch10", "Step 10"]], ["i-git", "orange", "Lifecycle", "Start small, ship as code.", "Begin with a small pilot, then keep the agent in Git and deploy it like any other code.", [["genie-agents/best-practices#start-small", "Start small and plan to iterate"], ["genie-agents/best-practices#deploy-and-version-your-agent-with-declarative-automation-bundles", "Agents as code: bundles or the management APIs"], ["genie-agents/set-up#clone-a-genie-agent", "Clone to test changes; add agents gradually"]], ["ch9", "Step 9"]]]

DATA = {
 "title": "Genie builders session: from tables to a trusted agent",
 "hero": {
   "kick": "Hands-on session for data teams",
   "h1": "From tables to a trusted Genie agent",
   "lede": "One hour on the core business: the final DA lines our analysts check every day. Describe the data, define the business terms, build one metric view and one agent, test it with benchmarks, watch it in production, ship it to Genie One, deploy it like code and run it at scale.",
   "facts": [["i-db", "One gold table: 3,338 final DA lines"], ["i-box", "Your sandbox: harborlab.builders_sandbox"], ["i-check", "Reference agent: DA audit"]],
 },
 "TERMS": {
   "domain": "A business area in Discover, for example Disbursement Accounts, built on a governed tag. Assets with the tag appear in the domain, and every Page belongs to one domain.",
   "metric view": "Governed business metrics in Unity Catalog, written once in YAML. Genie, dashboards and SQL all use the same definition.",
   "benchmark": "A test question with its correct SQL answer. Genie runs it again after every change and scores the result.",
   "Page": "A governed business definition in Discover. Genie One uses published Pages and cites them.",
   "wiki": "A rich description of one table or view in Catalog Explorer, with sources. Beta.",
   "certified": "A data owner marked the asset as trusted (governed tag system.certification_status). Genie prefers certified assets.",
   "OVER_QUOTE": "The verdict of a final line billed more than 2% above its quote.",
 },
 "FLOW": [
   {"c": "navy", "i": "i-db", "t": "Data", "s": "One gold table, the columns that matter"},
   {"c": "blue", "i": "i-text", "t": "Describe", "s": "Descriptions, a <span class=\"term\">wiki</span>, certification"},
   {"c": "green", "i": "i-page", "t": "Define", "s": "Business terms as <span class=\"term\">Page</span>s"},
   {"c": "orange", "i": "i-chart", "t": "Measure", "s": "One <span class=\"term\">metric view</span>"},
   {"c": "lava", "i": "i-agent", "t": "Agent", "s": "Instructions, example SQL, <span class=\"term\">benchmark</span>s"},
   {"c": "navy", "i": "i-one", "t": "Ship and run", "s": "Genie One, monitoring, budgets"},
 ],
 "STATS": [["3,338", "final DA lines"], ["1,538", "over the quote"], ["15", "ports"], ["30", "port agents"], ["13", "expense categories"]],
 "PERSONA": {
   "who": "Data team", "sub": "Data engineers, analysts and curators",
   "def": "You prepare the data, the definitions and the agents. Business users only ask.",
   "goal": "Our goal: every answer a DA analyst gets is right, explained and governed.",
   "close": "Business users ask. <b>We make sure the answer is right.</b>",
   "do": [["i-code", "Write SQL and YAML"], ["i-tag", "Describe and certify data"], ["i-agent", "Build and test agents"], ["i-chart", "Watch usage and cost"]],
   "dont": [["i-alert", "Answer every question by hand"], ["i-branch", "Build one dashboard per question"], ["i-users", "Give everyone access to everything"]],
 },
 "CH": [
  {"id": "ch0", "c": "navy", "icon": "i-flag", "k": "Start", "t": "Before you start", "d": "Sandbox, the plan",
   "why": "Five minutes: your sandbox, who we are, and what we build.",
   "steps": [
     {"t": "Type your initials", "iniField": True, "text": "Two or three letters, for example <b>dk</b>. They fill in every <span class=\"ini-static\">&lt;initials&#62;</span> on this page and in everything you copy, so your tables and views never overwrite anyone else's."},
     {"t": "Open the workspace", "where": ["Open the workspace"], "text": "Sign in with your work email. You have workspace and SQL access, so you see the full workspace, not only Genie One."},
     {"t": "Who we are today", "persona": True},
     {"t": "What we build", "flow": True, "text": "A small <b>Over-invoicing</b> agent on the final DA lines: the question the business asked in their workshop, <i>how much was billed above the quote?</i> The full <b>DA audit</b> agent is the reference."},
     {"t": "Your sandbox", "text": f"Create everything in <code>{S}</code> and put your initials in every name (for example <code>dk_overinvoicing_metrics</code>), so nobody overwrites anyone else. Your initials from the first step are filled in everywhere."},
   ]},
  {"id": "chbp", "nosid": True, "c": "orange", "icon": "i-check", "k": "Guide", "t": "Agent best practices", "d": "Nine habits",
   "why": "Nine habits from the official docs. Every step of this session applies one of them: the chip on each card takes you to the step.",
   "steps": [
     {"t": "The nine habits", "habits": HABITS, "cards": [["Open the best practices page", "The same nine habits as an interactive page, to keep open while you build.", "https://koritadenada.github.io/genie-deep-dive/#1/bp"]], "docs": [["Best practices", "genie-agents/best-practices"], ["Tune quality", "genie-agents/tune-quality"]]},
   ]},
  {"id": "ch1", "c": "blue", "icon": "i-db", "k": "Step 1", "t": "The data", "d": "Small and focused",
   "why": "Start small. The docs recommend five or fewer tables per agent, and only the columns that matter.",
   "steps": [
     {"t": "Look at the table", "links": [["Open the table expense_reconciliation", "/explore/data/harborlab/portcall_gold/expense_reconciliation"]], "where": ["Catalog", "harborlab", "portcall_gold", "expense_reconciliation"], "text": "One row per final DA line: port, port agent, expense category, quote, final amount, the rule's verdict and the over-invoiced amount. 51 columns, of which the agent needs a handful.", "sample": {"cols": ["agent_name", "expense_category", "quoted_amount_eur", "final_amount_eur", "over_invoiced_amount_eur", "verdict"], "rows": [["Pierhead Agency Rotterdam", "Port dues", "7,395.55", "9,947.20", "2,551.65", "OVER_QUOTE"], ["Compass Ship Agency Rotterdam", "Towage", "13,831.04", "13,634.19", "0.00", "MATCH"], ["Pierhead Agency Rotterdam", "Pilotage", "7,830.73", "10,319.21", "2,488.48", "OVER_QUOTE"]], "cap": "Three real lines from Rotterdam, six of the 51 columns. <b>OVER_QUOTE</b>: billed more than 2% above the quote, the difference is the over-invoiced amount. <b>MATCH</b>: within 2% of the quote."}, "docs": [["Best practices", "genie-agents/best-practices"]]},
     {"t": "Ask the table one question", "links": [["Open the SQL editor", "/sql/editor"]], "where": ["SQL editor"], "text": "Open the SQL editor, paste the query and run it. It groups the final DA lines by <i>verdict</i>, the result of the rule that compares each final amount with its quote, and for each verdict counts the lines and adds up how much was billed above the quote.", "code": [["SQL", f"SELECT verdict, COUNT(*) AS lines, ROUND(SUM(over_invoiced_amount_eur)) AS over_invoiced_eur\nFROM {G}.expense_reconciliation\nGROUP BY ALL\nORDER BY lines DESC"]], "check": "One row per verdict, the most common first: how often each outcome happens, and where the money is. Only <b>OVER_QUOTE</b> lines carry an over-invoiced amount; all the other verdicts show 0. This is the number the business asks about."},
   ]},
  {"id": "ch2", "c": "green", "icon": "i-text", "k": "Step 2", "t": "Describe and define tables", "d": "Descriptions, wikis",
   "why": "Genie reads the column descriptions and the table wiki before it writes SQL. This is the cheapest quality you can add.",
   "steps": [
     {"t": "Read good column descriptions", "links": [["Open the table expense_reconciliation", "/explore/data/harborlab/portcall_gold/expense_reconciliation"]], "where": ["Catalog", "expense_reconciliation", "Columns"], "text": "Every column says what it means in business words, including its values (for example <i>verdict</i> and <i>review_action</i>). Use <b>AI generate</b> for a first draft on your own tables, and always review it."},
     {"t": "Make your own copy of the table", "links": [["Open the SQL editor", "/sql/editor"]], "where": ["SQL editor"], "text": "A wiki belongs to one table, so everyone works on their own copy of expense_reconciliation in the sandbox. <i>LIKE</i> copies the columns with their descriptions, not the wiki; five rows are enough.", "code": [["SQL", f"CREATE TABLE {S}.<initials>_expense_reconciliation\nLIKE {G}.expense_reconciliation USING DELTA;\n\nINSERT INTO {S}.<initials>_expense_reconciliation\nSELECT * FROM {G}.expense_reconciliation LIMIT 5;"]], "check": "A new table <b>&lt;initials&gt;_expense_reconciliation</b> in builders_sandbox: the same 51 columns, all with their descriptions, 5 rows and no wiki yet."},
     {"t": "Exercise: generate a wiki for your table", "ex": True, "pill": "beta", "pillT": "Wikis: Beta", "links": [["Open builders_sandbox", "/explore/data/harborlab/builders_sandbox"], ["Open the gold table and its wiki", "/explore/data/harborlab/portcall_gold/expense_reconciliation"]], "where": ["Catalog", "builders_sandbox", "&lt;initials&gt;_expense_reconciliation", "Overview", "Create wiki"], "text": "Open your table. On the <b>Overview</b> tab click <b>Create wiki</b>, then ask the Genie Code pane in the wiki editor to draft it from the table, its columns and their descriptions. Review the draft and <b>Save as draft</b>. Then compare it with the published wiki on the gold table.", "check": "A draft wiki on your table: a one-line description, a page body (what one row is, the key columns, caveats) and its sources. <b>Publish</b> makes it visible to everyone who can see the table.", "note": "You created the table, so you own it and can write its wiki.", "docs": [["Table wikis", "uc-semantics/wikis"]]},
   ]},
  {"id": "ch3", "c": "orange", "icon": "i-page", "k": "Step 3", "t": "Business Definitions, Pages", "d": "Domains, Pages",
   "why": "Domains organize the assets and the Pages by business area. A wiki explains one table. A Page defines a business term that can span many assets, in the words people actually use. Genie One uses published Pages in every chat and cites them.",
   "steps": [
     {"t": "Domains: the business areas", "pill": "pp", "pillT": "Domains: Public Preview", "links": [["Open Discover", "/discover"]], "where": ["Discover", "Disbursement Accounts", "DA Audit"], "text": "A <span class=\"term\">domain</span> groups assets by business area, so business users find data by team, not by catalog. Each domain is a governed tag: the tag <i>Operations</i> shows as <b>Disbursement Accounts</b> (renaming changes only the display name), and the subdomain <b>DA Audit</b> is the tag <i>Operations/DA Audit</i>. An asset is in a domain when it carries the tag, and every Page belongs to exactly one domain.", "check": "Disbursement Accounts with two subdomains, <b>DA Audit</b> and <b>DA Workflow</b>, each with its own agents, data and Pages.", "note": "Creating subdomains and adding assets needs MANAGE DOMAIN on the domain, or MANAGE DISCOVER for all of them.", "docs": [["Domains and subdomains", "uc-semantics/domains"]]},
     {"t": "Read a business definition", "pill": "beta", "pillT": "Pages: Beta", "links": [["Open the Page Verdict", "/discover/pages/e6c27079-2406-4bd4-9ae4-a0211ff50632"], ["Open the Page Over-invoiced amount", "/discover/pages/d5bf7f13-a328-42c0-905f-c1af40eada86"]], "text": "Pages hold the terms people actually say (overcharged, billed above the quote). Genie One uses published Pages in every chat and cites them.", "docs": [["Pages", "uc-semantics/pages"]]},
     {"t": "Exercise: add a missing Page", "ex": True, "where": ["Discover", "Pages", "Create page"], "text": "<b>Cash to master</b> is where the rule verdicts agree least with the analysts (~88%), and it has no Page yet. Copy each field into the form and <b>Save as draft</b>. Many Pages at once: the Genie Code pane in Pages has <b>Bulk import pages</b>.",
      "fields": [["Title", "Cash to master (CTM)"], ["Domain", "DA Audit"], ["Synonyms", "CTM, cash to master, master cash, cash advance to master"],
                 ["Description", "Cash the port agent hands to the master (captain) on board during the port call, billed in the final DA."],
                 ["Page body", "## Definition\n**Cash to master (CTM)** is cash that the port agent delivers to the master on board during the port call, for example for crew wages or small purchases. The agent pays it out and bills it in the final DA (FDA) as a separate line.\n\n## How we check it\nA CTM line must match the amount the master signed for. It is often quoted at 0 in the PDA and billed later, so compare it with the signed receipt in the final DA pack, not only with the quote.\n\n## Where to find it\nExpense category Cash to master in portcall_gold.expense_reconciliation."]],
      "check": "A draft under <b>Show drafts</b>, used by Genie only for you until a curator publishes it. Then ask Genie One: <i>What is CTM?</i>"},
   ]},
  {"id": "ch4", "c": "lava", "icon": "i-chart", "k": "Step 4", "t": "One metric view", "d": "A small star schema",
   "why": "A metric view defines each KPI once, in YAML, so Genie, dashboards and SQL give the same number. Model it as a small star schema: the DA lines are the fact, joined to two dimension tables, port and buyer. Six dimensions, three measures.",
   "steps": [
     {"t": "Create it", "where": ["SQL editor"], "code": [["SQL + YAML", METRIC_VIEW]], "text": "Your initials from <b>Before you start</b> are filled in (green). If you see <b>&lt;initials&gt;</b> in red, type them there first, so you do not overwrite anyone else. Every dimension and measure has a <i>comment</i> (Genie and Catalog Explorer show it) and <i>synonyms</i>, the words people use. The <i>joins</i> bring in the dimension tables: each DA line matches exactly one port and one buyer (many-to-one), so totals never double. The tags at the end label your view; they are free tags, not domain tags, so your copy stays out of the business domains.", "docs": [["Metric views", "uc-semantics/metric-views/"], ["YAML reference", "uc-semantics/metric-views/yaml-reference"], ["Joins", "metric-views/data-modeling/joins"]]},
     {"t": "Query it with MEASURE()", "code": [["SQL: by port", QUERY_MV], ["SQL: by region and buyer type", QUERY_MV_DIMS]], "text": "The second query groups by columns from the dimension tables, without writing a join: the metric view does it.", "check": "By port: Rotterdam first (~EUR 88k above the quote), then Singapore (~EUR 63k) and Genoa (~EUR 41k), the same numbers the business saw in Genie One. By region and buyer type: North Europe operators (~EUR 67k) and charterers (~EUR 64k) first, then Mediterranean charterers (~EUR 51k). North Europe is the biggest region in total, ~EUR 165k."},
     {"t": "Certify it", "text": "The description is already in the YAML. Certification tells Genie and business users that the data owner trusts this view.", "code": [["SQL", f"SET TAG ON TABLE {S}.<initials>_overinvoicing_metrics `system.certification_status` = `certified`;"]], "note": "Certifying needs permission on the governed tag. If it fails in the sandbox, skip it: the reference metric views are certified already."},
     {"t": "Write its wiki", "pill": "beta", "pillT": "Wikis: Beta", "where": ["Catalog", "your metric view", "Overview", "Create wiki"], "fields": [["Description", "Over-invoicing on final DA lines, per port, region, port agent, buyer type and expense category."], ["Page body", WIKI]], "docs": [["Table wikis", "uc-semantics/wikis"]]},
   ]},
  {"id": "ch5", "c": "blue", "icon": "i-agent", "k": "Step 5", "t": "Build the agent", "d": "Instructions, example SQL",
   "why": "Teach the agent what is not in the data: the analysts' own words and rules. Prioritize SQL (metric views, SQL expressions, example SQL) over text, and keep the text instructions short and never contradictory.",
   "steps": [
     {"t": "Create it", "where": ["Genie Agents", "New"], "text": f"Add two data sources only: your metric view <code>{S}.&lt;initials&gt;_overinvoicing_metrics</code> and the table <code>{G}.expense_reconciliation</code>. Title: <b>&lt;initials&gt; Over-invoicing</b>.", "docs": [["Set up an agent", "genie-agents/set-up"]]},
     {"t": "Tune one column: Port", "where": ["Your agent", "Resources", "your metric view", "Port", "Edit"], "text": "Each column can get extra context for this agent only; Unity Catalog does not change. Open <b>Port</b> and look at each field:<br><b>Description</b>: comes from the comment in your metric view. Edit it here only if this agent needs something different.<br><b>Synonyms</b>: the words your users actually type, in every language they use. Greek colleagues may write <i>λιμάνι</i> (limani) for port.<br><b>Format assistance</b> (Advanced): Genie sees sample values such as <i>Jebel Ali, Antwerp, Valencia</i>, so it knows what a port looks like.<br><b>Entity matching</b> (Advanced): Genie matches the values in a question to the real ones, also with typos, for example <i>Roterdam</i>. Up to 120 text columns per agent.", "fields": [["Synonyms", "harbour, harbor, port of call, λιμάνι, limani"]], "p": "Which λιμάνι has the most over-invoicing?", "check": "Rotterdam (~EUR 88k above the quote): Genie understood the Greek word through the synonym.", "docs": [["Best practices: metadata and synonyms", "genie-agents/best-practices"]]},
     {"t": "General instructions: keep them short", "where": ["Your agent", "Configure", "Instructions"], "code": [["Markdown", INSTRUCTIONS]], "text": "Genie Code can draft the instructions for you. Then cut: keep only what the data and SQL cannot say. This is a Genie Code draft, edited down: what each column means is already in the column descriptions, words like <i>overcharged</i> are synonyms in your metric view and the Pages, and benchmarks belong to another agent. What is left: purpose, which source to use when, one currency rule, one clarification rule, and the summary rules. Summary rules need exactly that heading, at the end, and they only change how Genie writes the answer, not the SQL.", "docs": [["Best practices", "genie-agents/best-practices"]]},
     {"t": "Example SQL: repeat offenders", "where": ["Your agent", "Configure", "Examples", "Add"], "text": "Example SQL is for the questions Genie cannot work out alone. <i>Repeat offender</i> is the analysts' word for a port agent who overcharges the same expense month after month; it is in no column, and the query needs months in a row. First ask the question below <b>before</b> you add the example, then add it and ask again.", "fields": [["Question", "Which port agents are repeat offenders?"]], "code": [["SQL", EXAMPLE_SQL]], "p": "Which port agents are repeat offenders?", "check": "With the example: <b>Pierhead Agency Rotterdam</b>, Towage, over the quote 6 months in a row (March to August 2026, ~EUR 6.4k), then Mainsail Port Services Valencia (Pilotage, 5 months) and Bayview Maritime Antwerp and Portline Services Singapore (Port dues, 4 months each). Without it, Genie guesses: usually the agents with the most over-quote lines in total."},
     {"t": "SQL expression: tariff reset month", "where": ["Your agent", "Configure", "Examples", "Add", "Field"], "text": "<b>A field</b> is a value calculated for every row, used to group or filter by (like a dimension). Ports publish new tariffs on 1 January, but quotes written in December still use the old ones. That knowledge is in the analysts' heads, not in the data. A field puts it into the agent. Ask before and after.", "fields": [["Name", "Tariff reset month"], ["Code", "CASE WHEN MONTH(expense_reconciliation.call_month) = 1 THEN 'Tariff reset month' ELSE 'Rest of year' END"], ["Synonyms", "tariff reset, new tariffs, January tariff change"], ["Instructions", "Ports publish new tariffs on 1 January, so January calls are often billed above quotes written with the old tariff. Use this field when users ask about tariff resets or new tariffs."]], "p": "Are we overcharged more in tariff reset months?", "check": "Yes: in January ~5.1% of the spend is billed above the quote (~EUR 30.5k a month), against ~3.6% the rest of the year (~EUR 20.0k a month). Without the field, Genie has to guess what a tariff reset is.", "docs": [["SQL expressions", "genie-agents/tune-quality#sql-expressions"]]},
     {"t": "SQL expression: recoverable over-invoicing", "where": ["Your agent", "Configure", "Examples", "Add", "Measure"], "text": "<b>A measure</b> is a number added up over many rows with SUM or COUNT (like a KPI). Not every euro above the quote can be claimed back. Cash to master is cash handed to the captain and checked against the signed receipt, not against the quote (see the Page in step 3). A measure gives the business number, not the raw sum.", "fields": [["Name", "Recoverable over-invoicing"], ["Code", "SUM(CASE WHEN expense_reconciliation.expense_category <> 'Cash to master' THEN expense_reconciliation.over_invoiced_amount_eur ELSE 0 END)"], ["Synonyms", "recoverable amount, amount to claim back, recoverable overcharge"], ["Instructions", "The amount above the quote that can be claimed back from port agents, in EUR. Cash to master is excluded: it is checked against the master's signed receipt, not the quote. Use it when users ask what they can recover or claim back."]], "p": "How much can we recover from port agents?", "check": "About <b>EUR 447k</b>, not the EUR 461k of the raw sum: the 141 Cash to master lines (~EUR 14k) are left out.", "docs": [["SQL expressions", "genie-agents/tune-quality#sql-expressions"]]},
   ]},
  {"id": "ch6", "c": "green", "icon": "i-check", "k": "Step 6", "t": "Test with benchmarks", "d": "Questions with answers",
   "why": "A benchmark is a question with its correct SQL. Run them after every change: you see at once what got better or worse.",
   "steps": [
     {"t": "Look at the reference", "where": ["Genie Agents", "DA audit", "Benchmarks"], "text": "Questions with their SQL answers. <b>Run</b> them and open the results: Good when the result matches, Bad otherwise.", "docs": [["Benchmarks", "genie-agents/monitor"]]},
     {"t": "Add two to your agent", "where": ["Your agent", "Benchmarks"], "fields": [["Question", "How much can we recover from port agents?"]], "code": [["SQL answer", BENCH_1]], "text": "Test what you taught it, not what Genie knows anyway. Add 2 to 4 phrasings of each question, for example <i>How much can we claim back?</i>"},
     {"t": "And a second one", "fields": [["Question", "Are we overcharged more in tariff reset months?"]], "code": [["SQL answer", BENCH_2]]},
     {"t": "Run and read", "where": ["Your agent", "Benchmarks", "Run"], "check": "Both Good: about EUR 447k recoverable, and 5.1% of the spend in tariff reset months against 3.6% the rest of the year. If one is Bad, compare the SQL, fix the context (not the question), run again. Remove the measure or the field and run again: the benchmark turns Bad, so you see what each one is worth."},
   ]},
  {"id": "ch7", "c": "orange", "icon": "i-eye", "k": "Step 7", "t": "Watch it in use", "d": "Monitoring, audit log",
   "why": "After go-live, the questions people really ask are the best input for the next round of instructions and benchmarks.",
   "steps": [
     {"t": "The Monitor tab", "where": ["Genie Agents", "DA audit", "Monitor"], "text": "Every question and answer, with ratings and filters by time, user and status. <b>Analyze Agent Usage</b> asks Genie Code to review the last six months.", "docs": [["Monitor an agent", "genie-agents/monitor"]]},
     {"t": "Usage across all agents", "where": ["SQL editor"], "code": [["SQL", AUDIT]], "text": "The audit log is the system of record: every question, every agent, every user."},
   ]},
  {"id": "ch8", "c": "lava", "icon": "i-one", "k": "Step 8", "t": "Ship it to Genie One", "d": "Access, domain, consumers",
   "why": "Business users find the agent in Genie One, by their team, and Genie One sends their questions to it by itself.",
   "steps": [
     {"t": "Access: run the agent and read the data", "where": ["Your agent", "Share"], "text": "Give the group <b>Can run</b> on the agent. Genie runs every query as the asking user, so the group also needs read access to the data:", "code": [["SQL", GRANTS]]},
     {"t": "Put it in its domain and certify it", "where": ["Discover", "Disbursement Accounts", "DA Audit", "Add to Domain"], "text": "The team finds it in its own domain, with the certified badge."},
     {"t": "Who the business users are: Consumer access", "links": [["Open the group harborlab-consumers", "/settings/workspace/identity-and-access/groups/79283127417299"]], "where": ["Settings", "Identity and access", "Groups", "harborlab-consumers"], "text": "Business users get the <b>Consumer access</b> entitlement: they open Genie One, Genie Agents, dashboards and apps that are shared with them, and nothing else (no notebooks, no SQL editor, no Unity Gateway UI). Manage it once, on a group: every user in <b>harborlab-consumers</b> gets the entitlement, and the group gets <b>Can run</b> on each agent (step 8.1), so each user is allowed to use the agent. Genie still runs every query as that user, so Unity Catalog decides which rows they see.", "check": "The group with the entitlement <b>Consumer access</b>. For this workshop it also has Workspace access and Databricks SQL access; for business users in production, Consumer access alone is enough.", "note": "Before many consumer users start, set a budget for them in Unity Gateway (step 10.2).", "docs": [["Entitlements", "security/auth/entitlements"], ["What is consumer access?", "ai-bi/consumers/"]]},
     {"t": "Pin it on the home page", "where": ["Settings", "Appearance", "Genie One home page", "Edit"], "text": "Turn on <b>Pinned content</b> and add the agent, so the team sees it first.", "docs": [["Customize the home page", "genie-one/customize-genie-homepage"]]},
   ]},
  {"id": "ch9", "c": "blue", "icon": "i-git", "k": "Step 9", "t": "Deploy agents like code", "d": "Bundles, CI/CD",
   "why": "Treat the agent like software: it lives in Git, every change is tested with your benchmarks, and only a passing agent reaches the business users.",
   "steps": [
     {"t": "The agent as a bundle", "code": [["YAML", BUNDLE]], "text": "Export the agent, keep it in Git and deploy it with a bundle. The DA audit agent in this workspace is deployed with a bundle like this one.", "docs": [["Bundles: genie_spaces", "dev-tools/bundles/resources"], ["Deploy and version an agent", "genie-agents/best-practices#deploy-and-version-your-agent-with-declarative-automation-bundles"], ["Benchmarks", "genie-agents/monitor#benchmarks"]]},
     {"t": "Take it to production: the CI/CD pipeline", "embed": ["https://koritadenada.github.io/genie-deep-dive/cicd-pipeline.html", "Animated: a pull request deploys to dev, a release to staging runs the benchmark gate, and only an agent above the accuracy bar is promoted to prod. Click a tab in the diagram to open a part."], "cards": [["Deployment guide", "Fast start, deployment lifecycle, onboarding checklist and the six success pillars, with Genie One, Domains, Pages and certification.", "https://koritadenada.github.io/genie-deep-dive/genie-deployment-guide.html"], ["Deployment checklist", "The same guide as a checklist your team ticks off, with owners and due dates per phase.", "https://koritadenada.github.io/genie-deployment-checklist/"], ["CI/CD for Genie Agents", "Copy this repository: the agent and its benchmarks as code, dev, staging and prod, promoted only above 80% accuracy.", "https://github.com/koritadenada/genie-agents-ci-cd"]], "text": "Dev, staging and prod, with your benchmarks as the gate: every change is tested before it reaches users."},
   ]},
  {"id": "ch10", "c": "green", "icon": "i-shield", "k": "Step 10", "t": "Run it at scale", "d": "Cost, budgets, usage",
   "why": "Hundreds of users: know the cost, cap it, and watch the usage.",
   "steps": [
     {"t": "What it costs", "text": "Until 31 January 2027, Genie One and Genie Agents usage by users is free (it shows as <b>GENIE_FREE_USAGE</b>); service principals are billed.", "code": [["SQL", COST]], "docs": [["Monitor Genie cost", "genie/monitor-cost"]]},
     {"t": "Budgets in Unity Gateway", "links": [["Open the budget genie-budget", "https://accounts.cloud.databricks.com/governance/cost/budgets/e3937c9b-1259-4764-ac2b-f5e6660d839e?account_id=f4e379e4-9da6-401f-9bef-7c0fb0da99f1"]], "where": ["Unity Gateway", "Govern", "Budgets"], "text": "Budgets cover pay-per-token models, AI Functions and Genie. This workspace has one: <b>genie-budget</b>, Genie only, an email and a <b>block</b> at USD 10 a month, plus a per-user daily threshold of USD 5.", "check": "Thresholds can email, block usage (users see a budget-exhausted message) or call a webhook. Per-user thresholds reset daily at 00:00 UTC.", "docs": [["Budgets and spend limits", "ai-gateway/budgets"]]},
     {"t": "The usage dashboard", "links": [["Open the dashboard Genie usage and cost", "/dashboardsv3/01f1ee5036ed14e5b9ebc0c9f61be44d/published"]], "where": ["Unity Gateway", "Govern", "Usage Dashboard"], "text": "Unity Gateway has a built-in usage dashboard: spend over time, by service tag and by request tag, with <b>Ask Genie</b> on top. For this workspace there is also <b>Genie usage and cost</b>, built on the audit log and the billing system tables: questions per day in Genie One and in Genie Agents, active users, and Genie DBUs per SKU.", "check": "Questions, active users and Genie DBUs for the last 90 days, and two charts per day. The DBUs show as GENIE_FREE_USAGE."},
   ]},
 ],
 "CAPS": [
   {"c": "blue", "icon": "i-text", "t": "Semantic layer", "items": [["Column descriptions", "ch2"], ["Domains", "ch3", "pp"], ["Pages", "ch3", "beta"], ["Bulk import pages", "ch3"], ["Metric views", "ch4"], ["Table wikis", "ch2", "beta"], ["Certification", "ch4"]]},
   {"c": "lava", "icon": "i-agent", "t": "Agent", "items": [["Best practices", "chbp"], ["General instructions", "ch5"], ["Example SQL", "ch5"], ["SQL expressions", "ch5"], ["Benchmarks", "ch6"]]},
   {"c": "green", "icon": "i-eye", "t": "Operate", "items": [["Monitor tab", "ch7"], ["Audit log", "ch7"], ["Consumer access", "ch8"], ["Budgets", "ch10"], ["Usage dashboard", "ch10"], ["Bundles", "ch9"], ["CI/CD", "ch9"]]},
 ],
 "MORE": [
   ["Business users workshop", "The Genie One storyline for the business teams.", "./"],
   ["Deployment checklist", "From a validated agent to an enterprise rollout.", "https://koritadenada.github.io/genie-deployment-checklist/"],
   ["Best practices", "Curate an effective Genie Agent.", "genie-agents/best-practices"],
 ],
}
