VERIFIED_HUMAN_BADGE_TEMPLATE = (
    "Verified Human: This creator completed an additional Provenance Guard "
    "verification step. Certificate ID: {certificate_id}."
)


def build_verified_human_badge(certificate_id):
    return VERIFIED_HUMAN_BADGE_TEMPLATE.format(certificate_id=certificate_id)


def certificate_to_public(record):
    if record is None:
        return None

    return {
        "certificate_id": record["certificate_id"],
        "creator_id": record["creator_id"],
        "status": record["status"],
        "verification_method": record["verification_method"],
        "issued_at": record["issued_at"],
        "expires_at": record.get("expires_at"),
    }
