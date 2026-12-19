# 4. The Game Master resolves in code first

World facts (positions, who meets whom, state variables, removals) are changed only by code. The model is consulted only where a scenario opts in, through the narrator resolver for free-text actions. Observations are routed by the space, not chosen by the model.

This keeps worlds exact and cheap to run on small local models, and avoids inferring state from narration.
