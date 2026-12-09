---
layout: post
title: "Cloud data platforms are expensive"
date: 2026-12-08 20:30:00 UTC
last_modified_at: 2026-12-09 17:57:05 UTC
description: "Platform-agnostic ways to rein in Snowflake, Databricks, BigQuery, and data platform spend from right-sizing compute and job cadence to automated tagging and storage hygiene."
tags: [data-platforms, finops]
---

Most modern cloud data platforms don't charge per user. They charge by compute. With AI and ML pushing data to the center of everything, more teams are building pipelines, training models, and querying larger datasets. That pricing model makes it easy to get started, and just as easy for your bill to spike overnight from a few misconfigured jobs.

I've worked across Snowflake, Databricks, and GCP BigQuery, and rolled my own setups on Kubernetes, AWS EMR, and GCP Dataproc. Across all of them, costs get out of hand quickly if you aren't paying attention.

Below are the platform-agnostic approaches I've used to keep spend in check, organized by priority: what to focus on first, the foundational pieces that stop costs from creeping back up, and the later-stage optimizations once the basics are covered.

## Start here

### Weigh engineering time against cloud spend
Before optimizing anything, weigh cost against effort. It's easy to get tunnel vision on the cloud bill. I've seen the opposite problem, where teams get so focused on shaving compute costs that they neglect delivering business value. Spending two weeks of engineering time to save a few hundred dollars a month is a bad trade.

A growing bill isn't automatically a problem either. Track unit economics like cost per TB processed, cost per job, or cost per user so you can tell whether spend is getting less efficient or just scaling with the business.

When it is time to cut costs, lean on the Pareto rule. Data workloads almost always follow a power law: a few top jobs drive most of your spend, the next 10 to 20 drive most of the rest, and the hundreds or thousands after that barely register. Fix the top of the list and leave the long tail alone until it matters.

### Minimize the amount of data a job touches
Data engineering optimization often comes down to one thing: *minimizing the amount of data a job touches to accomplish the same task.*

In my experience, unlike traditional software engineering, this is hard to estimate upfront and is as much art as science. Small, situation-specific decisions can slash your bill or accidentally blow it up, so optimization ends up being an incremental process.

The fundamentals go a long way: partitioning and clustering to reduce scans, pre-filtering early, and using broadcast joins to cut shuffle. Full table refreshes where an incremental load would do are another major cost driver. Reprocessing years of history every night is easy to write, sure, but it gets expensive fast as the table grows. I've seen a single nightly job eat 40% of a team's compute bill because it was doing a full recompute on a 10 TB table, hadn't right-sized its cluster, and was dealing with massive shuffling.

### Question your job cadence
I'm a big fan of SLA-driven development. Before spending days tuning a pipeline, check if it needs to run as often as it does. Running a job every 15 minutes or every hour when the downstream dashboard is checked once a day makes little sense.

If costs are high and time is tight, ask if stakeholders can live with slightly stale data. If they can, dialing back the schedule (especially on non-incremental jobs) or turning it off altogether is an easy win. If not, *then* it's worth investing the time to optimize.

### Tune clusters and warehouses
Engineers without a data platform background (part of why [hiring in this space is so tricky]({% post_url 2026-07-26-data-space-hiring-difficult %})) often pick compute tiers far bigger than they need. Default to a smaller tier, and only bump it up when metrics show it's insufficient (disk spill, OOMs, high latency).

Many engineers also mix up horizontal scaling (concurrency) with vertical scaling (CPU, memory, and disk for a single job). Queueing is usually a horizontal scaling problem, not a vertical one. You see this constantly with dashboards: a single dashboard loads dozens of panels at once and overwhelms a warehouse with concurrency. Teams respond by sizing the warehouse up, which doesn't fix the queueing and just multiplies the bill. A Formula 1 car can do over 210 mph on a track, but it's still stuck crawling in single-lane rush-hour traffic. You need more lanes, not a faster car.

Set aggressive auto-shutoff policies to avoid paying for idle compute. Snowflake warehouses resume in seconds (with a 60-second billing minimum), so 1 minute is a solid default there, while clusters with slower startup times usually need a 5 to 15 minute floor depending on your workflow.

### Don't duplicate prod costs in dev
Too many teams duplicate prod costs in dev and staging by copying full production datasets (on top of the PII risks). Use zero-copy clones where supported, build sampled dev datasets, or point dev workloads at read-only prod tables instead.

Watch dev schedules, too. I've seen costs on major pipelines drop in half just by turning off unneeded daily dev runs while leaving them as manual triggers for testing.

## Build the foundation

### Cloud providers don't prioritize saving you money
Cloud providers are incentivized to bill, so their built-in cost tools usually lag behind the products that drive usage. Use them as a baseline, but expect to build an approach that fits how your org actually operates.

### Keep things simple
Tool sprawl is a huge cost driver. Teams use managed solutions like Databricks' Delta Live Tables (now Spark Declarative Pipelines) while still maintaining custom pipeline setups on the side. Or they run multiple cloud data platforms that do the same thing.

With limited resources, you're better off picking a smaller core set of features and patterns, getting good at optimizing them, and building tooling around them instead of supporting everything.

The same applies to architecture. Keep data and compute in the same region whenever you can. Spreading across regions or constantly moving data out to external tools invites egress and cross-region transfer fees that add up faster than people expect.

### Tagging is a must
If you can't classify your costs, you can't manage them. Set up *automated* tagging for basic metadata like team, service, and environment (prod vs. dev).

Manual tagging doesn't work. It's a classic example of [process slowing teams down without solving the root problem]({% post_url 2026-08-16-death-by-process %}). Tags get missed, you end up running "tag days" to clean up untagged resources and chase teams down, and stuff still slips through. Bake tagging into Terraform/IaC, CI/CD pipelines, or job templates so nobody has to think about it.

### Build observability (and accountability) ahead of time
Set up monitors, alerts, and dashboards *before* you hit a cost overrun so you can catch trends, spikes, and expensive one-offs early.

Dashboards alone won't lower your bill if nobody owns them. Platform teams shouldn't be stuck playing "cost police" (I've been there). Give teams self-serve visibility into their spend and route alerts directly to owners so they can self-manage.

Keep expectations realistic on showback and chargeback. True chargeback is hard to pull off. Shared platform costs are relatively fixed, and splitting them by users, GB stored, or job count usually creates more friction than it's worth. It's easier to have one team own the fixed platform overhead and allocate individual job costs to the teams running them.

### Dedicated compute for large workloads, shared for small ones
Give large, predictable workloads dedicated compute. It avoids the noisy neighbor problem and lets you right-size resources for that specific job without affecting anything else.

Run smaller workloads on shared compute. They're hard to right-size individually, and spinning dedicated clusters up and down causes death by a thousand cuts from startup and teardown overhead. Shared compute is usually easier for teams to use anyway, so it's a win-win.

## Later-stage optimizations

### Don't ignore storage hygiene
Compute gets most of the attention, but storage adds up. Unvacuumed Delta or Iceberg snapshots, long time-travel retention windows, and forgotten staging tables quietly accumulate costs. Small files and messy layouts also slow down metadata operations and scans, which hits your compute bill anyway.

Most of this can be automated, whether through Predictive Optimization in Databricks or recurring maintenance jobs in your orchestrator. Put lifecycle policies and retention defaults on autopilot, and run scheduled checks to flag unused tables and dormant pipelines so teams can clean up their stale assets.

### Use AI to investigate and optimize your jobs
It's still early, but AI is already handy for investigating top spenders. Snowflake Cortex Code, Databricks Genie Code, or your LLM agent of choice can review query plans, check metadata tables, inspect raw data, and look at join patterns much faster than doing it by hand. They're especially good at catching skewed joins or unnecessary full scans. Don't blindly apply every suggestion, of course ([AI works best when you still have situational awareness in the domain]({% post_url 2026-08-06-ai-helps-you-do-more-with-less %})), but it's a fast way to spot inefficiencies you might have missed.

### Spot capacity and committed-use discounts
Once your baseline is clean, look at how you pay for compute. Running fault-tolerant batch workloads on spot or preemptible instances is one of the easiest discounts available.

When spend becomes predictable, negotiate committed-use discounts instead of paying on-demand rates. Just clean up the obvious waste *first*. Locking into a commit on a bloated baseline gives away your leverage, and you want to walk into those negotiations from a position of strength.

### Know the serverless tradeoff
Serverless works well for spiky, unpredictable workloads where you don't want to manage infrastructure, though it's usually more expensive than dedicated batch compute. Dedicated clusters take more effort to tune and maintain, so the tradeoff makes the most sense on heavier, steady-state jobs.

## Wrapping up

You can't fix cloud data costs once and forget about it. As teams ship more pipelines and data grows, spend will inevitably drift back up. Most of the battle is putting good defaults, automation, and visibility in place early so cost stays part of the normal engineering conversation instead of turning into a recurring fire drill.