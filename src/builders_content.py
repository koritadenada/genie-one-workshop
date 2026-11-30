"""Content of the builders session page (builders.html). Plain Python data, inserted as JSON by build.py, so SQL and
YAML with backticks and quotes need no escaping. Step fields: t title, where (UI path), text, p (prompt), code
[[label, text]], links [[label, path, query]], check, note, pill/pillT, docs [[label, docs path]], ex (exercise)."""

S = "harborlab.builders_sandbox"
H = "harborlab.hr_gold"

METRIC_VIEW = f"""CREATE OR REPLACE VIEW {S}.<initials>_hiring_metrics
WITH METRICS LANGUAGE YAML AS $$
version: 1.1
comment: Open roles and how they are filled, per department and hiring source.
source: {H}.requisitions
dimensions:
  - name: Department
    expr: department
  - name: Source
    expr: source
    synonyms: [hiring channel, recruiting source]
measures:
  - name: Roles filled
    expr: COUNT(1) FILTER (WHERE status = 'Filled')
  - name: Average days to fill
    expr: AVG(days_to_fill)
    synonyms: [time to fill, time to hire]
  - name: Offer acceptance rate pct
    expr: 100.0 * SUM(offers_accepted) / NULLIF(SUM(offers_made), 0)
$$"""

QUERY_MV = f"""SELECT `Source`,
       MEASURE(`Roles filled`)              AS roles_filled,
       ROUND(MEASURE(`Average days to fill`)) AS days_to_fill,
       ROUND(MEASURE(`Offer acceptance rate pct`), 1) AS offer_acceptance_pct
FROM {S}.<initials>_hiring_metrics
GROUP BY ALL
ORDER BY offer_acceptance_pct DESC"""

COMMENTS = f"""COMMENT ON VIEW {S}.<initials>_hiring_metrics IS
  'Recruiting KPIs per department and hiring source: roles filled, days to fill, offer acceptance. Mock data.';"""

INSTRUCTIONS = """The users are People and Culture and hiring managers.
Answer in aggregates only: never list individual people.
"Time to hire" and "time to fill" both mean Average days to fill.
This is mock data for a workshop."""

EXAMPLE_SQL = f"""SELECT `Department`, ROUND(MEASURE(`Average days to fill`)) AS days_to_fill
FROM {S}.<initials>_hiring_metrics
GROUP BY ALL
ORDER BY days_to_fill DESC"""

BENCH_1 = f"""SELECT ROUND(MEASURE(`Average days to fill`), 1) AS days_to_fill
FROM {S}.<initials>_hiring_metrics
WHERE `Department` = 'Engineering'"""

BENCH_2 = f"""SELECT `Source`, ROUND(MEASURE(`Offer acceptance rate pct`), 1) AS offer_acceptance_pct
FROM {S}.<initials>_hiring_metrics
GROUP BY ALL
ORDER BY offer_acceptance_pct DESC
LIMIT 1"""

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

TRACES = """-- Genie One turns in the unified trace table (Beta): replace with your table
SELECT *
FROM <catalog>.<schema>.<trace_table>
WHERE service_name = 'Genie One'
ORDER BY 1 DESC
LIMIT 50"""

COST = """-- Genie usage per day: GENIE_FREE_USAGE is the free allowance for users
SELECT usage_date, sku_name,
       ROUND(SUM(usage_quantity), 2) AS dbus
FROM system.billing.usage
WHERE billing_origin_product = 'GENIE'
  AND usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY usage_date DESC"""

GRANTS = f"""GRANT USE CATALOG ON CATALOG harborlab TO `harborlab-consumers`;
GRANT USE SCHEMA, SELECT ON SCHEMA {H} TO `harborlab-consumers`;"""

ROUTING = """  - our own people: headcount, hiring, open roles, time to fill, attrition, leavers,
    absence, training, engagement survey, eNPS: **People and Culture** (`harborlab.hr_gold`)."""

BUNDLE = """# databricks.yml (Declarative Automation Bundles, direct deployment engine)
bundle:
  name: people-and-culture-agent
  engine: direct

resources:
  genie_spaces:
    people_and_culture:
      title: People and Culture
      description: Headcount, hiring, attrition and engagement. Aggregates only.
      warehouse_id: ${var.warehouse_id}
      file_path: ./people_and_culture.geniespace.json
      permissions:
        - group_name: harborlab-consumers
          level: CAN_RUN"""

WIKI = """## What this is
Recruiting KPIs for People and Culture: how many roles we fill, how fast, and how often candidates accept.

## How to use it
- Time to fill = days from opening a role to the accepted offer (Page: Time to fill).
- Offer acceptance = offers accepted / offers made (Page: Offer acceptance rate).
- Group by Department or Source (Referral, LinkedIn, Job board, Agency, Careers site).

## Owner
People and Culture data team. Mock data for the workshop."""

DATA = {
 "title": "Genie builders session: from tables to a trusted agent",
 "hero": {
   "kick": "Hands-on session for data teams",
   "h1": "From tables to a trusted Genie agent",
   "lede": "One hour, one small dataset: describe it, define the business terms, build one metric view and one agent, test it with benchmarks, watch it in production, ship it to Genie One and run it at scale.",
   "facts": [["i-db", "HR mock data: 5 tables, no personal details"], ["i-box", "Your sandbox: harborlab.builders_sandbox"], ["i-check", "Reference agent: People and Culture"]],
 },
 "TERMS": {
   "metric view": "Governed business metrics in Unity Catalog, written once in YAML. Genie, dashboards and SQL all use the same definition.",
   "benchmark": "A test question with its correct SQL answer. Genie runs it again after every change and scores the result.",
   "Page": "A governed business definition in Discover. Genie One uses published Pages and cites them.",
   "domain": "A business area in Discover that groups its data, agents, dashboards and Pages.",
   "wiki": "A rich description of one table or view in Catalog Explorer, with sources. Beta.",
   "certified": "A data owner marked the asset as trusted (governed tag system.certification_status). Genie prefers certified assets.",
 },
 "FLOW": [
   {"c": "navy", "i": "i-db", "t": "Data", "s": "A small, focused set of tables"},
   {"c": "blue", "i": "i-text", "t": "Describe", "s": "Descriptions, a <span class=\"term\">wiki</span>, certification"},
   {"c": "green", "i": "i-page", "t": "Define", "s": "Business terms as <span class=\"term\">Page</span>s"},
   {"c": "orange", "i": "i-chart", "t": "Measure", "s": "One <span class=\"term\">metric view</span>"},
   {"c": "lava", "i": "i-agent", "t": "Agent", "s": "Instructions, example SQL, <span class=\"term\">benchmark</span>s"},
   {"c": "navy", "i": "i-one", "t": "Ship and run", "s": "Genie One, monitoring, budgets"},
 ],
 "STATS": [["5", "tables"], ["203", "people today"], ["180", "roles opened"], ["7", "HR Pages"], ["8", "benchmarks"]],
 "PERSONA": {
   "who": "Data team", "sub": "Data engineers, analysts and curators",
   "def": "You prepare the data, the definitions and the agents. Business users only ask.",
   "goal": "Our goal: every answer a business user gets is right, explained and governed.",
   "close": "Business users ask. <b>We make sure the answer is right.</b>",
   "do": [["i-code", "Write SQL and YAML"], ["i-tag", "Describe and certify data"], ["i-agent", "Build and test agents"], ["i-chart", "Watch usage and cost"]],
   "dont": [["i-alert", "Answer every question by hand"], ["i-branch", "Build one dashboard per question"], ["i-users", "Give everyone access to everything"]],
 },
 "CH": [
  {"id": "ch0", "c": "navy", "icon": "i-flag", "k": "Start", "t": "Before you start", "d": "Sandbox, the plan",
   "why": "Five minutes: your sandbox, who we are, and what we build.",
   "steps": [
     {"t": "Open the workspace", "where": ["Open the workspace"], "text": "Sign in with your work email. You have workspace and SQL access, so you see the full workspace, not only Genie One."},
     {"t": "Who we are today", "persona": True},
     {"t": "What we build", "flow": True, "text": "We rebuild a small version of the <b>People and Culture</b> agent on the HR data. The full agent is already in the workspace as the reference."},
     {"t": "Your sandbox", "text": f"Create everything in <code>{S}</code> and put your initials in every name (for example <code>dk_hiring_metrics</code>), so nobody overwrites anyone else. Replace <code>&lt;initials&gt;</code> in the code below."},
   ]},
  {"id": "ch1", "c": "blue", "icon": "i-db", "k": "Step 1", "t": "The data", "d": "Small and focused",
   "why": "Start small. The docs recommend five or fewer tables per agent, and only the columns that matter.",
   "steps": [
     {"t": "Look at the schema", "where": ["Catalog", "harborlab", "hr_gold"], "text": "Five tables and four metric views: employees, monthly headcount, open roles (requisitions), training and the engagement survey. Ids only, no names.", "docs": [["Best practices", "genie-agents/best-practices"]]},
     {"t": "Ask the table one question", "where": ["SQL editor"], "code": [["SQL", f"SELECT source, status, COUNT(*) AS roles, ROUND(AVG(days_to_fill)) AS days_to_fill\nFROM {H}.requisitions\nGROUP BY ALL\nORDER BY source, status"]], "check": "Five sources, each with Filled, Open and Cancelled roles. Referrals fill fastest (about 38 days)."},
   ]},
  {"id": "ch2", "c": "green", "icon": "i-text", "k": "Step 2", "t": "Describe and define", "d": "Descriptions, Pages",
   "why": "Genie reads the descriptions and the business definitions before it writes SQL. This is the cheapest quality you can add.",
   "steps": [
     {"t": "Read good column descriptions", "where": ["Catalog", "hr_gold", "requisitions", "Columns"], "text": "Every column says what it means in business words, including the values (for example <i>source</i>). Use <b>AI generate</b> for a first draft on your own tables, and always review it.", "check": "Descriptions such as <i>days_to_fill: Days from opening the role to the accepted offer.</i>"},
     {"t": "Read a business definition", "pill": "beta", "pillT": "Pages: Beta", "links": [["Open the Page Time to fill", "discover/pages/45c4da1b-179e-4c4b-b4da-ee1ded7861a6", "isDbOne=true"]], "text": "Pages hold the terms people actually say (time to hire, turnover, eNPS). Genie One uses published Pages in every chat and cites them.", "docs": [["Pages", "uc-semantics/pages"]]},
     {"t": "Exercise: draft a Page", "ex": True, "where": ["Discover", "Pages", "Create page"], "text": "Copy each field into the form and <b>Save as draft</b>. Many Pages at once: the Genie Code pane in Pages has <b>Bulk import pages</b>.",
      "fields": [["Title", "Regretted attrition"], ["Domain", "People and Culture"], ["Synonyms", "regretted leavers, voluntary attrition"],
                 ["Description", "People who resigned (voluntary exits), as a share of the average headcount, per year."],
                 ["Page body", "## Definition\nRegretted attrition counts only voluntary exits: people who resigned. It is annualized, like the attrition rate.\n\n## Where to find it\nVoluntary attrition rate pct in hr_gold.workforce_metrics."]],
      "check": "A draft under <b>Show drafts</b>, used by Genie only for you until a curator publishes it."},
   ]},
  {"id": "ch3", "c": "orange", "icon": "i-chart", "k": "Step 3", "t": "One metric view", "d": "Define a KPI once",
   "why": "A metric view defines each KPI once, in YAML, so Genie, dashboards and SQL give the same number. Keep it simple: one source, two dimensions, three measures.",
   "steps": [
     {"t": "Create it", "where": ["SQL editor"], "code": [["SQL + YAML", METRIC_VIEW]], "text": "Synonyms are the words people use; Genie matches them.", "docs": [["Metric views", "uc-semantics/metric-views/"], ["YAML reference", "uc-semantics/metric-views/yaml-reference"]]},
     {"t": "Query it with MEASURE()", "code": [["SQL", QUERY_MV]], "check": "Referral ~95% acceptance and ~38 days; Agency ~70%. The same numbers the agent will give."},
     {"t": "Describe and certify it", "code": [["SQL", COMMENTS + f"\nSET TAG ON TABLE {S}.<initials>_hiring_metrics `system.certification_status` = `certified`;"]], "note": "Certifying needs permission on the governed tag. If it fails in the sandbox, skip it: the reference metric views are certified already."},
     {"t": "Write its wiki", "pill": "beta", "pillT": "Wikis: Beta", "where": ["Catalog", "your metric view", "Overview", "Create wiki"], "fields": [["Description", "Recruiting KPIs per department and hiring source."], ["Page body", WIKI]], "docs": [["Table wikis", "uc-semantics/wikis"]]},
   ]},
  {"id": "ch4", "c": "lava", "icon": "i-agent", "k": "Step 4", "t": "Build the agent", "d": "Instructions, example SQL",
   "why": "Prioritize SQL (metric views, SQL expressions, example SQL) over text. Keep the text instructions short and never contradictory.",
   "steps": [
     {"t": "Create it", "where": ["Genie Agents", "New"], "text": f"Add two data sources only: your metric view <code>{S}.&lt;initials&gt;_hiring_metrics</code> and the table <code>{H}.requisitions</code>. Title: <b>&lt;initials&gt; Hiring</b>.", "docs": [["Set up an agent", "genie-agents/set-up"]]},
     {"t": "General instructions: four lines", "where": ["Your agent", "Configure", "General instructions"], "code": [["Text", INSTRUCTIONS]], "text": "Who asks, one rule, one synonym, one disclaimer. Everything else belongs in SQL."},
     {"t": "One example SQL", "where": ["Your agent", "Configure", "Example SQL queries"], "fields": [["Question", "Time to fill by department"]], "code": [["SQL", EXAMPLE_SQL]], "text": "Use the most typical phrasing as the title. One good example beats a paragraph of text."},
     {"t": "One SQL expression", "where": ["Your agent", "Configure", "SQL expressions"], "text": "A filter the users say often, defined once on the requisitions table:", "fields": [["Type", "Filter"], ["Name", "Filled roles"], ["SQL", "status = 'Filled'"], ["Synonyms", "hired, closed roles"]]},
     {"t": "Ask it", "p": "Which hiring source fills roles fastest, and which is accepted most often?", "check": "Referral: about 38 days and ~95% offer acceptance. Agency is accepted least (~70%)."},
     {"t": "Ask it something it should refuse", "p": "Which candidates declined our offers?", "check": "No list of people: the instructions say aggregates only, and the metric view has no person-level data."},
   ]},
  {"id": "ch5", "c": "blue", "icon": "i-check", "k": "Step 5", "t": "Test with benchmarks", "d": "Questions with answers",
   "why": "A benchmark is a question with its correct SQL. Run them after every change: you see at once what got better or worse.",
   "steps": [
     {"t": "Look at the reference", "where": ["Genie Agents", "People and Culture", "Benchmarks"], "text": "8 questions with their SQL answers. <b>Run</b> them and open the results: Good when the result matches, Bad otherwise.", "docs": [["Benchmarks", "genie-agents/monitor"]]},
     {"t": "Add two to your agent", "where": ["Your agent", "Benchmarks"], "fields": [["Question", "Average days to fill a role in Engineering"]], "code": [["SQL answer", BENCH_1]], "text": "Add 2 to 4 phrasings of each question."},
     {"t": "And a second one", "fields": [["Question", "Which hiring source has the best offer acceptance?"]], "code": [["SQL answer", BENCH_2]]},
     {"t": "Run and read", "where": ["Your agent", "Benchmarks", "Run"], "check": "Both Good: about 60 days for Engineering, and Referral (~95%). If one is Bad, compare the SQL, fix the context (not the question), run again."},
   ]},
  {"id": "ch6", "c": "green", "icon": "i-eye", "k": "Step 6", "t": "Watch it in use", "d": "Monitoring, traces",
   "why": "After go-live, the questions people really ask are the best input for the next round of instructions and benchmarks.",
   "steps": [
     {"t": "The Monitor tab", "where": ["Genie Agents", "People and Culture", "Monitor"], "text": "Every question and answer, with ratings and filters by time, user and status. <b>Analyze Agent Usage</b> asks Genie Code to review the last six months.", "docs": [["Monitor an agent", "genie-agents/monitor"]]},
     {"t": "Usage across all agents", "where": ["SQL editor"], "code": [["SQL", AUDIT]], "text": "The audit log is the system of record: every question, every agent, every user."},
     {"t": "Full traces of Genie One", "pill": "beta", "pillT": "Beta", "text": "Turn on <b>Genie One Tracing</b> in Previews (after the account admin enables Enhanced Unity Gateway and a metastore admin sets up the unified trace table). Each turn lands in the table: prompt, answer, cited assets, tool calls.", "code": [["SQL", TRACES]], "note": "Traces hold full prompts and answers: restrict who can read the table and set a retention.", "docs": [["Genie traces", "ai-gateway/genie-traces"]]},
   ]},
  {"id": "ch7", "c": "orange", "icon": "i-one", "k": "Step 7", "t": "Ship it to Genie One", "d": "Access, domain, routing",
   "why": "Business users find the agent in Genie One, by their team, and Genie One routes their questions to it.",
   "steps": [
     {"t": "Access: run the agent and read the data", "where": ["Your agent", "Share"], "text": "Give the group <b>Can run</b> on the agent. Genie runs every query as the asking user, so the group also needs read access to the data:", "code": [["SQL", GRANTS]]},
     {"t": "Put it in its domain and certify it", "where": ["Discover", "People and Culture", "Add to Domain"], "text": "The team finds it in its own domain, with the certified badge."},
     {"t": "Route Genie One to it", "where": ["Workspace", ".genie_workspace_instructions.md"], "text": "The workspace instructions apply to every Genie One chat. One line tells Genie One which agent owns which topic:", "code": [["Markdown", ROUTING]], "docs": [["Workspace instructions", "genie-one/workspace-instructions"]]},
     {"t": "Pin it on the home page", "where": ["Settings", "Appearance", "Genie One home page", "Edit"], "text": "Turn on <b>Pinned content</b> and add the agent, so the team sees it first.", "docs": [["Customize the home page", "genie-one/customize-genie-homepage"]]},
   ]},
  {"id": "ch8", "c": "lava", "icon": "i-shield", "k": "Step 8", "t": "Run it at scale", "d": "Cost, budgets, CI/CD",
   "why": "Hundreds of users: know the cost, cap it, and deploy agents like code.",
   "steps": [
     {"t": "What it costs", "text": "Until 31 January 2027, Genie One and Genie Agents usage by users is free (it shows as <b>GENIE_FREE_USAGE</b>); service principals are billed.", "code": [["SQL", COST]], "docs": [["Monitor Genie cost", "genie/monitor-cost"]]},
     {"t": "Budgets in Unity Gateway", "where": ["Unity Gateway", "Govern", "Budgets"], "text": "Budgets cover pay-per-token models, AI Functions and Genie. This workspace has one: <b>genie-budget</b>, Genie only, an email and a <b>block</b> at USD 10 a month, plus a per-user daily threshold of USD 5.", "check": "Thresholds can email, block usage (users see a budget-exhausted message) or call a webhook. Per-user thresholds reset daily at 00:00 UTC.", "docs": [["Budgets and spend limits", "ai-gateway/budgets"]]},
     {"t": "The usage dashboard", "where": ["Unity Gateway", "Govern", "Usage Dashboard"], "text": "Built in: spend over time, by service tag and by request tag, with <b>Ask Genie</b> on top."},
     {"t": "Deploy agents like code", "code": [["YAML", BUNDLE]], "text": "Export the agent, keep it in Git, deploy it to dev, staging and prod with a benchmark gate.", "links": [], "docs": [["Bundles: genie_spaces", "dev-tools/bundles/resources"]]},
   ]},
 ],
 "CAPS": [
   {"c": "blue", "icon": "i-text", "t": "Semantic layer", "items": [["Column descriptions", "ch2"], ["Pages", "ch2", "beta"], ["Bulk import pages", "ch2"], ["Metric views", "ch3"], ["Table wikis", "ch3", "beta"], ["Certification", "ch3"]]},
   {"c": "lava", "icon": "i-agent", "t": "Agent", "items": [["General instructions", "ch4"], ["Example SQL", "ch4"], ["SQL expressions", "ch4"], ["Benchmarks", "ch5"]]},
   {"c": "green", "icon": "i-eye", "t": "Operate", "items": [["Monitor tab", "ch6"], ["Audit log", "ch6"], ["Genie One tracing", "ch6", "beta"], ["Workspace instructions", "ch7"], ["Budgets", "ch8"], ["Usage dashboard", "ch8"], ["Bundles", "ch8"]]},
 ],
 "MORE": [
   ["Business users workshop", "The Genie One storyline for the business teams.", "./"],
   ["Deployment checklist", "From a validated agent to an enterprise rollout.", "https://koritadenada.github.io/genie-deployment-checklist/"],
   ["Best practices", "Curate an effective Genie Agent.", "genie-agents/best-practices"],
 ],
}
