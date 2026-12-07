"""First-expiry-first-out planner. Product and lot records come from SCO."""

from datetime import date, timedelta

SNAPSHOT = date(2026, 12, 11)
LAST_SHIP = date(2027, 1, 31)
LIFE_DAYS = 21


def plan(lots, ship, requested):
    if not SNAPSHOT <= ship <= LAST_SHIP:
        raise ValueError("Choose a ship date from 11 December 2026 to 31 January 2027.")
    if type(requested) is not int or not 1 <= requested <= 1000000:
        raise ValueError("Enter a whole number between 1 and 1,000,000 units.")
    cutoff = ship + timedelta(days=LIFE_DAYS)
    remaining = requested
    eligible = held = 0
    picks, holds = [], []
    for lot in sorted(lots, key=lambda r: (r["expires"] or "9999", r["lot"])):
        qty = max(0, lot["on_hand"] - lot["reserved"])
        if not qty:
            continue
        expiry = date.fromisoformat(lot["expires"]) if lot["expires"] else None
        if not expiry or expiry <= cutoff:
            reason = (
                "Missing expiry"
                if not expiry
                else ("Expired by ship date" if expiry < ship else "Within 21-day hold")
            )
            held += qty
            holds.append(
                dict(lot=lot["lot"], expires=lot["expires"], units=qty, reason=reason)
            )
            continue
        eligible += qty
        take = min(remaining, qty)
        if take:
            picks.append(
                dict(
                    lot=lot["lot"],
                    expires=lot["expires"],
                    units=take,
                    remaining_in_lot=qty - take,
                )
            )
            remaining -= take
    return dict(
        ship=ship.isoformat(),
        cutoff=cutoff.isoformat(),
        first_eligible=(cutoff + timedelta(days=1)).isoformat(),
        requested=requested,
        filled=requested - remaining,
        shortage=remaining,
        eligible=eligible,
        held=held,
        picks=picks,
        holds=holds,
    )
