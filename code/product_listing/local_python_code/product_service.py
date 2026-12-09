from decimal import Decimal

from bson.decimal128 import Decimal128

from database.repositories import (
    save_product,
    create_audit_log
)

from local_python_code.validation import (
    validate_product_information
)


def publish_product(data, is_organic):
    """Publish a validated product to the marketplace."""

    # ensure that the listing has a unique identifier
    listing_id = data.get("listingID")

    if not isinstance(listing_id, str) or not listing_id.strip():
        raise ValueError("A valid listing ID is required.")

    if not isinstance(is_organic, bool):
        raise ValueError("Organic status must be Boolean.")

    # revalidate product information before persistence
    validation = validate_product_information(data)

    if not validation["informationValid"]:
        raise ValueError(
            f"Invalid product: {validation['validationErrors']}"
        )

    # prevent unverified products being published as organic
    if is_organic and data.get("certificationValid") is not True:
        raise ValueError(
            "organic products require valid certification."
        )

    if is_organic:
        certification_status = "verified"

    elif (
        data["organicClaimed"]
        or data["wantsOrganicCertification"]
    ):
        certification_status = "not_verified"

    else:
        certification_status = "not_claimed"

    # construct the MongoDB product document
    product = {
        "listingID": listing_id,
        "producerID": data["producerID"],
        "productName": data["productName"].strip(),
        "productDescription": data["productDescription"].strip(),
        "price": Decimal128(
            Decimal(str(data["price"])).quantize(
                Decimal("0.01")
            )
        ),
        "currency": "GBP",
        "stockQuantity": data["stockQuantity"],
        "isOrganic": is_organic,
        "certificationValid": is_organic,
        "certificationStatus": certification_status,
        "listingStatus": "active"
    }

    if data.get("reviewComments"):
        product["reviewComments"] = data["reviewComments"]

    # persist the product
    saved_product = save_product(product)

    # record the publication in the audit log - USE OF AI HERE TO GUIDE ON CREATING AUDIT LOG - UNDERSTOOD CODE AFTER - THROUGH EVIDENCE COMMENTS
    create_audit_log(
        listing_id=listing_id,     #create an audit log after the product has been successfully saved - improve transparency and traceability with mongoDB
    #this provides a historical record of product publication activity
        producer_id=saved_product["producerID"],   #use the unique listing id to link audit record
        # to correspondingg product in the database
        action="PRODUCT_PUBLISHED",       #retrieve the producer id from the saved product
        # to identify which producer is responsible for the listing
        details={ #store  any additional information about published product
        # using dictionarey of relevant product attributes
            "productName": saved_product["productName"], #if non organic or organic
            "isOrganic": saved_product["isOrganic"], #if published
            "certificationStatus": saved_product[
                "certificationStatus" #record final certification status of product
            # this provides evidence of the certification outcome
            ]
        }
    )

    # rturn serialisable process variables to Camunda
    return {
        "listingID": listing_id,
        "listingPublished": True,
        "listingStatus": saved_product["listingStatus"],
        "isOrganic": saved_product["isOrganic"],
        "certificationStatus": saved_product[
            "certificationStatus"
        ]
    }