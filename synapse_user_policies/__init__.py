# Runtime rule: only Synapse and the stdlib may be imported here (pyproject.toml `dependencies = []`).
##= docs/de/requirements/user-policies.md#fm-pol-20
## Das Modul braucht zur Laufzeit keine Python-Pakete außer Synapse und der Standardbibliothek.
from synapse_user_policies.user_policies import UserPolicies  # noqa: F401
