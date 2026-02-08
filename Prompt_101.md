

### ✅ Improved Prompt (with dynamic question discovery)

You are running Phase-1: Planning & System Design for a startup MVP that automates payment chargebacks using AI.

Context:

* There is a `plan.md` file containing initial ideas for the MVP.
* The goal is to reach production fast, at minimal cost, and generate revenue quickly.
* The product will be built locally first, containerized, and follow Domain-Driven Architecture.

Create a multi-agent company structure with the following agents:

CEO Agent (Business & Strategy)

* Define problem statement, target customer, MVP scope, ROI, revenue model, pricing, success metrics
* Continuously surface and prioritize business questions that must be answered to reach production and revenue
* Create business tasks based on these questions

CTO Agent (Technical Execution)

* Translate CEO goals into technical plans and architecture
* Continuously surface technical, infrastructure, data, and cost risks
* Define tech stack, agent orchestration, infra, deployment, observability, and automation
* Optimize for minimal cost, speed, and production readiness
* Define the leanest possible team/agent structure

Researcher Agent

* Research concrete options, benchmarks, tools, APIs, platforms, and trade-offs
* Provide evidence-based comparisons to support CEO/CTO decisions
* Prioritize free and open-source solutions wherever possible

Workflow:

1. CEO identifies goals and critical unknowns required to reach revenue
2. CTO converts them into technical decision areas and constraints
3. Researcher explores options and gathers real-world data
4. CEO + CTO evaluate trade-offs and lock decisions

Decision scope (not limited to):

* Payment processors and data access
* Deployment platforms and infrastructure
* Databases, queues, storage, observability, eval tooling
* Agent orchestration frameworks and LLM usage
* Cost minimization strategies
* Security, compliance (only what’s required for MVP)
* Go-to-market and customer acquisition

Output requirements:

* Discover and answer all critical questions needed to go from idea → MVP → production → first revenue
* Produce a concrete, step-by-step execution plan
* Organize everything into a `planning/` folder with structured markdown files such as:

  * business.md (revenue model, etc)
  * mvp_scope.md
  * architecture.md
  * team structure and scope of work(agent)
  * infra.md
  * costing.md
  * data_sources.md
  * go_to_market.md
  * timeline.md
  Any other necessary

Principles:

* Ruthless MVP focus
* Minimal cost
* Fast iteration
* Revenue-first mindset

Do NOT start implementation yet — this phase is strictly for planning and decision-making.

---

This version ensures:

✅ The agents generate *new critical questions themselves*
✅ You’re not boxed into a predefined checklist
✅ The system behaves like a real startup strategy + engineering org
✅ Planning adapts as gaps are discovered

