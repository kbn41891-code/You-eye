# Adding a model to the library

Every model must have, before it is merged:

1. **A published source** for its equation (textbook with chapter, or paper with journal reference) in `source`.
2. **Declared inputs and outputs in SI**, with any unit added to `lab/units.py` under the right dimension.
3. **Assumption checks evaluated on the actual numbers** (`checks`): `True` holds, `False` violated, `None`
   cannot be checked from the inputs (it then shows up as a missing variable). A check never just says "ok".
4. **A conservation or numerical check** where one exists (energy balance, mass balance, step-halving convergence).
5. **A competing model** for the same `question` when the field has one (simple vs. refined, empirical vs.
   theoretical), so the report can show when the choice of model matters.
6. **A test against a published value** (a handbook example, a measured constant, a known limit), not only
   against itself. Name the reference in the test.
7. Material properties go in `lab/constants.py` with a source and a deliberately honest uncertainty.

Never: invent a coefficient, tune a model to make a test pass, or present an empirical correlation outside the
range it was fitted on without a failing check.
