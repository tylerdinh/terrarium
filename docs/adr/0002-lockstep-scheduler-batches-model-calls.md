# 2. A lockstep scheduler batches model calls

Components never call the model. Cognition is written as routines that yield model requests. The scheduler advances every entity's routine until it yields, sends all yielded requests to the backend in one batch, and answers them in a fixed order by entity id and request order. Each request's seed is derived from the run seed, step, entity and that entity's request count, so it does not depend on batching.

With the fake backend, whose answers depend only on request content, runs are byte-identical whatever the batch size. This is the one place where batching and determinism are guaranteed.
