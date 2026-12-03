from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.flats.dependencies import get_flat_service
from app.modules.inquiries.dependencies import get_inquiry_service
from app.modules.knowledge.dependencies import get_knowledge_service
from app.modules.users.dependencies import get_current_user

client = TestClient(app)

CUSTOMER_A_ID = uuid4()
CUSTOMER_B_ID = uuid4()
ADMIN_ID = uuid4()
INQUIRY_ID = uuid4()
CHUNK_ID = uuid4()

SAMPLE_FLAT = {
    "title": "Test Flat in Badda",
    "description": "Bright 3-bedroom apartment",
    "location": "Badda, Dhaka",
    "listing_type": "sale",
    "status": "available",
    "price": 8500000,
    "size_sqft": 1350,
    "bedrooms": 3,
    "bathrooms": 3,
    "floor_number": 4,
    "features": {"parking": True},
    "slug": "test-flat-badda-1",
}


class FakeFlatService:
    async def delete_flat(self, slug: str) -> None:
        return None


class FakeInquiryService:
    async def get_inquiry(self, inquiry_id: UUID) -> SimpleNamespace:
        # Always owned by Customer A
        return SimpleNamespace(id=inquiry_id, user_id=CUSTOMER_A_ID)

    async def delete_inquiry(self, inquiry_id: UUID) -> None:
        return None


class FakeKnowledgeService:
    async def delete_chunk(self, chunk_id: UUID) -> None:
        return None


def fake_user(user_id: UUID, role: str) -> SimpleNamespace:
    return SimpleNamespace(id=user_id, email=f"{role}@example.com", role=role)


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


# --- 1. Health Check ---
def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200


# --- 2. Unauthenticated (401 Unauthorized) ---
def test_unauthenticated_requests_return_401():
    assert client.post("/api/v1/flats", json=SAMPLE_FLAT).status_code == 401
    assert client.delete("/api/v1/flats/test-flat").status_code == 401
    assert client.get("/api/v1/inquiries").status_code == 401
    assert client.post("/api/v1/knowledge/ingest").status_code == 401
    assert client.delete(f"/api/v1/knowledge/{CHUNK_ID}").status_code == 401


# --- 3. Customer Blocked from Admin Routes (403 Forbidden) ---
def test_customer_cannot_write_flats_or_knowledge():
    app.dependency_overrides[get_current_user] = lambda: fake_user(CUSTOMER_A_ID, "customer")
    app.dependency_overrides[get_flat_service] = lambda: FakeFlatService()
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService()

    assert client.post("/api/v1/flats", json=SAMPLE_FLAT).status_code == 403
    assert client.delete("/api/v1/flats/test-flat").status_code == 403
    assert client.post("/api/v1/knowledge/ingest").status_code == 403
    assert client.delete(f"/api/v1/knowledge/{CHUNK_ID}").status_code == 403


# --- 4. Ownership Check / IDOR Protection (403 Forbidden) ---
def test_customer_cannot_access_other_users_inquiry():
    # Logged in as Customer B, trying to read/delete Customer A's inquiry
    app.dependency_overrides[get_current_user] = lambda: fake_user(CUSTOMER_B_ID, "customer")
    app.dependency_overrides[get_inquiry_service] = lambda: FakeInquiryService()

    assert client.get(f"/api/v1/inquiries/{INQUIRY_ID}").status_code == 403
    assert client.delete(f"/api/v1/inquiries/{INQUIRY_ID}").status_code == 403


# --- 5. Valid Access (204 No Content) ---
def test_customer_can_delete_own_inquiry():
    app.dependency_overrides[get_current_user] = lambda: fake_user(CUSTOMER_A_ID, "customer")
    app.dependency_overrides[get_inquiry_service] = lambda: FakeInquiryService()

    res = client.delete(f"/api/v1/inquiries/{INQUIRY_ID}")
    assert res.status_code == 204


def test_admin_can_access_admin_and_inquiry_routes():
    app.dependency_overrides[get_current_user] = lambda: fake_user(ADMIN_ID, "admin")
    app.dependency_overrides[get_flat_service] = lambda: FakeFlatService()
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService()
    app.dependency_overrides[get_inquiry_service] = lambda: FakeInquiryService()

    assert client.delete("/api/v1/flats/test-flat").status_code == 204
    assert client.delete(f"/api/v1/knowledge/{CHUNK_ID}").status_code == 204
    assert client.delete(f"/api/v1/inquiries/{INQUIRY_ID}").status_code == 204