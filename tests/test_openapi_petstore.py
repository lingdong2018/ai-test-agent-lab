import requests

from ai_test_agent_lab.openapi_tools import build_test_plan, load_spec, plan_to_pytest_data
from ai_test_agent_lab.petstore_mock import (
    analyze_request_log,
    render_log_report,
    request_with_retry,
)


def test_openapi_plan_covers_operations_and_assertions(examples):
    plan = build_test_plan(load_spec(examples / "openapi" / "petstore.json"))
    operation_ids = {entry["operation_id"] for entry in plan}
    assert operation_ids == {
        "addPet",
        "updatePet",
        "findPetsByStatus",
        "getPetById",
        "deletePet",
    }
    add_pet = next(e for e in plan if e["operation_id"] == "addPet")
    assert any("401" in a for a in add_pet["assertions"])
    assert len(plan_to_pytest_data(plan)) == len(plan)


def test_petstore_crud_flow(petstore):
    headers = {"api_key": petstore.api_key}
    created = requests.post(
        f"{petstore.base_url}/pet",
        headers=headers,
        json={"name": "buddy", "status": "available"},
        timeout=5,
    )
    assert created.status_code == 201
    pet_id = created.json()["id"]

    fetched = requests.get(f"{petstore.base_url}/pet/{pet_id}", timeout=5)
    assert fetched.json()["name"] == "buddy"

    updated = requests.put(
        f"{petstore.base_url}/pet",
        headers=headers,
        json={"id": pet_id, "status": "sold"},
        timeout=5,
    )
    assert updated.json()["status"] == "sold"

    deleted = requests.delete(
        f"{petstore.base_url}/pet/{pet_id}", headers=headers, timeout=5
    )
    assert deleted.status_code == 200
    assert requests.get(f"{petstore.base_url}/pet/{pet_id}", timeout=5).status_code == 404


def test_petstore_auth_and_validation(petstore):
    unauthorized = requests.post(
        f"{petstore.base_url}/pet", json={"name": "x"}, timeout=5
    )
    assert unauthorized.status_code == 401
    invalid = requests.post(
        f"{petstore.base_url}/pet",
        headers={"api_key": petstore.api_key},
        json={"status": "available"},
        timeout=5,
    )
    assert invalid.status_code == 400
    missing = requests.get(f"{petstore.base_url}/pet/99999", timeout=5)
    assert missing.status_code == 404


def test_find_by_status(petstore):
    response = requests.get(
        f"{petstore.base_url}/pet/findByStatus", params={"status": "available"}, timeout=5
    )
    assert response.status_code == 200
    assert all(pet["status"] == "available" for pet in response.json())


def test_retry_recovers_from_transient_503(petstore):
    response = request_with_retry("GET", f"{petstore.base_url}/pet/flaky", retries=2)
    assert response.status_code == 200
    assert response.json()["hits"] == 2


def test_request_log_analysis(petstore):
    requests.get(f"{petstore.base_url}/pet/1", timeout=5)
    requests.get(f"{petstore.base_url}/pet/99999", timeout=5)
    analysis = analyze_request_log(petstore.state.request_log)
    assert analysis["total_requests"] == 2
    assert analysis["error_count"] == 1
    assert analysis["error_rate"] == 0.5
    assert "Total requests: 2" in render_log_report(analysis)
