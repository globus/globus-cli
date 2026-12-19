import json
import uuid

import globus_sdk
import responses
from globus_sdk.testing import get_response_set, load_response_set


def test_user_credential_list(add_gcs_login, run_line):
    load_response_set(globus_sdk.GCSClient.get_user_credential_list)
    get_response_set(globus_sdk.AuthClient.get_identities).lookup("default").add()

    meta = load_response_set("cli.collection_operations").metadata
    ep_id = meta["endpoint_id"]
    add_gcs_login(ep_id)

    line = f"globus endpoint user-credential list {ep_id}"
    result = run_line(line)

    expected = (
        "ID                                   | Display Name     | Globus Identity                      | Local Username | Invalid\n"  # noqa: E501
        "-------------------------------------+------------------+--------------------------------------+----------------+--------\n"  # noqa: E501
        "af43d884-64a1-4414-897a-680c32374439 | posix_credential | 948847d4-ffcc-4ae0-ba3a-a4c88d480159 | testuser       | False  \n"  # noqa: E501
        "c96b8f70-1448-46db-89af-292623c93ee4 | s3_credential    | 948847d4-ffcc-4ae0-ba3a-a4c88d480159 | testuser       | False  \n"  # noqa: E501
    )
    assert expected == result.output


def test_user_credential_show(add_gcs_login, run_line, get_identities_mocker):
    cred_meta = load_response_set(globus_sdk.GCSClient.get_user_credential).metadata
    cred_id = cred_meta["id"]

    meta = load_response_set("cli.collection_operations").metadata
    ep_id = meta["endpoint_id"]
    get_identities_mocker.configure_one(id=meta["identity_id"])
    add_gcs_login(ep_id)

    line = f"globus endpoint user-credential show {ep_id} {cred_id}"
    result = run_line(line)

    expected = (
        "ID:              af43d884-64a1-4414-897a-680c32374439\n"
        "Display Name:    posix_credential\n"
        "Globus Identity: 948847d4-ffcc-4ae0-ba3a-a4c88d480159\n"
        "Local Username:  testuser\n"
        "Connector:       POSIX\n"
        "Invalid:         False\n"
        "Provisioned:     False\n"
        'Policies:        {"DATA_TYPE": "posix_user_credential_policies#1.0.0"}\n'
    )
    assert expected == result.output


def test_user_credential_delete(add_gcs_login, run_line):
    cred_meta = load_response_set(globus_sdk.GCSClient.delete_user_credential).metadata
    cred_id = cred_meta["id"]

    meta = load_response_set("cli.collection_operations").metadata
    ep_id = meta["endpoint_id"]
    add_gcs_login(ep_id)

    line = f"globus endpoint user-credential delete {ep_id} {cred_id}"
    result = run_line(line)

    expected = f"Deleted User Credential {cred_id}\n"
    assert result.output == expected


def test_user_credential_create_from_json(add_gcs_login, run_line):
    cred_meta = load_response_set(globus_sdk.GCSClient.create_user_credential).metadata
    cred_id = cred_meta["id"]

    meta = load_response_set("cli.collection_operations").metadata
    ep_id = meta["endpoint_id"]
    add_gcs_login(ep_id)

    json_body = json.dumps({"foo": "bar"})
    line = f"globus endpoint user-credential create from-json {ep_id} '{json_body}'"
    result = run_line(line)

    expected = f"Created User Credential {cred_id}\n"
    assert result.output == expected

    # confirm that the arbitrary dict passed was used
    sent_body = json.loads(responses.calls[-1].request.body)
    assert sent_body == json.loads(json_body)


def test_user_credential_create_from_json_rejects_malformed_data(
    add_gcs_login, run_line
):
    # even though this test should bail out early, setup a full environment for it
    # to run within, ensuring that changes to the order of operations and
    # errors will not break it
    load_response_set(globus_sdk.GCSClient.create_user_credential).metadata

    meta = load_response_set("cli.collection_operations").metadata
    ep_id = meta["endpoint_id"]
    add_gcs_login(ep_id)

    json_body = json.dumps(["foo", "bar"])
    line = f"globus endpoint user-credential create from-json {ep_id} '{json_body}'"
    result = run_line(line, assert_exit_code=2)

    assert "User Credential JSON must be a JSON object" in result.stderr


def test_user_credential_create_posix(add_gcs_login, run_line, get_identities_mocker):
    cred_meta = load_response_set(globus_sdk.GCSClient.create_user_credential).metadata
    cred_id = cred_meta["id"]

    meta = load_response_set("cli.collection_operations").metadata
    user_meta = get_identities_mocker.configure_one(id=meta["identity_id"]).metadata
    add_gcs_login(meta["endpoint_id"])

    gateway_id = str(uuid.uuid4())
    local_username = "user"

    result = run_line(
        [
            "globus",
            "endpoint",
            "user-credential",
            "create",
            "posix",
            meta["endpoint_id"],
            gateway_id,
            user_meta["username"],
            local_username,
        ]
    )

    expected = f"Created User Credential {cred_id}\n"
    assert result.output == expected

    # confirm passed values were used
    sent_body = json.loads(responses.calls[-1].request.body)
    expected_body = {
        "DATA_TYPE": "user_credential#1.0.0",
        "storage_gateway_id": gateway_id,
        "identity_id": meta["identity_id"],
        "username": local_username,
    }
    assert sent_body == expected_body


def test_user_credential_create_s3(add_gcs_login, run_line, get_identities_mocker):
    cred_meta = load_response_set(globus_sdk.GCSClient.create_user_credential).metadata
    meta = load_response_set("cli.collection_operations").metadata
    user_meta = get_identities_mocker.configure_one(id=meta["identity_id"]).metadata
    add_gcs_login(meta["endpoint_id"])

    gateway_id = str(uuid.uuid4())
    local_username = "user"
    key_id = "foo"
    secret_key = "bar"

    # test with and without --s3-token
    for token in (None, "baz"):
        args = [
            "globus",
            "endpoint",
            "user-credential",
            "create",
            "s3",
            meta["endpoint_id"],
            gateway_id,
            user_meta["username"],
            local_username,
            key_id,
            secret_key,
        ]
        if token is not None:
            args.extend(["--s3-token", token])

        result = run_line(args)

        expected = f"Created User Credential {cred_meta['id']}\n"
        assert result.output == expected

        # confirm passed values were used
        sent_body = json.loads(responses.calls[-1].request.body)
        expected_body = {
            "DATA_TYPE": "user_credential#1.0.0",
            "storage_gateway_id": gateway_id,
            "identity_id": meta["identity_id"],
            "username": local_username,
            "policies": {
                "DATA_TYPE": "s3_user_credential_policies#1.0.0",
                "s3_key_id": key_id,
                "s3_secret_key": secret_key,
            },
        }
        if token is not None:
            expected_body["policies"]["DATA_TYPE"] = "s3_user_credential_policies#1.3.0"
            expected_body["policies"]["s3_token"] = token

        assert sent_body == expected_body


def test_user_credential_update_from_json(add_gcs_login, run_line):
    cred_meta = load_response_set(globus_sdk.GCSClient.update_user_credential).metadata
    cred_id = cred_meta["id"]

    meta = load_response_set("cli.collection_operations").metadata
    ep_id = meta["endpoint_id"]
    add_gcs_login(ep_id)

    json_body = json.dumps({"foo": "bar"})
    line = (
        f"globus endpoint user-credential update from-json {ep_id} "
        f"{cred_id} '{json_body}'"
    )
    result = run_line(line)

    expected = f"Updated User Credential {cred_id}\n"
    assert result.output == expected

    # confirm that the arbitrary dict passed was used
    sent_body = json.loads(responses.calls[-1].request.body)
    assert sent_body == json.loads(json_body)


def test_user_credential_update_from_json_rejects_malformed_data(
    add_gcs_login, run_line
):
    # even though this test should bail out early, setup a full environment for it
    # to run within, ensuring that changes to the order of operations and
    # errors will not break it
    cred_meta = load_response_set(globus_sdk.GCSClient.update_user_credential).metadata
    cred_id = cred_meta["id"]

    meta = load_response_set("cli.collection_operations").metadata
    ep_id = meta["endpoint_id"]
    add_gcs_login(ep_id)

    json_body = json.dumps(["foo", "bar"])
    line = (
        f"globus endpoint user-credential update from-json {ep_id} "
        f"{cred_id} '{json_body}'"
    )
    result = run_line(line, assert_exit_code=2)

    assert "User Credential JSON must be a JSON object" in result.stderr
