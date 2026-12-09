from datetime import datetime, timezone

from database.repositories import get_certification


def check_service_availability(data):
    """simulate external certification service availability."""

    simulation_mode = data.get(
        "serviceSimulationMode", "available"
    )

    retry_counter = data.get("retryCounter", 0)

    if simulation_mode == "unavailable":
        available = False

    elif simulation_mode == "temporary_failure":
        available = retry_counter >= 2

    elif simulation_mode == "available":
        available = True

    else:
        raise ValueError("Unknown service simulation mode.")

    return {
        "serviceAvailable": available
    }


def check_organic_certification(producer_id):
    """check whether a producer has valid organic certification."""

    certification = get_certification(producer_id)

    if certification is None:
        return {
            "certificationValid": False,
            "certificationStatus": "not_verified",
            "certificationReason": "No certification found."
        }

    if certification.get("valid") is not True:
        return {
            "certificationValid": False,
            "certificationStatus": "not_verified",
            "certificationReason": "Certification is invalid."
        }

    expiry_date = certification.get("expiryDate")

    if not isinstance(expiry_date, datetime):
        return {
            "certificationValid": False,
            "certificationStatus": "not_verified",
            "certificationReason": "Invalid expiry date."
        }

    # mongoDB may return UTC dates without tz infoo
    if expiry_date.tzinfo is None:
        expiry_date = expiry_date.replace(
            tzinfo=timezone.utc
        )

    if expiry_date <= datetime.now(timezone.utc):
        return {
            "certificationValid": False,
            "certificationStatus": "not_verified",
            "certificationReason": "Certification has expired."
        }

    return {
        "certificationValid": True,
        "certificationStatus": "verified",
        "certificationReason": "Valid organic certification.",
        "certificateID": certification["certificateID"]
    }