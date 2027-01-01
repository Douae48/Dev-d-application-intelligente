"""Exporter les observations validées du conteneur pour une revue humaine."""

from energicast.monitoring import db, observations

with db() as conn:
    print(observations(conn).to_csv(index=False), end="")
