from dataclasses import dataclass, field

@dataclass
class Ledger:
    executed: int = 0
    accepted: int = 0
    allocated: int = 0
    ids: set = field(default_factory=set)

    def record(self, event_id: str, kind: str, qty: int):
        if not event_id or event_id in self.ids or type(qty) is not int or qty <= 0:
            raise ValueError('invalid or duplicate event')
        if kind == 'executed':
            self.executed += qty
        elif kind == 'accepted' and self.accepted + qty <= self.executed:
            self.accepted += qty
        elif kind == 'allocated' and self.allocated + qty <= self.accepted:
            self.allocated += qty
        else:
            raise ValueError('invalid kind or exceeds balance')
        self.ids.add(event_id)
