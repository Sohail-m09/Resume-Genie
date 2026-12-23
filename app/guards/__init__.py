from guards import core
from guards.injection import injection_guard
from guards.limits import limits_guard
from guards.pii import pii_guard
from guards.sanitize import sanitize_guard

# The guards that run, in this order. The size check goes first
# because it is the cheapest. Later steps add more here.
core.GUARDS[:] = [limits_guard, sanitize_guard, injection_guard, pii_guard]