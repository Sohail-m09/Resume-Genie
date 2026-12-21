from guards import core
from guards.injection import injection_guard
from guards.pii import pii_guard
from guards.sanitize import sanitize_guard

# The guards that run, in this order. Later steps add more here.
core.GUARDS[:] = [sanitize_guard, injection_guard, pii_guard]