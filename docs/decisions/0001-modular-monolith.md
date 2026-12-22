# 0001 Modular monolith
Status: accepted
Context: small team, seven modules sharing data.
Decision: one backend, one database, clear module folders.
Consequences: simple deployment; modules must not reach into each other's tables carelessly.
