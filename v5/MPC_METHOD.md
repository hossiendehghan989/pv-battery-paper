# V5 MPC method

`code/dispatch_mpc.py` implements a portable mixed-integer linear-programming core for the planned decision study. Its canonical input is interval energy: PV and load in kWh, price in EUR/kWh, and interval duration in hours. The model does not silently treat a power series as energy. It requires a documented conversion under the site input contract.

For each scenario and horizon step, import, curtailment, charge, discharge and state of charge satisfy the no-export energy balance. A binary mode variable forces either charge or discharge to be zero in each interval. A receding-horizon simulation executes only the first planned action, clips it against the realized physical state, and carries state of charge forward. The stochastic formulation duplicates scenario paths but constrains first-step charge and discharge to be identical across all scenarios. Its objective is expected import-energy cost plus an explicitly labelled throughput proxy.

The current engine deliberately provides no retail-bill claim, export settlement implementation, validated aging model, distributionally robust optimization, or claim of global optimality. The function `solve_conservative_path_mpc` solves a transparent conservative forecast path and is a robust comparator, not a claim of full budgeted or distributionally robust optimization. Such features may be added only with a preregistration amendment, cited parameter sources and an executed audit.

The initial tests demonstrate complementarity, common first action and realized energy accounting on synthetic toy paths. They are software unit tests, not empirical PV–battery results.
