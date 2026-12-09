import pytest

from backend.database.connection import (
    initialize_database,
    database_session,
)

from backend.database.ownership import (
    create_owned,
    delete_owned,
)

from backend.database.discovery_repository import (
    save_discovery,
    get_discovery,
    set_task_progress,
    reset_task_progress,
)

from backend.services.discovery_preview import (
    get_discovery_preview,
)


@pytest.fixture
def context(tmp_path):

    path = str(tmp_path / "discoveries.db")

    initialize_database(path)

    owner = "a" * 64

    conversation = create_owned(path, owner)

    return path, owner, conversation["id"]


def test_discovery_tables(context):

    path, _, _ = context

    with database_session(path) as connection:

        names = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

    assert "discovery_results" in names

    assert "roadmap_progress" in names


def test_save_and_retrieve(context):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stored = get_discovery(*context)

    assert stored["result"] == result

    assert stored["revision"] == revision

    assert stored["completed_tasks"] == []


def test_missing_discovery(context):

    assert get_discovery(*context) is None


def test_persistence(context):

    save_discovery(*context, get_discovery_preview())

    initialize_database(context[0])

    assert get_discovery(*context) is not None


def test_replacement(context):

    first = save_discovery(*context, get_discovery_preview())

    second = save_discovery(*context, get_discovery_preview())

    assert first != second

    assert get_discovery(*context)["revision"] == second


def test_cross_owner_read_denied(context):

    path, _, cid = context

    save_discovery(*context, get_discovery_preview())

    with pytest.raises(LookupError):

        get_discovery(path, "b" * 64, cid)


def test_cross_owner_write_denied(context):

    path, _, cid = context

    with pytest.raises(LookupError):

        save_discovery(
            path,
            "b" * 64,
            cid,
            get_discovery_preview(),
        )


def test_complete_task(context):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    set_task_progress(*context, revision, stage, 0, True)

    tasks = get_discovery(*context)["completed_tasks"]

    assert len(tasks) == 1

    assert tasks[0]["task_index"] == 0


def test_duplicate_completion(context):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    for _ in range(2):

        set_task_progress(*context, revision, stage, 0, True)

    assert len(get_discovery(*context)["completed_tasks"]) == 1


def test_uncomplete_task(context):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    set_task_progress(*context, revision, stage, 0, True)

    set_task_progress(*context, revision, stage, 0, False)

    assert get_discovery(*context)["completed_tasks"] == []


def test_reset_progress(context):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    set_task_progress(*context, revision, stage, 0, True)

    reset_task_progress(*context, revision)

    assert get_discovery(*context)["completed_tasks"] == []


@pytest.mark.parametrize("index", [-1, 999, True, "0"])
def test_invalid_task_index(context, index):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    with pytest.raises(ValueError):

        set_task_progress(
            *context, revision, stage, index, True
        )


def test_invalid_stage(context):

    revision = save_discovery(*context, get_discovery_preview())

    with pytest.raises(ValueError):

        set_task_progress(
            *context, revision, "missing", 0, True
        )


def test_invalid_completion_status(context):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    with pytest.raises(ValueError):

        set_task_progress(
            *context, revision, stage, 0, "true"
        )


def test_stale_revision_denied(context):

    result = get_discovery_preview()

    old_revision = save_discovery(*context, result)

    save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    with pytest.raises(ValueError):

        set_task_progress(
            *context, old_revision, stage, 0, True
        )


def test_replacement_clears_old_progress(context):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    set_task_progress(*context, revision, stage, 0, True)

    save_discovery(*context, result)

    assert get_discovery(*context)["completed_tasks"] == []


def test_cross_owner_progress_denied(context):

    path, _, cid = context

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    with pytest.raises(LookupError):

        set_task_progress(
            path, "b" * 64, cid,
            revision, stage, 0, True
        )


def test_cross_owner_reset_denied(context):

    path, _, cid = context

    revision = save_discovery(*context, get_discovery_preview())

    with pytest.raises(LookupError):

        reset_task_progress(
            path, "b" * 64, cid, revision
        )


def test_delete_cascade(context):

    path, owner, cid = context

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    stage = result["action_roadmap"][0]["id"]

    set_task_progress(*context, revision, stage, 0, True)

    assert delete_owned(path, owner, cid)

    with database_session(path) as connection:

        for table in ("discovery_results", "roadmap_progress"):

            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert count == 0


def test_invalid_result_rejected(context):

    with pytest.raises(ValueError):

        save_discovery(*context, {})


def test_duplicate_stage_rejected(context):

    result = get_discovery_preview()

    result["action_roadmap"].append(
        result["action_roadmap"][0]
    )

    with pytest.raises(ValueError):

        save_discovery(*context, result)


def test_invalid_replacement_preserves_result(context):

    result = get_discovery_preview()

    revision = save_discovery(*context, result)

    with pytest.raises(ValueError):

        save_discovery(*context, {})

    assert get_discovery(*context)["revision"] == revision


def test_example_not_marked_personalized(context):

    save_discovery(*context, get_discovery_preview())

    stored = get_discovery(*context)

    assert stored["result"]["is_personalized"] is False


def test_database_integrity(context):

    with database_session(context[0]) as connection:

        assert connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"

        assert connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall() == []
