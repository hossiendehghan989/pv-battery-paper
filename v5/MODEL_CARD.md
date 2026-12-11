# Model card — v5 decision engine

## Intended use

The v5 decision engine is a research software component for evaluating specified PV/load/price scenario paths in a receding-horizon battery model. It is intended for reproducible simulation after a site-year passes the data protocol. It is not a deployment controller, tariff calculator, battery warranty estimator or proof of global economic optimality.

## Inputs and outputs

Inputs are scenario arrays ordered as PV interval energy (kWh), gross-load interval energy (kWh), and energy-import price (EUR/kWh); a documented interval duration; a battery specification; initial SOC; and an explicit terminal rule. The output supplies planned scenario paths, a common first action for stochastic solves, solver status text and a realized execution accounting record when `execute_first_action` is applied.

## Operational design

The MILP imposes nonnegative import/curtailment/charge/discharge, energy balance, SOC transition, bounds, a no-export accounting contract and a binary charge/discharge mode. The robust comparator applies a specified conservative path. The stochastic engine minimizes expected scenario cost and requires common first-step charge and discharge. The through-put cost parameter is only a transparent proxy until a cited, validated ageing model is added.

## Limitations and hazards

The code cannot validate input provenance, forecast causality, settlement rules, electricity-market eligibility or real-world battery behaviour. It does not implement export revenue, price-node congestion, degradation physics, demand charges, reserve services or a distributionally robust uncertainty set. Numerical feasibility needs audit on each output. Any dataset with ambiguous units/timezones or missing official price semantics is inappropriate for confirmatory use.
