# BridgeOps: From Inspection Reports to Action

**Detailed product concept for the Massachusetts Bridges hackathon track**

## 1. The problem

Massachusetts bridge owners need to repair hundreds of bridges, while inspection reports and other records arrive faster than engineers can review and act on them. A report may be around 40 pages, with important details spread across many pages. A one-page summary can strip out evidence and technical specifics; the full report can be difficult to turn into a clear next step. Engineers must also reconcile bridge condition history, deadlines, current projects, crew availability, equipment, time, and money.

This is a coordination problem as well as a document problem. Inspection engineers assess bridges and write findings. Working engineers decide how to address them and schedule the work. Managers and capital decision-makers set budgets and resource limits, weigh competing needs, and approve or condition plans. Contractors or construction agencies may perform approved work, while legal, procurement, or compliance staff may review certain decisions. These people need connected information but different views and decision rights.

## 2. Target customers and users

The primary customer is a public bridge owner, such as MassDOT or another public agency responsible for bridge maintenance and capital planning.

| User | Role in the workflow |
|---|---|
| **Inspection engineers** | Upload field reports, verify extracted findings, add professional context, and confirm or adjust urgency. |
| **Working / maintenance engineers** | Review assigned findings, provide workload and availability, build action plans, coordinate shared resources, and prepare delegations. |
| **Managers / capital decision-makers** | Review proposed timing, evidence, cost, and resource needs; approve, reject, or add conditions such as budget or crew limits. |
| **Junior engineers / crew leads** | Receive proposed delegated tasks with scope, evidence, deadlines, and required resources, subject to their supervisor’s approval. |
| **Contractors / construction agencies** | May receive an approved work package and limited supporting documents when engaged by the public owner. |
| **Legal / procurement / compliance reviewers** | May review the record and constraints when a project requires it. |

## 3. Product concept

BridgeOps is a role-based portal for inspection intake, prioritization, work planning, approvals, and follow-through. It preserves each original report and links findings back to their source pages instead of flattening the document into a dense one-page summary. Each bridge case can hold its source documents, extracted findings, deadlines, engineer notes, proposed plan, requested resources, approvals, assignments, and updates.

The same case remains connected across roles. Access rights determine which work and actions each user can see or take. The intended core users are inspectors, working engineers, and managers; contractor and legal workflows can be added where the owner’s process requires them.

## 4. Role-based portal views

### Inspection engineer view

The inspector’s workspace centers on report intake and verification. Inspectors can upload reports they wrote in the field, including PDFs or scans. Reports already held by the organization can also be loaded into the portal’s document collection, where they appear in an intake queue.

For each report, the portal should:

- Match it to a bridge and related records when possible.
- Extract bridge identifiers, location, observed defects, elements, condition details, dates, recommendations, and stated safety concerns.
- Keep the original report available and link each extracted fact to its page or passage.
- Compare findings with relevant bridge history and other available records.
- Flag uncertain extraction, missing details, and conflicts instead of silently filling gaps.
- Let the inspector correct details, add context, and confirm or change the proposed urgency.
- Record who verified or edited the finding.

The inspector can see the resulting priority list, including which findings need immediate attention, which are due soon, and which can be monitored. Safety, severity, workability, deadlines, and available resources inform the view, but the inspector can correct the classification based on professional judgment.

### Working engineer view and voice agent

The working engineer’s home view is an action queue with reports awaiting action, time in queue, deadlines, source evidence, current status, and required approvals. For example, the portal could notify an engineer that six reports have been waiting for ten days and display each report’s deadline and supporting findings.

A prominent central dot or orb opens the voice-first planning agent. The orb is a UI entry point; the agent’s value is that it already has context from the portal, including the selected reports, bridge records, deadlines, current assignments, and resource data.

The engineer can speak naturally, for example:

> “I have six reports in my queue. These are the deadlines. I’m available on these days, I’m already working on these projects, and these are the crews, equipment, and budget I can use. Build an action plan that handles the urgent work and uses our resources efficiently.”

The engineer can also provide their expertise, working days, available time, existing workload, budget limits, crew and equipment availability, and which tasks may be delegated. The agent drafts a plan that:

1. Orders cases by verified urgency, deadlines, dependencies, and feasibility.
2. Shows which projects can happen at the same time using distinct available crews or equipment.
3. Finds projects that can share a crew, equipment, mobilization, or other resource when timing and task requirements allow.
4. Separates projects that cannot safely or practically be combined.
5. Shows conflicts when two jobs need the same person, crew, or equipment at the same time.
6. Estimates time and resource needs when the data supports an estimate.
7. Recommends delegation if the engineer’s workload or deadlines make the current plan infeasible.
8. Drafts assignments for junior engineers or crews with task scope, source evidence, deadline, and required resources.
9. Explains the assumptions, trade-offs, and effect of changing a deadline, resource, or budget.

The agent can return one coordinated schedule when work can share resources or run concurrently, or separate plans when projects need different people, equipment, or time windows. It should explain how separate plans fit together. The engineer reviews and edits the result before assigning work.

### Manager and capital decision-maker view

Managers see proposed plans awaiting a decision as clear project or engineer cards rather than a wall of report text. A card should show the bridge and finding, source evidence, priority, deadline, proposed sequence, requested resources, estimated cost when available, constraints, and unresolved questions.

A manager can use the agent to add organizational context, such as available capital, funding limits, staffing priorities, or a priority project group. The manager can:

- **Approve** the plan and authorize the proposed resources.
- **Reject or return** it with a reason or request for more evidence.
- **Conditionally approve** it with limits, such as a budget cap, fewer crew days, a different sequence, or different resources.

A conditional approval returns to the working engineer. The agent revises the plan against the manager’s conditions and identifies what changed. The engineer reviews the revised plan; if another approval is needed, the updated version goes back to the manager. The portal keeps this communication and decision history together.

### External and supporting reviewers

Where a contractor or construction agency is engaged, it should see only approved work packages and information the owner has chosen to share. Legal, procurement, and compliance staff can be added to the approval path when required. These are possible stakeholders; the hackathon prototype can focus on the public owner’s inspectors, working engineers, and managers.

## 5. End-to-end workflow

1. **Reports enter the queue.** An inspector uploads a report or an existing document is added to the portal. The portal matches it to a bridge when possible and flags uncertain matches.
2. **The portal extracts and links evidence.** It creates structured findings while preserving the original report. Each detail links to the source page or passage.
3. **The inspector verifies the case.** The inspector corrects errors, resolves conflicts, adds context, and confirms or changes urgency. Uncertain extraction remains flagged until reviewed.
4. **The portal routes findings.** High-priority items can be sent for immediate attention. Moderate items can be surfaced as urgent work nears completion or as their own deadlines approach. Low-priority items can be placed in a planned or long-range queue under owner-approved timing rules.
5. **The working engineer plans.** The engineer selects cases and tells the agent about availability, expertise, current projects, deadlines, crews, equipment, and budget. The agent proposes a feasible sequence, shared-resource opportunities, conflicts, and delegation drafts.
6. **The manager reviews.** The manager sees evidence, priority, deadlines, requested resources, and estimated cost, then approves, rejects, or adds conditions.
7. **Conditional plans are revised.** The agent updates the plan against the manager’s conditions and shows the changes. The engineer reviews the updated version before it returns for any required approval.
8. **Approved work is assigned and tracked.** The portal records the owner, target date, approved resources, status, and decision trail. It can prepare an internal work assignment or authorized contractor package.
9. **New information can reopen a case.** A new inspection, work-order update, crew change, or deadline change can prompt the engineer to revisit the plan.

## 6. Priority, deadlines, and routing

Priority should reflect available evidence, including engineer-verified severity, safety implications, bridge condition history, deadlines, work feasibility, and available resources. The portal should show why a case is prioritized instead of presenting an unexplained score.

A practical queue can distinguish:

- **Immediate attention:** a verified urgent or safety-related finding that needs prompt engineering review.
- **Near-term action:** work with a defined deadline to schedule alongside or after the most urgent tasks.
- **Planned / monitor:** lower-urgency work retained for a future review cycle.

The owner sets timing and notification rules. An immediate item can notify its responsible engineer at once. A moderate item can be surfaced after the urgent work is nearing completion, or earlier if its own deadline requires it. A low item can enter a longer-range queue. The original concept included the example of postponing low-priority work for five years; that interval should be available only if the owner’s inspection policy and a responsible engineer support it, and it must remain visible and editable. The inspector or authorized engineer can change routing when new evidence or professional judgment calls for it.

## 7. Resource-aware planning

The agent treats resources as constraints, not as unlimited capacity. Its recommendations are only as reliable as the available data about:

- Engineer and crew schedules, skills, and responsibility boundaries.
- Equipment availability and task compatibility.
- Task duration, estimated cost, and funding limits.
- Dependencies, access restrictions, deadlines, and other active projects.
- Whether tasks can share a crew, equipment, mobilization, or time window.

When information is missing, the agent asks for it or labels the plan provisional. It should identify which resources make simultaneous work possible and should not claim that jobs can run together solely because they appear in the same queue.

## 8. Permissions, human control, and audit history

Role-based access controls the portal views and available actions. Inspectors verify findings; working engineers create and revise plans; managers approve plans and resource decisions; external partners receive only the approved information assigned to them.

The case record logs who uploaded, verified, edited, approved, returned, assigned, or completed each step. Extracted findings, priorities, schedules, and delegation drafts are recommendations until an authorized human reviews them. The portal does not make final structural safety judgments, authorize spending, or dispatch work without required human approval.

## 9. Hackathon prototype fit

The Bridges track provides 200 real Massachusetts bridges and data such as rating history, element conditions, MassDOT bid prices, storm events, and town inspection reports, alongside simulated inspection reports, work orders, and crew calendars. A prototype can demonstrate an end-to-end path from a report and bridge record to an engineer-verified priority, a resource-aware plan, a manager decision, and a tracked work assignment.

The interface should label public and simulated records clearly. Recommendations should link to the report pages and source records they rely on, so an engineer or judge can check the evidence. The goal is a working, reviewable workflow on the provided data, with a human signing off on decisions.

**Reference:** [Grokathon Bridges track and dataset description](https://github.com/Enlaye/Grokathon)
