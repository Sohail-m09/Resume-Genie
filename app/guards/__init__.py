from guards import core
from guards.pii import pii_guard

# The guards that run, in this order. Later steps add more here.
core.GUARDS[:] = [pii_guard]