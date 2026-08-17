from app.repository.base import ProductRepository
from app.repository.memory import InMemoryProductRepository
from app.repository.row import ProductRow

# SupabaseProductRepository is deliberately absent: importing it pulls in the
# supabase package, and `STORAGE_BACKEND=memory` should need neither that nor
# any network configuration. `app/deps.py` imports it lazily.
__all__ = ["InMemoryProductRepository", "ProductRepository", "ProductRow"]
