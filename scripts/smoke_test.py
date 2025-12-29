#!/usr/bin/env python3
import os
import json
import time
import base64
import uuid
import requests


def main():
    base = os.environ.get("BASE_URL", "http://localhost:3001/api/v1")
    email = f"demo_{uuid.uuid4().hex[:8]}@example.com"
    password = os.environ.get("SMOKE_TEST_PASSWORD", "Str0ng!Passw0rd")

    results = {}

    # Health
    r = requests.get(f"{base}/health", timeout=5)
    results["health"] = {"status": r.status_code, "body": r.json()}

    # Register
    r = requests.post(
        f"{base}/auth/register",
        json={
            "email": email,
            "password": password,
            "first_name": "Demo",
            "last_name": "User",
        },
        timeout=10,
    )
    reg = r.json()
    results["register"] = {"status": r.status_code, "user": reg.get("user"), "error": reg.get("error")}
    if r.status_code not in (200, 201):
        print(json.dumps(results, indent=2))
        raise SystemExit("Register failed")

    access = reg["tokens"]["access_token"]
    headers = {"Authorization": f"Bearer {access}"}

    # Upload a tiny PNG
    img = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII="
    )
    fn = "/tmp/kyc_smoke_test.png"
    with open(fn, "wb") as f:
        f.write(img)
        # Append a unique marker so SHA-256 differs across runs
        f.write(("\n" + email).encode())
    with open(fn, "rb") as f:
        files = {"file": ("test.png", f, "image/png")}
        data = {"document_type": "passport"}
        ur = requests.post(f"{base}/documents/upload", headers=headers, files=files, data=data, timeout=20)
    uj = ur.json()
    results["upload"] = {"status": ur.status_code, "document": uj.get("document"), "error": uj.get("error")}
    if ur.status_code not in (200, 201):
        print(json.dumps(results, indent=2))
        raise SystemExit("Upload failed")

    doc_id = uj["document"]["id"]

    # Start verification (background processing may be disabled; this is fine for smoke)
    sv = requests.post(
        f"{base}/verification/start",
        headers={**headers, "Content-Type": "application/json"},
        json={"verification_type": "document", "document_id": doc_id},
        timeout=10,
    )
    results["start_verification"] = {"status": sv.status_code, "body": sv.json()}
    ver_id = sv.json().get("verification", {}).get("id")

    # Blockchain status
    bs = requests.get(f"{base}/blockchain/status", headers=headers, timeout=5)
    results["blockchain_status"] = {"status": bs.status_code, "body": bs.json()}

    # Identity demo: register, grant, audit
    idreg = requests.post(
        f"{base}/blockchain/identity/register",
        headers={**headers, "Content-Type": "application/json"},
        json={"metadata": "smoke"},
        timeout=10,
    )
    results["identity_register"] = {"status": idreg.status_code, "body": idreg.json()}
    grant = requests.post(
        f"{base}/blockchain/identity/grant",
        headers={**headers, "Content-Type": "application/json"},
        json={"institution_address": "0xInstitutionDEMO"},
        timeout=10,
    )
    results["identity_grant"] = {"status": grant.status_code, "body": grant.json()}
    audit = requests.get(f"{base}/blockchain/identity/audit", headers=headers, timeout=5)
    results["identity_audit"] = {"status": audit.status_code, "body": audit.json()}

    # Verification on-chain info (expected false without background)
    if ver_id:
        vinfo = requests.get(f"{base}/blockchain/verification/{ver_id}/blockchain-info", headers=headers, timeout=5)
        results["verification_chain_info"] = {"status": vinfo.status_code, "body": vinfo.json()}

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
