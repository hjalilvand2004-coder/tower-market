"""تجمیع همهٔ مسیرهای API نسخهٔ ۱."""
from fastapi import APIRouter

from app.api.v1 import (admin, agent, auth, cart, charges, disputes, featurectl, governance,
                        integrations, markets, me, misc, nodes, orders, payments, pricing,
                        progression, reputation, seller, superadmin, surveys, wallet, welfare)

api_router = APIRouter()
api_router.include_router(misc.router)
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(markets.router)
api_router.include_router(cart.router)
api_router.include_router(orders.router)
api_router.include_router(payments.router)
api_router.include_router(seller.router)
api_router.include_router(agent.router)
api_router.include_router(nodes.router)
api_router.include_router(admin.router)
api_router.include_router(superadmin.router)
api_router.include_router(featurectl.router)
api_router.include_router(governance.router)
api_router.include_router(disputes.router)
api_router.include_router(welfare.router)
api_router.include_router(integrations.router)
api_router.include_router(reputation.router)
api_router.include_router(progression.router)
api_router.include_router(surveys.router)
api_router.include_router(wallet.router)
api_router.include_router(charges.router)
api_router.include_router(pricing.router)
