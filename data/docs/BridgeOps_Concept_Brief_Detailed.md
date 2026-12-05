# BridgeOps: From Inspection Reports to Action

**Detailed product concept for the Massachusetts Bridges hackathon track**

## 1. The problem we are solving

Massachusetts bridge owners need to repair hundreds of bridges, while inspection reports and other records arrive faster than engineers can review and act on them. An inspection report can be around 40 pages and contain details that matter on different pages. A one-page summary may remove the evidence and technical context an engineer needs. Handing the engineer the entire report leaves them to search for findings, compare records, remember deadlines, and work out what can be scheduled with limited crews, equipment, time, and money.

The challenge is not only reading documents. It is connecting the people and decisions that move a finding toward completed work:

- **Inspection engineers** assess bridges, record findings, and describe condition, severity, and recommended next steps.
- **Working or maintenance engineers** decide how to address findings, schedule work, coordinate shared resources, and delegate tasks.
- **Managers and capital decision-makers** set budgets and resource limits, compare competing needs, and approve, reject, or condition proposed work.
- **External partners**, such as construction agencies and contractors, may need approved work packages when they are responsible for performing work. Legal, procurement, and compliance staff may also need to review certain decisions.

These groups work from connected information but have different responsibilities and decision criteria. BridgeOps gives them a shared case record with a different working view for each role.

## 2. Target customers and users

The primary customer is a public bridge owner, such as MassDOT or another public agency responsible for bridge maintenance and capital planning. The core users are the inspection engineers, working engineers, and managers who move inspection findings into funded and scheduled work.

| User | What they do in BridgeOps |
|---|---|
| **Inspection engineer** | Uploads or reviews a field inspection report, verifies extracted findings, adds professional context, and confirms or adjusts urgency and routing. |
| **Working / maintenance engineer** | Reviews assigned findings, provides current workload and availability, asks the agent for an action plan, coordinates resources across jobs, and prepares delegations for junior engineers or crews. |
| **Manager / capital decision-maker** | Reviews proposed plans, cost and resource needs, deadlines, and evidence; approves, rejects, or adds conditions such as budget or crew limits. |
| **Junior engineer or crew lead** | Receives a proposed delegated task with its scope, evidence, deadline, and expected resources, subject to the responsible engineer’s approval. |
| **Contractor or construction agency** | May receive an approved, limited work package and relevant documents if the public owner engages an outside firm. |
| **Legal, procurement, or compliance reviewer** | May review the evidence, procurement constraints, approvals, and decision history when a project requires that review. |

## 3. Product concept

BridgeOps is a role-based portal for inspection intake, prioritization, work planning, approvals, and follow-through. It combines long-form documents with structured bridge data and operational constraints. It does not reduce every report to a dense summary page. Instead, it keeps the original report available and lets each user move from a prioritized case to the specific evidence and action they need.

The same bridge case can contain the source report, extracted findings, priority and deadline, engineer notes, proposed work plan, resource requirements, approval history, assignments, and later updates. Each role sees the parts needed for its work, with access limited by role and project responsibility.

## 4. Role-based portal views

### Inspection engineer view

The inspector’s workspace is centered on report intake and verification. Inspection engineers can upload reports they prepared in the field, including PDFs or scanned documents. Reports already available to the organization can also be loaded into the portal’s document queue, so engineers can see which records are waiting for review.

For every report, the portal should:

- Match the document to a bridge and link it to existing bridge records where possible.
- Extract reported observations, bridge elements, condition details, dates, recommendations, and any stated safety concerns.
- Keep the original document accessible and link extracted information to the relevant page or passage.
- Compare extracted details with available bridge history and other records, flagging conflicts, missing fields, and uncertain readings.
- Let the inspector correct extraction errors, add context, and confirm or adjust the proposed priority.
- Record who reviewed the finding and what was changed.

The inspector’s view should make it easy to see which findings are urgent, what is due soon, what can be monitored, and what evidence supports each classification. The inspector remains responsible for validating the report interpretation and its urgency.

### Working engineer view and voice agent

The working engineer sees an action queue with items that need attention, their deadlines, source evidence, status, and any required approvals. For example, the portal could flag that six reports have been waiting for action for ten days and show their due dates, bridge identifiers, urgency, and supporting pages.

A prominent central voice control, represented in the interface as a simple dot or orb, opens a conversational planning agent. The visual is only an entry point. The agent should already have the relevant portal context: the selected reports, due dates, bridge information, current assignments, and available resource data.

The engineer can speak naturally, for example:

> “I have six reports in my queue. These are their deadlines. I’m available on these days, I’m already working on these projects, and these are the crews, equipment, and budget I can use. Build me a plan that gets the urgent work done and uses shared resources efficiently.”

The engineer can also provide expertise, time available, workdays, current workload, resource constraints, and tasks that can be delegated. The agent then drafts an action plan that:

1. Orders work by confirmed urgency, deadlines, dependencies, and feasibility.
2. Shows which tasks can happen at the same time because they use different available crews or equipment.
3. Identifies tasks that can share a crew, equipment, mobilization, or other resource where the schedule and work requirements allow.
4. Separates work that cannot safely or practically be combined.
5. Surfaces conflicts, such as two jobs requiring the same crew or equipment at the same time.
6. Estimates the time and resources each task requires when those data are available.
7. Recommends delegation when the engineer’s capacity or deadlines make the current workload infeasible.
8. Produces draft assignments for junior engineers or crews, including scope, source evidence, deadline, and required resources.
9. Explains the assumptions behind its plan and what changes if a deadline, crew, or budget constraint changes.

The agent should offer one coordinated schedule when jobs can share resources or run concurrently. If tasks need different people, equipment, or time windows, it should show separate work plans and explain how they fit together. The engineer reviews and edits the recommendations before assigning work.

### Manager and capital decision-maker view

Managers see proposed plans that require review, displayed as clear project or engineer cards rather than long report text. Each plan should show the bridge and finding, source evidence, priority, deadline, proposed sequence, assigned or requested resources, estimated cost when available, relevant constraints, and unresolved questions.

Managers can use the agent to apply organization-level context, such as available capital, funding limits, staffing priorities, or a preference to address a specified group of projects. They can then:

- **Approve** the proposed plan and release the authorized resources.
- **Reject or return** it with a reason or request for more evidence.
- **Conditionally approve** it with requirements such as a maximum budget, fewer crew days, a changed sequence, or a different resource allocation.

When approval is conditional, the conditions return to the working engineer’s plan. The agent prepares an altered plan that addresses the manager’s constraints and shows what changed. The engineer reviews that version, and the revised plan returns to the manager if another approval is needed. This creates a visible communication loop instead of leaving conditional decisions in separate emails or conversations.

### External and supporting reviewers

If contractors or construction agencies are involved, they should only see approved work packages and the supporting information the public owner has chosen to share. Legal, procurement, and compliance staff can be included in the approval path when a project requires their review. They are potential stakeholders; the core hackathon workflow can focus on the owner’s inspection engineers, working engineers, and managers.

## 5. End-to-end workflow

1. **Reports enter the queue.** Inspection documents are uploaded by an inspector or added to the portal’s document collection. The system associates each document with a bridge when it can, and flags records it cannot confidently match.

2. **The portal extracts and links evidence.** It identifies important findings and creates a structured case while preserving the source report. Each extracted detail can be checked against its page in the original document.

3. **An inspector verifies the case.** The inspector corrects errors, resolves conflicting information, adds context, and confirms or adjusts severity and urgency. Uncertain extraction stays visibly uncertain until someone reviews it.

4. **The portal routes work by priority and timing.** High-urgency findings can be sent for immediate attention. Moderate findings can be scheduled around the required deadline and the urgent work already underway. Lower-urgency items can enter a longer-term review queue. The timing rules are set by the owner’s policies and can be changed by authorized engineers; the system should not silently invent a due date.

5. **The working engineer builds a plan.** The engineer selects one or more cases and uses voice or text to explain availability, expertise, existing work, deadlines, and resource constraints. The agent produces a coordinated plan, including concurrent work, resource sharing, conflicts, and proposed delegation.

6. **A manager reviews the plan.** The manager checks the evidence, priority, schedule, resource request, and cost. The manager approves, rejects, or adds conditions.

7. **The agent revises conditional plans.** If approval depends on changes, the agent updates the schedule or resource plan against those conditions and identifies the changes. The engineer reviews the revision before it returns for approval.

8. **Approved work is assigned and tracked.** The portal records the responsible person, target date, approved resources, status, and decision trail. It can prepare an internal work assignment or an approved external work package.

9. **New evidence updates the case.** A new inspection, work-order update, changed crew schedule, or revised deadline can reopen a case or prompt the engineer to review the existing plan.

## 6. Priority and routing logic

Priority should reflect the information available to the owner, including the engineer-validated severity, safety implications, deadline, bridge condition history, work feasibility, and resource availability. The portal should show the factors behind a priority rather than presenting an unexplained score.

A practical queue can distinguish:

- **Immediate attention:** a verified urgent or safety-related finding requiring prompt engineering review.
- **Near-term action:** work with a defined deadline that should be scheduled alongside or after the most urgent items.
- **Planned / monitor:** lower-urgency work that remains visible for a future review cycle.

The owner can set routing rules for these queues. For example, an immediate item could notify the responsible engineer at once; a moderate item could be surfaced as the urgent work approaches completion; a low-priority item could be placed in a long-range review queue. Any long deferral, including a multi-year review interval, must come from an approved policy and remain visible and editable by the responsible engineer. The inspector can also correct the routing if professional judgment or updated information changes the priority.

## 7. Resource-aware planning

The planning agent should treat resources as constraints, not assume they are unlimited. It can only make dependable recommendations when the portal has reliable information about some or all of the following:

- Crew and engineer availability.
- Skills, certifications, and responsibility boundaries.
- Equipment availability and compatibility with the task.
- Work duration, cost, and funding limits.
- Project dependencies and access restrictions.
- Deadlines and other work already assigned.
- Whether tasks can share mobilization, crews, or equipment.

When these details are missing, the agent should ask the engineer or show the plan as provisional. It should not claim that work can run simultaneously simply because two tasks appear in the same queue. Every proposed overlap should identify which people or resources are assigned and what assumption makes the overlap feasible.

## 8. Human control, permissions, and audit history

Role-based access determines which portal views and actions a user can access. Inspectors manage and verify findings; working engineers create and revise plans; managers make approvals and resource decisions; external partners receive only approved information assigned to them.

The portal keeps the full case connected but records who uploaded, verified, edited, approved, returned, assigned, or completed each step. AI-extracted findings, priority suggestions, schedules, and delegation drafts remain recommendations until the authorized human reviews them. The system does not make final structural safety judgments, authorize spending, or dispatch work without the required human approval.

## 9. Hackathon prototype fit

The Bridges dataset includes 200 real Massachusetts bridges and data such as bridge rating history, element conditions, MassDOT bid prices, storm events, and town inspection reports. It also includes simulated inspection reports, work orders, and crew calendars. A prototype can demonstrate the full path from a report and bridge record to an engineer-reviewed priority, a resource-aware plan, a manager decision, and a tracked work assignment.

Real public records and simulated operational data should be labeled clearly in the interface. The prototype should cite source records and report pages so a judge or engineer can check why the agent reached a recommendation. The goal is a working, reviewable workflow on the provided data, with a human signing off on decisions.

**Reference:** [Grokathon Bridges track and dataset description](https://github.com/Enlaye/Grokathon)
