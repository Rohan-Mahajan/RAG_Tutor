"""RLS integration tests for Phase 2 (spec Phase 2, step 6).

These tests need a live Supabase project and are skipped when the env vars are
not set. Use worker/.env (never commit it) with:
    SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY
Push the migrations first (docs/phase-2-setup.md).

What is checked:
  1. User B cannot read, update or delete user A's document rows.
  2. User B cannot read user A's job rows or add a job to user A's document.
  3. User B cannot read or delete user A's PDF file in Storage.
  4. User B cannot upload a file into user A's Storage folder.
  5. User B cannot create a document row that belongs to user A.

The service-role key is used here only to make test users and clean up.
In the app, only the worker uses it.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass

import pytest
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

URL = os.environ.get("SUPABASE_URL", "").strip()
ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "").strip()
SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
HAVE_ENV = bool(URL and ANON_KEY and SERVICE_KEY)

pytestmark = pytest.mark.skipif(
    not HAVE_ENV,
    reason="RLS tests need SUPABASE_URL, SUPABASE_ANON_KEY and SUPABASE_SERVICE_ROLE_KEY",
)


@dataclass
class RlsSetup:
    admin: Client
    user_a: Client
    user_b: Client
    id_a: str
    id_b: str
    document_id: str
    storage_path: str


def _signed_in_user(email: str, password: str) -> Client:
    client = create_client(URL, ANON_KEY)
    client.auth.sign_in_with_password({"email": email, "password": password})
    return client


@pytest.fixture(scope="module")
def setup() -> Iterator[RlsSetup]:
    admin = create_client(URL, SERVICE_KEY)
    suffix = uuid.uuid4().hex[:10]
    created_ids: list[str] = []
    storage_paths: list[str] = []

    def make_user(tag: str) -> tuple[str, Client]:
        email = f"rls-test-{tag}-{suffix}@example.com"
        password = f"RlsTest-{suffix}-{tag}!"
        created = admin.auth.admin.create_user(
            {"email": email, "password": password, "email_confirm": True}
        )
        assert created.user is not None
        created_ids.append(created.user.id)
        return created.user.id, _signed_in_user(email, password)

    id_a, user_a = make_user("a")
    id_b, user_b = make_user("b")

    document_id = str(uuid.uuid4())
    storage_path = f"{id_a}/{document_id}.pdf"
    storage_paths.append(storage_path)

    # Seed with user A's own session, so the insert policies are tested too.
    user_a.table("documents").insert(
        {
            "id": document_id,
            "user_id": id_a,
            "title": "RLS test document",
            "storage_path": storage_path,
            "file_sha256": f"rls-test-{suffix}",
            "status": "queued",
        }
    ).execute()
    user_a.table("jobs").insert(
        {"document_id": document_id, "type": "ingest", "status": "queued"}
    ).execute()
    user_a.storage.from_("pdfs").upload(
        storage_path, b"%PDF-1.4 rls test", {"content-type": "application/pdf"}
    )

    yield RlsSetup(
        admin=admin,
        user_a=user_a,
        user_b=user_b,
        id_a=id_a,
        id_b=id_b,
        document_id=document_id,
        storage_path=storage_path,
    )

    # Cleanup (service role bypasses RLS).
    for user_id in created_ids:
        with suppress(Exception):
            admin.table("documents").delete().eq("user_id", user_id).execute()
    for path in storage_paths:
        with suppress(Exception):
            admin.storage.from_("pdfs").remove([path])
    for user_id in created_ids:
        with suppress(Exception):
            admin.auth.admin.delete_user(user_id)


def test_user_b_cannot_read_a_document(setup: RlsSetup) -> None:
    result = (
        setup.user_b.table("documents").select("id").eq("id", setup.document_id).execute()
    )
    assert result.data == []


def test_user_b_cannot_update_or_delete_a_document(setup: RlsSetup) -> None:
    update = (
        setup.user_b.table("documents")
        .update({"title": "hacked"})
        .eq("id", setup.document_id)
        .execute()
    )
    assert update.data == []
    delete = (
        setup.user_b.table("documents").delete().eq("id", setup.document_id).execute()
    )
    assert delete.data == []

    still_there = (
        setup.admin.table("documents")
        .select("id,title")
        .eq("id", setup.document_id)
        .execute()
    )
    assert len(still_there.data) == 1
    assert still_there.data[0]["title"] == "RLS test document"


def test_user_b_cannot_read_a_jobs(setup: RlsSetup) -> None:
    read = (
        setup.user_b.table("jobs").select("id").eq("document_id", setup.document_id).execute()
    )
    assert read.data == []


def test_user_b_cannot_add_a_job_to_a_document(setup: RlsSetup) -> None:
    with pytest.raises(Exception):  # noqa: B017 - any API error means denied
        setup.user_b.table("jobs").insert(
            {"document_id": setup.document_id, "type": "ingest", "status": "queued"}
        ).execute()


def test_user_b_cannot_create_a_document_for_a(setup: RlsSetup) -> None:
    with pytest.raises(Exception):  # noqa: B017
        setup.user_b.table("documents").insert(
            {
                "user_id": setup.id_a,
                "title": "spoofed",
                "storage_path": f"{setup.id_a}/spoofed.pdf",
                "file_sha256": uuid.uuid4().hex,
                "status": "queued",
            }
        ).execute()


def test_user_b_cannot_read_or_delete_a_file(setup: RlsSetup) -> None:
    with pytest.raises(Exception):  # noqa: B017
        setup.user_b.storage.from_("pdfs").download(setup.storage_path)

    listed = setup.user_b.storage.from_("pdfs").list(setup.id_a)
    assert listed == []

    # A denial error is expected here too.
    with suppress(Exception):
        setup.user_b.storage.from_("pdfs").remove([setup.storage_path])

    # The file must still exist for the owner.
    downloaded = setup.admin.storage.from_("pdfs").download(setup.storage_path)
    assert downloaded.startswith(b"%PDF-")


def test_user_b_cannot_upload_to_a_folder(setup: RlsSetup) -> None:
    path = f"{setup.id_a}/{uuid.uuid4()}.pdf"
    with pytest.raises(Exception):  # noqa: B017
        setup.user_b.storage.from_("pdfs").upload(
            path, b"%PDF-1.4 intruder", {"content-type": "application/pdf"}
        )
