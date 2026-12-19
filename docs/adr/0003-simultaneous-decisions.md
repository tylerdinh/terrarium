# 3. Entities decide at the same time; conflicts are settled in code

In each phase every entity taking part decides at once, so decisions can be batched. In a grid, two entities may choose the same tile; moves are applied in a seeded random order, repeatedly, and a move whose target stays taken is blocked. State changes from probes apply at the end of the step, so no entity sees another's half-finished state.

Sequential decision-making, where each entity sees earlier entities' moves, cannot be batched and is not the default.
